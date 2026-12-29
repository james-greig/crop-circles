"""The tidied layer must add no false details of its own: each cause found on the drawings held back on 2026-12-28, on a made-up design
whose right answer is known (docs/notes/held-drawings-2026-12.md).

- one copy's flaw was spread to every copy, because averaging blunts points and a knob fits a blunted point better;
- a short curved edge at a blunted point was drawn as a round knob.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import copy
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import trace  # noqa: E402

try:
    import cv2
    import numpy as np
    from benchmark import held_drawings_bench as hb
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = hb = None

N, K = 800, 10.0                       # photo px, px per metre
F = {"cx": 400.0 * 8 / K, "cy": 400.0 * 8 / K, "s": 8 / K, "work": 8.0, "A": None, "Ainv": None}
TRIANGLE = [(12, -6), (26, 0), (12, 6)]


def turned(p, deg):
    a = math.radians(deg)
    return [p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)]


def copies(points, n, **more):
    return [dict({"type": "polygon", "fill": "flat", "points": [turned(p, 360 * k / n) for p in points]}, **more) for k in range(n)]


def averaged(points, n, off):
    """The map of n copies of an outline, each off metres out of place in a direction of its own, averaged over the turns."""
    total = np.zeros((N, N))
    for k in range(n):
        d = turned((off, 0), 360 * k / n)
        total += vz.paint([dict(s, points=[[x + dx, y + dy] for x, y in s["points"]]) for j, s in enumerate(copies(points, n))
                           for dx, dy in [turned(d, 360 * j / n)]], F, (N, N))
    return (total > n / 2).astype(np.uint8)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class CopyChosen(unittest.TestCase):
    """Which copy stands for its set (replicate with copy_price)."""

    def setUp(self):
        self.C, self.R = trace.to_px(F, (0, 0)), 32 * trace.px_per_m(F)
        self.flat = averaged(TRIANGLE, 6, 0.45)
        # one copy's point is drawn blunt, just as the averaged map has it, and is so the best fit
        blunt = [(12, -6), (24.9, -0.47), (25.2, 0), (24.9, 0.47), (12, 6)]
        self.shapes = copies(TRIANGLE, 6)
        self.shapes[2] = dict(self.shapes[2], points=[turned(p, 120) for p in blunt])

    def chosen(self, price):
        out = copy.deepcopy(self.shapes)
        self.assertEqual(vz.replicate(out, (0, 0), 6, score=lambda sh: vz.disagreement(sh, F, self.flat, self.C, self.R), price=price), 1)
        self.assertEqual(len({len(s["points"]) for s in out}), 1)
        return out

    def test_the_old_way_spreads_a_blunted_point(self):
        self.assertEqual(len(self.chosen(None)[0]["points"]), 5)

    def test_a_blunted_point_is_not_spread(self):
        out = self.chosen(vz.copy_price(F, self.flat, self.C, self.R))
        self.assertEqual(len(out[2]["points"]), 3)
        self.assertLess(min(math.dist(p, turned((26, 0), 120)) for p in out[2]["points"]), 0.01)

    def test_a_corner_that_is_there_is_kept(self):
        """Five copies drawn without a notch the map shows, one with it: the one with more corners has shown that they are there."""
        notched = [(12, -6), (26, -6), (26, 6), (20, 6), (20, 2), (16, 2), (16, 6), (12, 6)]
        flat = vz.paint(copies(notched, 4), F, (N, N))
        plain = [(12, -6), (26, -6), (26, 6), (12, 6)]
        out = copies(plain, 4)
        out[1] = copies(notched, 4)[1]
        vz.replicate(out, (0, 0), 4, score=lambda sh: vz.disagreement(sh, F, flat, self.C, self.R), price=vz.copy_price(F, flat, self.C, self.R))
        self.assertEqual({len(s["points"]) for s in out}, {8})

    def test_many_corners_do_not_hide_a_bad_outline(self):
        """A copy whose sides are cut into teeth is all corners. It is judged none the less."""
        side = [(12 + 14 * k / 24, -6 + 6 * k / 24 + (0.6 if k % 2 else -0.6)) for k in range(1, 24)]
        toothed = [(12, -6)] + side + [(26, 0)] + [(x, -y) for x, y in side[::-1]] + [(12, 6)]
        price = vz.copy_price(F, self.flat, self.C, self.R)
        clean, cut = copies(TRIANGLE, 6), copies(toothed, 6)
        self.assertGreater(price(cut, list(range(6)), clean, 3), price(clean, list(range(6)), clean, 3) + vz.ROUND_BETTER)

    def test_the_plainest_of_equals(self):
        self.assertEqual(vz._plainest([(5.0, "a", 12), (9.0, "b", 6), (30.0, "c", 2)])[1], "b")
        self.assertIsNone(vz._plainest([]))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class BluntPoints(unittest.TestCase):
    """A point rounded off by the averaging is drawn as a point (smooth, averaged)."""

    PPM = 10.0

    def loop(self, r):
        """The edges of a triangle whose far point is rounded to radius r (m)."""
        a = math.atan2(6, 14)                               # half the angle at the point
        cx, reach = 26 - r / math.sin(a), r / math.tan(a)
        t0, t1 = [(26 - reach * math.cos(a), s * reach * math.sin(a)) for s in (-1, 1)]
        line = lambda p, q: np.array([[p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t] for t in np.linspace(0, 1, 60)])  # noqa: E731
        end = math.pi / 2 - a
        cap = np.array([[cx + r * math.cos(t), r * math.sin(t)] for t in np.linspace(-end, end, 25)])
        return [{"pts": P * self.PPM + 400, "circle": None} for P in (line((12, -6), t0), cap, line(t1, (12, 6)), line((12, 6), (12, -6)))]

    def corners(self, loop, **k):
        (_, geo, _), = vz.smooth([loop], self.PPM, **k)[0]
        return geo

    def test_a_small_round_end_becomes_a_point(self):
        pts, mids = self.corners(self.loop(0.4), averaged=True)
        self.assertEqual((len(pts), sum(m is not None for m in mids)), (3, 0))
        self.assertLess(min(math.dist(p, (660, 400)) for p in pts), 3.0)

    def test_a_wide_round_end_stays_round(self):
        pts, mids = self.corners(self.loop(1.5), averaged=True)
        self.assertEqual((len(pts), sum(m is not None for m in mids)), (4, 1))

    def test_the_measured_layer_keeps_every_curve(self):
        pts, mids = self.corners(self.loop(0.4))
        self.assertEqual((len(pts), sum(m is not None for m in mids)), (4, 1))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class Bench(unittest.TestCase):
    def test_only_its_own_seeds(self):
        self.assertFalse(set(hb.SEEDS_OPEN) & (set(range(101, 109)) | set(range(166, 204)) | set(range(223, 400))))
        self.assertTrue({s for _, _, s in hb.runs()} <= set(hb.OWN_SEEDS))
        with self.assertRaises(SystemExit):
            hb.run_one("six_slivers", "clean", 101, Path("/nowhere"))

    def test_every_run_once(self):
        self.assertEqual(len(hb.runs()), len(set(hb.runs())))
        self.assertEqual(len(hb.new()), 7)


if __name__ == "__main__":
    unittest.main()
