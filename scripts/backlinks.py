#!/usr/bin/env python3
"""Backlinks: qualify pages that could mention you, and guard every outreach message.

find      read candidate pages (found by a web search) and say which are worth writing to, and to whom
ready     may this draft go out at all? law by country, channel, banned tactics, limits
approve   record the user's yes to exactly this text
verify    last check before sending (exit 4 = do not send)
sent      log that it went out

This script sends nothing. A message leaves only after `verify` passes, through the user's own mail tool, one at a time.
Link exchanges, bought links and link networks are refused. Addresses are kept under out/ (not in git)."""
from __future__ import annotations

import hashlib
import os
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from twwa_lib import cli, htmlx, http, state as st  # noqa: E402
import offsite  # noqa: E402

KINDS = (("list", re.compile(r"\b(best|top[ -]?\d+|\d+ best|alternatives|die besten|beste[nr]?|vergleich|лучш\w*|топ)\b", re.I)),
         ("directory", re.compile(r"\b(directory|listings?|verzeichnis|branchenbuch|каталог)\b", re.I)),
         ("resources", re.compile(r"\b(resources|useful links|tools we use|nützliche links|полезн\w*)\b", re.I)))
BASE_SCORE = {"unlinked_mention": 80, "list": 40, "resources": 25, "directory": 20, "article": 10}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
NOT_EMAIL = re.compile(r"\.(png|jpe?g|webp|svg|gif)$|@(example\.(com|org)|sentry|[0-9]x\.)", re.I)
CONTACT_RE = re.compile(r"(contact|about|author|write-for|impressum|imprint|kontakt|контакт|о-нас|об-авторе)", re.I)
FREE_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "yahoo.com", "icloud.com", "proton.me", "protonmail.com",
             "gmx.de", "gmx.net", "web.de", "t-online.de", "mail.ru", "yandex.ru", "aol.com", "live.com"}
STRICT_COUNTRIES = {"DE", "AT", "CH"}
OPT_OUT_RE = re.compile(r"(unsubscribe|no further (messages|e-?mails)|won'?t (write|contact)|will not (write|contact)|opt[ -]?out|reply .{0,20}stop|"
                        r"keine weiteren|widerspr|не пис\w+|отпис\w+|больше не)", re.I)


def host(value: str) -> str:
    value = value.strip().lower()
    netloc = urllib.parse.urlsplit(value if "://" in value else "https://" + value).netloc
    return netloc[4:] if netloc.startswith("www.") else netloc


def same_or_sub(h: str, domain: str) -> bool:
    return h == domain or h.endswith("." + domain)


def _emails(page: htmlx.Page) -> List[str]:
    found = []
    for link in page.links:
        raw = link.get("raw") or ""
        if raw.lower().startswith("mailto:"):
            found.append(raw[7:].split("?")[0])
    found += EMAIL_RE.findall(page.full_text)
    return sorted({e.strip().lower() for e in found if EMAIL_RE.fullmatch(e.strip()) and not NOT_EMAIL.search(e.strip())})


def _page(url: str, allow_private: bool) -> Tuple[Optional[htmlx.Page], str]:
    if not http.robots_allows(url, http.UA_TOKEN, allow_private=allow_private):
        return None, "robots.txt does not allow reading it"
    try:
        r = http.fetch(url, allow_private=allow_private)
    except http.FetchError as exc:
        return None, "not reachable: %s" % exc
    if r.status >= 400 or "html" not in r.content_type:
        return None, "answered %s" % r.status
    return htmlx.parse(r.text, r.url), ""


def qualify(url: str, domain: str, brand: Optional[str], rivals: List[str], allow_private: bool) -> Dict[str, Any]:
    h = host(url)
    if same_or_sub(h, domain):
        return {"url": url, "why": "your own site"}
    if any(same_or_sub(h, r) for r in rivals):
        return {"url": url, "why": "a competitor's own page"}
    page, problem = _page(url, allow_private)
    if page is None:
        return {"url": url, "why": problem}
    linked = {host(l.get("href") or "") for l in page.links if str(l.get("href") or "").startswith("http")}
    if any(same_or_sub(x, domain) for x in linked):
        return {"url": url, "why": "already links to you"}
    text = page.full_text.lower()
    named = [r for r in rivals if any(same_or_sub(x, r) for x in linked)
             or re.search(r"\b%s\b" % re.escape(r.split(".")[0]), text)]
    mentioned = domain in text or bool(brand and re.search(r"\b%s\b" % re.escape(brand.lower()), text))
    heading = " ".join([page.title or ""] + list(page.h1))
    kind = "unlinked_mention" if mentioned else next((k for k, rx in KINDS if rx.search(heading)), "article")
    emails = _emails(page)
    contacts = []
    for link in page.links:
        href = link.get("href") or ""
        if href.startswith("http") and same_or_sub(host(href), h) and CONTACT_RE.search(href + " " + (link.get("text") or "")):
            if href not in contacts:
                contacts.append(href)
    for extra in contacts[:2]:
        if emails:
            break
        other, _ = _page(extra, allow_private)
        if other is not None:
            emails = _emails(other)
    score = BASE_SCORE[kind] + 15 * min(len(named), 3) + (10 if emails else 0)
    return {"url": url, "domain": h, "title": (page.title or "").strip()[:150], "kind": kind, "competitors": sorted(named),
            "emails": emails[:3], "contact_pages": contacts[:3], "score": score}


def _book(state: Path) -> Dict[str, Any]:
    book = st.load_json(state / "backlinks.json", None) or {}
    for key, empty in (("prospects", []), ("approved", {}), ("sent", [])):
        book.setdefault(key, empty)
    return book


def cmd_find(args: Any) -> int:
    state = st.resolve_state_arg(getattr(args, "state", None))
    if args.fixture:
        http.use_fixture(args.fixture)
    try:
        urls = [u.strip() for u in Path(args.candidates).read_text(encoding="utf-8").splitlines() if u.strip().startswith("http")]
    except OSError as exc:
        cli.die(cli.EXIT_USAGE, str(exc))
    rivals = [host(r) for r in args.competitor]
    good, skipped = [], []
    for url in dict.fromkeys(urls):
        result = qualify(url, host(args.domain), args.brand, rivals, args.allow_private)
        (skipped if "why" in result else good).append(result)
    good.sort(key=lambda p: (-p["score"], p["url"]))
    if state:
        book = _book(state)
        known = {p["url"]: p for p in book["prospects"]}
        for p in good:
            known[p["url"]] = {k: p[k] for k in ("url", "domain", "title", "kind", "competitors", "score")} | {"seen": st.today()}
        book["prospects"] = sorted(known.values(), key=lambda p: -p["score"])
        st.save_json(state / "backlinks.json", book)
        contacts = state / "out" / "outreach" / "contacts.json"
        contacts.parent.mkdir(parents=True, exist_ok=True)
        kept = st.load_json(contacts, {}) or {}
        kept.update({p["url"]: {"emails": p["emails"], "contact_pages": p["contact_pages"]} for p in good})
        st.save_json(contacts, kept)
    lines = ["%3d  %-17s %s  %s" % (p["score"], p["kind"], p["url"], p["emails"][0] if p["emails"] else "(no address found)") for p in good]
    lines += ["  -  %s: %s" % (s["url"], s["why"]) for s in skipped]
    cli.emit({"prospects": good, "skipped": skipped}, args, "\n".join(lines) or "No candidates.")
    return cli.EXIT_OK


# ---------------------------------------------------------------- outreach

def parse_draft(path: Path) -> Dict[str, str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        cli.die(cli.EXIT_USAGE, str(exc))
    head, sep, body = text.partition("\n\n")
    fields = {}
    for line in head.splitlines():
        k, colon, v = line.partition(":")
        if colon:
            fields[k.strip().lower()] = v.strip()
    missing = [k for k in ("to", "subject", "relationship") if not fields.get(k)]
    if missing or not sep or not body.strip():
        cli.die(cli.EXIT_USAGE, "A draft starts with To:, Subject:, Relationship:, Country: lines, then an empty line, then the message. Missing: %s"
                % (", ".join(missing) or "message"))
    fields.update({"body": body, "channel": fields.get("channel", "email").lower(), "country": fields.get("country", "").upper(),
                   "relationship": fields["relationship"].lower(), "sha": hashlib.sha256(text.encode("utf-8")).hexdigest()})
    if fields["relationship"] not in offsite.RELATIONSHIPS:
        cli.die(cli.EXIT_USAGE, "Relationship must be one of %s" % ", ".join(sorted(offsite.RELATIONSHIPS)))
    return fields


def _recipient(d: Dict[str, str]) -> Tuple[str, Optional[str]]:
    """A hash of the recipient and, for company addresses, the domain: enough to avoid writing twice, no address stored."""
    to = d["to"].strip().lower()
    domain = to.rsplit("@", 1)[1] if "@" in to else host(to)
    return hashlib.sha256(to.encode("utf-8")).hexdigest()[:16], None if domain in FREE_MAIL else domain


def check(state: Path, path: Path) -> Dict[str, Any]:
    d = parse_draft(path)
    cfg, book = st.load_config(state), _book(state)
    problems: List[str] = []
    resolved, root = path.resolve(), state.resolve()
    if root in resolved.parents and (root / "out") not in resolved.parents:
        problems.append("drafts hold addresses: keep them under %s/out/, which stays out of git" % state.name)
    why, channels = offsite.RELATIONSHIPS[d["relationship"]]
    cold_mail = d["relationship"] == "cold" and d["channel"] in ("email", "form")
    if cold_mail:
        allowed_countries = [str(c).upper() for c in (cfg.get("outreach") or {}).get("cold_email_countries") or []]
        if not d["country"] or d["country"] in STRICT_COUNTRIES:
            problems.append("cold e-mail is not allowed to %s: use a letter or a call, or a real relationship" % (d["country"] or "an unknown country"))
        elif d["country"] not in allowed_countries:
            problems.append("add %s to outreach.cold_email_countries only after you have checked that country's rules for unsolicited business e-mail" % d["country"])
        if not OPT_OUT_RE.search(d["body"]):
            problems.append("a cold message needs a plain way to say no (one sentence)")
    elif d["channel"] not in channels:
        problems.append("channel %s is not allowed for '%s': %s" % (d["channel"], d["relationship"], why))
    blocked = sorted({i["rule"] for i in offsite.lint(d["subject"] + "\n" + d["body"]) if i["level"] == "block"})
    blocked += ["link exchange"] if re.search(r"link (exchange|swap)|exchange (back)?links|обмен\w* ссылк", d["body"], re.I) else []
    if blocked:
        problems.append("banned content: %s" % ", ".join(blocked))
    key, domain = _recipient(d)
    before = [s for s in book["sent"] if s.get("recipient") == key or (domain and s.get("domain") == domain)]
    limit = 1 if d["relationship"] == "cold" else 2  # one reminder only where a relationship exists
    if len(before) >= limit:
        problems.append("already written to this recipient or company (%d time(s), last %s)" % (len(before), before[-1]["date"]))
    elif before and (st.today_date() - st.parse_date(before[-1]["date"])).days < 7:
        problems.append("a reminder waits at least 7 days")
    cap = int((cfg.get("caps") or {}).get("outreach_per_day", 10))
    if sum(1 for s in book["sent"] if s.get("date") == st.today()) >= cap:
        problems.append("daily limit of %d messages reached (caps.outreach_per_day)" % cap)
    return {"allowed": not problems, "problems": problems, "to": d["to"], "subject": d["subject"], "sha": d["sha"],
            "relationship": d["relationship"], "channel": d["channel"], "country": d["country"], "recipient": key, "domain": domain}


def _report(args: Any, res: Dict[str, Any], ok_line: str) -> int:
    lines = [ok_line if res["allowed"] else "BLOCKED"] + ["  - %s" % p for p in res["problems"]] + ["Not legal advice."]
    cli.emit(res, args, "\n".join(lines))
    return cli.EXIT_OK if res["allowed"] else cli.EXIT_BLOCKED


def _guarded(args: Any) -> Tuple[Path, Dict[str, Any]]:
    state = st.require_state(args)
    st.require_not_stopped(state)
    return state, check(state, Path(args.draft))


def cmd_ready(args: Any) -> int:
    _, res = _guarded(args)
    return _report(args, res, "OK to ask the user for approval")


def cmd_approve(args: Any) -> int:
    state, res = _guarded(args)
    if res["allowed"]:
        book = _book(state)
        book["approved"][res["sha"]] = {"by": args.by, "date": st.today(), "domain": res["domain"]}
        st.save_json(state / "backlinks.json", book)
    return _report(args, res, "APPROVED by %s for exactly this text" % args.by)


def _approved(state: Path, res: Dict[str, Any]) -> Dict[str, Any]:
    if res["allowed"] and res["sha"] not in _book(state)["approved"]:
        res["allowed"] = False
        res["problems"].append("no approval for exactly this text: show it to the user and record their yes with `approve`")
    return res


def cmd_verify(args: Any) -> int:
    state, res = _guarded(args)
    return _report(args, _approved(state, res), "SEND: this exact message, once")


def cmd_sent(args: Any) -> int:
    state, res = _guarded(args)
    res = _approved(state, res)
    if res["allowed"]:
        book = _book(state)
        book["sent"].append({"date": st.today(), "recipient": res["recipient"], "domain": res["domain"], "sha": res["sha"], "relationship": res["relationship"]})
        del book["approved"][res["sha"]]
        st.save_json(state / "backlinks.json", book)
    return _report(args, res, "Logged")


def main() -> int:
    p = cli.base_parser(__doc__, "example:\n  backlinks.py find --candidates urls.txt --domain acme.com --competitor rival.com")
    subs = cli.add_subcommands(p)
    sp = cli.add_sub(subs, "find", "which candidate pages are worth writing to")
    sp.add_argument("--candidates", required=True, help="file with one URL per line")
    sp.add_argument("--domain", required=True, help="your domain")
    sp.add_argument("--brand", default=None)
    sp.add_argument("--competitor", action="append", default=[])
    sp.add_argument("--fixture", default=None)
    sp.add_argument("--allow-private", action="store_true")
    sp.set_defaults(fn=cmd_find)
    for name, fn, text in (("ready", cmd_ready, "may this draft go out?"), ("approve", cmd_approve, "record the user's yes to this text"),
                           ("verify", cmd_verify, "last check before sending"), ("sent", cmd_sent, "log that it went out")):
        sp = cli.add_sub(subs, name, text)
        sp.add_argument("draft")
        if name == "approve":
            sp.add_argument("--by", required=True, help="who said yes")
        sp.set_defaults(fn=fn)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
