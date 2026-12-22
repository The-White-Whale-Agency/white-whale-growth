"""The instructions must not name things that do not exist: scripts, subcommands, flags, files, skills, agents."""
from __future__ import annotations

import functools
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("ww-audit", "ww-fix", "ww-content", "ww-backlinks", "ww-local", "ww-ai", "ww-progress")
AGENTS = ("ww-audit-code", "ww-audit-browser", "ww-audit-content", "ww-audit-market", "ww-audit-verifier",
          "ww-writer", "ww-quality-reviewer")
DOCS = sorted(ROOT.glob("skills/**/*.md")) + sorted(ROOT.glob("agents/*.md")) + sorted(ROOT.glob("references/*.md")) + [ROOT / "README.md"]
CALL = re.compile(r"(?<![\w/])(?:scripts/)?([a-z_0-9]+)\.py\"?((?: +[^\s`|;)]+)*)")


@functools.lru_cache(maxsize=None)
def help_of(script: str, *sub: str) -> str:
    return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *sub, "--help"], capture_output=True, text=True, timeout=60).stdout


def subcommands(script: str):
    m = re.search(r"\n  <command>\n(.*?)\n\n", help_of(script), re.S)
    return set(re.findall(r"^    ([a-z][a-z0-9\-]*)", m.group(1), re.M)) if m else set()


def commands(path: Path):
    """(script, rest) for every script call written in code spans or code blocks."""
    text = path.read_text(encoding="utf-8")
    code = re.findall(r"```.*?```", text, re.S) + re.findall(r"`[^`\n]+`", re.sub(r"```.*?```", "", text, flags=re.S))
    for chunk in code:
        for line in chunk.splitlines():
            for m in CALL.finditer(line):
                if m.group(1) not in ("name", "foo"):
                    yield m.group(1) + ".py", m.group(2).split()


class LayoutTests(unittest.TestCase):
    def test_exactly_the_seven_skills(self):
        self.assertEqual(sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir()), sorted(SKILLS))
        for name in SKILLS:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\nname: %s\ndescription: " % name), name)

    def test_only_the_audit_is_in_the_menu(self):
        for name in SKILLS:
            header = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
            self.assertEqual("user-invocable: false" in header, name != "ww-audit", name)

    def test_agents(self):
        self.assertEqual(sorted(p.stem for p in (ROOT / "agents").glob("*.md")), sorted(AGENTS))
        for name in AGENTS:
            self.assertIn("\nname: %s\n" % name, (ROOT / "agents" / (name + ".md")).read_text(encoding="utf-8"))

    def test_the_router_names_every_other_skill(self):
        text = (ROOT / "skills/ww-audit/SKILL.md").read_text(encoding="utf-8")
        for name in SKILLS[1:]:
            self.assertIn(name, text)

    def test_no_text_names_a_removed_skill(self):
        gone = re.compile(r"ww-(growth|check|onboard|serp-teardown|plan|ship|tech|pages|gbp|reviews|leads|ai-visibility|offsite|measure|weekly|report|writer-de)\b(?![-/])")
        hits = []
        for path in DOCS + sorted((ROOT / "scripts").rglob("*.py")):
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if gone.search(line):
                    hits.append("%s:%d %s" % (path.relative_to(ROOT), n, line.strip()[:80]))
        self.assertEqual(hits, [])


class ReferenceTests(unittest.TestCase):
    def test_named_reference_files_exist(self):
        missing = []
        for path in DOCS:
            for ref in re.findall(r"(?:\.\./)*(?:skills/[a-z\-]+/)?references/[a-z0-9\-]+\.md", path.read_text(encoding="utf-8")):
                near = [path.parent / ref, ROOT / ref.lstrip("./"), ROOT / ref]
                if not any(p.is_file() for p in near):
                    missing.append("%s -> %s" % (path.relative_to(ROOT), ref))
        self.assertEqual(missing, [])

    def test_named_scripts_subcommands_and_flags_exist(self):
        wrong = []
        for path in DOCS:
            for script, rest in commands(path):
                where = "%s: %s %s" % (path.relative_to(ROOT), script, " ".join(rest[:3]))
                if not (ROOT / "scripts" / script).is_file():
                    wrong.append(where + " (no such script)")
                    continue
                subs = subcommands(script)
                sub = []
                if rest and re.fullmatch(r"[a-z][a-z0-9\-]*", rest[0]) and subs:
                    if rest[0] not in subs:
                        wrong.append(where + " (no such subcommand)")
                        continue
                    sub = [rest[0]]
                    rest = rest[1:]
                    nested = re.search(r"\{([a-z0-9_,\-]+)\}", help_of(script, *sub))
                    if nested and rest and rest[0] in nested.group(1).split(","):
                        sub, rest = sub + [rest[0]], rest[1:]
                known = help_of(script, *sub) + help_of(script)
                for flag in [w for w in rest if w.startswith("--")]:
                    name = re.match(r"--[a-z0-9\-]+", flag)
                    if name and name.group(0) not in known:
                        wrong.append("%s (unknown flag %s)" % (where, name.group(0)))
        self.assertEqual(wrong, [])


if __name__ == "__main__":
    unittest.main()
