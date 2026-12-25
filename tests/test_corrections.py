"""Run: python3 -m unittest discover tests"""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from db.corrections import CSV_PATH, Corrections  # noqa: E402

HEAD = ["source", "source_ref", "field", "was", "value", "note", "reviewer", "reviewed_on"]


class Correct(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "source_corrections.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, *rows):
        with self.path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(HEAD)
            w.writerows([*r, "why", "me", "2026-12-25"] for r in rows)
        return Corrections("crop_decoder", self.path)

    def test_replaces_the_value_and_sets_the_date_precision(self):
        c = self.write(("crop_decoder", "x", "date_found", "2008", "2009-07-23"),
                       ("crop_decoder", "x", "region", "", "Lincoln County"))
        v = c.apply("x", {"date_found": "2008", "date_found_precision": "year", "region": None, "name": "W"})
        self.assertEqual(v, {"date_found": "2009-07-23", "date_found_precision": "day",
                             "region": "Lincoln County", "name": "W"})
        c.check_all_used()

    def test_other_records_and_sources_are_left_alone(self):
        c = self.write(("vigay_iccdb", "x", "name", "X", "Martinsell Hill"))
        self.assertEqual(c.apply("x", {"name": "X"}), {"name": "X"})
        c.check_all_used()

    def test_stops_when_the_archive_value_changed(self):
        c = self.write(("crop_decoder", "x", "name", "It is", "Borchen"))
        with self.assertRaises(ValueError):
            c.apply("x", {"name": "Borchen nr Paderborn"})

    def test_stops_when_the_record_is_gone(self):
        c = self.write(("crop_decoder", "x", "name", "It is", "Borchen"))
        with self.assertRaises(ValueError):
            c.check_all_used()

    def test_rejects_unknown_fields_sources_and_repeats(self):
        for rows in ([("crop_decoder", "x", "crop", "", "wheat")], [("iccra", "x", "name", "", "a")],
                     [("crop_decoder", "x", "name", "", "a"), ("crop_decoder", "x", "name", "", "b")]):
            with self.assertRaises(ValueError):
                self.write(*rows)

    def test_no_file_means_no_corrections(self):
        self.assertEqual(Corrections("crop_decoder", self.path).rows, {})

    def test_every_committed_row_has_a_reason(self):
        with CSV_PATH.open(newline="") as f:
            for r in csv.DictReader(f):
                self.assertTrue(r["note"] and r["reviewer"] and r["reviewed_on"], r)
                self.assertNotEqual(r["was"], r["value"], r)


if __name__ == "__main__":
    unittest.main()
