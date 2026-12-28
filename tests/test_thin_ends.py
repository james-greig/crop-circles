"""Exact copies must not close up a thin bar: no two points of one shape are put in one place (vectorise.exact_symmetry)."""

import copy
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    from benchmark import thin_ends_bench as tb
    from geometry import vectorise as vz
except ImportError:
    tb = vz = None


def turned(p, deg):
    a = math.radians(deg)
    return [p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)]


def bars(n, corners, shake=0.0, seed=1):
    g = random.Random(seed)
    return [{"type": "polygon", "fill": "flat", "points": [[v + g.uniform(-shake, shake) for v in turned(p, 360 * k / n)] for p in corners]} for k in range(n)]


def thin(width, x0=8.0, x1=24.0, y=3.0):
    return [[x0, y], [x1, y], [x1, y + width], [x0, y + width]]


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinEnds(unittest.TestCase):
    def exact(self, shapes, n, mirror=None):
        out = copy.deepcopy(shapes)
        self.ex = vz.exact_symmetry(out, (0.0, 0.0), n, mirror)
        return out

    def copies(self, shapes, n, places=2):
        """Whether each shape is the first one turned, corner for corner."""
        for k, s in enumerate(shapes):
            for p, q in zip(shapes[0]["points"], s["points"]):
                self.assertLess(math.dist(turned(p, 360 * k / n), q), 10 ** -places)

    def test_the_old_way_loses_a_thin_bar(self):
        out = bars(4, thin(0.45))
        tb.exact_as_it_was(out, (0.0, 0.0), 4)
        self.assertLess(tb.area(out[0]), 0.01)

    def test_a_thin_bar_keeps_its_width(self):
        for width in (0.1, 0.2, 0.3, 0.45, 0.6):
            for n in (2, 3, 4, 6, 12):
                out = self.exact(bars(n, thin(width)), n)
                for s in out:
                    self.assertAlmostEqual(tb.area(s), 16 * width, delta=0.05)

    def test_uneven_copies_are_still_made_exact(self):
        out = self.exact(bars(5, thin(0.45), shake=0.08), 5)
        self.copies(out, 5)
        self.assertEqual(self.ex["distinct"], 4)
        self.assertAlmostEqual(tb.area(out[0]), 16 * 0.45, delta=1.0)

    def test_no_bar_is_twisted(self):
        for seed in range(30):
            for s in self.exact(bars(6, thin(0.4), shake=0.1, seed=seed), 6):
                self.assertFalse(tb.crosses_itself(s["points"]), seed)

    def test_a_bar_on_a_mirror_line(self):
        shapes = bars(3, [[8, -0.2], [24, -0.2], [24, 0.2], [8, 0.2]])
        out = self.exact(shapes, 3, (1.0, 0.0))
        for s in out:
            self.assertAlmostEqual(tb.area(s), 6.4, delta=0.05)

    def test_a_small_shape_at_the_centre_is_not_a_point(self):
        out = self.exact([{"type": "polygon", "points": [turned([0.4, 0], 120 * k) for k in range(3)]}], 3)
        self.assertGreater(tb.area(out[0]), 0.15)

    def test_a_curved_end_stays_curved(self):
        shapes = [{"type": "polygon", "points": [turned(p, 90 * k) for p in thin(0.45)], "mids": [None, turned([24.2, 3.225], 90 * k), None, None]} for k in range(4)]
        for k, s in enumerate(self.exact(shapes, 4)):
            self.assertLess(math.dist(s["mids"][1], shapes[k]["mids"][1]), 0.01)

    def test_corners_of_two_shapes_still_meet(self):
        a = {"type": "polygon", "points": [[8, 0], [12, 0], [12, 4]]}
        b = {"type": "polygon", "points": [[12.2, 0.1], [16, 0], [16, 4]]}
        shapes = [dict(s, points=[turned(p, 180 * k) for p in s["points"]]) for s in (a, b) for k in (0, 1)]
        out = self.exact(shapes, 2)
        self.assertEqual(out[0]["points"][1], out[2]["points"][0])

    def test_wide_shapes_come_out_as_before(self):
        shapes = bars(6, [[8, 1], [20, 2], [22, 6], [10, 5]], shake=0.12, seed=3) + [{"type": "circle", "cx": 0.2, "cy": -0.1, "r": 3.0}]
        was = copy.deepcopy(shapes)
        before = tb.exact_as_it_was(was, (0.0, 0.0), 6)
        now = self.exact(shapes, 6)
        self.assertEqual(before, self.ex)
        for s, t in zip(was, now):
            for p, q in zip(s.get("points", [[s.get("cx"), s.get("cy")]]), t.get("points", [[t.get("cx"), t.get("cy")]])):
                self.assertLess(math.dist(p, q), 0.002)


if __name__ == "__main__":
    unittest.main()
