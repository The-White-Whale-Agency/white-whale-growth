"""The audit must fit any business: local-only and German-only rules apply only where they belong."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import twwa_testutil as tu

SAAS = """<!doctype html><html lang="en"><head><title>Acme invoicing for freelancers</title>
<meta name="description" content="Acme sends invoices, tracks payments and reminds late payers, built for freelancers.">
<link rel="canonical" href="https://acme.example/"></head><body><h1>Invoicing for freelancers</h1>
<a href="/signup">Get started free</a><p>Send an invoice in a minute.</p>
<form action="/subscribe"><input type="email" name="email"><select name="heard"><option>How did you hear about us?</option></select></form>
<a href="/imprint">Imprint</a></body></html>"""
IMPRINT = """<!doctype html><html lang="en"><head><title>Imprint</title></head><body><h1>Imprint</h1>
<p>Acme Inc, 500 Market Street, 94105 San Francisco. Phone: +1 415 555 0100</p></body></html>"""
GERMAN = """<!doctype html><html lang="de"><head><title>Muster</title></head><body><h1>Muster</h1><p>Wir verputzen Wände.</p></body></html>"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="twwa-uni-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def audit(self, home, *extra, host="https://acme.example", pages=None):
        responses = {host + "/": {"text": home}}
        for path, text in (pages or {}).items():
            responses[host + path] = {"text": text}
        fixture = self.tmp / "http.json"
        fixture.write_text(json.dumps({"responses": responses}), encoding="utf-8")
        code, out = tu.run_json("site_audit.py", "live", host + "/", "--fixture", str(fixture), *extra, cwd=str(self.tmp))
        self.assertEqual(code, 0, out)
        return [f["id"] for f in out["findings"]]


class SoftwareCompanyTests(Base):
    def test_no_town_phone_or_german_law_rules(self):
        ids = self.audit(SAAS, "--type", "saas", "--country", "US", pages={"/imprint": IMPRINT})
        for rule in ("onpage.title.no_town", "onpage.h1.no_town", "cro.phone.no_tel_link", "cro.whatsapp.missing", "cro.form.missing"):
            self.assertNotIn(rule, ids)
        self.assertEqual([i for i in ids if i.startswith("legal.") and i != "legal.country.not_checked"], [])
        self.assertIn("legal.country.not_checked", ids)

    def test_english_buttons_and_source_question_are_understood(self):
        ids = self.audit(SAAS, "--type", "saas")
        self.assertNotIn("cro.cta.first_screen", ids)
        self.assertNotIn("tracking.form.source_field_missing", ids)

    def test_an_english_imprint_page_does_not_make_the_business_german(self):
        ids = self.audit(SAAS, pages={"/imprint": IMPRINT})
        self.assertEqual([i for i in ids if i.startswith("legal.") and i != "legal.country.not_checked"], [])
        self.assertNotIn("onpage.title.no_town", ids)


class LocalAndGermanTests(Base):
    def test_german_site_still_gets_german_law(self):
        ids = self.audit(GERMAN, host="https://muster.example")
        self.assertTrue([i for i in ids if i.startswith("legal.") and "not_checked" not in i], ids)

    def test_country_flag_wins_over_the_page_language(self):
        ids = self.audit(SAAS, "--country", "DE")
        self.assertNotIn("legal.country.not_checked", ids)

    def test_local_business_abroad_keeps_the_phone_rule(self):
        ids = self.audit(SAAS, "--type", "local", "--country", "US")
        self.assertIn("cro.phone.no_tel_link", ids)


class NoTariffTests(Base):
    """The agency's tariffs live in a scope file. Anyone without one is not limited by them."""

    def test_a_repo_without_a_scope_file_may_add_pages(self):
        (self.tmp / "repo").mkdir()
        code, out = tu.run_json("twwa_state.py", "scope", "check", "--repo", str(self.tmp / "repo"), "--type", "new_page", cwd=str(self.tmp))
        self.assertEqual((code, out["in_scope"], out["tier"]), (0, True, "open"))

    def test_a_scope_file_with_an_unreadable_tariff_stays_careful(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        (repo / "scope.md").write_text("# Umfang\nirgendwas\n", encoding="utf-8")
        code, out = tu.run_json("twwa_state.py", "scope", "check", "--repo", str(repo), "--type", "new_page", cwd=str(self.tmp))
        self.assertEqual((code, out["in_scope"]), (4, False))


class ChatApprovalTests(unittest.TestCase):
    def test_a_yes_given_in_the_conversation_can_be_recorded(self):
        c = tu.TempClient()
        self.addCleanup(c.cleanup)
        code, out = tu.run_json("twwa_actions.py", "propose", "--type", "tech_fix", "--title-de", "Fix titles", "--hypothesis", "x then y",
                                "--pages", "/", "--state", str(c.state))
        self.assertEqual(code, 0, out)
        action = out["action_id"] if "action_id" in out else out["action"]["action_id"]
        drafts = c.state / "drafts" / action
        drafts.mkdir(parents=True, exist_ok=True)
        (drafts / "change.txt").write_text("new title\n", encoding="utf-8")
        code, _, err = tu.run("twwa_actions.py", "approve", action, "--role", "twwa", "--by", "Sam", "--channel", "chat",
                              "--evidence", "said yes in this session", "--state", str(c.state))
        self.assertEqual(code, 0, err)


class AuditHistoryTests(Base):
    def test_scores_survive_the_gitignored_audit_folder(self):
        state = self.tmp / "repo" / ".twwa-growth"
        for date in ("2026-10-01", "2026-11-17"):
            folder = state / "out" / "audit" / date
            folder.mkdir(parents=True)
            (folder / "raw.json").write_text(json.dumps({"date": date, "url": "https://acme.example/", "findings": [],
                                                         "collectors": [{"name": "site", "ran": True, "note": ""}], "inventory": {}}), encoding="utf-8")
            code, out = tu.run_json("audit.py", "report", "--dir", str(folder), cwd=str(self.tmp))
            self.assertEqual(code, 0)
            shutil.rmtree(folder)
            folder.mkdir()
        self.assertTrue((state / "history" / "audit-2026-10-01.json").is_file())
        self.assertEqual(out["previous"]["date"], "2026-10-01")


if __name__ == "__main__":
    unittest.main()
