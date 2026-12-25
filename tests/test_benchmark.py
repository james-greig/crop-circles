"""The benchmark's own parts: true designs, synthetic photos, and the scorer (src/benchmark/)."""

import copy
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402
from geometry import shapes as shp  # noqa: E402

try:
    import numpy as np
    import cv2  # noqa: F401
    from benchmark import render, repeat, run, score
    from geometry import trace
except ImportError:
    np = render = repeat = run = score = None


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
class TrueSize(unittest.TestCase):
    """Shapes are drawn at the size they are. OpenCV's filled circles and polygons, used until 2026-12-25, also take
    every pixel the outline touches: a 4 m disc came out 20 mm too large at 20 px/m and 32 mm at 14."""

    def test_the_grounds_shapes_have_their_true_area(self):
        star = [designs.polar(9.0 if k % 2 == 0 else 4.0, 13 + 36 * k) for k in range(10)]
        x, y = np.array(star).T
        star_m2 = abs(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) / 2
        for ppm in (20.0, 14.0):
            for name, shape, m2, edge in (
                    ("small disc", designs.circle(1.03, -0.41, 1.2), math.pi * 1.44, 2 * math.pi * 1.2),
                    ("disc", designs.circle(0.37, 2.11, 4.0), math.pi * 16, 2 * math.pi * 4),
                    ("ring", designs.ring(8.0, 9.0), math.pi * 17, 2 * math.pi * 17),
                    ("arc", designs.arc(6.0, 9.0, 20, 60), math.radians(40) * 22.5, math.radians(40) * 15 + 6),
                    ("star", designs.polygon(star), star_m2, 10 * math.dist(star[0], star[1])),
                    ("level path", designs.path([(-5.0, 0.013), (5.0, 0.013)], 0.6), 6 + math.pi * 0.09, 20 + math.pi * 0.6),
                    ("path", designs.path([(0.0, 0.0), designs.polar(8.0, 33)], 0.6), 4.8 + math.pi * 0.09,
                     16 + math.pi * 0.6)):
                off = (float(render.cover([shape], ppm, 10.0).sum()) / ppm ** 2 - m2) / edge
                self.assertLess(abs(off), 0.002, f"{name}, {ppm} px/m: edge {1000 * off:+.1f} mm out")
                if "path" not in name:                          # whole pixels: a narrow level path is too few of them
                    off = (float(render.paint_design([shape], ppm, 10.0).sum()) / ppm ** 2 - m2) / edge
                    self.assertLess(abs(off), 0.004, f"{name}, {ppm} px/m, whole pixels: edge {1000 * off:+.1f} mm out")

    def test_a_later_shape_lies_over_an_earlier_one(self):
        shapes = [designs.circle(0, 0, 5.0), designs.circle(1.0, 0, 2.0, "standing"), designs.circle(1.0, 0, 1.0)]
        self.assertAlmostEqual(float(render.cover(shapes, 20.0, 6.0).sum()) / 400, math.pi * (25 - 4 + 1), delta=0.03)

    def test_a_built_design_keeps_its_area_and_turns_oval(self):
        m = render.paint_design([designs.circle(0, 0, 4.0)], 20.0, 6.0, build=[[1.1, 0.0], [0.0, 1 / 1.1]])
        self.assertAlmostEqual(m.sum() / 400, math.pi * 16, delta=0.1)
        self.assertAlmostEqual(m.any(0).sum() / 20, 8.8, delta=0.11)
        self.assertAlmostEqual(m.any(1).sum() / 20, 8 / 1.1, delta=0.11)

    def test_a_finished_picture_shows_a_disc_at_its_size(self):
        """The edge as photographed: where brightness is halfway between the two crops, over all directions."""
        case = designs.case("t", "t", [designs.circle(0, 0, 4.0)], tags=["t"])
        plain = dict(render.CONDITIONS["clean"], noise=0.0, jpeg=100)
        flat = lambda rng, shape, *_: np.zeros(shape, np.float32)  # noqa: E731
        with mock.patch.dict(render.CONDITIONS, clean=plain), mock.patch.object(render, "_noise_field", flat), \
                mock.patch.object(render, "track_mask", lambda lines, g, half: np.zeros((int(2 * half * g),) * 2, bool)):
            ov = render.overhead(render.scene(case, "clean", seed=1))
        im = ov["image"].astype(np.float32).mean(2)
        q = np.arange(3.6, 4.4, 0.01)
        a = np.radians(np.arange(0.5, 360, 2))[:, None]
        u, v = trace.to_px(ov["frame"], (q * np.cos(a), q * np.sin(a)))
        p = cv2.remap(im, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR).mean(0)
        half = (p[:8].mean() + p[-8:].mean()) / 2
        self.assertAlmostEqual(float(np.interp(-half, -p, q)), 4.0, delta=0.004)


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


@unittest.skipIf(render is None, "needs numpy and OpenCV (the tracing environment)")
class Suite(unittest.TestCase):
    def test_seed_lists(self):
        self.assertEqual(run.seeds_arg("2-4"), [2, 3, 4])
        self.assertEqual(run.seeds_arg("1,3"), [1, 3])

    def test_conditions_filter_the_suite(self):
        s = run.suite([2, 3], ["hard"])
        self.assertEqual({(c, st) for _, c, st, _ in s}, {("hard", "B")})
        self.assertEqual(len(s), 2 * len(designs.library()))


def fake_run(shapes, H=None, G=None):
    f = {"cx": 400.0, "cy": 400.0, "s": 1.0, "work": 8.0}
    return {"H": (np.eye(3) if H is None else np.array(H)).tolist(), "frame": f, "A": None,
            "measured": shapes, "idealised": None, "G": G}


@unittest.skipIf(render is None, "needs numpy and OpenCV (the tracing environment)")
class Repeat(unittest.TestCase):
    shapes = [designs.ring(28.0, 30.0), designs.circle(0.0, 0.0, 5.0), designs.circle(*designs.polar(18.0, 30), 3.0)]

    def test_nudged_marks_are_the_same_every_time_and_stay_in_the_photo(self):
        marks = {"circles": [[[10.0, 10.0], [500.0, 300.0], [999.0, 0.0]]], "tramlines": [[[[0.0, 5.0], [999.0, 600.0]]]],
                 "even": [True]}
        a, b = repeat.nudge(marks, 1000, 700, 2, "CC-X"), repeat.nudge(marks, 1000, 700, 2, "CC-X")
        self.assertEqual(a, b)
        self.assertIs(repeat.nudge(marks, 1000, 700, 0, "CC-X"), marks)
        self.assertNotEqual(a["circles"], marks["circles"])
        for x, y in a["circles"][0] + a["tramlines"][0][0]:
            self.assertTrue(0 <= x <= 999 and 0 <= y <= 699)

    def test_a_trace_against_itself_has_moved_nowhere(self):
        r = fake_run(self.shapes)
        c = repeat.compare(r, r)
        self.assertEqual((c["iou"], c["area_change_pct"], c["scale_change_pct"], c["outer_change_pct"]),
                         (1.0, 0.0, 0.0, 0.0))
        self.assertEqual((c["gone_pieces"], c["new_pieces"]), (0, 0))

    def test_a_correction_10_percent_larger_shows_as_scale(self):
        c = repeat.compare(fake_run(self.shapes), fake_run(self.shapes, H=np.diag([1.1, 1.1, 1.0])))
        self.assertAlmostEqual(c["scale_change_pct"], 10.0, places=1)
        self.assertAlmostEqual(c["anisotropy_change_pct"], 0.0, places=3)

    def test_a_lost_disc_is_counted(self):
        c = repeat.compare(fake_run(self.shapes), fake_run(self.shapes[:2]))
        self.assertEqual(c["gone_pieces"], 1)
        self.assertAlmostEqual(c["gone_m2"], math.pi * (3.0 - 0.3) ** 2, delta=2.0)

    def test_a_second_photo_is_carried_through_its_map(self):
        G = [[1.0, 0.0, 40.0], [0.0, 1.0, -25.0], [0.0, 0.0, 1.0]]         # photo 2 px -> photo 1 px
        Gi = np.linalg.inv(np.array(G))
        other = fake_run(self.shapes, H=np.eye(3) @ np.linalg.inv(Gi), G=G)  # its own correction: photo 2 -> same metres
        c = repeat.compare(fake_run(self.shapes), other)
        self.assertEqual(c["iou"], 1.0)
        self.assertAlmostEqual(c["scale_change_pct"], 0.0, places=6)


if __name__ == "__main__":
    unittest.main()
