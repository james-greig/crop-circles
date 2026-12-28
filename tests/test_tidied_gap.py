"""The bench that asks why the tidied layer is the worse drawing (src/benchmark/tidied_gap_bench.py): its changes to the tracer do what
they say, and the tracer is as it was afterwards."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from benchmark import designs, render
    from benchmark import symmetry_rule_bench as rb
    from benchmark import tidied_gap_bench as tb
    from geometry import vectorise as vz
except ImportError:
    np = designs = render = rb = tb = vz = None

PPM = 11.0


@unittest.skipIf(tb is None, "needs numpy and OpenCV (the tracing environment)")
class TheChanges(unittest.TestCase):
    def test_the_finer_centre_is_nearer(self):
        # a design whose centre lies between the points of the tracer's 0.1 m grid
        shapes = rb.new()["three_leaves"][0]["design"]["shapes"]
        half = 34.0
        flat = render.paint_design(shapes, PPM, half)
        true = half * PPM - 0.5
        C = (true + 0.045 * PPM, true - 0.045 * PPM)
        off = lambda P: math.dist(P, (true, true)) / PPM  # noqa: E731
        coarse, fine = vz.symmetry_centre(flat, C, 30 * PPM, PPM), tb.finer_centre(flat, C, 30 * PPM, PPM)
        self.assertGreater(off(coarse), 0.05)
        self.assertLess(off(fine), 0.02)

    def test_the_firmer_mirror(self):
        s = {"rotation": {n: 0.9 if n == 3 else 0.0 for n in range(2, 41)}, "mirror": (10.0, 0.65)}
        self.assertEqual(vz.choose_symmetry(s)["mirror"], 10.0)
        self.assertIsNone(tb.firmer_mirror(s)["mirror"])
        self.assertEqual(tb.firmer_mirror(dict(s, mirror=(10.0, 0.85)))["mirror"], 10.0)
        self.assertIsNone(tb.firmer_mirror({"rotation": {2: 0.1}, "mirror": (10.0, 0.9)})["mirror"])      # no turn, no mirror: nothing to compare

    def test_true_mirrors(self):
        new = rb.new()
        for name, want in (("three_leaves", False), ("four_sails", False), ("twelve_rays", True), ("five_paths", True)):
            self.assertEqual(tb.has_mirror(new[name][0]["design"]["shapes"]), want, name)


@unittest.skipIf(tb is None, "needs numpy and OpenCV (the tracing environment)")
class TheDrawings(unittest.TestCase):
    def test_the_design_laid_on_a_trace(self):
        # a trace turned, sized and shifted, but not bent: the design laid on it at its own centre is the design; shifted, it is not
        shapes = designs.by_name()["ring_6_discs"]["design"]["shapes"]
        X, Y = render.ground_xy(10.0, 34.0)
        a, s = math.radians(20), 1.05

        def to(x, y):
            return s * (x * math.cos(a) - y * math.sin(a)) + 0.3, s * (x * math.sin(a) + y * math.cos(a)) - 0.2
        k = {"to": to, "X": X, "Y": Y, "inside": np.hypot(X, Y) < 33, "shapes": shapes, "centre": (0.3, -0.2),
             "truth": render.paint_design(shapes, 10.0, 34.0).astype(bool)}
        self.assertGreater(tb.laid_on(k, k["centre"]), 0.995)
        self.assertLess(tb.laid_on(k, (0.36, -0.2)), 0.98)


if __name__ == "__main__":
    unittest.main()
