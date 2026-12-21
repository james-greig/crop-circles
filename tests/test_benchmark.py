"""The benchmark's own parts: true designs, synthetic photos, and the scorer (src/benchmark/)."""

import copy
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402
from geometry import shapes as shp  # noqa: E402

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import render, score
except ImportError:
    np = render = score = None


class Designs(unittest.TestCase):
    def test_every_case_is_a_valid_design_with_named_probes(self):
        lib = designs.library()
        self.assertEqual(len({c["name"] for c in lib}), len(lib))
        for c in lib:
            shp.validate(c["design"])
            self.assertTrue(c["tags"], c["name"])
            for p in c["probes"]:
                self.assertIn(p["kind"], ("region", "radius", "round"))

    def test_the_same_every_time(self):
        self.assertEqual(designs.library(), designs.library())

    def test_asymmetric_cases_carry_probes(self):
        for c in designs.library():
            if "asymmetric" in c["tags"] and "unsupported" not in c["tags"]:
                self.assertTrue(c["probes"], c["name"])


def identity(X, Y):
    return X, Y


@unittest.skipIf(render is None, "needs numpy and OpenCV (the tracing environment)")
class Camera(unittest.TestCase):
    def test_ground_to_photo_and_back(self):
        rng = np.random.default_rng(3)
        for cond in render.CONDITIONS.values():
            cam = render.camera(cond, rng)
            X, Y = np.array([0.0, 12.0, -25.0, 30.0]), np.array([0.0, -7.0, 18.0, 30.0])
            u, v = render.ground_to_photo(cam, X, Y)
            X2, Y2 = render.photo_to_ground(cam, u, v)
            self.assertLess(float(np.max(np.hypot(X - X2, Y - Y2))), 1e-6)

    def test_resolution_at_the_centre(self):
        cam = render.camera(render.CONDITIONS["clean"], np.random.default_rng(0))
        u0, v0 = render.ground_to_photo(cam, np.array(0.0), np.array(0.0))
        u1, v1 = render.ground_to_photo(cam, np.array(1.0), np.array(0.0))
        self.assertAlmostEqual(math.hypot(u1 - u0, v1 - v0), render.CONDITIONS["clean"]["ppm"], places=6)

    def test_marks_lie_on_the_ring_and_tramlines(self):
        case = designs.by_name()["ring_6_discs"]
        sc = render.scene(case, "typical", seed=2)
        ph = render.photo(sc)
        cam = ph["camera"]
        pts = np.array(ph["marks"]["circles"][0])
        X, Y = render.photo_to_ground(cam, pts[:, 0], pts[:, 1])
        self.assertLess(float(np.max(np.abs(np.hypot(X, Y) - 30.0))), 0.6)       # 1.5 px of click noise
        self.assertGreaterEqual(len(ph["marks"]["tramlines"][0]), 2)
        self.assertEqual(ph["marks"]["even"], [True])


@unittest.skipIf(render is None, "needs numpy and OpenCV (the tracing environment)")
class Score(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = designs.by_name()["bit_ring"]
        cls.sc = render.scene(cls.case, "clean", seed=1)

    def test_the_truth_scores_perfectly(self):
        r = score.score(self.sc, self.case["design"]["shapes"], identity)
        self.assertEqual((r["recall"], r["precision"], r["iou"]), (1.0, 1.0, 1.0))
        self.assertEqual((r["missed_m2"], r["invented_m2"], r["area_err_pct"]), (0.0, 0.0, 0.0))
        self.assertEqual(r["radius_err_max_pct"], 0.0)
        self.assertEqual(r["probes_passed"], len(self.case["probes"]))
        self.assertEqual((r["scale_err_pct"], r["anisotropy_pct"]), (0.0, 0.0))

    def test_a_lost_bit_and_a_swollen_disc_are_caught(self):
        sh = copy.deepcopy(self.case["design"]["shapes"])
        del sh[-1]                         # the last bit set
        sh[1]["r"] += 0.5
        r = score.score(self.sc, sh, identity)
        self.assertLess(r["recall"], 1.0)
        self.assertGreater(r["missed_m2"], 2.0)
        self.assertGreater(r["radius_err_max_pct"], 10.0)
        self.assertEqual(r["probes_passed"], len(self.case["probes"]) - 1)

    def test_an_invented_bit_is_caught(self):
        sh = copy.deepcopy(self.case["design"]["shapes"])
        sh.append(designs.circle(*designs.polar(21.0, 45 + 22.5), 1.2))      # bit 1 was 0
        r = score.score(self.sc, sh, identity)
        self.assertEqual(r["invented_pieces"], 1)
        self.assertLess(r["precision"], 1.0)
        self.assertFalse(next(p for p in r["probes"] if p["name"] == "bit 1 = 0")["pass"])

    def test_a_wrong_scale_is_reported_apart(self):
        r = score.score(self.sc, self.case["design"]["shapes"], lambda X, Y: (X * 1.1, Y * 1.1))
        self.assertAlmostEqual(r["scale_err_pct"], 10.0, places=1)

    def test_a_trace_made_round_fails_the_roundness_probe(self):
        case = designs.by_name()["out_of_round"]
        sc = render.scene(case, "clean", seed=1)
        r = score.score(sc, case["design"]["shapes"], identity)              # drawn round
        self.assertFalse(r["probes"][0]["pass"])
        k = case["build"][0][0]
        oval = designs.polygon([(30.0 * k * math.cos(math.radians(a)), 30.0 / k * math.sin(math.radians(a)))
                                for a in range(0, 360, 2)])
        r = score.score(sc, [oval], identity)                                # as built, 3% out
        self.assertTrue(r["probes"][0]["pass"], r["probes"])

if __name__ == "__main__":
    unittest.main()
