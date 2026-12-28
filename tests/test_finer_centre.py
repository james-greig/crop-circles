"""The finer centre (vectorise.finer_centre), and the bench that compares the tracer with and without it."""

import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from benchmark import finer_centre_bench as fb
    from benchmark import render
    from benchmark import symmetry_rule_bench as rb
    from geometry import vectorise as vz
except ImportError:
    np = fb = render = rb = vz = None

PPM, HALF, R_M = 11.0, 34.0, 30.0
TRUE = HALF * PPM - 0.5


def painted(name):
    return render.paint_design(rb.cases()[name]["design"]["shapes"], PPM, HALF)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class FinerCentre(unittest.TestCase):
    def off(self, P):
        return math.dist(P, (TRUE, TRUE)) / PPM

    def test_it_ends_nearer_from_anywhere_between_the_grids_points(self):
        for name, n in (("three_leaves", 3), ("two_horns", 2), ("twelve_rays", 12)):
            flat = painted(name)
            for dx, dy in ((0.05, 0.05), (-0.03, 0.045), (0.0, -0.05), (0.02, 0.01)):
                P = vz.finer_centre(flat, (TRUE + dx * PPM, TRUE + dy * PPM), R_M * PPM, PPM, n)
                self.assertLess(self.off(P), 0.012, (name, dx, dy))

    def test_a_right_centre_stays(self):
        P = vz.finer_centre(painted("three_leaves"), (TRUE, TRUE), R_M * PPM, PPM, 3)
        self.assertLess(self.off(P), 0.006)

    def test_no_order_no_move(self):
        self.assertEqual(vz.finer_centre(painted("leaning_fan"), (300.0, 301.0), R_M * PPM, PPM, 1), (300.0, 301.0))

    def test_it_goes_no_further_than_the_grid_can_be_out(self):
        start = (TRUE + 0.6 * PPM, TRUE)
        P = vz.finer_centre(painted("three_leaves"), start, R_M * PPM, PPM, 3)
        self.assertLessEqual(math.dist(P, start) / PPM, vz.SYM_CENTRE_NEAR_M + 1e-6)

    def test_the_order_and_mirror_are_settled_before(self):
        # a design with no symmetry can score just over the mark about a finer centre: it must not get one that way
        class Enough(Exception):
            pass
        flat, asked = painted("three_leaves"), []
        F = {"cx": HALF * 8, "cy": HALF * 8, "s": 8 / PPM, "work": 8.0, "A": None, "Ainv": None}
        C = vz.trace.to_px(F, (0, 0))
        found = (C[0] + 3.0, C[1])
        photo = np.repeat((90 + 80 * flat)[:, :, None], 3, axis=2).astype(np.uint8)

        def scores(flat, P, R, ppm):
            asked.append(("scores", P))
            return {"rotation": {3: 0.39, 5: 0.9}, "mirror": (12.0, 0.7), "chance": 0.1}

        def finer(flat, P, R, ppm, order):
            asked.append(("finer", P, order))
            raise Enough
        with mock.patch.multiple(vz, symmetry_centre=lambda *a: found, symmetry_scores=scores, finer_centre=finer), self.assertRaises(Enough):
            vz.vectorise(photo, F, None, (28.0, 30.0), [])
        self.assertEqual(asked, [("scores", found), ("finer", found, 5)])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class TheBench(unittest.TestCase):
    def a_run(self, cond="clean", case="three_leaves", measured=0.99, old=0.95, new=0.99, off=(0.05, 0.005), stray=(0.0, 0.0), lost=(0, 0), order=(3, 3)):
        way = lambda i, iou: {"iou": iou, "stray_m2": stray[i], "lost_shapes": lost[i], "off_m": off[i], "order": order[i], "mirror": None}  # noqa: E731
        return {"case": case, "condition": cond, "seed": 5, "ok": True, "start": (0.0, 0.0),
                "measured": {"iou": measured, "stray_m2": 0.0, "lost_shapes": 0}, "tidied": {"old": way(0, old), "new": way(1, new)}}

    def kept(self, rs):
        return [k for k, _ in fb.marks(rs).values()]

    def test_the_marks(self):
        good = [self.a_run(c) for c in fb.CONDITIONS for _ in range(10)]
        self.assertEqual(self.kept(good), [True] * 5)
        self.assertEqual(self.kept([self.a_run(c, off=(0.05, 0.03)) for c in fb.CONDITIONS])[0], False)
        self.assertEqual(self.kept([self.a_run(c, new=0.955) for c in fb.CONDITIONS])[1], False)
        self.assertEqual(self.kept(good + [self.a_run("hard", old=0.99, new=0.2)])[2:4], [False, False])
        self.assertEqual(self.kept(good + [self.a_run(stray=(0.0, 2.0), order=(3, 6))])[3:], [True, False])
        self.assertEqual(self.kept(good[:4] + [self.a_run(lost=(0, 1))])[3], False)

    def test_better_and_worse(self):
        for want, kw in (("better", {}), ("same", {"new": 0.952}), ("worse", {"new": 0.94}), ("both", {"stray": (0.0, 1.5)}), ("worse", {"new": 0.95, "lost": (0, 1)})):
            self.assertEqual(fb.compared(self.a_run(**kw)), want)

    def test_the_start_is_moved_by_chance_but_always_the_same(self):
        self.assertEqual(fb.start("a", "clean", 5), fb.start("a", "clean", 5))
        self.assertNotEqual(fb.start("a", "clean", 5), fb.start("a", "hard", 5))
        self.assertTrue(all(abs(v) <= fb.START_M for n in "abcdefgh" for v in fb.start(n, "clean", 5)))

    def test_reserved_seeds_are_refused(self):
        for seed in (0, 15, 101):
            with self.assertRaises(SystemExit):
                fb.run_one("three_leaves", "clean", seed, Path("/nonexistent"))


if __name__ == "__main__":
    unittest.main()
