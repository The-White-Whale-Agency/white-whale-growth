"""rivals.py: sections of a rival's site, how its strong pages are built, and when a difference may be called a pattern."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import ww_testutil as tu

import rivals

STRONG = """<html lang="en"><head><title>Best 7 roof tiles 2026</title>
<script type="application/ld+json">{"@type":"Article","author":{"@type":"Person","name":"A"},"dateModified":"2026-10-01"}</script></head>
<body><main><h1>Best roof tiles</h1><p>Clay lasts longest and costs 40 € per square metre.</p>
<h2>Prices</h2><table><tr><td>Clay</td><td>40 €</td></tr></table><h2>Which one fits?</h2><p>text</p></main></body></html>"""
WEAK = "<html><head><title>News</title></head><body><main><h1>News</h1><p>We moved.</p></main></body></html>"


def site(host: str, strong: int, weak: int, lastmod: bool = True) -> dict:
    urls = ["https://%s/guides/s%d" % (host, i) for i in range(strong)] + ["https://%s/guides/w%d" % (host, i) for i in range(weak)]
    out = {"https://%s/robots.txt" % host: {"status": 200, "text": "User-agent: *\nAllow: /\nSitemap: https://%s/sm.xml\n" % host}}
    rows = "".join("<url><loc>%s</loc>%s</url>" % (u, "<lastmod>2026-%02d-01</lastmod>" % (i % 11 + 1) if lastmod else "") for i, u in enumerate(urls))
    out["https://%s/sm.xml" % host] = {"status": 200, "headers": {"content-type": "application/xml"},
                                       "text": '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>' % rows}
    for u in urls:
        out[u] = {"status": 200, "text": STRONG if "/s" in u.rsplit("guides", 1)[1] else WEAK}
    return out


class Rivals(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ww-rivals-"))

    def study(self, responses: dict, strong: list, *extra: str):
        (self.tmp / "http.json").write_text(json.dumps({"responses": responses}))
        (self.tmp / "strong-pages.txt").write_text("\n".join(strong) + "\n")
        code, d = tu.run_json("rivals.py", "study", "--strong", str(self.tmp / "strong-pages.txt"), "--out", str(self.tmp),
                              "--http-fixture", str(self.tmp / "http.json"), *extra)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads((self.tmp / "rivals.json").read_text())["rivals"], d["rivals"])
        return d

    def test_section_skips_the_language(self) -> None:
        self.assertEqual(rivals.section("https://a.example/en/guides/x"), "/guides/")
        self.assertEqual(rivals.section("https://a.example/de-at/preise"), "/preise/")
        self.assertEqual(rivals.section("https://a.example/"), "/")
        self.assertEqual(rivals.section("https://a.example/blog"), rivals.section("https://a.example/blog/x"))

    def test_sections_and_traits(self) -> None:
        d = self.study(site("a.example", 2, 3), ["https://a.example/guides/s0"], "--rival", "https://a.example/")
        r = d["rivals"][0]
        self.assertEqual(r["sections"][0]["section"], "/guides/")
        self.assertEqual(r["sections"][0]["pages"], 5)
        page = next(p for p in r["pages"] if p["strong"])
        self.assertTrue(page["traits"]["table"] and page["traits"]["price"] and page["traits"]["author"] and page["traits"]["year_in_title"])
        self.assertEqual(page["outline"], ["Prices", "Which one fits?"])
        self.assertTrue(page["opening"].startswith("Best roof tiles"))
        self.assertFalse(next(p for p in r["pages"] if p["url"].endswith("w0"))["traits"]["table"])

    def test_few_pages_are_no_pattern(self) -> None:
        d = self.study(site("a.example", 2, 3), ["https://a.example/guides/s0", "https://a.example/guides/s1"], "--rival", "https://a.example/")
        self.assertFalse(d["comparison"]["enough"])
        self.assertTrue(all("pattern" not in t for t in d["comparison"]["traits"]))

    def test_enough_pages_show_the_difference(self) -> None:
        d = self.study(site("a.example", 20, 20), ["https://a.example/guides/s%d" % i for i in range(20)],
                       "--rival", "https://a.example/", "--pages", "40")
        self.assertTrue(d["comparison"]["enough"])
        t = {x["trait"]: x for x in d["comparison"]["traits"]}
        self.assertTrue(t["table"]["pattern"])
        self.assertFalse(t["faq"]["pattern"])

    def test_same_date_everywhere_says_nothing(self) -> None:
        resp = site("a.example", 6, 6)
        sm = resp["https://a.example/sm.xml"]
        import re
        sm["text"] = re.sub(r"2026-\d\d-01", "2026-12-01", sm["text"])
        r = self.study(resp, [], "--rival", "https://a.example/")["rivals"][0]
        self.assertIsNone(r["sections"][0]["changed_last_year"])
        self.assertIn("dates", r["not_checked"])

    def test_section_without_dates_is_unknown_not_zero(self) -> None:
        dated = [{"url": "https://a.example/blog/%d" % i, "lastmod": "2026-0%d-01" % (i + 1)} for i in range(5)]
        bare = [{"url": "https://a.example/tools/%d" % i, "lastmod": None} for i in range(5)]
        rows = {r["section"]: r["changed_last_year"] for r in rivals.sections(dated + bare)["rows"]}
        self.assertEqual(rows, {"/blog/": 5, "/tools/": None})

    def test_translated_home_pages_are_not_compared(self) -> None:
        resp = site("a.example", 2, 3)
        resp["https://a.example/"] = {"status": 200, "text": STRONG}
        resp["https://a.example/fr"] = {"status": 200, "text": WEAK}
        resp["https://a.example/sm.xml"]["text"] = resp["https://a.example/sm.xml"]["text"].replace("</urlset>", "<url><loc>https://a.example/fr</loc></url></urlset>")
        r = self.study(resp, ["https://a.example/"], "--rival", "https://a.example/")["rivals"][0]
        self.assertNotIn("https://a.example/fr", [p["url"] for p in r["pages"]])

    def test_robots_and_missing_sitemap_are_reported(self) -> None:
        resp = {"https://b.example/robots.txt": {"status": 200, "text": "User-agent: *\nDisallow: /\n"}}
        r = self.study(resp, ["https://b.example/x"], "--rival", "https://b.example/")["rivals"][0]
        self.assertEqual(r["pages"], [])
        self.assertIn("sitemap", r["not_checked"])
        self.assertIn("pages", r["not_checked"])
        self.assertEqual(r["strong_unread"], ["https://b.example/x"])

    def test_sections_we_lack(self) -> None:
        resp = dict(site("a.example", 2, 3), **{
            "https://own.example/robots.txt": {"status": 404, "text": ""},
            "https://own.example/sitemap.xml": {"status": 200, "headers": {"content-type": "application/xml"},
                "text": '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://own.example/shop/a</loc></url></urlset>'}})
        d = self.study(resp, [], "--rival", "https://a.example/", "--own", "https://own.example/")
        self.assertEqual(d["sections_we_lack"], [{"rival": "a.example", "section": "/guides/", "pages": 5}])

    def test_unreadable_own_sitemap_claims_nothing(self) -> None:
        resp = dict(site("a.example", 2, 3), **{"https://own.example/robots.txt": {"status": 404, "text": ""}})
        d = self.study(resp, [], "--rival", "https://a.example/", "--own", "https://own.example/")
        self.assertIsNone(d["sections_we_lack"])


if __name__ == "__main__":
    unittest.main()
