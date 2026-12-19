"""Synthetic checks only: these never read the real index."""

import csv
import random
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import eclipses  # noqa: E402
from test_datetest import seasonal_rows  # noqa: E402

SOLAR = ("  9506  476   1999 Aug 11  11:04:09     64     -5  145   T    0.5062  1.0286  45.1N  24.3E  59  197  112  02m23s\n"
         "  9507  477   2000 Feb 05  12:50:27     64      1  150   P   -1.2233  0.5795  70.2S 134.1E   0  241\n"
         "    1  001  -1999 Jun 12  03:14:51  46438 -49456    5   T   -0.2701  1.0733   6.0N  33.3W  74  344  247  06m37s\n")
LUNAR = ("<pre>09649 <a href='x'>2000 Jan 21</a> 04:44:34 64 0 124 T -p -0.2957 2.3060\n"
         "09650 2000 Jul 16 13:56:39 64 6 129 T+ pp 0.0302 2.8375</pre>")


class Parse(unittest.TestCase):
    def test_solar(self):
        got = eclipses.parse_solar(SOLAR)
        self.assertEqual([(t.strftime("%Y-%m-%d %H:%M:%S"), b, k) for t, b, k in got],
                         [("1999-08-11 11:03:05", "solar", "total"), ("2000-02-05 12:49:23", "solar", "partial")])

    def test_lunar(self):
        got = eclipses.parse_lunar(LUNAR)
        self.assertEqual([(t.date().isoformat(), k) for t, _, k in got],
                         [("2000-01-21", "total"), ("2000-07-16", "total")])


class Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "eclipses.csv"
        rng = random.Random(5)
        with self.path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(eclipses.FIELDS)
            for y in range(1989, 2012):          # one invented summer eclipse a year
                w.writerow([date(y, 7, 1 + rng.randrange(28)).isoformat(), "12:00:00", "solar", "total", "test"])
        eclipses._days.cache_clear()

    def tearDown(self):
        self.tmp.cleanup()
        eclipses._days.cache_clear()

    def test_hit_days_window(self):
        first = sorted(eclipses._days(self.path))[1]
        days = eclipses.hit_days(first.year, path=self.path)
        self.assertEqual(len(days), 3)
        self.assertIn(first, days)

    def test_no_effect_is_not_significant(self):
        ps = [eclipses.test(seasonal_rows(600, seed), self.path)["p"] for seed in range(6)]
        self.assertGreater(min(ps), 0.01)

    def test_planted_excess_is_found(self):
        rows = seasonal_rows(600, 2)
        for i, d in enumerate(sorted(eclipses._days(self.path))[1:-1] * 3):
            rows.append((f"E{i}", d, "GB"))
        r = eclipses.test(rows, self.path)
        self.assertLess(r["p"], 0.001)
        self.assertGreater(r["ratio"], 1.5)


if __name__ == "__main__":
    unittest.main()
