#!/usr/bin/env python3
"""Google Search Console: normalised snapshot from a connector, an export, or (optional) the API.

Data comes, in this order (references/google-access.md):
  1. an official Search Console connector in the session: save its rows as JSON, then `snapshot --from-json`;
  2. an export from the Search Console interface (Performance > Export > CSV): `snapshot --from-csv Queries.csv Pages.csv`;
     the generative AI report export: `--ai-from-csv` (or `--ai-from-json`);
  3. only when the user already has Google credentials in the environment (GOOGLE_ACCESS_TOKEN,
     GOOGLE_APPLICATION_CREDENTIALS, gcloud): the API, which also pulls Google's own branded flag, the generative AI
     scope and web multimodal (Lens, Circle to Search) where the property has them.
The plugin has no Google login of its own. Windows end 3 days before today. Every snapshot carries `warnings`:
known Search Console data faults (impressions 2025-05-13 to 2026-04-27) and Google updates inside the window."""
from __future__ import annotations

import csv
import os
import sys
import urllib.parse
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ww_lib import cli, connect, google_auth, state as st  # noqa: E402

API = "https://www.googleapis.com/webmasters/v3"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
SCOPE = ["https://www.googleapis.com/auth/webmasters.readonly"]


def _token() -> str:
    try:
        return google_auth.access_token(SCOPE)
    except google_auth.NoCredentials as ex:
        cli.die(cli.EXIT_NOCREDS, str(ex))
    return ""


def _prop(args: Any, state: Any) -> str:
    p = getattr(args, "property", None) or ((st.load_config(state).get("connectors") or {}).get("gsc") or {}).get("property")
    if not p:
        cli.die(cli.EXIT_USAGE, "Set --property (e.g. sc-domain:example.de) or connectors.gsc.property in config.json")
    return p


def query(token: str, prop: str, start: str, end: str, dims: List[str], search_type: str = "web",
          scope: Optional[str] = None) -> List[Dict[str, Any]]:
    rows, start_row = [], 0
    while True:
        body: Dict[str, Any] = {"startDate": start, "endDate": end, "dimensions": dims, "type": search_type,
                                "rowLimit": 25000, "startRow": start_row, "dataState": "final"}
        if scope:
            body["scope"] = scope
        res = connect.get_json("%s/sites/%s/searchAnalytics/query" % (API, urllib.parse.quote(prop, safe="")), token, "POST", body)
        batch = res.get("rows") or []
        rows += batch
        if len(batch) < 25000:
            return rows
        start_row += 25000


def inspect(token: str, prop: str, url: str) -> Dict[str, Any]:
    r = connect.get_json(INSPECT, token, "POST", {"inspectionUrl": url, "siteUrl": prop, "languageCode": "de"})
    idx = ((r.get("inspectionResult") or {}).get("indexStatusResult")) or {}
    return {"url": url, "verdict": idx.get("verdict"), "coverage_state": idx.get("coverageState"),
            "google_canonical": idx.get("googleCanonical"), "user_canonical": idx.get("userCanonical"),
            "last_crawl": idx.get("lastCrawlTime")}


def _norm_rows(raw: List[Dict[str, Any]], terms: list) -> List[Dict[str, Any]]:
    out = []
    for r in raw:
        page, q = (r.get("keys") or [None, None])[:2]
        out.append({"page": page, "query": q, "clicks": r.get("clicks", 0), "impressions": r.get("impressions", 0),
                    "ctr": round(r.get("ctr", 0), 4), "position": round(r.get("position", 0), 1),
                    "branded": connect.is_branded(q or "", terms)})
    return out


def aggregate_pages(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    agg: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        a = agg.setdefault(r["page"], {"page": r["page"], "clicks": 0, "impressions": 0, "_pos": 0.0})
        a["clicks"] += r["clicks"]
        a["impressions"] += r["impressions"]
        a["_pos"] += r["position"] * r["impressions"]
    for a in agg.values():
        a["position"] = round(a.pop("_pos") / a["impressions"], 1) if a["impressions"] else None
    return sorted(agg.values(), key=lambda a: -a["impressions"])


def _from_csv(path: str, terms: list) -> List[Dict[str, Any]]:
    """One Search Console export file. The interface exports queries and pages as separate files (no
    page x query pairs): cannibalisation needs a connector or the API."""
    keymap = {"page": ("page", "seite", "top pages", "url"), "query": ("query", "suchanfrage", "top queries"),
              "clicks": ("clicks", "klicks"), "impressions": ("impressions", "impressionen"), "position": ("position",)}
    rows = []
    with open(path, encoding="utf-8-sig") as fh:
        for raw in csv.DictReader(fh):
            low = {k.strip().lower(): v for k, v in raw.items() if k}
            def g(field: str) -> Any:
                return next((low[k] for k in keymap[field] if k in low), None)
            num = lambda v: float(str(v).replace("%", "").replace(".", "").replace(",", ".")) if v not in (None, "") else 0.0  # noqa: E731
            q = g("query") or ""
            rows.append({"page": g("page"), "query": q or None, "clicks": int(num(g("clicks"))), "impressions": int(num(g("impressions"))),
                         "ctr": None, "position": float(str(g("position") or "0").replace(",", ".")), "branded": connect.is_branded(q, terms)})
    return rows


def soft(fn: Any, *a: Any, **kw: Any) -> Optional[Any]:
    """An optional extra pull: a refusal (no rows for this property, API error) is "not available", not a failure."""
    try:
        return fn(*a, **kw)
    except SystemExit:
        return None


def branded_flag(value: Any) -> Optional[bool]:
    """Google's brandedClassification value -> True / False / None."""
    v = str(value or "").lower().replace("-", "_")
    if not v:
        return None
    return False if ("non" in v or "not" in v) else (True if "brand" in v else None)


def apply_google_brand(rows: List[Dict[str, Any]], classified: List[Dict[str, Any]]) -> int:
    """Overwrite the name heuristic with Google's own branded flag where Google has one. Returns rows changed."""
    flag = {}
    for r in classified:
        keys = r.get("keys") or []
        if len(keys) >= 2 and branded_flag(keys[1]) is not None:
            flag[keys[0]] = branded_flag(keys[1])
    n = 0
    for r in rows:
        if r.get("query") in flag:
            r["branded"], r["branded_source"] = flag[r["query"]], "google"
            n += 1
    return n


def _rows_from_json(data: Any, terms: list) -> List[Dict[str, Any]]:
    """Connector output: the API shape {"rows": [{"keys": [...]}]} with dims page,query, or a list of flat rows
    with page / query / clicks / impressions / ctr / position (any of page or query may be missing)."""
    raw = data.get("rows", data) if isinstance(data, dict) else data
    if not isinstance(raw, list):
        cli.die(cli.EXIT_USAGE, "JSON must be a list of rows or an object with 'rows'")
    if raw and isinstance(raw[0], dict) and "keys" in raw[0]:
        return _norm_rows(raw, terms)
    out = []
    for r in raw:
        q = r.get("query") or None
        out.append({"page": r.get("page") or None, "query": q, "clicks": int(r.get("clicks") or 0),
                    "impressions": int(r.get("impressions") or 0), "ctr": r.get("ctr"),
                    "position": float(r.get("position") or 0), "branded": connect.is_branded(q or "", terms)})
    return out


def ai_block(rows: List[Dict[str, Any]], origin: str) -> Dict[str, Any]:
    """Generative AI report (AI Overviews, AI Mode): pages with clicks, impressions, CTR. No position, no queries."""
    pages = []
    for r in rows:
        page = (r.get("keys") or [None])[0] if "keys" in r else (r.get("page") or r.get("top pages") or r.get("seite"))
        c, i = int(r.get("clicks") or 0), int(r.get("impressions") or 0)
        pages.append({"page": page, "clicks": c, "impressions": i, "ctr": round(c / i, 4) if i else None})
    pages.sort(key=lambda x: -x["impressions"])
    return {"origin": origin, "since": "2026-05-18", "pages": pages,
            "totals": {"clicks": sum(x["clicks"] for x in pages), "impressions": sum(x["impressions"] for x in pages)}}


def _ai_from_file(path: str) -> List[Dict[str, Any]]:
    if path.lower().endswith(".json"):
        d = st.load_json(path)
        return d.get("rows", d) if isinstance(d, dict) else d
    rows = []
    with open(path, encoding="utf-8-sig") as fh:
        for raw in csv.DictReader(fh):
            low = {k.strip().lower(): v for k, v in raw.items() if k}
            num = lambda v: int(float(str(v or "0").replace(".", "").replace(",", ".") or 0))  # noqa: E731
            rows.append({"page": low.get("top pages") or low.get("page") or low.get("seite") or low.get("url"),
                         "clicks": num(low.get("clicks") or low.get("klicks")),
                         "impressions": num(low.get("impressions") or low.get("impressionen"))})
    return rows


def cmd_sites(args: Any) -> int:
    res = connect.get_json(API + "/sites", _token())
    cli.emit(res.get("siteEntry", []), args)
    return cli.EXIT_OK


def cmd_query(args: Any) -> int:
    state = st.find_state(".") if not getattr(args, "state", None) else st.resolve_state_arg(args.state)
    start, end = connect.gsc_window(args.days)
    rows = query(_token(), _prop(args, state), start, end, args.dims.split(","))
    cli.emit(rows, args)
    return cli.EXIT_OK


def cmd_inspect(args: Any) -> int:
    state = st.find_state(".")
    cli.emit([inspect(_token(), _prop(args, state), u) for u in args.urls], args)
    return cli.EXIT_OK


def cmd_sitemaps(args: Any) -> int:
    state = st.find_state(".")
    p = _prop(args, state)
    cli.emit(connect.get_json("%s/sites/%s/sitemaps" % (API, urllib.parse.quote(p, safe="")), _token()).get("sitemap", []), args)
    return cli.EXIT_OK


def cmd_snapshot(args: Any) -> int:
    state = st.require_state(args)
    terms = connect.brand_terms(st.load_business(state))
    start, end = connect.gsc_window(args.days)
    extra: Dict[str, Any] = {}
    if args.from_json or args.from_csv:
        rows, insp = [], []
        for f in args.from_csv or []:
            rows += _from_csv(f, terms)
        if args.from_json:
            rows += _rows_from_json(st.load_json(args.from_json), terms)
        origin = "connector" if args.from_json else "csv"
        if args.start and args.end:
            start, end = args.start, args.end
    else:
        tok, prop = _token(), _prop(args, state)
        rows = _norm_rows(query(tok, prop, start, end, ["page", "query"]), terms)
        insp = [inspect(tok, prop, u) for u in (args.inspect or [])]
        origin = "api"
        brand = soft(query, tok, prop, start, end, ["query", "brandedClassification"])
        extra["branded_by_google"] = apply_google_brand(rows, brand) if brand else None
        ai = soft(query, tok, prop, max(start, "2026-05-18"), end, ["page"], "web", "generativeAi")
        if ai is not None:
            extra["generative_ai"] = ai_block(ai, "api")
        mm = soft(query, tok, prop, start, end, ["page"], "webMultimodal")
        if mm is not None:
            extra["multimodal"] = {"pages": aggregate_pages(_norm_rows([{"keys": [r["keys"][0], None], **{k: v for k, v in r.items() if k != "keys"}}
                                                                         for r in mm], terms))}
    if args.ai_from_csv or args.ai_from_json:
        extra["generative_ai"] = ai_block(_ai_from_file(args.ai_from_csv or args.ai_from_json), "connector" if args.ai_from_json else "csv")
    if not any(r.get("page") and r.get("query") for r in rows):
        extra["limits"] = ["no page x query pairs: cannibalisation and per-page queries not checked"]
    warnings = connect.window_warnings(start, end)
    path = connect.write_snapshot(state, "gsc", {"rows": rows, "pages": aggregate_pages([r for r in rows if r["page"]]),
                                                 "inspection": insp, "brand_terms": terms, "warnings": warnings, **extra},
                                  origin, (start, end))
    human = "GSC snapshot: %s (%d rows, %s)" % (path, len(rows), origin)
    if any(w["kind"] == "data_fault" for w in warnings):
        human += "\nAchtung: Zeitraum überschneidet den Search-Console-Fehler bei Impressionen (2025-05-13 bis 2026-04-27); Klicks sind korrekt."
    cli.emit({"snapshot": path, "rows": len(rows), "origin": origin, "warnings": warnings}, args, human)
    return cli.EXIT_OK


def main() -> int:
    p = cli.base_parser(__doc__, "examples:\n  gsc.py snapshot --from-json .white-whale-growth/in/gsc-rows.json --start 2026-09-20 --end 2026-12-18\n"
                                 "  gsc.py snapshot --from-csv Queries.csv Pages.csv --ai-from-csv GenerativeAI-Pages.csv")
    subs = cli.add_subcommands(p)
    cli.add_sub(subs, "sites", "properties the credentials can read").set_defaults(fn=cmd_sites)
    sp = cli.add_sub(subs, "query", "raw search analytics rows")
    sp.add_argument("--property", default=None)
    sp.add_argument("--days", type=int, default=90)
    sp.add_argument("--dims", default="page,query")
    sp.set_defaults(fn=cmd_query)
    sp = cli.add_sub(subs, "inspect", "URL inspection (2,000 per day per site)")
    sp.add_argument("urls", nargs="+")
    sp.add_argument("--property", default=None)
    sp.set_defaults(fn=cmd_inspect)
    sp = cli.add_sub(subs, "sitemaps", "sitemap status")
    sp.add_argument("--property", default=None)
    sp.set_defaults(fn=cmd_sitemaps)
    sp = cli.add_sub(subs, "snapshot", "write snapshots/<date>/gsc.json")
    sp.add_argument("--property", default=None)
    sp.add_argument("--days", type=int, default=90)
    sp.add_argument("--inspect", nargs="*", default=None, help="URLs to inspect (money pages)")
    sp.add_argument("--from-csv", nargs="+", default=None, help="Search Console export files (Queries.csv, Pages.csv)")
    sp.add_argument("--from-json", default=None, help="rows saved from a Search Console connector")
    sp.add_argument("--ai-from-csv", default=None, help="generative AI report export (pages)")
    sp.add_argument("--ai-from-json", default=None, help="generative AI rows saved from a connector")
    sp.add_argument("--start", default=None, help="window start of the imported data (ISO date)")
    sp.add_argument("--end", default=None, help="window end of the imported data (ISO date)")
    sp.set_defaults(fn=cmd_snapshot)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
