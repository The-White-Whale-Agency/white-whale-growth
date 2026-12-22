"""Which customer questions a page does not answer yet, and the questions customers really ask."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import ww_testutil as tu  # noqa: F401  (puts scripts/ on sys.path)

from ww_lib import state as st

PAGE = ("<html lang=de><head><title>Dämmung</title></head><body><main><h1>Fassadendämmung</h1>"
        "<h2>Was kostet eine Fassadendämmung?</h2><p>Ab 120 Euro je Quadratmeter.</p>"
        "<p>Wem gehört die Fassade am Ende? Ihnen.</p>"
        "<p>Die Arbeiten dauern bei einem Einfamilienhaus zwei bis drei Wochen.</p></main></body></html>")


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ww-q-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state = self.tmp / ".white-whale-growth"
        st.save_json(self.state / "config.json", {})
        st.save_json(self.state / "business.json", {"name": "Muster", "url": "https://x.example"})
        st.save_json(self.state / "keywords.json", {"clusters": [
            {"id": "daemmung", "target_page": "/daemmung", "questions": [
                "was kostet eine fassadendämmung", "wie lange dauern die arbeiten am einfamilienhaus", "gibt es eine förderung"]},
            {"id": "putz", "target_page": None, "questions": ["welcher putz für den keller"]}]})
        (self.tmp / "dist" / "daemmung").mkdir(parents=True)
        (self.tmp / "dist" / "daemmung" / "index.html").write_text(PAGE, encoding="utf-8")

    def coverage(self):
        code, out = tu.run_json("opportunities.py", "coverage", "--state", str(self.state), "--dist", str(self.tmp / "dist"))
        self.assertEqual(code, 0, out)
        return {r["question"]: r for r in out["questions"]}

    def test_status_per_question(self):
        rows = self.coverage()
        self.assertEqual(rows["was kostet eine fassadendämmung"]["status"], "heading")
        self.assertEqual(rows["wie lange dauern die arbeiten am einfamilienhaus"]["status"], "text")
        self.assertEqual(rows["gibt es eine förderung"]["status"], "missing")
        self.assertEqual(rows["welcher putz für den keller"]["status"], "no_page")

    def test_prepositions_do_not_count_as_the_topic(self):
        st.save_json(self.state / "keywords.json", {"clusters": [{"id": "d", "target_page": "/daemmung", "questions": ["wem gehört die fassade nach dem projekt"]}]})
        self.assertEqual(self.coverage()["wem gehört die fassade nach dem projekt"]["status"], "text")

    def test_a_question_from_a_customer_is_recorded_and_checked(self):
        code, _, err = tu.run("leads.py", "question", "Wie oft muss man die Fassade streichen?", "--page", "/daemmung",
                              "--channel", "whatsapp", "--state", str(self.state))
        self.assertEqual(code, 0, err)
        row = self.coverage()["Wie oft muss man die Fassade streichen?"]
        self.assertEqual((row["status"], row["source"], row["page"]), ("missing", "customer", "/daemmung"))

    def test_contact_data_is_refused(self):
        for text in ("Rufen Sie mich an unter 0176 12345678?", "Antwort an max@beispiel.de bitte, was kostet das?"):
            code, _, _ = tu.run("leads.py", "question", text, "--state", str(self.state))
            self.assertNotEqual(code, 0, text)
        self.assertFalse((self.state / "questions.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
