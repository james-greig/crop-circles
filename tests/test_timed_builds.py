import csv
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "data" / "reference" / "timed_builds.csv"


class TimedBuilds(unittest.TestCase):
    """Rows marked as counting toward T-A1 must meet the rule in docs/hypotheses.md (2026-12-20)."""

    def setUp(self):
        with PATH.open(newline="") as f:
            self.rows = list(csv.DictReader(f))

    def test_ids_unique_and_decided(self):
        ids = [r["build_id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(r["counts"] in ("yes", "no") and r["reason"] for r in self.rows))

    def test_counted_builds_meet_the_rule(self):
        for r in self.rows:
            if r["counts"] != "yes":
                continue
            with self.subTest(r["build_id"]):
                self.assertTrue(r["team"])
                self.assertGreater(int(r["crew"]), 0)
                self.assertGreater(float(r["duration_h"]), 0)
                self.assertIn(r["duration_kind"], ("approx", "exact", "upper_bound"))
                self.assertNotIn(r["crop"], ("wild grass", "grass", "sand", "paint"))
                self.assertTrue(r["witness"] and not r["witness"].startswith("not stated"))
                self.assertTrue(r["sources"].startswith("http"))


if __name__ == "__main__":
    unittest.main()
