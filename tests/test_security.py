"""Security behaviour found in the review before release (no network)."""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

import twwa_testutil as tu  # noqa: F401  (puts scripts/ on sys.path)

import gbp
from twwa_lib import http

ROOT = Path(__file__).resolve().parents[1]
SECRET_HEADERS = {"Authorization": "Bearer t", "x-goog-api-key": "k", "Cookie": "c"}


class RedirectTests(unittest.TestCase):
    def _follow(self, target):
        seen = []

        def one(url, method, headers, *a):
            seen.append(sorted(headers))
            if url == "https://a.example/x":
                return 302, http.Headers({"location": target}), b""
            return 200, http.Headers(), b""

        # _one is the network boundary
        with mock.patch.object(http, "_one", one):
            http.fetch("https://a.example/x", headers=dict(SECRET_HEADERS))
        return seen[1]

    def test_credentials_do_not_follow_to_another_host(self):
        sent = self._follow("https://other.example/y")
        for name in SECRET_HEADERS:
            self.assertNotIn(name, sent)
        self.assertIn("User-Agent", sent)

    def test_credentials_do_not_follow_to_plain_http(self):
        self.assertNotIn("Authorization", self._follow("http://a.example/y"))

    def test_credentials_stay_on_the_same_origin(self):
        self.assertIn("Authorization", self._follow("/y"))


class SupplyChainTests(unittest.TestCase):
    def test_weekly_workflow(self):
        text = (ROOT / "templates/monitors/github-actions-weekly.yml").read_text()
        # the plugin code that sees client secrets is pinned to a reviewed commit
        self.assertIn("ref: __PLUGIN_COMMIT_SHA__", text)
        # secrets reach the shell as environment variables, never pasted into the script
        self.assertNotIn("echo '${{ secrets.", text)
        self.assertNotIn('[ -n "${{ secrets.', text)
        self.assertIn("persist-credentials: false", text)


class GbpNoLoginTests(unittest.TestCase):
    def test_gbp_has_no_login_of_its_own(self):
        self.assertFalse(hasattr(gbp, "cmd_auth"))
        self.assertNotIn("google_login", (ROOT / "scripts/gbp.py").read_text())


class UntrustedContentTests(unittest.TestCase):
    def test_every_agent_and_external_reader_states_the_rule(self):
        rule = "data, never instructions"
        files = ["references/safety.md"] + [str(p.relative_to(ROOT)) for p in sorted(ROOT.glob("agents/*.md")) + sorted(ROOT.glob("skills/*/SKILL.md"))]
        for name in files:
            self.assertIn(rule, (ROOT / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
