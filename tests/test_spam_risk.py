"""Checks for patterns Google's spam policies name, and the new detectors (no network)."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import twwa_testutil as tu  # noqa: F401  (puts scripts/ on sys.path)

import code_scan
import opportunities
from twwa_lib import state as st

TOWNS = ["Potsdam", "Werder", "Teltow", "Stahnsdorf", "Kleinmachnow", "Beelitz", "Michendorf", "Schwielowsee", "Nuthetal", "Caputh"]
TEXT = ("Wir verputzen Fassaden mit mineralischem Kalkputz und prüfen vorher den Untergrund auf Feuchtigkeit und Salze. "
        "Danach wird grundiert, armiert und in zwei Lagen verputzt. Die Trocknung dauert je nach Wetter eine bis drei Wochen. ") * 8


class SiteSpamTests(unittest.TestCase):
    def audit(self, pages):
        tmp = Path(tempfile.mkdtemp(prefix="twwa-spam-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        state = tmp / ".twwa-growth"
        st.save_json(state / "config.json", {"site": {"money_pages": ["/"]}})
        st.save_json(state / "business.json", {"name": "Muster Putz", "business_type": "local", "trade": "Putz",
                                                "services": [{"name": "Fassade"}], "address": {"city": "Potsdam"},
                                                "service_area": [{"town": t} for t in TOWNS]})
        dist = tmp / "dist"
        for name, body in pages.items():
            path = dist / ("index.html" if name == "index" else "%s/index.html" % name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("<html lang=de><head><title>%s</title></head><body><main><h1>%s</h1>%s</main></body></html>" % (name, name, body))
        _, res = tu.run_json("site_audit.py", "--state", str(state), "dist", str(dist), "--site", "https://x.example")
        return {f["id"]: f for f in res["findings"]}

    def test_copies_town_lists_and_town_link_blocks_are_found(self):
        links = "".join('<a href="/%s">Fassade %s</a> ' % (t.lower(), t) for t in TOWNS)
        found = self.audit({"index": "<p>%s</p><p>Wir arbeiten in %s.</p>%s" % (TEXT, ", ".join(TOWNS), links),
                            "a": "<p>%s</p>" % TEXT, "b": "<p>%s Werder.</p>" % TEXT})
        self.assertIn("content.pages.near_duplicate", found)
        self.assertIn("content.townlist", found)
        self.assertIn("content.links.town_anchor_block", found)

    def test_distinct_pages_are_quiet(self):
        found = self.audit({"index": "<p>%s</p><p>Einsatzgebiet: Potsdam und Umgebung.</p>" % TEXT,
                            "a": "<p>%s</p>" % ("Innenputz aus Lehm reguliert die Feuchte im Raum, wir zeigen drei Projekte aus Werder mit Fotos. " * 12)})
        for rule in ("content.pages.near_duplicate", "content.townlist", "content.links.town_anchor_block"):
            self.assertNotIn(rule, found)


class BackButtonTests(unittest.TestCase):
    def scan(self, files):
        tmp = Path(tempfile.mkdtemp(prefix="twwa-code-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "package.json").write_text('{"dependencies": {"astro": "5"}}')
        for rel, text in files.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_text(text)
        return {f["id"] for f in code_scan.scan(tmp)["findings"]}

    def test_history_trap_is_flagged(self):
        trap = "history.pushState(null,'',location.href); window.addEventListener('popstate', () => { location.href = '/angebot'; });"
        self.assertIn("code.ux.back_button", self.scan({"src/scripts/stay.js": trap}))

    def test_a_router_file_is_not_flagged(self):
        router = "window.addEventListener('popstate', render); function go(u){ history.pushState({}, '', u); render(); }"
        self.assertNotIn("code.ux.back_button", self.scan({"src/router.js": router}))


class DecayTests(unittest.TestCase):
    def test_lost_clicks_against_an_older_snapshot(self):
        c = tu.TempClient()
        try:
            shutil.rmtree(c.state / "snapshots", ignore_errors=True)
            old = {"source": "gsc", "range": {"start": "2026-05-01", "end": "2026-07-29"},
                   "rows": [{"page": "https://x.de/a", "query": "a", "clicks": 100, "impressions": 900, "position": 4},
                            {"page": "https://x.de/b", "query": "b", "clicks": 50, "impressions": 500, "position": 6}]}
            new = {"source": "gsc", "range": {"start": "2026-08-17", "end": "2026-11-14"},
                   "rows": [{"page": "https://x.de/a", "query": "a", "clicks": 40, "impressions": 900, "position": 7},
                            {"page": "https://x.de/b", "query": "b", "clicks": 48, "impressions": 500, "position": 6, "branded": True}]}
            st.save_json(c.state / "snapshots" / "2026-08-01" / "gsc.json", old)
            st.save_json(c.state / "snapshots" / "2026-11-17" / "gsc.json", new)
            d = opportunities.decay(c.state, new)
            self.assertEqual([x["page"] for x in d], ["https://x.de/a"])
            self.assertIn("November 2026 core update", d[0]["updates_between"])
            res = opportunities.detect(c.state)
            self.assertIn("content_decay", {i["kind"] for i in res["items"]})
            self.assertEqual(res["summary"]["brand_split"]["branded_clicks"], 48)
        finally:
            shutil.rmtree(c.tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
