"""audit.py: collect measurements, merge specialist findings, score, report."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import ww_testutil as tu

PAGE = """<!doctype html><html lang="en"><head><title>Acme invoicing for freelancers</title>
<meta name="description" content="Acme sends invoices, tracks payments and reminds late payers, built for freelancers.">
<link rel="canonical" href="https://acme.example/"></head><body><h1>Invoicing for freelancers</h1>
<p>Send an invoice in a minute.</p><a href="/pricing">Get started</a></body></html>"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ww-audit-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.out = self.tmp / "ww-audit" / "2026-11-17"

    def put(self, name, data, folder=None):
        folder = folder or self.out
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(data), encoding="utf-8")

    def raw(self, findings=(), collectors=("code", "site")):
        self.put("raw.json", {"url": "https://acme.example/", "date": "2026-11-17",
                              "collectors": [{"name": n, "ran": n in collectors, "note": "" if n in collectors else "no access"}
                                             for n in ("code", "site", "speed", "data")],
                              "inventory": {"pages_crawled": 7, "files_scanned": 42}, "findings": list(findings), "opportunities": []})

    def report(self, *extra):
        code, out = tu.run_json("audit.py", "report", "--dir", str(self.out), *extra, cwd=str(self.tmp))
        self.assertEqual(code, 0, out)
        return out

    def md(self):
        return (self.out / "report.md").read_text(encoding="utf-8")


def script_finding(rule, area, severity, url="https://acme.example/"):
    return {"id": rule, "area": area, "severity": severity, "title": "T " + rule, "detail": "D " + rule,
            "evidence": {"url": url, "file": None, "line": None, "snippet": "x", "value": None}, "status": "verified",
            "fix_hint": "", "action_type": "tech_fix", "priority_group": 3}


def agent_finding(rule, pillar, severity="P2", **ev):
    return {"id": rule, "pillar": pillar, "severity": severity, "title": "A " + rule, "detail": "B",
            "evidence": ev or {"url": "https://rival.example/pricing"}}


class ScoreTests(Base):
    def test_a_pillar_nobody_looked_at_has_no_score(self):
        self.raw()
        pillars = self.report()["pillars"]
        self.assertIsNone(pillars["visibility"]["score"])
        self.assertIsNone(pillars["speed"]["score"])
        self.assertEqual(pillars["technical"]["score"], 100)

    def test_one_rule_on_many_pages_costs_once(self):
        self.raw([script_finding("tech.canonical.missing", "tech", "P2", "https://acme.example/%d" % i) for i in range(9)])
        self.assertEqual(self.report()["pillars"]["technical"]["score"], 90)
        self.assertIn("9", self.md())

    def test_only_confirmed_specialist_findings_lower_the_score(self):
        self.raw()
        self.put("findings-market.json", {"agent": "market", "pillars_checked": ["visibility"], "findings": [
            agent_finding("market.no_pricing_page", "visibility", "P1"),
            agent_finding("market.no_comparison_page", "visibility"),
            agent_finding("market.no_blog", "visibility")]})
        code, todo = tu.run_json("audit.py", "candidates", "--dir", str(self.out))
        self.assertEqual(code, 0)
        keys = {f["id"]: f["key"] for f in todo["to_verify"]}
        self.assertEqual(len(keys), 3)
        self.put("verdicts.json", {keys["market.no_pricing_page"]: {"verdict": "confirmed"},
                                   keys["market.no_blog"]: {"verdict": "rejected", "reason": "blog exists"}})
        pillars = self.report()["pillars"]
        self.assertEqual(pillars["visibility"]["score"], 75)
        text = self.md()
        self.assertIn("A market.no_pricing_page", text)
        self.assertIn("A market.no_comparison_page", text)  # listed as unconfirmed
        self.assertNotIn("A market.no_blog", text)

    def test_a_confirmed_verdict_cannot_rescue_a_finding_without_evidence(self):
        self.raw()
        f = agent_finding("content.vague", "content", "P1")
        f["evidence"] = {}
        self.put("findings-content.json", {"agent": "content", "pillars_checked": ["content"], "findings": [f]})
        code, todo = tu.run_json("audit.py", "candidates", "--dir", str(self.out))
        self.assertEqual(todo["to_verify"], [])
        self.assertEqual(self.report()["pillars"]["content"]["score"], 100)

    def test_progress_against_the_previous_audit(self):
        self.put("scores.json", {"date": "2026-10-01", "total": 60, "pillars": {"technical": {"score": 70}}},
                 folder=self.tmp / "ww-audit" / "2026-10-01")
        self.raw()
        out = self.report()
        self.assertEqual(out["previous"]["date"], "2026-10-01")
        self.assertIn("+30", self.md())


class IdeasAndToolsTests(Base):
    def test_an_idea_needs_a_reason_and_does_not_change_the_score(self):
        self.raw()
        before = self.report()["total"]
        self.put("summary.json", {"ideas": [{"title": "A price page", "channel": "site", "why": "buyers ask, no page answers"},
                                            {"title": "Start a podcast"}]})
        self.assertEqual(self.report()["total"], before)
        self.assertIn("A price page (website)", self.md())
        self.assertNotIn("Start a podcast", self.md())

    def test_only_tools_for_real_gaps_are_suggested(self):
        self.raw()
        data = json.loads((self.out / "raw.json").read_text(encoding="utf-8"))
        data["connected"] = {"gsc": True, "ga4": False, "bing": True}
        self.put("raw.json", data)
        self.put("findings-browser.json", {"agent": "browser", "pillars_checked": [], "findings": []})
        self.report("--lang", "ru")
        text = self.md()
        self.assertIn("Google Analytics MCP", text)
        for absent in ("Google Search Console", "Bing Webmaster Tools", "Chrome DevTools MCP", "REA SEO"):
            self.assertNotIn(absent, text)

    def test_a_third_party_tool_is_marked_as_one(self):
        self.raw()
        self.put("summary.json", {"competitors": [{"name": "Rival", "why": []}]})
        self.report()
        self.assertIn("Superdesign (Apache-2.0 with extra terms), not by the platform owner, third party", self.md())

    def test_every_listed_tool_is_complete_in_all_report_languages(self):
        catalog = json.loads((tu.ROOT / "data" / "tools.json").read_text(encoding="utf-8"))
        for tool in catalog["tools"]:
            self.assertTrue(tool["url"].startswith("https://"), tool["id"])
            for lang in ("en", "de", "ru"):
                self.assertEqual(set(tool["text"][lang]), {"gives", "cost", "data"}, "%s %s" % (tool["id"], lang))


class ReportTests(Base):
    def test_the_worst_problem_is_listed_first_whatever_its_area(self):
        self.raw([script_finding("tech.canonical.missing", "tech", "P3"), script_finding("legal.imprint.dead", "legal", "P1")])
        self.report()
        text = self.md()
        self.assertLess(text.index("T legal.imprint.dead"), text.index("T tech.canonical.missing"))

    def test_machine_checks_alone_do_not_give_a_full_verdict_on_judgement_areas(self):
        self.raw()
        pillars = self.report()["pillars"]
        self.assertEqual([p for p in ("technical", "code", "content", "conversion") if pillars[p]["partial"]], ["code", "content", "conversion"])
        self.put("findings-content.json", {"agent": "content", "pillars_checked": ["content"], "findings": []})
        self.assertFalse(self.report()["pillars"]["content"]["partial"])

    def test_not_checked_notes_are_in_the_report_language(self):
        self.raw(collectors=("code",))
        data = json.loads((self.out / "raw.json").read_text(encoding="utf-8"))
        for c in data["collectors"]:
            if c["name"] == "speed":
                c["note"] = "switched off"
        self.put("raw.json", data)
        self.report("--lang", "ru")
        self.assertIn("скорость: отключено", self.md())

    def test_a_site_without_defects_still_gets_a_full_report(self):
        self.raw()
        self.put("summary.json", {"headline": "Technically sound, invisible to buyers.",
                                  "competitors": [{"name": "Rival", "url": "https://rival.example", "why": ["has a pricing page"]}],
                                  "actions": [{"title": "Publish a pricing page", "why": "3 rivals rank with one", "where": "/pricing",
                                               "fix": "draft ready", "effort": "2 h"}],
                                  "calendar": [{"week": "1", "title": "Invoice template", "target_query": "freelance invoice template"}],
                                  "tests": [{"command": "npm run build", "result": "passed"}]})
        self.report()
        text = self.md()
        for part in ("Technically sound", "Rival", "has a pricing page", "Publish a pricing page", "draft ready",
                     "freelance invoice template", "npm run build", "42", "7"):
            self.assertIn(part, text)
        self.assertIn("no access", text)  # what was not checked, and why

    def test_html_escapes_text_that_came_from_other_sites(self):
        self.raw()
        self.put("summary.json", {"competitors": [{"name": "<script>alert(1)</script>", "url": "javascript:alert(2)", "why": []}]})
        self.report()
        html = (self.out / "report.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)", html)
        self.assertNotIn('href="javascript:', html)

    def test_every_rule_text_is_offered_for_translation_with_its_language(self):
        german = {"id": "tech.canonical.missing", "area": "tech", "severity": "P2", "title_de": "Kein Canonical", "detail_de": "x",
                  "evidence": {"url": "https://acme.example/"}, "status": "verified"}
        self.raw([german, script_finding("code.images.heavy", "tech", "P3")])
        code, todo = tu.run_json("audit.py", "candidates", "--dir", str(self.out))
        self.assertEqual({r["id"]: r["lang"] for r in todo["to_translate"]}, {"tech.canonical.missing": "de", "code.images.heavy": "en"})

    def test_labels_and_translations_follow_the_chosen_language(self):
        self.raw([script_finding("tech.canonical.missing", "tech", "P2")])
        self.put("texts.json", {"tech.canonical.missing": {"title": "Нет canonical", "detail": "Google выбирает сам."}})
        self.report("--lang", "ru")
        text = self.md()
        self.assertIn("Нет canonical", text)
        self.assertIn("Не проверено", text)

    def test_broken_specialist_file_is_named(self):
        self.raw()
        (self.out / "findings-code.json").write_text("{not json", encoding="utf-8")
        code, _, err = tu.run("audit.py", "report", "--dir", str(self.out))
        self.assertEqual(code, 2)
        self.assertIn("findings-code.json", err)


class CollectTests(Base):
    def fixture(self):
        p = self.tmp / "http.json"
        p.write_text(json.dumps({"responses": {
            "https://acme.example/": {"text": PAGE},
            "https://acme.example/robots.txt": {"text": "User-agent: *\nAllow: /\n", "headers": {"content-type": "text/plain"}}}}), encoding="utf-8")
        return p

    def test_collects_code_and_site_and_records_what_did_not_run(self):
        repo = self.tmp / "site"
        (repo / "public").mkdir(parents=True)
        (repo / "index.html").write_text(PAGE, encoding="utf-8")
        (repo / "public" / "hero.jpg").write_bytes(b"x" * 1_200_000)
        code, out = tu.run_json("audit.py", "collect", "--url", "https://acme.example/", "--repo", str(repo), "--out", str(self.out),
                                "--fixture", str(self.fixture()), "--no-speed", cwd=str(self.tmp))
        self.assertEqual(code, 0, out)
        raw = json.loads((self.out / "raw.json").read_text(encoding="utf-8"))
        ran = {c["name"]: c["ran"] for c in raw["collectors"]}
        self.assertEqual((ran["code"], ran["site"], ran["speed"], ran["data"]), (True, True, False, False))
        self.assertIn("code.images.heavy", [f["id"] for f in raw["findings"]])
        self.assertGreaterEqual(raw["inventory"]["pages_crawled"], 1)

    def test_url_only_works_without_any_code(self):
        code, out = tu.run_json("audit.py", "collect", "--url", "https://acme.example/", "--out", str(self.out),
                                "--fixture", str(self.fixture()), "--no-speed", cwd=str(self.tmp))
        self.assertEqual(code, 0, out)
        raw = json.loads((self.out / "raw.json").read_text(encoding="utf-8"))
        self.assertFalse(next(c for c in raw["collectors"] if c["name"] == "code")["ran"])

    def test_a_site_that_cannot_be_reached_is_not_checked_rather_than_broken(self):
        code, out = tu.run_json("audit.py", "collect", "--url", "http://127.0.0.1:1/", "--allow-private", "--no-speed", "--out", str(self.out), cwd=str(self.tmp))
        self.assertEqual(code, 0, out)
        raw = json.loads((self.out / "raw.json").read_text(encoding="utf-8"))
        site = next(c for c in raw["collectors"] if c["name"] == "site")
        self.assertFalse(site["ran"])
        self.assertIn("Could not fetch", site["note"])
        self.assertEqual(raw["findings"], [])

    def test_a_crawl_that_read_no_page_gives_no_scores_for_pages(self):
        p = self.tmp / "blocked.json"
        p.write_text(json.dumps({"responses": {"https://acme.example/robots.txt": {"text": "User-agent: *\nDisallow: /\n", "headers": {"content-type": "text/plain"}}}}), encoding="utf-8")
        code, out = tu.run_json("audit.py", "collect", "--url", "https://acme.example/", "--out", str(self.out), "--fixture", str(p), "--no-speed", cwd=str(self.tmp))
        self.assertEqual(code, 0, out)
        raw = json.loads((self.out / "raw.json").read_text(encoding="utf-8"))
        self.assertFalse(next(c for c in raw["collectors"] if c["name"] == "site")["ran"])
        self.assertTrue(raw["findings"])  # the robots.txt that shuts everyone out is still reported

    def test_a_long_service_error_becomes_one_short_line(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import audit
        self.assertEqual(audit.short_error('HTTP 429 from https://x.example/run: {\n  "error": {\n    "code": 429'), "HTTP 429 from https://x.example/run")

    def test_nothing_to_audit_is_a_usage_error(self):
        code, _, _ = tu.run("audit.py", "collect", "--out", str(self.out), cwd=str(self.tmp))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
