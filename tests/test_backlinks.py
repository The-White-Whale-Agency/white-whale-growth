"""backlinks.py: qualify link prospects, and let a message out only when the law, the caps and the user allow it."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import twwa_testutil as tu

LIST = """<html lang="en"><head><title>7 best invoicing tools for freelancers</title></head><body><h1>Best invoicing tools</h1>
<p>Our picks.</p><a href="https://rival.example/">Rival</a> <a href="https://www.other.example/pricing">Other</a>
<a href="/contact">Contact the editor</a></body></html>"""
CONTACT = """<html lang="en"><body><h1>Contact</h1><a href="mailto:editor@list.example">Mail us</a></body></html>"""
MENTION = """<html lang="en"><head><title>My week</title></head><body><p>I tried Acme Invoicing and liked it.</p></body></html>"""
LINKED = """<html lang="en"><head><title>Tools</title></head><body><a href="https://acme.example/">Acme</a></body></html>"""
RIVALS_OWN = """<html lang="en"><head><title>Best tools by Rival</title></head><body>Rival is best.</body></html>"""


class FindTests(unittest.TestCase):
    def setUp(self):
        self.c = tu.TempClient()
        self.addCleanup(self.c.cleanup)
        fixture = self.c.tmp / "http.json"
        fixture.write_text(json.dumps({"responses": {
            "https://list.example/best": {"text": LIST}, "https://list.example/contact": {"text": CONTACT},
            "https://blog.example/week": {"text": MENTION}, "https://done.example/tools": {"text": LINKED},
            "https://rival.example/best": {"text": RIVALS_OWN},
            "https://closed.example/robots.txt": {"text": "User-agent: *\nDisallow: /\n", "headers": {"content-type": "text/plain"}},
            "https://closed.example/list": {"text": LIST}}}), encoding="utf-8")
        urls = self.c.tmp / "urls.txt"
        urls.write_text("\n".join(["https://list.example/best", "https://blog.example/week", "https://done.example/tools",
                                   "https://rival.example/best", "https://closed.example/list"]), encoding="utf-8")
        code, self.out = tu.run_json("backlinks.py", "find", "--candidates", str(urls), "--domain", "acme.example", "--brand", "Acme Invoicing",
                                     "--competitor", "rival.example", "--competitor", "other.example", "--fixture", str(fixture),
                                     "--state", str(self.c.state))
        self.assertEqual(code, 0, self.out)
        self.by = {p["url"]: p for p in self.out["prospects"]}

    def test_a_list_naming_rivals_but_not_you_with_a_contact(self):
        p = self.by["https://list.example/best"]
        self.assertEqual((p["kind"], p["competitors"]), ("list", ["other.example", "rival.example"]))
        self.assertEqual(p["emails"], ["editor@list.example"])

    def test_a_mention_without_a_link_ranks_first(self):
        self.assertEqual(self.out["prospects"][0]["url"], "https://blog.example/week")
        self.assertEqual(self.out["prospects"][0]["kind"], "unlinked_mention")

    def test_skipped_pages_say_why(self):
        skipped = {s["url"]: s["why"] for s in self.out["skipped"]}
        self.assertIn("already links", skipped["https://done.example/tools"])
        self.assertIn("competitor", skipped["https://rival.example/best"])
        self.assertIn("robots", skipped["https://closed.example/list"])

    def test_addresses_stay_out_of_the_committed_file(self):
        committed = (self.c.state / "backlinks.json").read_text(encoding="utf-8")
        self.assertNotIn("editor@", committed)
        self.assertIn("list.example", committed)
        self.assertIn("editor@list.example", (self.c.state / "out" / "outreach" / "contacts.json").read_text(encoding="utf-8"))


class SendTests(unittest.TestCase):
    def setUp(self):
        self.c = tu.TempClient()
        self.addCleanup(self.c.cleanup)
        self.drafts = self.c.state / "out" / "outreach"
        self.drafts.mkdir(parents=True, exist_ok=True)

    def draft(self, name="a.md", to="editor@list.example", relationship="cold", country="US", body=None):
        body = body or ("Hello,\n\nyour list of invoicing tools is missing one made for freelancers. Would you try it?\n\n"
                        "If you prefer no further messages, just reply and I will not write again.\n\nSam, Acme")
        p = self.drafts / name
        p.write_text("To: %s\nSubject: Your invoicing list\nRelationship: %s\nCountry: %s\n\n%s\n" % (to, relationship, country, body), encoding="utf-8")
        return p

    def call(self, command, path, *extra):
        code, out = tu.run_json("backlinks.py", command, str(path), "--state", str(self.c.state), *extra)
        return code, out

    def allow(self, *countries, **caps):
        cfg = json.loads((self.c.state / "config.json").read_text(encoding="utf-8"))
        cfg.setdefault("outreach", {})["cold_email_countries"] = list(countries)
        if caps:
            cfg.setdefault("caps", {}).update(caps)
        (self.c.state / "config.json").write_text(json.dumps(cfg), encoding="utf-8")

    def test_cold_mail_to_germany_is_never_allowed(self):
        self.allow("DE")
        code, out = self.call("ready", self.draft(country="DE"))
        self.assertEqual(code, 4)
        self.assertFalse(out["allowed"])

    def test_cold_mail_abroad_needs_the_country_to_be_confirmed_first(self):
        code, out = self.call("ready", self.draft())
        self.assertEqual(code, 4)
        self.assertIn("cold_email_countries", " ".join(out["problems"]))
        self.allow("US")
        self.assertEqual(self.call("ready", self.draft())[0], 0)

    def test_cold_mail_needs_a_way_to_say_no(self):
        self.allow("US")
        self.assertEqual(self.call("ready", self.draft(body="Hello, add us to your list. Sam"))[0], 4)

    def test_link_exchange_offers_are_blocked(self):
        self.allow("US")
        body = "Shall we do a link exchange? If you prefer no further messages, just reply."
        self.assertEqual(self.call("ready", self.draft(body=body))[0], 4)

    def test_nothing_is_sendable_without_approval_of_this_exact_text(self):
        self.allow("US")
        path = self.draft()
        self.assertEqual(self.call("verify", path)[0], 4)
        self.assertEqual(self.call("approve", path, "--by", "Sam")[0], 0)
        self.assertEqual(self.call("verify", path)[0], 0)
        path.write_text(path.read_text(encoding="utf-8") + "PS: one more thing\n", encoding="utf-8")
        self.assertEqual(self.call("verify", path)[0], 4)

    def test_the_same_person_is_not_written_twice(self):
        self.allow("US")
        path = self.draft()
        self.call("approve", path, "--by", "Sam")
        self.assertEqual(self.call("sent", path)[0], 0)
        again = self.draft("b.md", body="Hi again. If you prefer no further messages, just reply.")
        self.assertEqual(self.call("ready", again)[0], 4)
        self.assertNotIn("editor@", (self.c.state / "backlinks.json").read_text(encoding="utf-8"))

    def test_daily_limit(self):
        self.allow("US", outreach_per_day=1)
        first = self.draft()
        self.call("approve", first, "--by", "Sam")
        self.call("sent", first)
        self.assertEqual(self.call("ready", self.draft("b.md", to="x@second.example"))[0], 4)

    def test_sent_cannot_be_logged_for_an_unapproved_text(self):
        self.allow("US")
        self.assertEqual(self.call("sent", self.draft())[0], 4)

    def test_stop_file_stops_outreach(self):
        self.allow("US")
        (self.c.state / "STOP").write_text("pause\n", encoding="utf-8")
        self.assertEqual(self.call("ready", self.draft())[0], 4)


if __name__ == "__main__":
    unittest.main()
