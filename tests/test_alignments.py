"""T-M2a and T-M2b counting on synthetic points whose answers are known."""

import math
import random
import sys
import unittest
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import alignments as al  # noqa: E402


def line(k, spacing, angle_deg=0.0, x0=0.0, y0=0.0):
    t = math.radians(angle_deg)
    return [(x0 + i * spacing * math.cos(t), y0 + i * spacing * math.sin(t)) for i in range(k)]


class TriangleTest(unittest.TestCase):
    def test_collinear_has_no_width(self):
        w, longest, shortest = al.triangle((0, 0), (1000, 0), (2500, 0))
        self.assertAlmostEqual(w, 0.0)
        self.assertAlmostEqual(longest, 2500)
        self.assertAlmostEqual(shortest, 1000)

    def test_middle_point_off_the_line(self):
        # the narrowest strip is the altitude from the middle point
        self.assertTrue(al.is_aligned((0, 0), (1000, 40), (2000, 0)))
        self.assertFalse(al.is_aligned((0, 0), (1000, 60), (2000, 0)))

    def test_length_and_separation_limits(self):
        self.assertTrue(al.is_aligned((0, 0), (15000, 0), (30000, 0)))
        self.assertFalse(al.is_aligned((0, 0), (15000, 0), (30001, 0)))
        self.assertFalse(al.is_aligned((0, 0), (90, 0), (5000, 0)))          # two points 90 m apart
        self.assertTrue(al.is_aligned((0, 0), (90, 0), (5000, 0), min_sep=0))

    def test_wide_strip_beyond_a_short_pair(self):
        # a far point may sit well off the line through a short pair: the strip turns to hold it
        self.assertTrue(al.is_aligned((0, 0), (1000, 0), (20000, 900)))
        self.assertFalse(al.is_aligned((0, 0), (1000, 0), (20000, 1100)))


class CountTriplesTest(unittest.TestCase):
    def test_points_on_a_line(self):
        pts = line(12, 1000, angle_deg=37)
        self.assertEqual(al.count_triples(pts), comb(12, 3))

    def test_length_cap_on_a_long_line(self):
        # 20 points 2 km apart: a triple counts if its ends are at most 15 steps apart
        pts = line(20, 2000, angle_deg=-120)
        expected = sum((20 - g) * (g - 1) for g in range(2, 16))
        self.assertEqual(al.count_triples(pts), expected)

    def test_two_crossing_lines(self):
        # two 6-point lines through a shared point; nothing else aligns
        a = line(6, 1500, angle_deg=10)
        b = line(6, 1500, angle_deg=100)[1:]
        self.assertEqual(al.count_triples(a + b), 2 * comb(6, 3))

    def test_square_grid(self):
        # a 4 x 4 grid of 1 km: rows, columns and the two long diagonals; nothing else is within 50 m of a line
        pts = [(i * 1000.0, j * 1000.0) for i in range(4) for j in range(4)]
        expected = 8 * comb(4, 3) + 2 * comb(4, 3) + 4 * comb(3, 3)
        self.assertEqual(al.count_triples(pts), expected)

    def test_matches_brute_force_on_random_points(self):
        rng = random.Random(1)
        for trial in range(25):
            n = rng.randint(3, 40)
            spread = rng.choice([2000, 10000, 40000])
            pts = [(rng.uniform(0, spread), rng.uniform(0, spread)) for _ in range(n)]
            # clusters and repeats, as formations re-made in the same fields
            pts += [(x + rng.uniform(-80, 80), y + rng.uniform(-80, 80)) for x, y in pts[:n // 3]]
            pts += pts[:2]
            for kw in ({}, {"min_sep": 0.0}, {"width": 300.0}, {"width": 25.0, "length": 10000.0}):
                with self.subTest(trial=trial, kw=kw):
                    self.assertEqual(al.count_triples(pts, **kw), al.count_triples_brute(pts, **kw))


class MonumentTest(unittest.TestCase):
    def test_formation_between_two_monuments(self):
        field = al.MonumentField([(0.0, 0.0), (8000.0, 30.0), (3000.0, 2000.0)])
        self.assertEqual(al.count_point_monuments((4000.0, 0.0), field), 1)       # middle
        self.assertEqual(al.count_point_monuments((12000.0, 40.0), field), 1)     # end
        self.assertEqual(al.count_point_monuments((4000.0, 500.0), field), 0)

    def test_monument_between_two_formations(self):
        field = al.MonumentField([(5000.0, 10.0), (0.0, 7000.0)])
        idx = al.PairIndex((0.0, 0.0), field)
        self.assertEqual(idx.count((10000.0, 0.0)), 1)
        self.assertEqual(idx.count((2000.0, 0.0)), 1)          # monument beyond b
        self.assertEqual(idx.count((-3000.0, 0.0)), 1)         # monument beyond a's other side
        self.assertEqual(idx.count((0.0, 3000.0)), 1)          # the other monument, due north
        self.assertEqual(idx.count((7000.0, 7000.0)), 0)

    def test_matches_brute_force_on_random_points(self):
        rng = random.Random(2)
        for trial in range(15):
            spread = rng.choice([5000, 20000, 50000])
            mons = [(rng.uniform(0, spread), rng.uniform(0, spread)) for _ in range(rng.randint(5, 60))]
            pts = [(rng.uniform(0, spread), rng.uniform(0, spread)) for _ in range(rng.randint(2, 15))]
            # a few exact alignments
            for _ in range(3):
                (x0, y0), (x1, y1) = rng.sample(mons, 2)
                t = rng.uniform(-0.5, 1.5)
                pts.append((x0 + t * (x1 - x0) + rng.uniform(-20, 20), y0 + t * (y1 - y0) + rng.uniform(-20, 20)))
            for kw in ({}, {"min_sep": 0.0}, {"width": 400.0}):
                with self.subTest(trial=trial, kw=kw):
                    field = al.MonumentField(mons, kw.get("length", al.LENGTH_M))
                    one = sum(al.count_point_monuments(p, field, **kw) for p in pts)
                    two = 0
                    for i in range(len(pts)):
                        idx = al.PairIndex(pts[i], field, **kw)
                        two += sum(idx.count(pts[j]) for j in range(i + 1, len(pts)))
                    self.assertEqual((two, one), al.count_pair_monuments_brute(pts, mons, **kw))


class BearingTest(unittest.TestCase):
    def test_axis_bearing(self):
        axis, d = al.axis_bearing(51.0, -1.8, 51.1, -1.8)
        self.assertAlmostEqual(axis % 180, 0.0, places=6)
        self.assertAlmostEqual(d, 11130, delta=20)
        axis, _ = al.axis_bearing(51.0, -1.8, 51.0, -1.7)
        self.assertAlmostEqual(axis, 90.0, places=3)
        axis, _ = al.axis_bearing(51.1, -1.7, 51.0, -1.8)        # direction does not matter
        axis2, _ = al.axis_bearing(51.0, -1.8, 51.1, -1.7)
        self.assertAlmostEqual(axis, axis2, places=9)

    def test_solstice_azimuths_at_stonehenge(self):
        summer, winter = al.solstice_azimuths(51.18, 2000)
        self.assertAlmostEqual(summer, 49.6, delta=0.6)        # midsummer sunrise, flat horizon
        self.assertAlmostEqual(winter, 128.3, delta=0.6)       # midwinter sunrise
        axes = al.target_axes(51.18, 2000)
        self.assertEqual(len(axes), 6)
        self.assertAlmostEqual(axes[3], 180 - summer)          # midsummer sunset, as an axis

    def test_season_hits(self):
        # one point per corner of a right isosceles triangle (legs 6 km, north and east): two bearing hits
        # (N-S, E-W), the hypotenuse at 135 degrees misses; the hypotenuse/leg ratio is sqrt 2, twice
        from geo import osgrid
        e0, n0 = 420000.0, 150000.0
        pts = []
        for de, dn in ((0, 0), (0, 6000), (6000, 0)):
            lat, lon = osgrid.osgb36_to_wgs84(*osgrid.en_to_osgb36(e0 + de, n0 + dn))
            pts.append((e0 + de, n0 + dn, lat, lon, al.sigma_m(100), 2000))
        b_hits, b_n, r_hits, r_n = al.season_hits(pts)
        self.assertEqual((b_n, r_n), (3, 2))
        self.assertEqual(r_hits, 2)
        # grid north is not true north here, but by well under a degree
        self.assertEqual(b_hits, 2)

    def test_unresolvable_pairs_are_left_out(self):
        pts = [(0.0, 0.0, 51.0, -1.8, al.sigma_m(100), 1999), (0.0, 1000.0, 51.009, -1.8, al.sigma_m(100), 1999)]
        self.assertEqual(al.season_hits(pts)[:2], (0, 0))                   # 1 km: bearing error about 2.3 degrees
        self.assertEqual(al.season_hits(pts, resolvable=False)[:2], (1, 1))

    def test_seasons_are_kept_apart(self):
        pts = [(0.0, 0.0, 51.0, -1.8, 1.0, 1999), (0.0, 5000.0, 51.045, -1.8, 1.0, 2000)]
        self.assertEqual(al.m2b_counts(pts), (0, 0, 0, 0))


class RoadBandTest(unittest.TestCase):
    def test_bands(self):
        self.assertEqual([al.band_of(d) for d in (0, 49.9, 50, 120, 799, 801, 3000)], [0, 0, 0, 2, 4, 5, 5])


if __name__ == "__main__":
    unittest.main()
