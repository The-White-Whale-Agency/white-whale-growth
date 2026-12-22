#!/usr/bin/env python3
"""Opportunity detection from the client's own data: striking-distance queries, CTR outliers, uncovered clusters,
prune candidates, cannibalisation, long and question queries, GA4 findings (missing key events, money pages without conversions, low
engagement, Search Console vs GA4 gap), review velocity gap, seasonal triggers, changed sources, a missing
monthly project report, and content decay (pages that lost clicks against a snapshot 60+ days older). Summaries, not
tasks: branded vs non-branded clicks, generative AI clicks, and the data warnings of the snapshot.
Writes snapshots/<date>/opportunities.json for plan.py.
`coverage` lists which questions (keywords.json and leads.py question) the target page does not speak about."""
from __future__ import annotations

import os
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from twwa_lib import cli, connect, htmlx, http, spend, state as st, textde  # noqa: E402


def _curve() -> Dict[str, Any]:
    return st.load_json(spend.DATA_DIR / "ctr-curve.json", {}) or {}


def expected_ctr(pos: float, curve: Dict[str, Any]) -> float:
    pts = sorted((int(k), v) for k, v in curve.get("by_position", {}).items())
    for p, v in pts:
        if pos <= p:
            return v
    return pts[-1][1] if pts else 0.0


def long_queries(rows: List[Dict[str, Any]], cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Long and question queries with the page that currently answers them (principle P7). Grouping by meaning is the
    model's job. A price word also counts as the tail of a German compound ("dachsanierungskosten")."""
    lt = cfg["thresholds"]["longtail"]
    words, tails = set(lt["question_words"]), tuple(lt["compound_tails"])
    agg: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        q = (r.get("query") or "").lower().strip()
        if not q or r.get("branded"):
            continue
        tokens = q.split()
        question = any(t in words or t.endswith(tails) for t in tokens)
        if len(tokens) < lt["min_words"] and not question:
            continue
        a = agg.setdefault(q, {"query": q, "impressions": 0, "clicks": 0, "weighted": 0.0, "pages": {}, "question": question})
        a["impressions"] += r.get("impressions") or 0
        a["clicks"] += r.get("clicks") or 0
        a["weighted"] += (r.get("position") or 0) * (r.get("impressions") or 0)
        if r.get("page"):
            a["pages"][r["page"]] = a["pages"].get(r["page"], 0) + (r.get("impressions") or 0)
    out = [{"query": a["query"], "impressions": a["impressions"], "clicks": a["clicks"],
            "position": round(a["weighted"] / a["impressions"], 1) if a["impressions"] else None,
            "page": max(a["pages"], key=a["pages"].get) if a["pages"] else None, "question": a["question"]} for a in agg.values()]
    return sorted(out, key=lambda i: (-i["impressions"], i["query"]))[:lt["max_items"]]


def cannibalisation(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    byq: Dict[str, Dict[str, Dict[str, float]]] = {}
    for r in rows:
        if not r.get("query") or not r.get("page") or r.get("branded"):
            continue
        a = byq.setdefault(r["query"], {}).setdefault(r["page"].split("#")[0], {"imp": 0, "pos": 0.0})
        a["imp"] += r["impressions"]
        a["pos"] += r["position"] * r["impressions"]
    out = []
    for q, pages in byq.items():
        tot = sum(p["imp"] for p in pages.values())
        big = [(u, p["imp"], p["pos"] / p["imp"]) for u, p in pages.items() if p["imp"] and p["imp"] >= 0.2 * tot]
        if len(big) >= 2 and abs(big[0][2] - big[1][2]) <= 10 and tot >= 50:
            big.sort(key=lambda x: x[2])
            out.append({"query": q, "pages": [{"page": u, "impressions": i, "position": round(p, 1)} for u, i, p in big],
                        "owner_page": big[0][0], "advice_de": "eine Seite als Eigentümer festlegen; die andere differenzieren, verlinken oder zusammenführen"})
    return out


def ga4_items(cfg: Dict[str, Any], gsc: Optional[Dict[str, Any]], ga: Dict[str, Any]) -> List[Dict[str, Any]]:
    """GA4 detectors (pure): missing key events, money pages with organic visits but no key event, pages that lose
    visitors at once, and the gap between Search Console clicks and GA4 organic sessions (consent, broken tag)."""
    th = (cfg.get("thresholds") or {}).get("ga4") or {}
    min_s = th.get("min_page_sessions", 30)
    items: List[Dict[str, Any]] = []
    totals = ga.get("totals") or {}
    pages = ga.get("organic_pages") or []
    if not totals.get("key_events") and totals.get("sessions", 0) >= min_s:
        items.append(dict(kind="no_key_events", action_type="tracking_fix", priority_group=1,
                          reason_de="GA4 zählt keine Key Events: Formular-Absendungen und Klicks auf die Telefonnummer als Key Event einrichten, sonst bleibt jede Wirkung unsichtbar"))
    else:
        money = {("/" + m.strip("/")) if m.strip("/") else "/" for m in (cfg.get("site") or {}).get("money_pages") or ["/"]}
        for pg in pages:
            if pg["page"] in money and pg["sessions"] >= min_s and not pg["key_events"]:
                items.append(dict(kind="traffic_no_conversion", action_type="cro_change", priority_group=3, page=pg["page"], sessions=pg["sessions"],
                                  reason_de="%s: %d organische Besuche, aber keine Anfrage als Key Event. Anfrageweg (Formular, Telefon, Button) über dem Falz prüfen" % (pg["page"], pg["sessions"])))
    low = [p for p in pages if p["sessions"] >= min_s and p.get("engagement_rate") is not None and p["engagement_rate"] < th.get("low_engagement_rate", 0.3)]
    for pg in sorted(low, key=lambda p: -p["sessions"])[:5]:
        items.append(dict(kind="low_engagement", action_type="onpage_rewrite", priority_group=3, page=pg["page"], sessions=pg["sessions"],
                          engagement_rate=pg["engagement_rate"],
                          reason_de="%s: nur %.0f %% der organischen Besuche bleiben aktiv. Einstieg und direkte Antwort auf die Suchabsicht prüfen" % (pg["page"], 100 * pg["engagement_rate"])))
    clicks = sum(r.get("clicks", 0) for r in (gsc or {}).get("rows", []))
    org = (ga.get("organic") or {}).get("sessions", 0)
    if gsc and clicks >= th.get("tracking_gap_min_clicks", 100) and org < clicks * th.get("tracking_gap_ratio", 0.5):
        items.append(dict(kind="tracking_gap", action_type=None, priority_group=6, clicks=clicks, sessions=org,
                          reason_de="GA4 sieht %d organische Sitzungen bei %d Klicks in der Search Console: meist fehlende Einwilligung, selten ein defektes Tag. GA4-Zahlen nur als Richtung lesen, Tag und Einwilligungsmodus prüfen" % (org, clicks)))
    return items


def _page_clicks(snap: Dict[str, Any]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for r in snap.get("rows", []):
        if r.get("page"):
            out[r["page"]] = out.get(r["page"], 0) + (r.get("clicks") or 0)
    return out


def decay(state: Path, latest: Dict[str, Any], min_lost: int = 20, min_drop: float = 0.3, min_age: int = 60) -> List[Dict[str, Any]]:
    """Pages whose clicks fell by min_drop and at least min_lost clicks against the newest snapshot at least
    min_age days older. Clicks only: impressions were inflated in Search Console until 2026-04-27."""
    end = (latest.get("range") or {}).get("end")
    if not end:
        return []
    older = None
    for f in sorted(state.glob("snapshots/*/gsc.json"), reverse=True):
        d = st.load_json(f) or {}
        e = (d.get("range") or {}).get("end")
        if e and st.parse_date(e) and (st.parse_date(end) - st.parse_date(e)).days >= min_age:
            older = d
            break
    if not older:
        return []
    now, then = _page_clicks(latest), _page_clicks(older)
    days = lambda s: max(1, ((st.parse_date(s["range"]["end"]) - st.parse_date(s["range"]["start"])).days + 1))  # noqa: E731
    scale = days(older) / days(latest)  # equal-length windows: 1.0
    upd = [w["id"] for w in connect.window_warnings(older["range"]["start"], end) if w["kind"] == "google_update"]
    out = []
    for page, c0 in then.items():
        c1 = now.get(page, 0) * scale
        if c0 - c1 >= min_lost and c1 <= c0 * (1 - min_drop):
            out.append({"page": page, "clicks_before": round(c0), "clicks_now": round(c1), "updates_between": upd})
    return sorted(out, key=lambda x: x["clicks_now"] - x["clicks_before"])


def summaries(gsc: Dict[str, Any]) -> Dict[str, Any]:
    rows = gsc.get("rows", [])
    b = sum(r.get("clicks") or 0 for r in rows if r.get("branded") is True)
    nb = sum(r.get("clicks") or 0 for r in rows if r.get("branded") is False)
    out: Dict[str, Any] = {"brand_split": {"branded_clicks": b, "non_branded_clicks": nb,
                                            "source": "google" if any(r.get("branded_source") == "google" for r in rows) else "name_guess"}}
    if gsc.get("generative_ai"):
        out["generative_ai"] = gsc["generative_ai"].get("totals")
    if gsc.get("warnings"):
        out["warnings"] = gsc["warnings"]
    return out


def detect(state: Path) -> Dict[str, Any]:
    cfg, b = st.load_config(state), st.load_business(state) or {}
    gsc = st.load_latest_snapshot(state, "gsc")
    out: Dict[str, Any] = {"date": st.today(), "items": [], "long_queries": [], "not_checked": []}
    add = lambda **kw: out["items"].append(kw)  # noqa: E731
    if gsc:
        out["long_queries"] = long_queries(gsc.get("rows", []), cfg)
        curve = _curve()
        agg: Dict[tuple, Dict[str, float]] = {}
        for r in gsc.get("rows", []):
            if r.get("query") and r.get("page"):
                a = agg.setdefault((r["query"], r["page"]), {"c": 0, "i": 0, "p": 0.0, "branded": r.get("branded")})
                a["c"] += r["clicks"]
                a["i"] += r["impressions"]
                a["p"] += r["position"] * r["impressions"]
        for (q, page), a in agg.items():
            if not a["i"]:
                continue
            pos = a["p"] / a["i"]
            if 8 <= pos <= 20 and a["i"] >= 50:
                add(kind="striking_distance", action_type="page_refresh", priority_group=6, query=q, page=page, impressions=a["i"],
                    position=round(pos, 1), reason_de="Position %.1f bei %d Impressionen: Seite mit Belegen und Antworten ausbauen" % (pos, a["i"]))
            exp = expected_ctr(pos, curve)
            if a["i"] >= curve.get("min_impressions", 100) and not a["branded"] and pos <= 10 and a["c"] / a["i"] < exp * curve.get("outlier_share", 0.5):
                add(kind="ctr_outlier", action_type="onpage_rewrite", priority_group=3, query=q, page=page, ctr=round(a["c"] / a["i"], 4),
                    expected=exp, reason_de="CTR %.1f %% statt erwartet ~%.1f %%: Title und Beschreibung schärfen (Ort, Leistung, Beleg)" % (100 * a["c"] / a["i"], 100 * exp))
        for c in cannibalisation(gsc.get("rows", [])):
            add(kind="cannibalisation", action_type="page_consolidate", priority_group=6, query=c["query"], pages=c["pages"], reason_de=c["advice_de"])
        for d in decay(state, gsc)[:10]:
            add(kind="content_decay", action_type="page_refresh", priority_group=6, page=d["page"], clicks_before=d["clicks_before"],
                clicks_now=d["clicks_now"], reason_de="Klicks %d -> %d gegenüber dem früheren Zeitraum: Fakten, Belege und Antworten auffrischen%s" % (
                    d["clicks_before"], d["clicks_now"], " (dazwischen: %s)" % ", ".join(d["updates_between"]) if d["updates_between"] else ""))
        out["summary"] = summaries(gsc)
    else:
        out["not_checked"].append("gsc")
    ga = st.load_latest_snapshot(state, "ga4")
    if ga:
        out["items"] += ga4_items(cfg, gsc, ga)
    else:
        out["not_checked"].append("ga4")
    for c in (st.load_json(state / "keywords.json", {}) or {}).get("clusters", []):
        if c.get("target") and not c.get("target_page"):
            add(kind="uncovered_cluster", action_type="new_page" if cfg.get("tier") == "scale" else "onpage_rewrite", priority_group=6,
                cluster=c["id"], queries=st.cluster_queries(c)[:3],
                reason_de="Keine Zielseite für %s" % ", ".join(st.cluster_queries(c)[:2]))
    try:
        from page_gates import prune_candidates  # type: ignore
        pr = prune_candidates(state, cfg)
        for cand in pr.get("candidates", []):
            add(kind="prune", action_type="page_consolidate", priority_group=6, page=cand.get("page") or cand.get("url"),
                reason_de="90+ Tage ohne Klicks und Anfragen: zusammenführen")
    except Exception as ex:  # noqa: BLE001
        out["not_checked"].append("prune (%s)" % ex)
    gbp = st.load_latest_snapshot(state, "gbp")
    if gbp:
        rev = gbp.get("reviews") or {}
        if rev.get("last_90") is not None and rev["last_90"] < 3:
            add(kind="review_velocity", action_type="review_engine", priority_group=4, value=rev["last_90"],
                reason_de="Nur %d neue Bewertungen in 90 Tagen (Ziel: mindestens 1 pro Monat)" % rev["last_90"])
        prof = gbp.get("profile") or {}
        # only judge fields the snapshot carries: a manual export without them is "not checked", not "empty"
        missing = [label for key, label in (("hours", "Öffnungszeiten"), ("services", "Leistungen")) if key in prof and not prof[key]]
        if missing:
            add(kind="gbp_profile_gap", action_type="gbp_content_edit", priority_group=2,
                reason_de="Im Business Profile fehlen: %s (nur echte Angaben des Inhabers eintragen)" % ", ".join(missing))
    else:
        out["not_checked"].append("gbp")
    ai_control = (cfg.get("checks") or {}).get("search_ai_control")
    if ai_control != "included":
        add(kind="ai_control_unchecked", action_type=None, priority_group=3,
            reason_de=("Website ist von den KI-Funktionen der Google-Suche ausgeschlossen: mit dem Inhaber klären"
                       if ai_control == "excluded" else
                       "Search Console > Einstellungen > Search generative AI control prüfen und in config.checks.search_ai_control eintragen"))
    seas = (st.load_json(spend.DATA_DIR / "seasonality.json", {}) or {}).get("trades", {}).get(b.get("trade") or "", {})
    month = st.today_date().month
    if seas and seas.get("prepare_month") == month:
        add(kind="seasonal", action_type="page_refresh", priority_group=6, topics=seas.get("topics_de"),
            reason_de="Saison beginnt bald: %s jetzt aktualisieren" % ", ".join(seas.get("topics_de", [])))
    if (cfg.get("owner_input") or {}).get("monthly_project_report"):
        inbox = state / "evidence" / "inbox"
        recent = [f for f in inbox.glob("*") if f.is_file() and (st.today_date() - st.parse_date(f.name[:7] + "-01")).days <= 45] if inbox.is_dir() else []
        if not recent and not any(p.name[:7] == st.today()[:7] for p in (state / "evidence" / "projects").glob("*.json")):
            add(kind="missing_project_report", action_type=None, priority_group=6,
                reason_de="Kein Projektbericht diesen Monat: Fotos und 3 Sätze beim Inhaber anfragen")
    for f in (st.load_json(state / "evidence" / "facts.json", {}) or {}).get("facts", []) if isinstance(st.load_json(state / "evidence" / "facts.json", {}), dict) else []:
        if f.get("changed_on") and f.get("changed_on") >= st.today()[:7]:
            add(kind="source_changed", action_type="page_refresh", priority_group=6, fact=f.get("id"), reason_de="Quelle geändert: %s prüfen" % f.get("claim"))
    return out


# words that carry no topic in a question (German and English)
FILLER = frozenset("""was wie wo wann warum wer welche welcher welches welchen kann koennen ist sind wird werden der die das den dem des
ein eine einen einem einer mein meine ich du sie es man wir fuer von mit bei in im am an auf zu zum zur und oder auch nicht gibt muss
muessen darf soll brauche braucht viel viele lange oft nach aus bis vor ueber unter ohne als noch schon dann denn man what how where when why who which can could is are be the a an my your i you it we
for of with at in on to and or do does did need much many long often there any""".split())


def _stems(text: str) -> List[str]:
    """Content words cut short, so that German and English endings do not hide a match (kostet/Kosten, dauern/dauert)."""
    words = re.findall(r"[a-z0-9]+", textde.fold_umlauts(text or "").lower())
    return [w[:max(4, len(w) - 3)] for w in words if w not in FILLER and len(w) > 2]


def _says(stems: List[str], text: str) -> bool:
    words = re.findall(r"[a-z0-9]+", textde.fold_umlauts(text or "").lower())
    hits = sum(1 for s in stems if any(s in w for w in words))
    return bool(stems) and hits >= len(stems) - len(stems) // 3  # one word of three may differ; two words must both be there


def _load_page(path: str, dist: Optional[str], base: str) -> Optional[htmlx.Page]:
    if dist:
        rel = path.strip("/")
        for f in ([Path(dist) / rel / "index.html", Path(dist) / (rel + ".html")] if rel else [Path(dist) / "index.html"]):
            if f.is_file():
                return htmlx.parse(f.read_text(encoding="utf-8", errors="replace"), path)
        return None
    try:
        r = http.fetch(urllib.parse.urljoin(base, path))
    except http.FetchError:
        return None
    return htmlx.parse(r.text, r.url) if r.status == 200 else None


def coverage(state: Path, dist: Optional[str] = None) -> List[Dict[str, Any]]:
    """Per question: heading (a heading asks or names it), text (one passage speaks about it), missing, or no_page.
    It finds words, not answers: the model still reads whether the answer is good."""
    base = (st.load_business(state) or {}).get("url") or ""
    asked = [(q, c.get("target_page"), "keywords") for c in (st.load_json(state / "keywords.json", {}) or {}).get("clusters", [])
             for q in c.get("questions") or []]
    asked += [(r["question"], r.get("page"), "customer") for r in st.read_jsonl(state / "questions.jsonl")]
    pages: Dict[str, Optional[htmlx.Page]] = {}
    out = []
    for q, path, source in asked:
        if path and path not in pages:
            pages[path] = _load_page(path, dist, base)
        page = pages.get(path) if path else None
        stems = _stems(q)
        if page is None:
            status = "no_page"
        elif any(_says(stems, h["text"]) for h in page.headings):
            status = "heading"
        elif any(_says(stems, b["text"]) for b in page.text_blocks):
            status = "text"
        else:
            status = "missing"
        out.append({"question": q, "page": path, "source": source, "status": status})
    return out


def cmd_coverage(args: Any) -> int:
    state = st.require_state(args)
    rows = coverage(state, args.dist)
    open_ = [r for r in rows if r["status"] in ("missing", "no_page")]
    cli.emit({"questions": rows, "open": len(open_)}, args, "\n".join("%-8s %-30s %s" % (r["status"], r["page"] or "-", r["question"]) for r in rows) +
             "\n%d von %d Fragen ohne Antwort auf der Zielseite." % (len(open_), len(rows)) if rows else "Keine Fragen erfasst (keywords.json: questions; leads.py question).")
    return cli.EXIT_OK


def cmd_detect(args: Any) -> int:
    state = st.require_state(args)
    res = detect(state)
    path = st.snapshot_dir(state) / "opportunities.json"
    st.save_json(path, res)
    cli.emit(res, args, "\n".join("%-22s %s" % (i["kind"], i["reason_de"]) for i in res["items"]) +
             ("\nnicht geprüft: %s" % ", ".join(res["not_checked"]) if res["not_checked"] else "") + "\n-> %s" % path)
    return cli.EXIT_OK


def cmd_cannibalisation(args: Any) -> int:
    state = st.require_state(args)
    gsc = st.load_latest_snapshot(state, "gsc")
    if not gsc:
        cli.die(cli.EXIT_NOCREDS, "no GSC snapshot: run gsc.py snapshot (or --from-csv)")
    res = cannibalisation(gsc.get("rows", []))
    cli.emit(res, args, "\n".join("%s: %s" % (c["query"], ", ".join("%s (Pos. %s)" % (p["page"], p["position"]) for p in c["pages"])) for c in res) or "Keine Kannibalisierung gefunden.")
    return cli.EXIT_FAIL if res else cli.EXIT_OK


def main() -> int:
    p = cli.base_parser(__doc__, "example:\n  opportunities.py detect")
    subs = cli.add_subcommands(p)
    cli.add_sub(subs, "detect", "all detectors -> snapshots/<date>/opportunities.json").set_defaults(fn=cmd_detect)
    cli.add_sub(subs, "cannibalisation", "own pages competing for one query").set_defaults(fn=cmd_cannibalisation)
    sp = cli.add_sub(subs, "coverage", "questions the target page does not speak about yet")
    sp.add_argument("--dist", default=None, help="built site folder; without it the live pages are fetched")
    sp.set_defaults(fn=cmd_coverage)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
