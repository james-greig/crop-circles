"""Synthetic checks only: these never read the real index."""

import random
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import astro, datetest  # noqa: E402


def seasonal_rows(n, seed, years=range(1990, 2011)):
    """Formations drawn like a UK season: mid-May to late August, more at weekends."""
    rng = random.Random(seed)
    rows = []
    while len(rows) < n:
        y = rng.choice(list(years))
        d = date(y, 5, 15) + timedelta(days=int(rng.triangular(0, 105, 60)))
        if d.weekday() < 5 and rng.random() < 0.4:
            continue
        rows.append((f"F{len(rows)}", d, "GB"))
    return rows


class Astro(unittest.TestCase):
    def test_known_dates(self):
        s = astro.seasons(2000)
        self.assertEqual(s["june_solstice"].strftime("%Y-%m-%d %H:%M"), "2000-06-21 01:48")
        self.assertEqual(s["december_solstice"].strftime("%Y-%m-%d %H"), "2000-12-21 13")
        self.assertEqual(astro.season(1962, "june_solstice").strftime("%Y-%m-%d %H:%M"),
                         "1962-06-21 21:25")      # Meeus, example 27.a
        new = astro.moon_phases(2000, full=False)[0]
        full = astro.moon_phases(2000, full=True)[0]
        self.assertEqual(new.strftime("%Y-%m-%d %H"), "2000-01-06 18")
        self.assertEqual(full.strftime("%Y-%m-%d %H"), "2000-01-21 04")
        new_2000 = astro.moon_phases(2000, full=False)     # 6 Jan ... 25 Dec: 13 of them
        self.assertEqual(len(new_2000), 13)
        self.assertEqual(new_2000[-1].strftime("%Y-%m-%d"), "2000-12-25")

    def test_hit_days(self):
        days = datetest.hit_days(2000, "solstice_equinox")
        self.assertIn(date(2000, 6, 20), days)
        self.assertIn(date(2000, 6, 22), days)
        self.assertNotIn(date(2000, 6, 23), days)
        self.assertEqual(len(days), 12)


class Baseline(unittest.TestCase):
    def test_no_effect_is_not_significant(self):
        ps = [datetest.test(seasonal_rows(600, seed), "solstice_equinox")["p"] for seed in range(8)]
        self.assertGreater(min(ps), 0.01)

    def test_planted_excess_is_found(self):
        rows = seasonal_rows(600, 1)
        rng = random.Random(1)
        for i in range(60):        # 60 extra formations on the June solstice
            y = rng.choice(range(1990, 2011))
            rows.append((f"S{i}", astro.season(y, "june_solstice").date(), "GB"))
        r = datetest.test(rows, "solstice_equinox")
        self.assertLess(r["p"], 0.001)
        self.assertGreater(r["ratio"], 1.5)

    def test_poisson_binomial(self):
        dist = datetest.poisson_binomial([0.5, 0.5])
        self.assertEqual([round(x, 6) for x in dist], [0.25, 0.5, 0.25])

    def test_one_per_group(self):
        rows = [("B", date(2000, 6, 21), "GB"), ("A", date(2000, 6, 22), "GB"), ("C", date(2000, 7, 1), "GB")]
        kept = datetest.one_per_group(rows, {"A": "A", "B": "A", "C": "C"})
        self.assertEqual([r[0] for r in kept], ["A", "C"])

    def test_moon_two_sided(self):
        r = datetest.test(seasonal_rows(400, 3), "full_moon", two_sided=True)
        self.assertTrue(0 <= r["p"] <= 1)


if __name__ == "__main__":
    unittest.main()
