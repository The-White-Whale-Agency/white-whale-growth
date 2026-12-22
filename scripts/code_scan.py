#!/usr/bin/env python3
"""Read the source of a web project, any stack, and report what hurts search, speed or safety, with file and line.
Also names the stack and the commands that can be run (build, test, lint, typecheck). Reads only; runs nothing.

These are pattern checks: they find candidates quickly and exactly. Judgement about the code (structure, content,
conversion) belongs to the audit's specialists, who start from this inventory."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ww_lib import cli  # noqa: E402

SKIP_DIRS = {".git", "node_modules", "dist", "build", "out", "vendor", ".next", ".nuxt", ".svelte-kit", ".astro",
             ".vercel", ".output", ".cache", "coverage", "__pycache__", ".white-whale-growth", ".twwa-growth", "target", ".venv", "venv"}
TEMPLATE_EXT = {".html", ".htm", ".astro", ".jsx", ".tsx", ".vue", ".svelte", ".php", ".liquid", ".njk", ".hbs", ".erb", ".twig"}
CODE_EXT = TEMPLATE_EXT | {".js", ".mjs", ".cjs", ".ts", ".css", ".scss", ".json", ".yml", ".yaml", ".toml", ".py", ".rb", ".md", ".mdx", ".env", ".example"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg", ".bmp", ".tif", ".tiff"}
MAX_FILES = 8000
MAX_BYTES = 1_000_000
HEAVY_IMAGE = 300_000
VERY_HEAVY_IMAGE = 1_000_000

# Only formats that are secret by definition; publishable keys (pk_, AIza) are left alone.
SECRET_RE = re.compile(r"(sk_live_[0-9A-Za-z]{16,}|rk_live_[0-9A-Za-z]{16,}|AKIA[0-9A-Z]{16}|ghp_[0-9A-Za-z]{36}|"
                       r"github_pat_[0-9A-Za-z_]{40,}|sk-ant-[0-9A-Za-z_\-]{20,}|xox[bp]-[0-9A-Za-z\-]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)")
PUBLIC_ENV_RE = re.compile(r"\b((?:NEXT_PUBLIC|PUBLIC|VITE|NUXT_PUBLIC|REACT_APP|GATSBY|EXPO_PUBLIC)_[A-Z0-9_]*"
                           r"(?:SECRET|PRIVATE_KEY|SERVICE_ROLE|PASSWORD)[A-Z0-9_]*)")
IMG_TAG_RE = re.compile(r"<img\b(?:[^>\"'{}]|\"[^\"]*\"|'[^']*'|\{(?:[^{}]|\{[^{}]*\})*\})*>", re.IGNORECASE)
SCRIPT_TAG_RE = re.compile(r"<script\b[^>]*\bsrc\s*=\s*[\"'](?:https?:)?//[^\"']+[\"'][^>]*>", re.IGNORECASE)
EMPTY_ROOT_RE = re.compile(r"<div\s+id=[\"'](?:root|app|__next)[\"']\s*>\s*</div>", re.IGNORECASE)
SERVER_RENDERERS = {"astro", "next", "nuxt", "gatsby", "@remix-run/react", "@sveltejs/kit", "@angular/ssr", "vite-plugin-ssr", "vike", "react-snap"}
HEAVY_DEPS = {"moment": "date-fns or the built-in Intl API", "jquery": "plain DOM APIs", "lodash": "lodash-es or single-method imports"}


POPSTATE_RE = re.compile(r"(addEventListener\(\s*['\"]popstate['\"]|onpopstate\s*=)")
BACK_TRAP_RE = re.compile(r"(history\.pushState|location\.(href|replace|assign))")
ROUTER_RE = re.compile(r"(^|/)(router|routing)[^/]*\.", re.I)


def F(rule: str, area: str, severity: str, title: str, detail: str, file: str = None, line: int = None, snippet: str = None,
      value: Any = None, status: str = "verified", fix: str = "") -> Dict[str, Any]:
    return cli.finding_en(rule, area, severity, title, detail, evidence={"file": file, "line": line, "snippet": snippet, "value": value},
                          status=status, fix_hint=fix, action_type="tech_fix")


def walk(root: Path) -> Tuple[List[Path], bool]:
    out: List[Path] = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            p = Path(folder) / name
            if p.is_symlink():
                continue
            out.append(p)
            if len(out) >= MAX_FILES:
                return out, True
    return out, False


def read(p: Path) -> str:
    try:
        if p.stat().st_size > MAX_BYTES:
            return ""
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def package(root: Path) -> Dict[str, Any]:
    try:
        data = json.loads((root / "package.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def detect_stack(root: Path, pkg: Dict[str, Any], rels: Iterable[str]) -> List[str]:
    deps = dict(pkg.get("dependencies") or {})
    deps.update(pkg.get("devDependencies") or {})
    rels = set(rels)
    names = {"next": "next", "astro": "astro", "nuxt": "nuxt", "@sveltejs/kit": "sveltekit", "gatsby": "gatsby",
             "@remix-run/react": "remix", "@angular/core": "angular", "vue": "vue", "react": "react", "vite": "vite"}
    stack = [label for dep, label in names.items() if dep in deps]
    if "style.css" in rels and "Theme Name:" in read(root / "style.css")[:2000]:
        stack.append("wordpress")
    if "wp-config.php" in rels:
        stack.append("wordpress")
    if "layout/theme.liquid" in rels:
        stack.append("shopify")
    if rels & {"hugo.toml", "hugo.yaml"} or ("config.toml" in rels and "baseURL" in read(root / "config.toml")):
        stack.append("hugo")
    if "_config.yml" in rels and "Gemfile" in rels:
        stack.append("jekyll")
    if "manage.py" in rels:
        stack.append("django")
    if "artisan" in rels:
        stack.append("laravel")
    if not stack and any(r.endswith((".html", ".htm")) for r in rels):
        stack.append("static-html")
    return sorted(set(stack)) or ["unknown"]


def commands(root: Path, pkg: Dict[str, Any]) -> Dict[str, str]:
    scripts = pkg.get("scripts") or {}
    runner = "npm"
    for lock, name in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("bun.lock", "bun")):
        if (root / lock).is_file():
            runner = name
            break
    return {k: "%s run %s" % (runner, k) for k in ("build", "test", "lint", "typecheck") if k in scripts}


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def tracked_env_files(root: Path) -> List[str]:
    try:
        p = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return []
    if p.returncode != 0:
        return []
    names = p.stdout.decode("utf-8", "replace").split("\0")
    return [n for n in names if re.search(r"(^|/)\.env(\.(local|production|prod))?$", n)]


def scan(root: Path) -> Dict[str, Any]:
    files, truncated = walk(root)
    rels = [p.relative_to(root).as_posix() for p in files]
    pkg = package(root)
    stack = detect_stack(root, pkg, rels)
    found: List[Dict[str, Any]] = []
    no_alt: List[Tuple[str, int, str]] = []
    blocking: List[Tuple[str, int, str]] = []
    remote_fonts: List[Tuple[str, int]] = []
    seo_text: List[str] = []
    back_trap: List[Tuple[str, int]] = []

    for p, rel in zip(files, rels):
        ext = p.suffix.lower()
        if ext in IMAGE_EXT:
            size = p.stat().st_size
            if size > HEAVY_IMAGE:
                found.append(F("code.images.heavy", "tech", "P2" if size > VERY_HEAVY_IMAGE else "P3", "Heavy image file",
                               "%s is %d KB. Large images are the most common reason a page loads slowly." % (rel, size // 1000),
                               file=rel, value=size, fix="Resize to the displayed size and save as WebP or AVIF."))
            continue
        if ext not in CODE_EXT and not p.name.startswith(".env"):
            continue
        text = read(p)
        if not text:
            continue
        # .env files hold secrets by design; their problem is being committed, checked below
        if not (p.name.startswith(".env") and not p.name.endswith(".example")):
            m = SECRET_RE.search(text)
            if m:
                found.append(F("code.secrets.exposed", "tech", "P1", "Secret key written into the source",
                               "A value that looks like a private key is in %s. Anyone with the code or the shipped files can use it." % rel,
                               file=rel, line=line_of(text, m.start()), snippet=m.group(0)[:7] + "…",
                               fix="Revoke the key at the provider, then move it to a server-side environment variable."))
        for m in PUBLIC_ENV_RE.finditer(text):
            if not any(f["id"] == "code.secrets.public_env" and f["evidence"]["snippet"] == m.group(1) for f in found):
                found.append(F("code.secrets.public_env", "tech", "P1", "Secret behind a public variable name",
                               "%s starts with a prefix that ships the value to every visitor." % m.group(1),
                               file=rel, line=line_of(text, m.start()), snippet=m.group(1), fix="Rename without the public prefix and read it only on the server."))
        if ext in TEMPLATE_EXT:
            for m in IMG_TAG_RE.finditer(text):
                tag = m.group(0)
                if not re.search(r"(\balt\b|\{\s*\.\.\.)", tag):
                    no_alt.append((rel, line_of(text, m.start()), " ".join(tag.split())[:100]))
            for m in SCRIPT_TAG_RE.finditer(text):
                if not re.search(r"\b(async|defer)\b|type\s*=\s*[\"']module", m.group(0), re.IGNORECASE):
                    blocking.append((rel, line_of(text, m.start()), " ".join(m.group(0).split())[:100]))
        if ext in TEMPLATE_EXT | {".css", ".scss"}:
            at = text.find("fonts.googleapis.com")
            if at >= 0:
                remote_fonts.append((rel, line_of(text, at)))
        if ext in TEMPLATE_EXT | {".js", ".mjs", ".cjs", ".ts", ".json"}:
            seo_text.append(text)
        m = POPSTATE_RE.search(text)
        if m and BACK_TRAP_RE.search(text) and not ROUTER_RE.search(rel):
            back_trap.append((rel, line_of(text, m.start())))

    if no_alt:
        rel, line, tag = no_alt[0]
        found.append(F("code.images.no_alt", "onpage", "P3", "Images without alt text in the source",
                       "%d image tag(s) have no alt attribute; screen readers and image search get nothing." % len(no_alt),
                       file=rel, line=line, snippet=tag, value=["%s:%d" % (r, n) for r, n, _ in no_alt[:50]], fix="Describe the image, or alt=\"\" if it is decoration."))
    if blocking:
        rel, line, tag = blocking[0]
        found.append(F("code.scripts.blocking", "tech", "P3", "External script blocks rendering",
                       "%d external script tag(s) without async, defer or type=module." % len(blocking),
                       file=rel, line=line, snippet=tag, value=["%s:%d" % (r, n) for r, n, _ in blocking[:50]], status="hypothesis", fix="Add defer, or load after the page is usable."))
    if remote_fonts:
        rel, line = remote_fonts[0]
        found.append(F("code.fonts.remote", "tech", "P3", "Fonts loaded from Google",
                       "Fonts come from fonts.googleapis.com: an extra connection before text appears, and in the EU a privacy question.",
                       file=rel, line=line, snippet="fonts.googleapis.com", fix="Self-host the font files."))

    if back_trap:
        rel, line = back_trap[0]
        found.append(F("code.ux.back_button", "tech", "P2", "Possible back-button interception",
                       "%s listens for the browser's back button and pushes or redirects to another address. Since 2026-04-13 Google treats "
                       "back-button hijacking as spam. Fine for a real single-page router; not fine for keeping visitors on the site." % rel,
                       file=rel, line=line, snippet="popstate + pushState/location", value=["%s:%d" % x for x in back_trap[:20]],
                       status="hypothesis", fix="Let the back button go back. Remove the history trap."))

    for name in tracked_env_files(root):
        found.append(F("code.secrets.env_committed", "tech", "P1", "Environment file is committed to git",
                       "%s is tracked by git, so its values are in the history for everyone with access." % name,
                       file=name, snippet=name, fix="git rm --cached, add it to .gitignore, and rotate every value in it."))

    deps = pkg.get("dependencies") or {}
    deps_dev = pkg.get("devDependencies") or {}
    every = set(deps) | set(deps_dev)
    if every & {"react", "vue"} and not every & SERVER_RENDERERS:
        for name in ("index.html", "public/index.html"):
            if name in rels and EMPTY_ROOT_RE.search(read(root / name)):
                found.append(F("code.render.client_only", "tech", "P2", "Content exists only after JavaScript runs",
                               "The HTML the server sends is an empty container. Google renders it late and most AI crawlers do not run JavaScript at all.",
                               file=name, snippet=EMPTY_ROOT_RE.search(read(root / name)).group(0), fix="Pre-render the public pages (SSG or SSR)."))
                break
    for dep, instead in HEAVY_DEPS.items():
        if dep in deps:
            found.append(F("code.deps.%s" % dep, "tech", "P3", "Heavy library: %s" % dep,
                           "%s adds weight to the shipped JavaScript if it reaches the browser; %s usually does the job." % (dep, instead),
                           file="package.json", snippet=dep, status="hypothesis"))

    web = stack != ["unknown"] and not set(stack) & {"wordpress", "shopify"}  # both generate these files themselves
    if web:
        blob = "\n".join(seo_text)
        base = {Path(r).name for r in rels}
        if not (base & {"robots.txt", "robots.ts", "robots.js", "robots.txt.ts", "robots.txt.js"} or "robots-txt" in " ".join(every)):
            found.append(F("code.seo.robots_missing", "tech", "P3", "No robots.txt in the project", "Nothing in the source creates a robots.txt.",
                           file=".", snippet="robots.txt", status="hypothesis"))
        has_map = any(re.match(r"sitemap[\w\-]*\.(xml|ts|js|xml\.ts|xml\.js)$", n) for n in base) or any("sitemap" in d for d in every) \
            or "sitemap" in blob.lower() and bool(set(stack) & {"hugo", "jekyll", "gatsby", "django", "laravel"})
        if not has_map:
            found.append(F("code.seo.sitemap_missing", "tech", "P3", "No sitemap in the project", "Nothing in the source creates a sitemap.",
                           file=".", snippet="sitemap", status="hypothesis"))

    found = cli.sort_findings(found)
    return {"repo": str(root), "stack": stack, "files_scanned": len(files), "images": sum(1 for p in files if p.suffix.lower() in IMAGE_EXT),
            "templates": [r for r in rels if Path(r).suffix.lower() in TEMPLATE_EXT][:400], "commands": commands(root, pkg),
            "findings": found, "truncated": truncated}


def main() -> int:
    p = cli.base_parser(__doc__, "example:\n  code_scan.py . --json")
    p.add_argument("repo", nargs="?", default=".")
    args = p.parse_args()
    root = Path(args.repo).resolve()
    if not root.is_dir():
        cli.die(cli.EXIT_USAGE, "Folder not found: %s" % args.repo)
    out = scan(root)
    lines = ["Code %s: %s, %d files" % (root.name, ", ".join(out["stack"]), out["files_scanned"])]
    for f in out["findings"]:
        ev = f["evidence"]
        lines.append("[%s] %s  %s%s" % (f["severity"], f["title"], ev.get("file") or "", ":%s" % ev["line"] if ev.get("line") else ""))
    cli.emit(out, args, "\n".join(lines))
    return cli.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
