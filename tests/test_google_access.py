"""Google data without a Google login of our own: connector and export imports, warnings, GA4 normalising (no network)."""
from __future__ import annotations

import csv
import json
import os
import shutil
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

import twwa_testutil as tu  # noqa: F401  (puts scripts/ on sys.path)

import ga4
import gsc
import opportunities
from twwa_lib import connect, google_auth, http, state as st

ROOT = Path(__file__).resolve().parents[1]


class NoOwnLoginTests(unittest.TestCase):
    def test_no_login_code_or_mcp_launcher_ships(self):
        for gone in ("scripts/google_login.py", "scripts/google_connect.py", "scripts/ga4_mcp.py", ".mcp.json"):
            self.assertFalse((ROOT / gone).exists(), gone)

    def test_without_credentials_the_message_names_connector_and_export(self):
        env = {k: v for k, v in os.environ.items() if k not in ("GOOGLE_ACCESS_TOKEN", "GOOGLE_APPLICATION_CREDENTIALS")}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(google_auth.shutil, "which", return_value=None):
            with self.assertRaises(google_auth.NoCredentials) as ctx:
                google_auth.access_token(["s"])
        self.assertIn("connector", str(ctx.exception))
        self.assertIn("--from-csv", str(ctx.exception))


class GscImportTests(unittest.TestCase):
    def setUp(self):
        self.c = tu.TempClient()
        self.d = Path(tempfile.mkdtemp(prefix="twwa-in-"))

    def tearDown(self):
        shutil.rmtree(self.c.tmp, ignore_errors=True)
        shutil.rmtree(self.d, ignore_errors=True)

    def args(self, **kw):
        base = dict(state=str(self.c.state), days=90, inspect=None, from_csv=None, from_json=None, ai_from_csv=None,
                    ai_from_json=None, start=None, end=None, property=None, json=True)
        base.update(kw)
        return Namespace(**base)

    def snap(self):
        return st.load_latest_snapshot(self.c.state, "gsc")

    def test_connector_rows_in_api_shape(self):
        f = self.d / "rows.json"
        f.write_text(json.dumps({"rows": [{"keys": ["https://x.de/a", "putz kosten potsdam"], "clicks": 3, "impressions": 90, "ctr": 0.03, "position": 7.2}]}))
        with mock.patch.object(gsc.cli, "emit"):
            self.assertEqual(gsc.cmd_snapshot(self.args(from_json=str(f), start="2026-08-17", end="2026-11-14")), 0)
        s = self.snap()
        self.assertEqual(s["origin"], "connector")
        self.assertEqual(s["rows"][0]["query"], "putz kosten potsdam")
        self.assertEqual(s["range"], {"start": "2026-08-17", "end": "2026-11-14"})
        self.assertNotIn("limits", s)

    def test_interface_export_has_no_pairs_and_says_so(self):
        q, pg = self.d / "Queries.csv", self.d / "Pages.csv"
        with open(q, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([["Top queries", "Clicks", "Impressions", "CTR", "Position"], ["putz kosten", "4", "120", "3,3%", "8,1"]])
        with open(pg, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([["Top pages", "Clicks", "Impressions", "CTR", "Position"], ["https://x.de/putz", "4", "150", "2,7%", "9"]])
        ai = self.d / "ai.csv"
        with open(ai, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([["Top pages", "Clicks", "Impressions", "CTR"], ["https://x.de/putz", "2", "40", "5%"]])
        with mock.patch.object(gsc.cli, "emit"):
            gsc.cmd_snapshot(self.args(from_csv=[str(q), str(pg)], ai_from_csv=str(ai)))
        s = self.snap()
        self.assertEqual(len(s["rows"]), 2)
        self.assertIn("limits", s)
        self.assertEqual(s["generative_ai"]["totals"], {"clicks": 2, "impressions": 40})
        self.assertEqual(s["generative_ai"]["pages"][0]["ctr"], 0.05)

    def test_window_over_the_impressions_fault_is_flagged(self):
        f = self.d / "rows.json"
        f.write_text("[]")
        with mock.patch.object(gsc.cli, "emit"):
            gsc.cmd_snapshot(self.args(from_json=str(f), start="2026-03-01", end="2026-05-30"))
        kinds = {(w["kind"], w["id"]) for w in self.snap()["warnings"]}
        self.assertIn(("data_fault", "gsc-impressions-logging-2025"), kinds)
        self.assertIn(("google_update", "March 2026 core update"), kinds)

    def test_google_brand_flag_beats_the_name_guess(self):
        rows = [{"query": "muster putz", "branded": False}, {"query": "putz kosten", "branded": None}]
        n = gsc.apply_google_brand(rows, [{"keys": ["muster putz", "BRANDED"]}, {"keys": ["putz kosten", "NON_BRANDED"]}])
        self.assertEqual(n, 2)
        self.assertEqual([r["branded"] for r in rows], [True, False])
        self.assertEqual(rows[0]["branded_source"], "google")

    def test_api_extras_are_optional(self):
        calls = []

        def fake_query(tok, prop, start, end, dims, search_type="web", scope=None):
            calls.append((tuple(dims), search_type, scope))
            if scope or search_type != "web" or "brandedClassification" in dims:
                raise SystemExit(5)  # property without that data
            return [{"keys": ["https://x.de/", "putz"], "clicks": 1, "impressions": 10, "ctr": 0.1, "position": 4}]
        with mock.patch.object(gsc, "_token", return_value="t"), mock.patch.object(gsc, "query", side_effect=fake_query),                 mock.patch.object(gsc.cli, "emit"):
            self.assertEqual(gsc.cmd_snapshot(self.args(property="sc-domain:x.de")), 0)
        s = self.snap()
        self.assertEqual(s["origin"], "api")
        self.assertNotIn("generative_ai", s)
        self.assertIn((("page",), "web", "generativeAi"), calls)
        self.assertIn((("page",), "webMultimodal", None), calls)


class Ga4ConnectorTests(unittest.TestCase):
    def test_flat_and_api_shaped_reports(self):
        data = {"property": "123", "start": "2026-08-17", "end": "2026-11-14",
                "channels": [{"sessionDefaultChannelGroup": "Organic Search", "sessions": "100", "engagedSessions": "60", "keyEvents": "3", "totalUsers": "90"}],
                "landing_pages": {"dimensionHeaders": [{"name": "landingPage"}],
                                  "metricHeaders": [{"name": "sessions"}, {"name": "engagedSessions"}, {"name": "keyEvents"}, {"name": "userEngagementDuration"}],
                                  "rows": [{"dimensionValues": [{"value": "/"}], "metricValues": [{"value": "80"}, {"value": "50"}, {"value": "3"}, {"value": "800"}]}]},
                "events": [{"eventName": "form_submit", "eventCount": 3, "keyEvents": 3}]}
        out = ga4.from_connector(data)
        self.assertEqual(out["organic"]["sessions"], 100)
        self.assertEqual(out["organic_pages"][0]["avg_engagement_s"], 10.0)
        self.assertEqual(out["key_events_by_name"][0]["event"], "form_submit")

    def test_snapshot_from_json(self):
        c = tu.TempClient()
        try:
            f = c.tmp / "ga4.json"
            f.write_text(json.dumps({"property": "properties/9", "channels": [], "landing_pages": [], "events": []}))
            with mock.patch.object(ga4.cli, "emit"):
                self.assertEqual(ga4.cmd_snapshot(Namespace(state=str(c.state), days=90, from_json=str(f), property=None, json=True)), 0)
            s = st.load_latest_snapshot(c.state, "ga4")
            self.assertEqual((s["origin"], s["property"]), ("connector", "properties/9"))
        finally:
            shutil.rmtree(c.tmp, ignore_errors=True)


class CalendarTests(unittest.TestCase):
    def test_calendar_is_sorted_and_complete(self):
        cal = connect.google_calendar()
        ups = cal["updates"]
        self.assertTrue(all(u["start"] <= u["end"] for u in ups))
        self.assertEqual([u["start"] for u in ups], sorted(u["start"] for u in ups))
        self.assertEqual(connect.window_warnings("2026-07-01", "2026-07-31"), [])


class TlsTests(unittest.TestCase):
    def test_ca_fallback_and_context(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "cert.pem"
            f.write_text("x")
            self.assertEqual(http.pick_ca_file(("/nonexistent/a", str(f))), str(f))
            self.assertIsNone(http.pick_ca_file(("/nonexistent/a",)))
        ctx = http.make_ssl_context()
        self.assertEqual(ctx.verify_mode, __import__("ssl").CERT_REQUIRED)  # verification is never switched off


class Ga4Tests(unittest.TestCase):
    def test_norm_property_and_path(self):
        self.assertEqual(ga4.norm_property("123"), "properties/123")
        self.assertEqual(ga4.norm_property("properties/123"), "properties/123")
        self.assertIsNone(ga4.norm_property("UA-1"))
        self.assertEqual(ga4.path_of("https://www.x.de/a/b/?q=1#z"), "/a/b/")
        self.assertEqual(ga4.path_of("/kontakt?utm=1"), "/kontakt")
        self.assertEqual(ga4.path_of("https://x.de"), "/")

    def test_normalise(self):
        channels = [{"sessionDefaultChannelGroup": "Direct", "sessions": 50, "engagedSessions": 20, "keyEvents": 1, "totalUsers": 40},
                    {"sessionDefaultChannelGroup": "Organic Search", "sessions": 100, "engagedSessions": 60, "keyEvents": 3, "totalUsers": 90}]
        pages = [{"landingPage": "/", "sessions": 70, "engagedSessions": 50, "keyEvents": 3, "userEngagementDuration": 700},
                 {"landingPage": "/?utm=x", "sessions": 10, "engagedSessions": 5, "keyEvents": 0, "userEngagementDuration": 100},
                 {"landingPage": "/blog", "sessions": 20, "engagedSessions": 5, "keyEvents": 0, "userEngagementDuration": 40}]
        events = [{"eventName": "form_submit", "keyEvents": 3, "eventCount": 3}, {"eventName": "scroll", "keyEvents": 0, "eventCount": 90}]
        out = ga4.normalise(channels, pages, events)
        self.assertEqual(out["totals"]["sessions"], 150)
        self.assertEqual(out["organic"]["sessions"], 100)
        self.assertEqual(out["channels"][0]["channel"], "Organic Search")
        home = next(p for p in out["organic_pages"] if p["page"] == "/")
        self.assertEqual((home["sessions"], home["key_events"], home["engagement_rate"], home["avg_engagement_s"]), (80, 3, 0.688, 10.0))
        self.assertEqual([e["event"] for e in out["key_events_by_name"]], ["form_submit"])

    def test_run_report_pages_and_flags(self):
        def fake(url, token, method="GET", body=None, **kw):
            self.assertIn(":runReport", url)
            self.assertEqual(body["dimensions"], [{"name": "landingPage"}])
            return {"rows": [{"dimensionValues": [{"value": "/"}], "metricValues": [{"value": "12"}, {"value": "0.5"}]}],
                    "rowCount": 1, "metadata": {"subjectToThresholding": True}}
        with mock.patch.object(ga4.connect, "get_json", side_effect=fake):
            res = ga4.run_report("t", "properties/1", "2026-01-01", "2026-01-31", ["landingPage"], ["sessions", "engagementRate"])
        self.assertEqual(res["rows"], [{"landingPage": "/", "sessions": 12, "engagementRate": 0.5}])
        self.assertTrue(res["flags"]["thresholded"])
        self.assertFalse(res["flags"]["other_row"])


class Ga4OpportunityTests(unittest.TestCase):
    CFG = st.DEFAULT_CONFIG

    @staticmethod
    def ga(key_events=2, home_sessions=80, home_keys=0, home_rate=0.6, organic_sessions=120):
        return {"totals": {"sessions": 200, "key_events": key_events},
                "organic": {"channel": "Organic Search", "sessions": organic_sessions},
                "organic_pages": [{"page": "/", "sessions": home_sessions, "key_events": home_keys, "engagement_rate": home_rate},
                                  {"page": "/blog", "sessions": 40, "key_events": 0, "engagement_rate": 0.1}]}

    def kinds(self, ga, gsc=None):
        return {i["kind"]: i for i in opportunities.ga4_items(self.CFG, gsc, ga)}

    def test_money_page_without_key_event_and_low_engagement(self):
        k = self.kinds(self.ga())
        self.assertEqual(k["traffic_no_conversion"]["page"], "/")  # /blog is not a money page
        self.assertEqual(k["traffic_no_conversion"]["action_type"], "cro_change")
        self.assertEqual(k["low_engagement"]["page"], "/blog")
        self.assertNotIn("no_key_events", k)

    def test_no_key_events_at_all_is_a_tracking_fix(self):
        k = self.kinds(self.ga(key_events=0))
        self.assertEqual(k["no_key_events"]["action_type"], "tracking_fix")
        self.assertEqual(k["no_key_events"]["priority_group"], 1)
        self.assertNotIn("traffic_no_conversion", k)  # without any key event the page signal would be noise

    def test_converting_money_page_is_quiet(self):
        k = self.kinds(self.ga(home_keys=4))
        self.assertNotIn("traffic_no_conversion", k)

    def test_tracking_gap_is_informational(self):
        gsc = {"rows": [{"clicks": 150}]}
        k = self.kinds(self.ga(organic_sessions=40), gsc)
        self.assertIsNone(k["tracking_gap"]["action_type"])
        self.assertNotIn("tracking_gap", self.kinds(self.ga(organic_sessions=120), gsc))
        self.assertNotIn("tracking_gap", self.kinds(self.ga(organic_sessions=5), {"rows": [{"clicks": 20}]}))  # too little data

    def test_detect_reads_the_snapshot_and_marks_missing_ga4(self):
        c = tu.TempClient()
        try:
            res = opportunities.detect(c.state)
            self.assertIn("ga4", res["not_checked"])
            st.save_json(st.snapshot_dir(c.state) / "ga4.json", dict(self.ga(), source="ga4"))
            res = opportunities.detect(c.state)
            self.assertNotIn("ga4", res["not_checked"])
            self.assertIn("traffic_no_conversion", {i["kind"] for i in res["items"]})
        finally:
            shutil.rmtree(c.tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()


class MeasureCalendarTests(unittest.TestCase):
    def write(self, state, day, rows, start, end):
        st.save_json(state / "snapshots" / day / "gsc.json", {"source": "gsc", "rows": rows, "range": {"start": start, "end": end}})

    def rows(self, target, other):
        return [{"page": "https://x.de/a", "query": "a", "clicks": target, "impressions": target * 20, "position": 5},
                {"page": "https://x.de/b", "query": "b", "clicks": other, "impressions": other * 20, "position": 5}]

    def test_update_in_window_lowers_confidence_and_fault_forces_clicks(self):
        import measure
        c = tu.TempClient()
        try:
            shutil.rmtree(c.state / "snapshots", ignore_errors=True)
            self.write(c.state, "2026-03-20", self.rows(50, 50), "2025-12-20", "2026-03-17")
            self.write(c.state, "2026-05-20", self.rows(80, 50), "2026-02-20", "2026-05-17")
            a = {"shipped_at": "2026-03-21", "window_days": 28, "pages_affected": ["https://x.de/a"],
                 "control_pages": ["https://x.de/b"], "primary_metric": "gsc.impressions"}
            res = measure.evaluate(c.state, a, st.load_config(c.state))
            self.assertEqual(res["data"]["metric"], "clicks")
            self.assertIn("Google-Update", res["text_de"])
            self.assertIn(res["confidence"], ("low", "medium"))
        finally:
            shutil.rmtree(c.tmp, ignore_errors=True)
