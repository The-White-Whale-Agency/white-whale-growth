"""The plugin must load and work in assistants other than Claude Code."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
# the closed field list of the Agent Plugins 1.0.0 manifest
FIELDS = {"$schema", "name", "version", "description", "author", "homepage", "repository", "license", "keywords", "extensions"}
SKILL_FILES = sorted(ROOT.glob("skills/*/SKILL.md"))
README = {name: ROOT / name for name in ("README.md", "README.ru.md")}


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def header(path: Path):
    block = re.match(r"---\n(.*?)\n---\n", text(path), re.S).group(1)
    return [line.partition(": ")[::2] for line in block.splitlines()]


class ManifestTests(unittest.TestCase):
    def test_the_shared_manifest_follows_the_standard(self):
        manifest = load("plugin.json")
        self.assertEqual(manifest["$schema"], SCHEMA)
        self.assertEqual(set(manifest) - FIELDS, set())
        self.assertRegex(manifest["name"], r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]{0,62}[a-z0-9])?$")
        self.assertEqual(set(manifest["author"]) - {"name", "email", "url"}, set())

    def test_both_manifests_say_the_same(self):
        shared, claude = load("plugin.json"), load(".claude-plugin/plugin.json")
        for key in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords"):
            self.assertEqual(shared[key], claude[key], key)


class HeaderTests(unittest.TestCase):
    def test_headers_are_valid_for_a_strict_reader(self):
        """An unquoted value with ': ' or ' #' breaks YAML, and a strict tool then skips the skill."""
        bad = []
        for path in SKILL_FILES + sorted(ROOT.glob("agents/*.md")):
            for key, value in header(path):
                if not value.startswith(("'", '"')) and (": " in value or " #" in value or value.endswith(":")):
                    bad.append("%s: %s" % (path.relative_to(ROOT), key))
        self.assertEqual(bad, [])

    def test_skill_headers_follow_the_skill_standard(self):
        for path in SKILL_FILES:
            fields = dict(header(path))
            self.assertEqual(fields["name"], path.parent.name)
            self.assertLessEqual(len(fields["description"]), 1024, path.parent.name)


class PathTests(unittest.TestCase):
    def test_every_skill_says_how_to_find_the_scripts_without_claude_code(self):
        for path in SKILL_FILES:
            body = text(path)
            self.assertIn("the plugin root is the folder that holds `skills/`", body, path.parent.name)
            self.assertIn("put the plugin root's absolute path in its place", body, path.parent.name)

    def test_files_that_are_only_read_do_not_use_the_variable(self):
        """Claude Code fills the variable in inside SKILL.md only."""
        files = list(ROOT.glob("references/*.md")) + list(ROOT.glob("skills/*/references/*.md"))
        files += [p for p in ROOT.glob("templates/**/*") if p.is_file() and p.suffix in (".md", ".yml")]
        files += list(ROOT.glob("scripts/**/*.py"))
        self.assertEqual([str(p.relative_to(ROOT)) for p in files if "CLAUDE_PLUGIN_ROOT" in text(p)], [])


class HelperTests(unittest.TestCase):
    def test_a_skill_that_calls_a_helper_says_what_to_do_without_it(self):
        for path in SKILL_FILES:
            body = text(path)
            for name in set(re.findall(r"white-whale-growth:(ww-(?:audit-[a-z]+|writer|quality-reviewer))", body)):
                self.assertIn("../../agents/", body, path.parent.name)
                self.assertRegex(body, r"`(?:\.\./\.\./agents/)?%s\.md`" % name, path.parent.name)


class ReadmeTests(unittest.TestCase):
    INSTALL = (
        "/plugin install white-whale-growth@white-whale",
        "codex plugin marketplace add The-White-Whale-Agency/white-whale-growth",
        "codex plugin add white-whale-growth@white-whale",
        "copilot plugin install white-whale-growth@white-whale",
        "agy plugin install https://github.com/The-White-Whale-Agency/white-whale-growth",
        ".cursor/plugins/local/white-whale-growth",
    )

    def test_both_readmes_say_how_to_install_everywhere(self):
        for name, path in README.items():
            for command in self.INSTALL:
                self.assertIn(command, text(path), "%s: %s" % (name, command))

    def test_the_plugin_is_not_introduced_as_claude_code_only(self):
        for name, path in README.items():
            intro = text(path).split("\n## ")[0]
            self.assertNotRegex(intro, r"(?i)claude code plugin|плагин для claude code", name)


class NameTests(unittest.TestCase):
    # the only places that may still say the old name: data made before the rename, the agency's
    # own tier skills outside this repository, and the history of the privacy note
    OLD_NAME_ALLOWED = {
        "scripts/ww_lib/state.py": ('".twwa-growth"',),
        "scripts/ww_state.py": (".claude/skills/twwa-basic/", ".claude/skills/twwa-premium/", '"TWWA-SCOPE.md"'),
        "scripts/ww_actions.py": ('"twwa"', '"[twwa:%s]"', '"Twwa-Action: %s"', '"twwa/%s"'),
        "scripts/offsite.py": ('"twwa_sends"',),
        "scripts/leads.py": ('"_twwa_probe"', '"X-TWWA-Probe"'),
        "scripts/page_gates.py": ("data-(?:ww|twwa)-shared",),
        "scripts/ww_lib/htmlx.py": ('"data-twwa-shared"',),
        "scripts/code_scan.py": ('".twwa-growth"',),
        "PRIVACY.md": ("~/.config/twwa-growth/",),
        "README.md": ("was called twwa-growth",),
        "README.ru.md": ("раньше twwa-growth", "`.twwa-growth/`"),
    }

    def test_the_public_name(self):
        claude, shared = load(".claude-plugin/plugin.json"), load("plugin.json")
        market = load(".claude-plugin/marketplace.json")
        self.assertEqual(claude["name"], "white-whale-growth")
        self.assertEqual(claude["displayName"], "White Whale Growth")
        self.assertEqual(shared["extensions"]["com.openai"]["interface"]["displayName"], "White Whale Growth")
        self.assertEqual(market["name"], "white-whale")
        self.assertEqual(market["plugins"][0]["name"], claude["name"])
        for path in SKILL_FILES:
            self.assertTrue(path.parent.name.startswith("ww-"), path.parent.name)

    def test_the_old_name_is_gone(self):
        skip = {".git", "notes", ".superpowers", "__pycache__"}
        left = []
        for path in ROOT.rglob("*"):
            rel = path.relative_to(ROOT)
            if not path.is_file() or skip & set(rel.parts) or str(rel) in ("CHANGELOG.md", "tests/test_portability.py"):
                continue
            if "twwa" in str(rel).lower():
                left.append(str(rel))
                continue
            for n, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                for allowed in self.OLD_NAME_ALLOWED.get(str(rel), ()):
                    line = line.replace(allowed, "")
                if "twwa" in line.lower():
                    left.append("%s:%d" % (rel, n))
        self.assertEqual(left, [])

    def test_a_project_set_up_before_the_rename_is_still_found(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from ww_lib import state
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp).resolve() / ".twwa-growth"
            old.mkdir()
            self.assertEqual(state.find_state(tmp), old)
            self.assertEqual(state.resolve_state_arg(tmp), old)
            new = Path(tmp).resolve() / ".white-whale-growth"
            new.mkdir()
            self.assertEqual(state.find_state(tmp), new)

    def test_what_an_older_project_recorded_still_counts(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import leads
        import offsite
        import ww_actions
        import ww_state
        from ww_lib import htmlx, state
        # an agency's tier file keeps limiting the work
        self.assertIn("TWWA-SCOPE.md", ww_state.SCOPE_NAMES)
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / ".twwa-growth"
            (old / "actions").mkdir(parents=True)
            state.save_json(ww_actions.approvals_path(old, "2026-11-a01"),
                            {"records": [{"role": "twwa", "content_hash": "x"}]})
            self.assertEqual(ww_actions.load_approvals(old, "2026-11-a01")["records"][0]["role"], "operator")
        self.assertEqual(offsite.send_mode({"outreach": {"send_mode": "twwa_sends"}}), "agency_sends")
        self.assertIn("[twwa:%s]", ww_actions.COMMIT_MARKS)
        with tempfile.TemporaryDirectory() as tmp:
            for cmd in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x"], ["branch", "twwa/2026-11-a01"]):
                subprocess.run(["git", "-C", tmp, *cmd], check=True, capture_output=True)
            self.assertEqual(ww_actions.action_branch(Path(tmp), {"action_id": "2026-11-a01"}), "twwa/2026-11-a01")
            self.assertEqual(ww_actions.action_branch(Path(tmp), {"action_id": "2026-11-a02"}), "ww/2026-11-a02")
        self.assertTrue(htmlx.parse('<div data-twwa-shared><p>x</p></div>').text_blocks[0]["shared"])
        # a form handler installed before the rename must still recognise a test enquiry
        self.assertEqual(leads.PROBE_FLAGS, {"_ww_probe": "1", "_twwa_probe": "1"})
        self.assertEqual(leads.PROBE_HEADERS, {"X-WW-Probe": "1", "X-TWWA-Probe": "1"})


if __name__ == "__main__":
    unittest.main()
