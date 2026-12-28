"""Tests for the measure of false line that shows (src/benchmark/false_lines_bench.py, fit_bench.shown)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from benchmark import false_lines_bench as flb
    from benchmark import fit_bench as fb
except ImportError:                                   # the tracing environment only (README.md)
    fb = None

RING = {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": 9.0, "r_out": 11.0, "fill": "flat"}
GAP = {"type": "polygon", "points": [[7.0, -2.0], [13.0, -2.0], [13.0, 2.0], [7.0, 2.0]], "fill": "standing"}


@unittest.skipIf(fb is None, "needs the tracing environment")
class Shown(unittest.TestCase):
    def test_every_edge_of_a_ring_alone_shows(self):
        self.assertTrue(all(v.all() for v in fb.shown([RING])))

    def test_an_edge_painted_over_does_not_show(self):
        shapes = [RING, GAP]
        for (i, q), v in zip(fb.shape_lines(shapes), fb.shown(shapes)):
            x, y = q["P"].T
            if i == 0:                                  # the ring: hidden where the gap was painted over it, shown elsewhere
                under = (x > 7.3) & (np.abs(y) < 1.7)
                self.assertTrue(under.any())
                self.assertFalse(v[under].any())
                self.assertTrue(v[(x < 0)].all())
            else:                                       # the gap's own edge shows only where it cuts the ring
                r = np.hypot(x, y)
                self.assertTrue(v[(r > 9.3) & (r < 10.7)].all())
                self.assertFalse(v[(r < 8.7) | (r > 11.3)].any())

    def test_totals_keep_the_curves_apart_from_the_rest(self):
        m = lambda d, n: {"design": d, "damage": 1.0, "wheel track": 2.0, "nothing": n}  # noqa: E731
        row = {"old": {"curves": m(10.0, 7.0), "rest": m(100.0, 0.0), "count": 2}, "new": {"curves": m(10.0, 0.0), "rest": m(100.0, 0.0), "count": 1}}
        got = flb.total([row, row])
        self.assertEqual((got["old"]["true"], got["old"]["false"], got["old"]["all_true"], got["old"]["all_false"]), (20, 20, 220, 26))
        self.assertEqual((got["new"]["false"], got["new"]["count"]), (6, 2))


if __name__ == "__main__":
    unittest.main()
