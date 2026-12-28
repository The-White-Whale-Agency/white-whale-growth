#!/usr/bin/env python3
"""The full audit's engine.

collect      run every measurement that applies (source code, whole-site crawl, speed, own data) -> raw.json
candidates   specialist findings that still need the verifier, and rules whose text may need translating
report       merge raw.json, findings-<agent>.json, verdicts.json, summary.json, texts.json -> report.md, report.html, scores.json

Scores are arithmetic, not opinion: per area 100 minus a fixed cost for each broken rule (counted once however many
pages it hits). Only measured findings and findings the verifier confirmed count. An area nobody examined has no score."""
from __future__ import annotations

import hashlib
import html
import json
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ww_lib import cli, state as st  # noqa: E402
import code_scan  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
TOOLS = SCRIPTS.parent / "data" / "tools.json"
MAX_IDEAS = 8
PILLARS = ("technical", "code", "speed", "content", "conversion", "visibility", "authority", "trust")
COST = {"P1": 25, "P2": 10, "P3": 3, "info": 0}
AREA_PILLAR = {"tech": "technical", "onpage": "content", "content": "content", "cro": "conversion", "tracking": "conversion",
               "legal": "trust", "ai": "visibility", "offsite": "authority", "citations": "authority", "reviews": "authority", "gbp": "authority"}
ID_PILLAR = (("code.secrets.", "trust"), ("code.images.heavy", "speed"), ("code.render.", "technical"), ("code.seo.", "technical"),
             ("code.images.no_alt", "content"), ("code.", "code"), ("tech.speed.", "speed"), ("tech.images.", "speed"))
# which collector examines which area. Scripts settle technique and speed; elsewhere they only catch mechanical faults,
# so the area stays "partly" until a specialist says it examined it
FULL_BY = {"site": ("technical",), "speed": ("speed",)}
PARTLY_BY = {"code": ("code", "trust"), "site": ("content", "conversion", "trust")}
NOTE_NAMES = {"de": {"code": "Quellcode", "site": "Website", "speed": "Geschwindigkeit", "data": "eigene Daten"},
              "ru": {"code": "исходный код", "site": "сайт", "speed": "скорость", "data": "ваши данные"}}
NOTES = {"de": {"switched off": "abgeschaltet", "needs a public URL": "braucht eine öffentliche Adresse", "Search Console not connected": "Search Console nicht verbunden",
                "no source code given (--repo)": "kein Quellcode angegeben", "no URL and no built folder": "keine Adresse und kein Build",
                "built files only, not the live site": "nur der Build, nicht die Live-Seite"},
         "ru": {"switched off": "отключено", "needs a public URL": "нужен публичный адрес", "Search Console not connected": "Search Console не подключён",
                "no source code given (--repo)": "исходный код не передан", "no URL and no built folder": "нет ни адреса, ни сборки",
                "built files only, not the live site": "только собранные файлы, не живой сайт"}}

LABELS = {
    "en": {"title": "Website audit", "overall": "Overall", "of": "areas examined", "area": "Area", "score": "Score", "change": "Change",
           "partial": "partly", "none": "not examined", "actions": "Do these first", "why": "Why", "where": "Where", "fix": "Fix", "effort": "Effort",
           "status": "Status", "rivals": "Who is ahead of you", "found": "What is wrong", "places": "places", "maybe": "Unconfirmed (check before changing)",
           "data": "Chances in your own data", "calendar": "Content plan", "ideas": "Ideas for later", "tools": "Tools that would fill the gaps",
           "needs": "Needed from you", "by": "By", "third": "not by the platform owner, third party", "cost": "Cost", "data_goes": "Your data",
           "consent": "Nothing is installed or connected without your yes. List checked",
           "channels": {"site": "website", "linkedin": "LinkedIn", "video": "video", "directories": "directories", "partners": "partners", "reviews": "reviews", "other": "other"},
           "week": "Week", "query": "Search it should win",
           "tests": "Tests that were run", "checked": "What was examined", "pages": "pages crawled", "files": "source files read", "stack": "technology",
           "missing": "Not checked", "clean": "No broken rule found in the areas examined.",
           "pillars": {"technical": "Indexing and technique", "code": "Code", "speed": "Speed", "content": "Content", "conversion": "Turning visitors into customers",
                       "visibility": "Visibility in Google and AI", "authority": "Links and reputation", "trust": "Trust and law"},
           "states": {}},
    "de": {"title": "Website-Audit", "overall": "Gesamt", "of": "Bereiche geprüft", "area": "Bereich", "score": "Wert", "change": "Veränderung",
           "partial": "teilweise", "none": "nicht geprüft", "actions": "Das zuerst tun", "why": "Warum", "where": "Wo", "fix": "Lösung", "effort": "Aufwand",
           "status": "Stand", "rivals": "Wer vor Ihnen liegt", "found": "Was nicht stimmt", "places": "Stellen", "maybe": "Unbestätigt (vor Änderungen prüfen)",
           "data": "Chancen in Ihren eigenen Daten", "calendar": "Themenplan", "ideas": "Ideen für später", "tools": "Werkzeuge, die Lücken schließen",
           "needs": "Von Ihnen nötig", "by": "Von", "third": "nicht vom Plattformbetreiber, Drittanbieter", "cost": "Kosten", "data_goes": "Ihre Daten",
           "consent": "Ohne Ihr Ja wird nichts installiert oder verbunden. Liste geprüft am",
           "channels": {"site": "Website", "linkedin": "LinkedIn", "video": "Video", "directories": "Verzeichnisse", "partners": "Partner", "reviews": "Bewertungen", "other": "Sonstiges"},
           "week": "Woche", "query": "Suchanfrage",
           "tests": "Ausgeführte Tests", "checked": "Was geprüft wurde", "pages": "Seiten gecrawlt", "files": "Quelldateien gelesen", "stack": "Technik",
           "missing": "Nicht geprüft", "clean": "In den geprüften Bereichen wurde keine Regel verletzt.",
           "pillars": {"technical": "Indexierung und Technik", "code": "Code", "speed": "Geschwindigkeit", "content": "Inhalte", "conversion": "Aus Besuchern Kunden machen",
                       "visibility": "Sichtbarkeit in Google und KI", "authority": "Links und Ruf", "trust": "Vertrauen und Recht"},
           "states": {"ready to do": "sofort machbar", "needs your facts": "braucht Ihre Angaben", "needs your decision": "braucht Ihre Entscheidung"}},
    "ru": {"title": "Аудит сайта", "overall": "Общая оценка", "of": "разделов проверено", "area": "Раздел", "score": "Оценка", "change": "Изменение",
           "partial": "частично", "none": "не проверено", "actions": "Сделать в первую очередь", "why": "Почему", "where": "Где", "fix": "Исправление", "effort": "Время",
           "status": "Состояние", "rivals": "Кто вас обгоняет", "found": "Что не так", "places": "мест", "maybe": "Не подтверждено (проверить перед правкой)",
           "data": "Возможности в ваших данных", "calendar": "План материалов", "ideas": "Идеи на будущее", "tools": "Инструменты, которые закроют пробелы",
           "needs": "Нужно от вас", "by": "Автор", "third": "сторонний сервис", "cost": "Стоимость", "data_goes": "Ваши данные",
           "consent": "Без вашего согласия ничего не устанавливается и не подключается. Список проверен",
           "channels": {"site": "сайт", "linkedin": "LinkedIn", "video": "видео", "directories": "каталоги", "partners": "партнёры", "reviews": "отзывы", "other": "другое"},
           "week": "Неделя", "query": "Какой запрос должен выиграть",
           "tests": "Какие тесты запускались", "checked": "Что проверено", "pages": "страниц обойдено", "files": "файлов кода прочитано", "stack": "технологии",
           "missing": "Не проверено", "clean": "В проверенных разделах нарушений не найдено.",
           "pillars": {"technical": "Индексация и техника", "code": "Код", "speed": "Скорость", "content": "Тексты и страницы", "conversion": "Превращение посетителей в клиентов",
                       "visibility": "Видимость в Google и ИИ", "authority": "Ссылки и репутация", "trust": "Доверие и закон"},
           "states": {"ready to do": "можно делать сразу", "needs your facts": "нужны ваши факты", "needs your decision": "нужно ваше решение"}},
}


# ---------------------------------------------------------------- collect

def short_error(message: Any) -> str:
    """One readable line out of a service's error answer."""
    return str(message).split(": {")[0].strip().split("\n")[0][:300]


def _run(script: str, argv: List[str], cwd: Path) -> Dict[str, Any]:
    """One measurement script. A failure is recorded, never fatal: the audit reports it as not checked."""
    try:
        p = subprocess.run([sys.executable, str(SCRIPTS / script)] + argv + ["--json"], capture_output=True, text=True, cwd=str(cwd), timeout=3600)
        data = json.loads(p.stdout or "null")
    except (subprocess.TimeoutExpired, ValueError, OSError) as exc:
        return {"ok": False, "error": "%s: %s" % (script, exc)}
    if isinstance(data, list):
        data = {"findings": data}
    if not isinstance(data, dict) or data.get("ok") is False or p.returncode in (cli.EXIT_USAGE, cli.EXIT_NOCREDS, cli.EXIT_REMOTE):
        msg = (data or {}).get("error") if isinstance(data, dict) else None
        err = p.stderr.strip()
        err = err.split(": {")[0] if ": {" in err else err
        return {"ok": False, "error": short_error(msg or (err.splitlines() or ["%s failed" % script])[-1])}
    data["ok"] = True
    return data


def collect(args: Any) -> Dict[str, Any]:
    repo = Path(args.repo).resolve() if args.repo else None
    out_dir = Path(args.out).resolve()
    state = st.resolve_state_arg(getattr(args, "state", None)) if getattr(args, "state", None) else (st.find_state(str(repo)) if repo else None)
    out_dir.mkdir(parents=True, exist_ok=True)
    findings: List[Dict[str, Any]] = []
    collectors: List[Dict[str, Any]] = []
    inventory: Dict[str, Any] = {}
    pages: List[Dict[str, Any]] = []
    opportunities: List[Dict[str, Any]] = []
    st_args = ["--state", str(state)] if state else []

    def mark(name: str, ran: bool, note: str = "") -> None:
        collectors.append({"name": name, "ran": ran, "note": note})

    if repo:
        res = code_scan.scan(repo)
        findings += res["findings"]
        inventory.update({"stack": res["stack"], "files_scanned": res["files_scanned"], "commands": res["commands"], "templates": res["templates"]})
        mark("code", True, "file limit reached, rest not read" if res["truncated"] else "")
    else:
        mark("code", False, "no source code given (--repo)")

    site_argv: Optional[List[str]] = None
    cfg = st.load_config(state)
    dist = repo / (cfg.get("site") or {}).get("dist_dir", "dist") if repo else None
    if args.url:
        site_argv = ["live", args.url, "--max-pages", str(args.max_pages), "--delay", str(args.delay)]
        if args.fixture:
            site_argv += ["--fixture", str(Path(args.fixture).resolve())]
        if args.allow_private:
            site_argv.append("--allow-private")
    elif dist and dist.is_dir():
        site_argv = ["dist", str(dist), "--repo", str(repo)]
    if site_argv:
        for flag, value in (("--country", args.country), ("--type", args.type)):
            if value:
                site_argv += [flag, value]
        res = _run("site_audit.py", site_argv + st_args, out_dir)
        if res["ok"]:
            findings += res.get("findings", [])
            pages = res.get("pages", [])
            inventory["pages_crawled"] = len(pages)
            note = "built files only, not the live site" if not args.url else ""
            if len(pages) >= args.max_pages:
                note = "stopped at %d pages" % args.max_pages
            mark("site", bool(pages), note if pages else "no page could be read (blocked by robots.txt or errors)")
        else:
            mark("site", False, res["error"])
    else:
        mark("site", False, "no URL and no built folder")

    if args.url and not args.no_speed and not args.fixture:
        urls = [args.url] + [p["url"] for p in pages if p.get("url") and p["url"].rstrip("/") != args.url.rstrip("/")][:2]
        res = _run("psi.py", ["run"] + urls, out_dir)
        if res["ok"]:
            findings += res.get("findings", [])
            inventory["speed"] = res.get("pages", [])
            mark("speed", True, "%d page(s), lab values" % len(urls))
        else:
            mark("speed", False, res["error"])
    else:
        mark("speed", False, "switched off" if args.no_speed or args.fixture else "needs a public URL")

    if state and st.load_latest_snapshot(state, "gsc"):
        res = _run("opportunities.py", ["detect"] + st_args, out_dir)
        if res["ok"]:
            opportunities = res.get("items", [])
            inventory["long_queries"] = res.get("long_queries", [])[:50]
            mark("data", True)
        else:
            mark("data", False, res["error"])
    else:
        mark("data", False, "Search Console not connected")
    if state:
        for script, argv in (("gbp.py", ["audit"]), ("gbp.py", ["lint"]), ("entity_check.py", ["run"]), ("measure.py", ["alerts"])):
            res = _run(script, argv + st_args, out_dir)
            if res["ok"]:
                findings += [f for f in res.get("findings", []) if isinstance(f, dict) and "severity" in f and "area" in f]

    connected = {"gsc": bool(state and st.load_latest_snapshot(state, "gsc")), "ga4": bool(state and st.load_latest_snapshot(state, "ga4")),
                 "bing": bool(os.environ.get("BING_WEBMASTER_API_KEY"))}
    raw = {"url": args.url, "repo": str(repo) if repo else None, "date": st.today(), "collectors": collectors, "inventory": inventory,
           "connected": connected,
           "findings": findings, "pages": pages, "opportunities": opportunities}
    st.save_json(out_dir / "raw.json", raw)
    return raw


def cmd_collect(args: Any) -> int:
    if not args.url and not args.repo:
        cli.die(cli.EXIT_USAGE, "Give --url, --repo or both.")
    if args.url and not args.url.startswith(("http://", "https://")):
        cli.die(cli.EXIT_USAGE, "URL must start with http:// or https://")
    if args.repo and not Path(args.repo).is_dir():
        cli.die(cli.EXIT_USAGE, "Repo folder not found: %s" % args.repo)
    raw = collect(args)
    human = "\n".join(["Measured into %s" % Path(args.out).resolve()] +
                      ["  %-6s %s %s" % (c["name"], "ok" if c["ran"] else "--", c["note"]) for c in raw["collectors"]] +
                      ["  %d findings" % len(raw["findings"])])
    cli.emit({"dir": str(Path(args.out).resolve()), "collectors": raw["collectors"], "findings": len(raw["findings"]),
              "commands": raw["inventory"].get("commands", {})}, args, human)
    return cli.EXIT_OK


# ---------------------------------------------------------------- merge

def _load(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        cli.die(cli.EXIT_USAGE, "%s is not valid JSON: %s" % (path.name, exc))


def _title(f: Dict[str, Any]) -> str:
    return f.get("title") or f.get("title_de") or f.get("id", "")


def _detail(f: Dict[str, Any]) -> str:
    return f.get("detail") or f.get("detail_de") or ""


def pillar_of(f: Dict[str, Any]) -> str:
    if f.get("pillar") in PILLARS:
        return f["pillar"]
    for prefix, pillar in ID_PILLAR:
        if str(f.get("id", "")).startswith(prefix):
            return pillar
    return AREA_PILLAR.get(f.get("area"), "technical")


def _has_evidence(f: Dict[str, Any]) -> bool:
    ev = f.get("evidence") or {}
    return isinstance(ev, dict) and any(ev.get(k) not in (None, "", []) for k in ("url", "file", "snippet", "value"))


def _key(agent: str, f: Dict[str, Any]) -> str:
    ev = f.get("evidence") or {}
    basis = json.dumps([agent, f.get("id"), _title(f), ev], sort_keys=True, ensure_ascii=False)
    return "%s:%s" % (f.get("id"), hashlib.sha256(basis.encode("utf-8")).hexdigest()[:8])


def specialists(folder: Path) -> Dict[str, Any]:
    findings, checked, missing = [], set(), []
    for path in sorted(folder.glob("findings-*.json")):
        data = _load(path, {})
        if not isinstance(data, dict):
            cli.die(cli.EXIT_USAGE, "%s must hold an object with a findings list" % path.name)
        agent = data.get("agent") or path.stem[len("findings-"):]
        checked |= {p for p in data.get("pillars_checked") or [] if p in PILLARS}
        missing += [m for m in data.get("not_checked") or [] if isinstance(m, dict)]
        for f in data.get("findings") or []:
            if not isinstance(f, dict) or not f.get("id") or f.get("severity") not in COST:
                cli.die(cli.EXIT_USAGE, "%s: every finding needs id and severity (P1, P2, P3, info)" % path.name)
            findings.append(dict(f, agent=agent, key=_key(agent, f)))
    return {"findings": findings, "checked": checked, "not_checked": missing}


def merge(folder: Path) -> Dict[str, Any]:
    raw = _load(folder / "raw.json", None)
    if raw is None:
        cli.die(cli.EXIT_USAGE, "No raw.json in %s: run audit.py collect first" % folder)
    spec = specialists(folder)
    verdicts = _load(folder / "verdicts.json", {})
    confirmed, unconfirmed = [], []
    for f in raw.get("findings", []):
        if f.get("status") == "verified" and f.get("severity") in ("P1", "P2", "P3"):
            confirmed.append(f)
        elif f.get("status") == "hypothesis":
            unconfirmed.append(f)
    for f in spec["findings"]:
        verdict = (verdicts.get(f["key"]) or {}).get("verdict")
        if verdict == "rejected":
            continue
        (confirmed if verdict == "confirmed" and _has_evidence(f) else unconfirmed).append(f)
    ran = {c["name"] for c in raw.get("collectors", []) if c.get("ran")}
    full = {p for name, ps in FULL_BY.items() if name in ran for p in ps} | spec["checked"]
    partly = {p for name, ps in PARTLY_BY.items() if name in ran for p in ps}
    pillars: Dict[str, Dict[str, Any]] = {}
    for pillar in PILLARS:
        rules: Dict[str, int] = {}
        for f in confirmed:
            if pillar_of(f) == pillar:
                rules[f["id"]] = max(rules.get(f["id"], 0), COST[f["severity"]])
        seen = pillar in full or pillar in partly or bool(rules)
        pillars[pillar] = {"score": max(0, 100 - sum(rules.values())) if seen else None, "partial": seen and pillar not in full}
    scored = [p["score"] for p in pillars.values() if p["score"] is not None]
    return {"raw": raw, "confirmed": confirmed, "unconfirmed": unconfirmed, "specialist_gaps": spec["not_checked"], "pillars": pillars,
            "total": round(sum(scored) / len(scored)) if scored else None}


def history_dir(folder: Path) -> Optional[Path]:
    """Audit folders under <state>/out/ are not in git; their scores are also kept in <state>/history/."""
    for parent in folder.parents:
        if parent.name == "out" and parent.parent.name in st.STATE_DIRNAMES:
            return parent.parent / "history"
    return None


def previous_scores(folder: Path, date: str) -> Optional[Dict[str, Any]]:
    older = []
    paths = [p for p in folder.parent.glob("*/scores.json") if p.parent != folder]
    kept = history_dir(folder)
    if kept and kept.is_dir():
        paths += list(kept.glob("audit-*.json"))
    for path in paths:
        data = st.load_json(path, None)
        if isinstance(data, dict) and str(data.get("date", "")) < date:
            older.append(data)
    return max(older, key=lambda d: d["date"]) if older else None


# ---------------------------------------------------------------- render

def _grouped(findings: List[Dict[str, Any]], texts: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    rules: Dict[str, Dict[str, Any]] = {}
    for f in findings:
        g = rules.setdefault(f["id"], {"id": f["id"], "pillar": pillar_of(f), "severity": f["severity"], "places": [],
                                       "title": (texts.get(f["id"]) or {}).get("title") or _title(f),
                                       "detail": (texts.get(f["id"]) or {}).get("detail") or _detail(f), "fix": f.get("fix_hint") or ""})
        if COST[f["severity"]] > COST[g["severity"]]:
            g["severity"] = f["severity"]
        ev = f.get("evidence") or {}
        where = ev.get("file") or ev.get("url") or ""
        if where and ev.get("line"):
            where += ":%s" % ev["line"]
        if where and where not in g["places"]:
            g["places"].append(where)
    out: Dict[str, List[Dict[str, Any]]] = {}
    for g in sorted(rules.values(), key=lambda g: (-COST[g["severity"]], g["id"])):
        out.setdefault(g["pillar"], []).append(g)
    return out


def suggested_tools(folder: Path, raw: Dict[str, Any], summary: Dict[str, Any]) -> Dict[str, Any]:
    """Tools from data/tools.json that fit a gap this audit really has. The list only names them; nothing is installed."""
    catalog = json.loads(TOOLS.read_text(encoding="utf-8"))
    connected = raw.get("connected")
    gaps = set()
    if connected is not None:  # an audit measured before this list existed says nothing about connections
        gaps = {gap for gap, key in (("no_search_data", "gsc"), ("no_analytics", "ga4"), ("no_bing", "bing")) if not connected.get(key)}
    if raw.get("url") and not (folder / "findings-browser.json").is_file():
        gaps.add("no_browser_check")
    if _items(summary, "competitors"):
        gaps.add("rivals")
    return {"checked": catalog["checked"], "items": [t for t in catalog["tools"] if t["when"] in gaps]}


def view(folder: Path, lang: str) -> Dict[str, Any]:
    """Everything both renderers need, in one place."""
    m = merge(folder)
    raw, L = m["raw"], LABELS[lang]
    texts = _load(folder / "texts.json", {})
    summary = _load(folder / "summary.json", {})
    prev = previous_scores(folder, raw.get("date", ""))
    rows = []
    for key in PILLARS:
        p = m["pillars"][key]
        before = ((prev or {}).get("pillars", {}).get(key) or {}).get("score")
        change = p["score"] - before if p["score"] is not None and before is not None else None
        value = L["none"] if p["score"] is None else "%d%s" % (p["score"], " (%s)" % L["partial"] if p["partial"] else "")
        rows.append((L["pillars"][key], value, "" if change is None else "%+d" % change, p["score"]))
    inv = raw.get("inventory", {})
    examined = []
    if "pages_crawled" in inv:
        examined.append("%s: %s" % (L["pages"], inv["pages_crawled"]))
    if "files_scanned" in inv:
        examined.append("%s: %s" % (L["files"], inv["files_scanned"]))
    if inv.get("stack"):
        examined.append("%s: %s" % (L["stack"], ", ".join(inv["stack"])))
    names, notes = NOTE_NAMES.get(lang, {}), NOTES.get(lang, {})
    collectors = raw.get("collectors", [])
    missing = ["%s: %s" % (names.get(c["name"], c["name"]), notes.get(c["note"], c["note"]))
               for c in [c for c in collectors if not c.get("ran")] + [c for c in collectors if c.get("ran") and c.get("note")]]
    missing += ["%s: %s" % (g.get("what", "?"), g.get("why", "")) for g in m["specialist_gaps"]]
    return {"L": L, "site": raw.get("url") or raw.get("repo") or "", "date": raw.get("date", ""), "total": m["total"], "rows": rows,
            "scored": sum(1 for r in rows if r[3] is not None), "previous": prev, "pillars": m["pillars"], "summary": summary,
            "found": _grouped(m["confirmed"], texts), "maybe": _grouped(m["unconfirmed"], texts),
            "opportunities": raw.get("opportunities", []), "tools": suggested_tools(folder, raw, summary), "lang": lang, "texts": texts, "examined": examined, "missing": missing}


def _items(summary: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
    return [x for x in summary.get(key) or [] if isinstance(x, dict)]


def sections(v: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The report as plain data: [{heading, blocks: [{title, lines, url}], table}]. Markdown and HTML share it."""
    L, s = v["L"], v["summary"]
    out: List[Dict[str, Any]] = []

    def add(heading: str, blocks: List[Dict[str, Any]]) -> None:
        if blocks:
            out.append({"heading": heading, "blocks": blocks})

    actions = []
    for i, a in enumerate(_items(s, "actions"), 1):
        shown = dict(a, status=L["states"].get(a.get("status"), a.get("status")))
        lines = ["%s: %s" % (L[k], shown[k]) for k in ("why", "where", "fix", "effort", "status") if shown.get(k)]
        actions.append({"title": "%d. %s" % (i, a.get("title", "")), "lines": lines})
    add(L["actions"], actions)
    add(L["rivals"], [{"title": c.get("name", ""), "url": c.get("url"), "lines": [str(w) for w in c.get("why") or []]} for c in _items(s, "competitors")])
    found = []
    for g in sorted((g for pillar in PILLARS for g in v["found"].get(pillar, [])), key=lambda g: -COST[g["severity"]]):
        places = g["places"][:5]
        if len(g["places"]) > 5:
            places.append("… %d %s" % (len(g["places"]), L["places"]))
        found.append({"title": "[%s] %s · %s" % (g["severity"], L["pillars"][g["pillar"]], g["title"]),
                      "lines": [x for x in [g["detail"], "%s: %s" % (L["fix"], g["fix"]) if g["fix"] else "", ", ".join(places)] if x]})
    add(L["found"], found or [{"title": L["clean"], "lines": []}])
    add(L["maybe"], [{"title": "[%s] %s" % (g["severity"], g["title"]), "lines": [x for x in [g["detail"], ", ".join(g["places"][:3])] if x]}
                     for pillar in PILLARS for g in v["maybe"].get(pillar, [])])
    data = []
    for o in v["opportunities"][:15]:
        name = o.get("query") or o.get("page")
        reason = str((v["texts"].get(o.get("kind")) or {}).get("title") or o.get("reason_de") or o.get("reason") or o.get("kind"))
        data.append({"title": str(name) if name else reason, "lines": [reason] if name else []})  # the kind is an internal word
    add(L["data"], data)
    add(L["calendar"], [{"title": "%s %s: %s" % (L["week"], c.get("week", "?"), c.get("title", "")),
                         "lines": ["%s: %s" % (L["query"], c["target_query"])] if c.get("target_query") else []} for c in _items(s, "calendar")])
    ideas = []
    for x in [i for i in _items(s, "ideas") if i.get("title") and i.get("why")][:MAX_IDEAS]:  # an idea without a reason is a guess
        channel = L["channels"].get(x.get("channel"))
        lines = ["%s: %s" % (L[k], x[k]) for k in ("why", "needs", "effort") if x.get(k)]
        ideas.append({"title": "%s%s" % (x["title"], " (%s)" % channel if channel else ""), "lines": lines})
    add(L["ideas"], ideas)
    tools = []
    for t in v["tools"]["items"]:
        text = t["text"][v["lang"]]
        by = t["by"] if t["official"] else "%s, %s" % (t["by"], L["third"])
        tools.append({"title": t["name"], "url": t["url"], "lines": [text["gives"], "%s: %s" % (L["by"], by),
                      "%s: %s" % (L["cost"], text["cost"]), "%s: %s" % (L["data_goes"], text["data"])]})
    if tools:
        tools.append({"title": "%s: %s" % (L["consent"], v["tools"]["checked"]), "lines": []})
    add(L["tools"], tools)
    add(L["tests"], [{"title": "%s: %s" % (t.get("command", ""), t.get("result", "")), "lines": [t["note"]] if t.get("note") else []} for t in _items(s, "tests")])
    add(L["checked"], [{"title": x, "lines": []} for x in v["examined"]])
    add(L["missing"], [{"title": x, "lines": []} for x in v["missing"]])
    return out


def render_md(v: Dict[str, Any]) -> str:
    L = v["L"]
    lines = ["# %s" % L["title"], "", "%s · %s" % (v["site"], v["date"]), ""]
    lines.append("**%s: %s/100** · %d/%d %s" % (L["overall"], v["total"] if v["total"] is not None else "–", v["scored"], len(PILLARS), L["of"]))
    if v["summary"].get("headline"):
        lines += ["", "> %s" % v["summary"]["headline"]]
    lines += ["", "| %s | %s | %s |" % (L["area"], L["score"], L["change"]), "|---|---|---|"]
    lines += ["| %s | %s | %s |" % r[:3] for r in v["rows"]]
    for sec in sections(v):
        lines += ["", "## %s" % sec["heading"], ""]
        for b in sec["blocks"]:
            lines.append("- **%s**%s" % (b["title"], " (%s)" % b["url"] if b.get("url") else ""))
            lines += ["  - %s" % x for x in b["lines"]]
    return "\n".join(lines) + "\n"


CSS = """:root{--bg:#f7f6f3;--card:#fff;--ink:#1c1b1a;--soft:#6b6762;--line:#e4e1db;--good:#1f7a4d;--mid:#a86a00;--bad:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#151514;--card:#1f1e1d;--ink:#eeece8;--soft:#a29e97;--line:#33312e;--good:#5ccf92;--mid:#e5ac4b;--bad:#ff8078}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:820px;margin:0 auto;padding:32px 18px 80px}h1{margin:0;font-size:1.6rem}h2{margin:36px 0 10px;font-size:1.15rem}
.meta,.soft{color:var(--soft)}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;margin:10px 0;overflow-wrap:anywhere}
.total{font-size:3.4rem;font-weight:700;line-height:1}.row{display:grid;grid-template-columns:1fr 120px 160px 40px;gap:10px;align-items:center;padding:6px 0}
.bar{height:8px;background:var(--line);border-radius:6px;overflow:hidden}.bar i{display:block;height:100%}.card h3{margin:0 0 4px;font-size:1rem}
ul{margin:4px 0 0;padding-left:18px}a{color:inherit}@media(max-width:560px){.row{grid-template-columns:1fr auto}.row .bar,.row .chg{display:none}}"""


def render_html(v: Dict[str, Any]) -> str:
    L = v["L"]
    e = lambda x: html.escape(str(x), quote=True)  # noqa: E731

    def colour(score: Optional[int]) -> str:
        if score is None:
            return "var(--soft)"
        return "var(--good)" if score >= 80 else "var(--mid)" if score >= 50 else "var(--bad)"

    def link(url: Any) -> str:
        if url and urllib.parse.urlsplit(str(url)).scheme in ("http", "https"):
            return ' <a class="soft" href="%s" rel="nofollow noreferrer">%s</a>' % (e(url), e(url))
        return " <span class=\"soft\">%s</span>" % e(url) if url else ""

    parts = ['<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             "<title>%s</title><style>%s</style></head><body><main>" % (e(v["lang"]), e(L["title"]), CSS),
             "<h1>%s</h1><div class=\"meta\">%s · %s</div>" % (e(L["title"]), e(v["site"]), e(v["date"])),
             '<div class="card"><div class="total" style="color:%s">%s<span class="soft" style="font-size:1.2rem">/100</span></div>'
             '<div class="soft">%s · %d/%d %s</div>' % (colour(v["total"]), e(v["total"] if v["total"] is not None else "–"),
                                                        e(L["overall"]), v["scored"], len(PILLARS), e(L["of"]))]
    if v["summary"].get("headline"):
        parts.append("<p>%s</p>" % e(v["summary"]["headline"]))
    parts.append("</div><div class=\"card\">")
    for name, value, change, score in v["rows"]:
        parts.append('<div class="row"><span>%s</span><span class="bar"><i style="width:%d%%;background:%s"></i></span>'
                     '<span style="color:%s">%s</span><span class="chg soft">%s</span></div>' % (e(name), score or 0, colour(score), colour(score), e(value), e(change)))
    parts.append("</div>")
    for sec in sections(v):
        parts.append("<h2>%s</h2>" % e(sec["heading"]))
        for b in sec["blocks"]:
            body = "".join("<li>%s</li>" % e(x) for x in b["lines"])
            parts.append('<div class="card"><h3>%s%s</h3>%s</div>' % (e(b["title"]), link(b.get("url")), "<ul>%s</ul>" % body if body else ""))
    parts.append("</main></body></html>")
    return "".join(parts)


def cmd_candidates(args: Any) -> int:
    folder = Path(args.dir).resolve()
    spec = specialists(folder)
    done = _load(folder / "verdicts.json", {})
    to_verify = [{k: f.get(k) for k in ("key", "agent", "id", "severity", "title", "detail", "evidence")}
                 for f in spec["findings"] if _has_evidence(f) and f["key"] not in done]
    rules: Dict[str, Dict[str, str]] = {}
    for f in (_load(folder / "raw.json", {}) or {}).get("findings", []):
        if f.get("severity") != "info":
            rules.setdefault(f["id"], {"id": f["id"], "lang": "de" if f.get("title_de") else "en", "title": _title(f), "detail": _detail(f)})
    for o in (_load(folder / "raw.json", {}) or {}).get("opportunities", []):
        if o.get("kind") and (o.get("reason_de") or o.get("reason")):
            rules.setdefault(o["kind"], {"id": o["kind"], "lang": "de" if o.get("reason_de") else "en", "title": o.get("reason_de") or o.get("reason"), "detail": ""})
    cli.emit({"to_verify": to_verify, "to_translate": list(rules.values())}, args,
             "%d findings to verify, %d rule texts" % (len(to_verify), len(rules)))
    return cli.EXIT_OK


def cmd_report(args: Any) -> int:
    folder = Path(args.dir).resolve()
    v = view(folder, args.lang)
    (folder / "report.md").write_text(render_md(v), encoding="utf-8")
    (folder / "report.html").write_text(render_html(v), encoding="utf-8")
    scores = {"date": v["date"], "total": v["total"], "pillars": v["pillars"]}
    st.save_json(folder / "scores.json", scores)
    if history_dir(folder):
        history_dir(folder).mkdir(parents=True, exist_ok=True)
        st.save_json(history_dir(folder) / ("audit-%s.json" % v["date"]), scores)
    out = dict(scores, report=str(folder / "report.md"), html=str(folder / "report.html"),
               previous={"date": v["previous"]["date"], "total": v["previous"].get("total")} if v["previous"] else None)
    cli.emit(out, args, "Score %s/100 (%d of %d areas)\n%s\n%s" % (v["total"], v["scored"], len(PILLARS), out["report"], out["html"]))
    return cli.EXIT_OK


def main() -> int:
    p = cli.base_parser(__doc__, "example:\n  audit.py collect --url https://example.com --repo . --out .white-whale-growth/out/audit/2026-12-07\n"
                                 "  audit.py report --dir .white-whale-growth/out/audit/2026-12-07 --lang en")
    subs = cli.add_subcommands(p)
    sp = cli.add_sub(subs, "collect", "run every measurement that applies -> raw.json")
    sp.add_argument("--url", default=None)
    sp.add_argument("--repo", default=None)
    sp.add_argument("--out", required=True)
    sp.add_argument("--max-pages", dest="max_pages", type=int, default=500)
    sp.add_argument("--delay", type=float, default=0.5, help="seconds between requests to the site")
    sp.add_argument("--country", default=None, help="two letter country of the business, e.g. DE, US")
    sp.add_argument("--type", default=None, choices=("local", "online", "shop", "saas", "content"))
    sp.add_argument("--no-speed", dest="no_speed", action="store_true")
    sp.add_argument("--fixture", default=None, help="answer site requests from a saved fixture file")
    sp.add_argument("--allow-private", action="store_true")
    sp.set_defaults(fn=cmd_collect)
    sp = cli.add_sub(subs, "candidates", "specialist findings to verify and rule texts to translate")
    sp.add_argument("--dir", required=True)
    sp.set_defaults(fn=cmd_candidates)
    sp = cli.add_sub(subs, "report", "scores, report.md and report.html")
    sp.add_argument("--dir", required=True)
    sp.add_argument("--lang", default="en", choices=sorted(LABELS), help="label language; finding texts come from texts.json")
    sp.set_defaults(fn=cmd_report)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
