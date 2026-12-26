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
                if r["duration_kind"] == "upper_bound":
                    self.assertIn("organisers' window", r["reason"], "a bound must be set by someone else")

    def test_counted_builds_say_what_they_could_be_measured_from(self):
        for r in self.rows:
            with self.subTest(r["build_id"]):
                if r["counts"] == "yes":
                    self.assertIn(r["geometry_kind"], ("plan", "aerial", "plan+aerial"))
                    self.assertTrue(r["geometry_scale"])
                    self.assertTrue(r["geometry_urls"].startswith("http"))

    def test_minimum_is_met_counting_the_1992_competition_once(self):
        counted = [r for r in self.rows if r["counts"] == "yes"]
        self.assertGreaterEqual(len({(r["date"], r["place"]) for r in counted}), 10)

    def test_a_counted_crop_is_known_or_owned_up_to(self):
        # The rule needs a standing field crop. TB05's is not stated anywhere; the README says so.
        unknown = [r["build_id"] for r in self.rows if r["counts"] == "yes" and r["crop"].startswith("not stated")]
        self.assertEqual(unknown, ["TB05"])

    def test_differing_times_follow_the_change_log(self):
        # docs/hypotheses.md, 2026-12-26: the time used, and the other one
        differ = {r["build_id"]: (r["duration_h"], r["duration_other_h"]) for r in self.rows if r["duration_other_h"]}
        self.assertEqual(differ, {"TB03": ("3", "2.5"), "TB22": ("4", "6"), "TB33": ("5.5", "4.5")})


if __name__ == "__main__":
    unittest.main()
