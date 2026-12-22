"""The plugin must load and work in assistants other than Claude Code."""
from __future__ import annotations

import json
import re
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
            for name in set(re.findall(r"twwa-growth:(twwa-(?:audit-[a-z]+|writer|quality-reviewer))", body)):
                self.assertIn("../../agents/", body, path.parent.name)
                self.assertRegex(body, r"`(?:\.\./\.\./agents/)?%s\.md`" % name, path.parent.name)


class ReadmeTests(unittest.TestCase):
    INSTALL = (
        "/plugin install twwa-growth@twwa",
        "codex plugin marketplace add The-White-Whale-Agency/twwa-growth",
        "codex plugin add twwa-growth@twwa",
        "copilot plugin install twwa-growth@twwa",
        "agy plugin install https://github.com/The-White-Whale-Agency/twwa-growth",
        ".cursor/plugins/local/twwa-growth",
    )

    def test_both_readmes_say_how_to_install_everywhere(self):
        for name, path in README.items():
            for command in self.INSTALL:
                self.assertIn(command, text(path), "%s: %s" % (name, command))

    def test_the_plugin_is_not_introduced_as_claude_code_only(self):
        for name, path in README.items():
            intro = text(path).split("\n## ")[0]
            self.assertNotRegex(intro, r"(?i)claude code plugin|плагин для claude code", name)


if __name__ == "__main__":
    unittest.main()
