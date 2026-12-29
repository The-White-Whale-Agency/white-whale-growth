#!/usr/bin/env python3
"""Rivals: which parts of their site they build, and how their strong pages are made. Free: sitemaps and pages only.

study   per rival: the sections of the sitemap (how many pages, how many changed in the last year), then the strong
        pages (found in search results or quoted by AI answers) next to other pages of the same sections

It does not know visitor numbers, positions or a rival's keywords. A difference between strong and other pages is
called a pattern only from 30 pages on; below that the rows are shown and nothing is concluded. A pattern is no cause.
Pages are read politely: robots.txt respected, GET only, half a second between requests."""
from __future__ import annotations

import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ww_lib import cli, htmlx, http, state as st  # noqa: E402
from ww_lib.stats import intervals_overlap, wilson  # noqa: E402

MIN_PAGES, MIN_SIDE = 30, 10          # below these counts no pattern is called
LARGE_SECTION = 100                   # worth a look: are these pages built from one template?
MAX_SITEMAPS, MAX_URLS = 25, 20000
LANG_RE = re.compile(r"^[a-z]{2}([-_][a-z]{2})?$", re.I)
PRICE_RE = re.compile(r"[€$£]\s?\d|\d\s?(€|euro?\b|usd|chf|руб)", re.I)
FAQ_RE = re.compile(r"\bfaq\b|frequently asked|häufige fragen|частые вопросы", re.I)
TRAITS = ("table", "list", "price", "faq", "year_in_title", "number_in_title", "question_heading", "author", "date_shown", "form")


def section(url: str) -> str:
    """First folder of the address, without a language folder: /en/guides/x -> /guides/"""
    parts = [p for p in urllib.parse.urlsplit(url).path.split("/") if p]
    if parts and LANG_RE.match(parts[0]):
        parts = parts[1:]
    return "/%s/" % parts[0] if parts else "/"


class Reader:
    def __init__(self, delay: float, allow_private: bool):
        self.delay, self.private, self.last = 0.0 if http.fixture_active() else delay, allow_private, 0.0

    def get(self, url: str, max_bytes: int = 3_000_000) -> Optional[http.Response]:
        try:
            if not http.robots_allows(url, allow_private=self.private):
                return None
            time.sleep(max(0.0, self.last + self.delay - time.time()))
            r = http.fetch(url, max_bytes=max_bytes, allow_private=self.private)
            self.last = time.time()
            return r if r.ok else None
        except http.FetchError:
            return None


def read_sitemap(rd: Reader, base: str) -> List[Dict[str, Any]]:
    _, info = http.robots_for(base + "/", allow_private=rd.private)
    named = [l.split(":", 1)[1].strip() for l in (info.get("text") or "").splitlines() if l.lower().startswith("sitemap:")]
    queue = named or [base + "/sitemap.xml", base + "/sitemap_index.xml", base + "/sitemap-index.xml"]
    seen, out, host = set(), {}, htmlx.bare_host(urllib.parse.urlsplit(base).netloc)
    while queue and len(seen) < MAX_SITEMAPS and len(out) < MAX_URLS:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        r = rd.get(sm, 20_000_000)
        # a sitemap has no use for a document type; refusing it keeps entity tricks out
        if r is None or "<!DOCTYPE" in r.text[:2000].upper() or "<!ENTITY" in r.text.upper():
            continue
        try:
            root = ET.fromstring(r.text.encode("utf-8"))
        except ET.ParseError:
            continue
        index = root.tag.endswith("sitemapindex")
        for node in root:
            val = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in node}
            loc = val.get("loc")
            if not loc:
                continue
            if index:
                queue.append(loc)
            elif htmlx.bare_host(urllib.parse.urlsplit(loc).netloc) == host and len(out) < MAX_URLS:
                out.setdefault(loc, {"url": loc, "lastmod": val.get("lastmod") or None})
    return list(out.values())


def sections(urls: List[Dict[str, Any]]) -> Dict[str, Any]:
    since = st.today_date() - timedelta(days=365)
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for u in urls:
        groups[section(u["url"])].append(u)
    rows = []
    for name, us in groups.items():
        rows.append({"section": name, "pages": len(us), "large": len(us) >= LARGE_SECTION,
                     "changed_last_year": sum(1 for d in _dates(us) if d > since) if usable_dates(us) else None})
    return {"rows": sorted(rows, key=lambda r: (-r["pages"], r["section"])), "dates_usable": any(r["changed_last_year"] is not None for r in rows)}


def _dates(urls: List[Dict[str, Any]]) -> List[Any]:
    return [d for d in (st.parse_date(str(u["lastmod"] or "")[:10]) for u in urls) if d]


def usable_dates(urls: List[Dict[str, Any]]) -> bool:
    """Most pages carry a date, and it is not one and the same: that would be the day of the last build, not of a change."""
    days = _dates(urls)
    return len(days) >= 0.8 * len(urls) and (len(urls) == 1 or Counter(days).most_common(1)[0][1] < 0.8 * len(days))


def read_page(rd: Reader, url: str) -> Optional[Dict[str, Any]]:
    r = rd.get(url)
    if r is None or "html" not in r.content_type:
        return None
    p = htmlx.parse(r.text, r.url)
    title, heads = (p.title or "").strip(), [h["text"] for h in p.headings if h["level"] == 2 and h.get("text")]
    nodes, types = p.jsonld_nodes(), p.schema_types()
    words = p.text.split()
    return {"url": url, "section": section(url), "title": title, "words": len(words), "opening": " ".join(words[:60]), "outline": heads[:12],
            "schema": types, "images": len(p.images), "buttons": [b["text"] for b in p.buttons if b.get("text")][:5],
            "traits": {"table": bool(re.search(r"<table\b", r.text, re.I)), "list": bool(p.lists), "price": bool(PRICE_RE.search(p.text)),
                       "faq": "FAQPage" in types or any(FAQ_RE.search(h["text"] or "") for h in p.headings),
                       "year_in_title": bool(re.search(r"\b20[2-4]\d\b", title)),
                       "number_in_title": bool(re.search(r"\b\d{1,3}\b", title)),
                       "question_heading": any(h.rstrip().endswith("?") for h in heads),
                       "author": bool(p.metas.get("author")) or any(n.get("author") for n in nodes),
                       "date_shown": bool(p.metas.get("article:modified_time") or p.metas.get("article:published_time")) or bool(re.search(r"<time\b", r.text, re.I))
                       or any(n.get("dateModified") or n.get("datePublished") for n in nodes),
                       "form": bool(p.forms)}}


def spread(urls: List[str], n: int) -> List[str]:
    """n addresses spread evenly over the list, so that one corner of a section does not stand for all of it."""
    if n <= 0 or not urls:
        return []
    step = max(1.0, len(urls) / float(n))
    return [urls[int(i * step)] for i in range(min(n, len(urls)))]


def study_rival(rd: Reader, url: str, strong: List[str], cap: int) -> Dict[str, Any]:
    parts = urllib.parse.urlsplit(url if "://" in url else "https://" + url)
    base, host = "%s://%s" % (parts.scheme, parts.netloc), htmlx.bare_host(parts.netloc)
    urls = read_sitemap(rd, base)
    sec = sections(urls)
    mine = [u for u in strong if htmlx.bare_host(urllib.parse.urlsplit(u).netloc) == host]
    known = {u.rstrip("/") for u in mine}
    # the others come from the same sections: a guide compared with an imprint would only show that they differ
    home = ({section(u) for u in mine} - {"/"}) or {r["section"] for r in sec["rows"][:3]}
    # home pages stay out: the others next to one are its translations
    others = [u["url"] for u in urls if section(u["url"]) in home - {"/"} and u["url"].rstrip("/") not in known]
    first = mine[:max(cap // 2, cap - len(others))]
    pages = []
    for u, is_strong in [(u, True) for u in first] + [(u, False) for u in spread(others, cap - len(first))]:
        page = read_page(rd, u)
        if page:
            pages.append(dict(page, strong=is_strong))
    unread = [u for u in first if u not in {p["url"] for p in pages}]
    missing = [k for k, ok in (("sitemap", urls), ("dates", sec["dates_usable"]), ("pages", pages), ("strong pages", mine)) if not ok]
    return {"host": host, "pages_in_sitemap": len(urls) or None, "sections": sec["rows"][:15], "pages": pages, "strong_unread": unread, "not_checked": missing}


def compare(pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    # only sections that have both kinds, or the sections would be compared instead of the pages
    both = {k for k, v in _sides(pages).items() if v == {True, False}}
    use = [p for p in pages if (p["host"], p["section"]) in both]
    a, b = [p for p in use if p["strong"]], [p for p in use if not p["strong"]]
    enough = len(use) >= MIN_PAGES and min(len(a), len(b)) >= MIN_SIDE
    rows = []
    for t in TRAITS:
        x, y = sum(p["traits"][t] for p in a), sum(p["traits"][t] for p in b)
        row: Dict[str, Any] = {"trait": t, "strong": "%d of %d" % (x, len(a)), "other": "%d of %d" % (y, len(b))}
        if enough:
            row["pattern"] = not intervals_overlap(wilson(x, len(a)), wilson(y, len(b)))
        rows.append(row)
    return {"strong_pages": len(a), "other_pages": len(b), "enough": enough, "needed": "%d pages, %d on each side" % (MIN_PAGES, MIN_SIDE), "traits": rows}


def _sides(pages: List[Dict[str, Any]]) -> Dict[Any, set]:
    out: Dict[Any, set] = defaultdict(set)
    for p in pages:
        out[(p["host"], p["section"])].add(p["strong"])
    return out


def cmd_study(args: Any) -> int:
    if args.http_fixture:
        http.use_fixture(args.http_fixture)
    strong: List[str] = []
    if args.strong:
        try:
            lines = Path(args.strong).read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            cli.die(cli.EXIT_USAGE, "cannot read %s: %s" % (args.strong, exc))
        strong = list(dict.fromkeys(l.strip() for l in lines if l.strip().startswith("http")))
    rd = Reader(args.delay, args.allow_private)
    found = [study_rival(rd, r, strong, args.pages) for r in args.rival]
    lack: Optional[List[Dict[str, Any]]] = None
    if args.own:
        parts = urllib.parse.urlsplit(args.own if "://" in args.own else "https://" + args.own)
        own = {section(u["url"]).strip("/") for u in read_sitemap(rd, "%s://%s" % (parts.scheme, parts.netloc))}
        if own:  # without our own list nothing can be called missing
            lack = [{"rival": r["host"], "section": s["section"], "pages": s["pages"]} for r in found for s in r["sections"]
                    if s["pages"] >= 3 and s["section"].strip("/") not in own]
    out = {"date": st.today_date().isoformat(), "rivals": found, "comparison": compare([dict(p, host=r["host"]) for r in found for p in r["pages"]]),
           "sections_we_lack": lack, "note": "Sitemaps and pages only. Visitors, positions and keywords of the rivals: not checked."}
    folder = Path(args.out)
    folder.mkdir(parents=True, exist_ok=True)
    st.save_json(folder / "rivals.json", out)
    cli.emit(out, args, human(out) + "\n\n%s" % (folder / "rivals.json"))
    return cli.EXIT_OK


def human(d: Dict[str, Any]) -> str:
    lines = []
    for r in d["rivals"]:
        lines.append("%s: %s pages in the sitemap" % (r["host"], r["pages_in_sitemap"] or "no readable"))
        for s in r["sections"][:6]:
            lines.append("  %-28s %5d pages%s%s" % (s["section"], s["pages"], ", %d changed in a year" % s["changed_last_year"] if s["changed_last_year"] is not None else "",
                                                    ", large: one template?" if s["large"] else ""))
        if r["not_checked"]:
            lines.append("  not checked: " + ", ".join(r["not_checked"]))
    c = d["comparison"]
    lines.append("Strong pages %d, other pages %d: %s" % (c["strong_pages"], c["other_pages"],
                 "enough to compare" if c["enough"] else "too few to call a pattern (needed: %s)" % c["needed"]))
    lines += ["  %-18s strong %-9s other %-9s%s" % (t["trait"], t["strong"], t["other"], " <- differs" if t.get("pattern") else "") for t in c["traits"]]
    return "\n".join(lines)


def main() -> int:
    p = cli.base_parser(__doc__, "example:\n  rivals.py study --rival https://rival.example --own https://mine.example --strong strong-pages.txt --out audit/")
    subs = cli.add_subcommands(p)
    sp = cli.add_sub(subs, "study", "sections and page design of the rivals")
    sp.add_argument("--rival", action="append", required=True, help="address of a rival's site (repeat for more)")
    sp.add_argument("--own", default=None, help="your own site, to list sections it lacks")
    sp.add_argument("--strong", default=None, help="file with one address per line: pages seen in search results or quoted by AI answers")
    sp.add_argument("--pages", type=int, default=12, help="pages to read per rival")
    sp.add_argument("--out", default=".", help="folder for rivals.json")
    sp.add_argument("--delay", type=float, default=0.5, help="seconds between requests")
    sp.add_argument("--allow-private", action="store_true", help="allow a site on this computer")
    sp.add_argument("--http-fixture", default=None, help="saved answers instead of the network (tests)")
    sp.set_defaults(fn=cmd_study)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
