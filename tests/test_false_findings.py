"""Findings a real site run produced that were wrong (2026-12-21): each one must stay quiet, the true case must stay."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import twwa_testutil as tu  # noqa: F401  (puts scripts/ on sys.path)

import legal_lint
import schema_gen
from twwa_lib import htmlx

HOST = "https://acme.example"
LD = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"ProfessionalService","name":"Acme",'
      '"telephone":"+49 731 1234567","address":{"@type":"PostalAddress","streetAddress":"Hauptweg 1","postalCode":"89075",'
      '"addressLocality":"Ulm"}}</script>')


def page(body, head=""):
    return "<html lang=de><head><title>Acme</title>%s</head><body><main><h1>Acme</h1>%s</main></body></html>" % (head, body)


class SchemaTests(unittest.TestCase):
    def rules(self, business):
        doc = htmlx.parse(page("Acme +49 731 1234567", LD), HOST + "/")
        return {f["id"]: f for f in schema_gen.validate_page(doc, business, HOST + "/")}

    def test_unknown_business_facts_are_not_a_mismatch(self):
        found = self.rules({"name": None, "phone": None, "address": {"street": None, "zip": None, "city": "Ulm"}})
        self.assertNotIn("tech.schema.nap_mismatch", found)

    def test_known_facts_still_compare(self):
        found = self.rules({"name": "Acme", "phone": "+49 731 1234567", "address": {"street": "Nebenweg 9", "zip": "89075", "city": "Ulm"}})
        self.assertIn("tech.schema.nap_mismatch", found)

    def test_a_subtype_fits_the_generic_fallback_but_not_a_chosen_type(self):
        self.assertNotIn("tech.schema.type_mismatch", self.rules({"name": "Acme"}))
        self.assertIn("tech.schema.type_mismatch", self.rules({"name": "Acme", "schema_type": "Dentist"}))


class ClaimTests(unittest.TestCase):
    def claims(self, text, url=HOST + "/leistung"):
        doc = htmlx.parse(page("<p>%s</p>" % text), url)
        return [f for f in legal_lint.page_findings(doc, url) if f["id"] == "legal.claims.unverifiable"]

    def test_saying_there_is_no_guarantee_is_not_a_guarantee(self):
        for text in ("Keine Garantie auf Platz eins, die kann niemand seriös geben.",
                     "Eine Nennung in KI-Antworten lässt sich nicht garantieren.",
                     "Niemand kann dir das garantieren.",
                     "Können Sie Platz eins bei Google garantieren?"):
            self.assertEqual(self.claims(text), [], text)

    def test_a_real_guarantee_is_still_found(self):
        for text in ("Wir garantieren Platz eins.", "Nicht nur schnell, sondern mit Garantie.", "Keine Sorge: Geld-zurück-Garantie."):
            self.assertTrue(self.claims(text), text)

    def test_legal_texts_are_not_advertising(self):
        text = "Dies gilt nicht bei Übernahme einer Garantie."
        self.assertEqual(self.claims(text, HOST + "/agb"), [])
        self.assertTrue(self.claims(text))


class TranslatedLegalTests(unittest.TestCase):
    def test_terms_shown_on_two_addresses_are_not_thin_copies(self):
        tmp = Path(tempfile.mkdtemp(prefix="twwa-legal-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        text = "<p>%s</p>" % ("Der Auftraggeber zahlt die vereinbarte Vergütung innerhalb von vierzehn Tagen nach Zugang der Rechnung. " * 30)
        for rel in ("agb", "en/terms"):
            (tmp / "dist" / rel).mkdir(parents=True)
            (tmp / "dist" / rel / "index.html").write_text(page(text))
        _, out = tu.run_json("site_audit.py", "dist", str(tmp / "dist"), "--site", HOST, cwd=str(tmp))
        self.assertNotIn("content.pages.near_duplicate", [f["id"] for f in out["findings"]])


class SitemapTests(unittest.TestCase):
    def test_a_sitemap_page_without_a_link_is_fetched_not_called_broken(self):
        tmp = Path(tempfile.mkdtemp(prefix="twwa-sm-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        locs = "".join("<url><loc>%s</loc></url>" % u for u in (HOST + "/", HOST + "/en", HOST + "/gone"))
        responses = {HOST + "/": {"text": page("Start")}, HOST + "/en": {"text": page("English")},
                     HOST + "/sitemap.xml": {"text": '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>' % locs,
                                             "headers": {"content-type": "application/xml"}}}
        fixture = tmp / "http.json"
        fixture.write_text(json.dumps({"responses": responses}), encoding="utf-8")
        _, out = tu.run_json("site_audit.py", "live", HOST + "/", "--fixture", str(fixture), cwd=str(tmp))
        broken = [f for f in out["findings"] if f["id"] == "tech.sitemap.broken_url"]
        self.assertEqual(len(broken), 1, broken)
        self.assertIn("/gone", broken[0]["detail_de"])
        self.assertNotIn(HOST + "/en", broken[0]["detail_de"])


class ContactWithoutFormTests(unittest.TestCase):
    def severity(self, body):
        tmp = Path(tempfile.mkdtemp(prefix="twwa-cf-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        fixture = tmp / "http.json"
        fixture.write_text(json.dumps({"responses": {HOST + "/": {"text": page(body)}}}), encoding="utf-8")
        _, out = tu.run_json("site_audit.py", "live", HOST + "/", "--fixture", str(fixture), cwd=str(tmp))
        return [f["severity"] for f in out["findings"] if f["id"] == "cro.form.missing"]

    def test_whatsapp_or_phone_is_a_way_to_ask(self):
        self.assertEqual(self.severity('<a href="https://wa.me/497311234567">WhatsApp</a>'), ["P3"])
        self.assertEqual(self.severity('<a href="tel:+497311234567">Anrufen</a>'), ["P3"])
        self.assertEqual(self.severity("Willkommen"), ["P2"])


class ReportTests(unittest.TestCase):
    def test_a_translated_report_has_no_internal_words(self):
        tmp = Path(tempfile.mkdtemp(prefix="twwa-rep-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "raw.json").write_text(json.dumps({"url": HOST, "date": "2026-12-22", "collectors": [], "inventory": {}, "pages": [], "findings": [
            {"id": "legal.form.privacy_notice", "pillar": "trust", "severity": "P2", "status": "verified", "title_de": "Hinweis fehlt", "detail_de": "x"}],
            "opportunities": [{"kind": "ai_control_unchecked", "reason_de": "Einstellung in der Search Console prüfen"}]}), encoding="utf-8")
        (tmp / "summary.json").write_text(json.dumps({"actions": [{"title": "Preis nennen", "status": "needs your decision"}]}), encoding="utf-8")
        _, listed = tu.run_json("audit.py", "candidates", "--dir", str(tmp))
        self.assertIn("ai_control_unchecked", [t["id"] for t in listed["to_translate"]])
        (tmp / "texts.json").write_text(json.dumps({"ai_control_unchecked": {"title": "Проверьте настройку в Search Console", "detail": ""}}), encoding="utf-8")
        code, _, err = tu.run("audit.py", "report", "--dir", str(tmp), "--lang", "ru")
        self.assertEqual(code, 0, err)
        report = (tmp / "report.md").read_text(encoding="utf-8")
        for wanted in ("Доверие и закон", "нужно ваше решение", "Проверьте настройку в Search Console"):
            self.assertIn(wanted, report)
        for unwanted in ("ai_control_unchecked", "needs your decision", "Einstellung in der"):
            self.assertNotIn(unwanted, report)


if __name__ == "__main__":
    unittest.main()
