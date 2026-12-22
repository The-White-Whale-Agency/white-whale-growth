"""A keyword cluster is a seed word, the phrases and the whole questions built from it; old `queries` still work."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import ww_testutil as tu  # noqa: F401  (puts scripts/ on sys.path)

import opportunities
import serp_teardown
from ww_lib import state as st

CLUSTER = {"id": "waermedaemmung", "seed": "dämmung", "phrases": ["fassadendämmung kosten potsdam"],
           "questions": ["was kostet eine fassadendämmung"], "queries": ["Fassadendämmung Kosten Potsdam"],
           "intent": "service_town", "priority": 1, "target_page": None, "target": True}


class ClusterQueryTests(unittest.TestCase):
    def state(self, cluster):
        tmp = Path(tempfile.mkdtemp(prefix="ww-kw-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        state = tmp / ".white-whale-growth"
        st.save_json(state / "config.json", {})
        st.save_json(state / "business.json", {"name": "Muster Putz", "address": {"city": "Potsdam"}})
        st.save_json(state / "keywords.json", {"schema_version": 1, "clusters": [cluster]})
        return state

    def test_phrases_and_questions_count_and_the_seed_word_does_not(self):
        self.assertEqual(st.cluster_queries(CLUSTER),
                         ["Fassadendämmung Kosten Potsdam", "was kostet eine fassadendämmung"])

    def test_old_and_empty_clusters(self):
        self.assertEqual(st.cluster_queries({"queries": ["a b", " a b ", "", None]}), ["a b"])
        self.assertEqual(st.cluster_queries({"seed": "dämmung"}), [])

    def test_uncovered_cluster_names_its_phrases(self):
        res = opportunities.detect(self.state(CLUSTER))
        item = next(i for i in res["items"] if i["kind"] == "uncovered_cluster")
        self.assertEqual(item["queries"], ["Fassadendämmung Kosten Potsdam", "was kostet eine fassadendämmung"])
        self.assertIn("fassadendämmung kosten potsdam", item["reason_de"].lower())

    def test_teardown_reads_a_cluster_without_a_queries_list(self):
        cluster = {k: v for k, v in CLUSTER.items() if k != "queries"}
        out = serp_teardown.target_queries(self.state(cluster))
        self.assertEqual([q["query"] for q in out], ["fassadendämmung kosten potsdam"])


if __name__ == "__main__":
    unittest.main()
