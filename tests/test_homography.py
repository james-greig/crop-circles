"""Perspective correction on synthetic photos with a known camera (offline).

A design is laid out on the ground in metres, "photographed" through a known
homography, and corrected from the marked circles and tramlines. The
correction is right if ground -> corrected is a similarity: every distance
scaled by the same factor.

Run: python3 -m unittest discover tests
"""

import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import homography as hg  # noqa: E402

# a tilted camera: ground metres -> photo pixels (a strong oblique view)
CAMERA = [[9.0, 1.2, 600.0], [0.5, 6.5, 420.0], [0.0009, 0.0042, 1.0]]
AFFINE = [[9.0, 2.5, 600.0], [0.8, 5.0, 420.0], [0.0, 0.0, 1.0]]
CHECK = [(0, 0), (10, 0), (0, 10), (30, 30), (-25, 15), (40, -20), (-30, -30)]


def circle(cx, cy, r, n=16, start=0.3):
    return [(cx + r * math.cos(start + 2 * math.pi * k / n), cy + r * math.sin(start + 2 * math.pi * k / n))
            for k in range(n)]


def photograph(camera, circles, tramlines, noise=0.0, seed=1):
    rnd = random.Random(seed)

    def shot(p):
        x, y = hg.apply(camera, p)
        return x + rnd.gauss(0, noise), y + rnd.gauss(0, noise)
    return ([[shot(p) for p in c] for c in circles],
            [[(shot(p), shot(q)) for p, q in g] for g in tramlines])


def scale_errors(result, camera):
    """Spread of (corrected distance / ground distance) over pairs of CHECK points, as a share."""
    total = hg.mat_mul(result["H"], camera)
    pts = [hg.apply(total, p) for p in CHECK]
    ratios = [math.dist(pts[i], pts[j]) / math.dist(CHECK[i], CHECK[j])
              for i in range(len(CHECK)) for j in range(i + 1, len(CHECK))]
    mean = sum(ratios) / len(ratios)
    return max(abs(r / mean - 1) for r in ratios)


RING = [circle(0, 0, 20), circle(0, 0, 25, start=0.1)]
SATELLITES = [circle(40, 0, 5, n=10), circle(-35, 20, 6, n=10)]
TRAMLINES = [[((x, -45), (x, 45)) for x in (-36, -24, -12, 12, 24, 36)]]


class Solve(unittest.TestCase):
    def test_circles_and_tramlines_give_a_true_top_down_view(self):
        circles, lines = photograph(CAMERA, RING + SATELLITES, TRAMLINES)
        r = hg.solve(circles, lines, 1200, 900)
        self.assertEqual(r["projective"], "full")
        self.assertGreater(max(r["before"]["roundness_pct"]), 2)
        self.assertLess(max(r["after"]["roundness_pct"]), 0.05)
        self.assertLess(max(r["after"]["tramline_spread_deg"]), 0.05)
        self.assertLess(scale_errors(r, CAMERA), 0.002)

    def test_circles_alone(self):
        circles, _ = photograph(CAMERA, RING + SATELLITES, [])
        r = hg.solve(circles, [], 1200, 900)
        self.assertEqual(r["projective"], "full")
        self.assertLess(scale_errors(r, CAMERA), 0.005)

    def test_marking_noise_and_its_error_estimate(self):
        # circles can only come out as round as the clicks allow: about noise / radius in the photo
        for seed in (1, 2, 3):
            circles, lines = photograph(CAMERA, RING + SATELLITES, TRAMLINES, noise=0.7, seed=seed)
            r = hg.solve(circles, lines, 1200, 900)
            true = scale_errors(r, CAMERA)
            self.assertLess(max(r["after"]["roundness_pct"]), min(r["before"]["roundness_pct"]) / 5)
            self.assertLess(true, 0.03)
            u = hg.uncertainty(circles, lines, 1200, 900, r)
            self.assertAlmostEqual(u["noise_px"], 0.7, delta=0.2)
            # the estimate is cautious: at or above the true error, but not wildly so
            self.assertGreaterEqual(u["distance_error_pct"], 100 * true)
            self.assertLess(u["distance_error_pct"], 4 * 100 * true)

    def test_one_circle_corrects_the_stretch_only(self):
        circles, _ = photograph(AFFINE, [circle(0, 0, 20)], [])
        r = hg.solve(circles, [], 1200, 900)
        self.assertEqual(r["projective"], "none")
        self.assertEqual(r["params"][2:], [0.0, 0.0])
        self.assertLess(r["after"]["roundness_pct"][0], 0.01)
        self.assertLess(scale_errors(r, AFFINE), 0.002)   # an affine camera needs no more

    def test_needs_a_circle(self):
        with self.assertRaises(ValueError):
            hg.solve([[(1, 1), (2, 2), (3, 1)]], [], 100, 100)


# a design like most: a big ring and a smaller ring almost on the same centre, with tramlines one way
NEAR_RINGS = [circle(0, 0, 31.6, n=60), circle(1.2, 0, 8, n=40)]
ONE_WAY = [[((x, -60), (x, 60)) for x in (-48, -24, 0, 24, 48)]]


class EvenSpacing(unittest.TestCase):
    def test_near_concentric_rings_and_parallel_tramlines_leave_a_tilt_open(self):
        # the tilt across the tramlines keeps them parallel and the rings round: noise moves it freely,
        # and the error estimate must say so rather than report the clicks alone
        circles, lines = photograph(CAMERA, NEAR_RINGS, ONE_WAY, noise=0.7, seed=1)
        r = hg.solve(circles, lines, 1200, 900)
        true = scale_errors(r, CAMERA)
        self.assertGreater(true, 0.02)
        self.assertGreaterEqual(hg.uncertainty(circles, lines, 1200, 900, r)["distance_error_pct"], 100 * true)

    def test_even_spacing_pins_the_tilt(self):
        for seed in (1, 2, 3):
            circles, lines = photograph(CAMERA, NEAR_RINGS, ONE_WAY, noise=0.7, seed=seed)
            r = hg.solve(circles, lines, 1200, 900, even=[True])
            true = scale_errors(r, CAMERA)
            self.assertEqual(r["constraints"], 4 + 4 + 3)
            self.assertLess(true, 0.006)
            self.assertLess(max(r["after"]["tramline_spacing_pct"]), 1.5)
            self.assertGreater(max(r["before"]["tramline_spacing_pct"]), 5)
            u = hg.uncertainty(circles, lines, 1200, 900, r, even=[True])
            self.assertGreaterEqual(u["distance_error_pct"], 100 * true)
            self.assertLess(u["distance_error_pct"], 4 * 100 * true)

    def test_a_missing_tramline_spans_two_spacings(self):
        gappy = [[((x, -60), (x, 60)) for x in (-48, -24, 24, 48)]]
        circles, lines = photograph(CAMERA, NEAR_RINGS, gappy)
        r = hg.solve(circles, lines, 1200, 900, even=[True])
        self.assertEqual(r["spacing"][0][1], [1, 2, 1])
        self.assertLess(scale_errors(r, CAMERA), 0.002)

    def test_exact_marks_need_no_pull_towards_less_perspective(self):
        # with the perspective fixed by the marks, the answer is exact for exact marks
        circles, lines = photograph(CAMERA, NEAR_RINGS, ONE_WAY)
        self.assertLess(scale_errors(hg.solve(circles, lines, 1200, 900), CAMERA), 0.002)

    def test_spacing_pieces(self):
        lines = [((x, 0), (x + 1, 10)) for x in (0, 10, 30, 40)]
        g = hg.gaps(lines, [0, 1, 2, 3])
        self.assertEqual(hg.multiples(lines, [0, 1, 2, 3]), [1, 2, 1])
        self.assertAlmostEqual(hg.unevenness(lines, [0, 1, 2, 3], [1, 2, 1]), 0.0, places=12)
        self.assertAlmostEqual(g[1] / g[0], 2.0, places=9)
        self.assertGreater(hg.spacing_pct(lines, [0, 1, 2, 3], [1, 1, 1]), 30)


class Pieces(unittest.TestCase):
    def test_inverse_and_apply(self):
        inv = hg.mat_inv(CAMERA)
        p = hg.apply(inv, hg.apply(CAMERA, (12.5, -7)))
        self.assertAlmostEqual(p[0], 12.5, places=9)
        self.assertAlmostEqual(p[1], -7, places=9)

    def test_fit_circle_and_roundness(self):
        cx, cy, r = hg.fit_circle(circle(3, -4, 7))
        self.assertAlmostEqual(cx, 3, places=9)
        self.assertAlmostEqual(r, 7, places=9)
        self.assertLess(hg.roundness(circle(3, -4, 7)), 1e-12)
        ellipse = [(2 * x, y) for x, y in circle(0, 0, 5)]
        self.assertGreater(hg.roundness(ellipse), 0.1)

    def test_stretch_keeps_area(self):
        m = hg.stretch(0.3, -0.2)
        self.assertAlmostEqual(m[0][0] * m[1][1] - m[0][1] * m[1][0], 1.0, places=12)

    def test_spread(self):
        self.assertAlmostEqual(hg.spread([((0, 0), (0, 1)), ((5, 0), (5, -3))]), 0.0, places=12)
        self.assertAlmostEqual(hg.spread_deg([((0, 0), (1, 0)), ((0, 0), (1, math.tan(0.1)))]),
                               math.degrees(0.05), places=6)


class Lens(unittest.TestCase):
    LENS = {"k": -0.08, "centre": [600.0, 450.0], "R": 750.0}

    def test_undistort_and_distort_are_inverses(self):
        for lens in (self.LENS, dict(self.LENS, k=0.05)):
            for p in [(0, 0), (1200, 900), (600, 450), (100, 800), (1199, 3)]:
                q = hg.distort(lens, hg.undistort(lens, p))
                self.assertAlmostEqual(q[0], p[0], places=6)
                self.assertAlmostEqual(q[1], p[1], places=6)

    def test_no_lens_moves_nothing(self):
        for lens in (None, {}, dict(self.LENS, k=0.0)):
            self.assertEqual(hg.undistort(lens, (3, 4)), (3.0, 4.0))
            self.assertEqual(hg.distort(lens, (3, 4)), (3.0, 4.0))

    def test_centre_stays_and_corners_move_out_for_barrel(self):
        self.assertEqual(hg.undistort(self.LENS, (600, 450)), (600.0, 450.0))
        x, y = hg.undistort(self.LENS, (0, 0))
        self.assertLess(x, 0)
        self.assertLess(y, 0)

    def test_past_the_lens_reach_is_none(self):
        self.assertIsNone(hg.distort({"k": 0.5, "centre": [0, 0], "R": 1.0}, (10.0, 0.0)))


if __name__ == "__main__":
    unittest.main()
