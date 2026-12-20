"""Tests for correcting two photos of a formation together (src/geometry/pair.py).

A synthetic field: a ring around a three-fold design (so it lines up just as well turned by 120 degrees),
crossed by evenly spaced tramlines, on textured crop. Photo 2 is the same ground turned, scaled and given a
little perspective.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:
    ~/research/crop-circles-env/bin/python -m unittest tests.test_pair
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import homography as hg  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import pair
except ImportError:
    np = cv2 = pair = None

N = 900
C = (450.0, 450.0)
RING_R = 250.0
TRAM_Y = [260.0, 560.0, 860.0]          # evenly spaced, not symmetric about the centre


def ground(seed=0, trams=True):
    rnd = np.random.default_rng(seed)
    img = cv2.GaussianBlur(rnd.normal(90, 12, (N, N)).astype(np.float32), (0, 0), 1.2)
    cv2.circle(img, (450, 450), int(RING_R), 200, 14)
    cv2.circle(img, (450, 450), 40, 200, -1)
    for k in range(3):                  # three spokes, each with a blob beside it: three-fold, not more
        a = math.radians(90 + 120 * k)
        p = (450 + 60 * math.cos(a), 450 + 60 * math.sin(a))
        q = (450 + 230 * math.cos(a), 450 + 230 * math.sin(a))
        cv2.line(img, tuple(map(int, p)), tuple(map(int, q)), 200, 12)
        b = math.radians(90 + 120 * k + 25)
        cv2.circle(img, (int(450 + 160 * math.cos(b)), int(450 + 160 * math.sin(b))), 22, 200, -1)
    for y in TRAM_Y if trams else []:
        cv2.line(img, (0, int(y)), (N - 1, int(y)), 170, 5)
    return np.clip(img, 0, 255).astype(np.uint8)


def view(deg, scale, persp=(0.0, 0.0)):
    """Ground -> photo 2: turned and scaled about the centre, then a little perspective."""
    a = math.radians(deg)
    ca, sa = scale * math.cos(a), scale * math.sin(a)
    s = np.array([[ca, -sa, C[0] - ca * C[0] + sa * C[1]], [sa, ca, C[1] - sa * C[0] - ca * C[1]], [0, 0, 1.0]])
    p = np.array([[1, 0, 0], [0, 1, 0], [persp[0], persp[1], 1.0]])
    t = np.array([[1, 0, C[0]], [0, 1, C[1]], [0, 0, 1.0]]) @ p @ np.array([[1, 0, -C[0]], [0, 1, -C[1]], [0, 0, 1.0]])
    return t @ s


def record(h):
    """A rectify record for a 'photo' that is the ground seen through h, corrected as it stands (H = I)."""
    ring = [(C[0] + RING_R * math.cos(t), C[1] + RING_R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24,
                                                                                          endpoint=False)]
    lines = [[(0.0, y), (N - 1.0, y)] for y in TRAM_Y]
    return {"formation_id": "CC-2000-XX-0000", "photo_size": [N, N],
            "marks": {"circles": [pair.apply(h, ring).tolist()]},
            "result": {"H": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                       "tramlines": [[pair.apply(h, ln).tolist() for ln in lines]], "tramline_even": [True],
                       "tramline_check": {"tramline_noise_px": [0.5]}}}


def bgr(g):
    return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class TestPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = ground()
        cls.h2 = view(131.0, 0.85, (6e-5, -4e-5))
        cls.img2 = cv2.warpPerspective(ground(seed=1), cls.h2, (N, N))   # same design, its own crop texture
        cls.rec1, cls.rec2 = record(np.eye(3)), record(cls.h2)

    def test_tramlines_settle_the_turn(self):
        ring2 = pair.outer_ring(self.rec2)
        R, reg = pair.best_registration(bgr(self.g), pair.outer_ring(self.rec1), self.rec1,
                                        self.img2, ring2, self.rec2)
        self.assertTrue(reg["ok"], reg)
        self.assertEqual(reg["turn_by"], "tramlines")
        # R should undo the view: ground points seen in photo 2 land back where they are
        pts = [(C[0] + r * math.cos(t), C[1] + r * math.sin(t)) for r in (80, 200) for t in np.linspace(0, 6, 7)]
        back = pair.apply(R, pair.apply(self.h2, pts))
        self.assertLess(float(np.max(np.linalg.norm(back - np.array(pts), axis=1))), 1.5)
        self.assertLess(reg["tramlines"]["lattice_px"], 3.0)

    def test_disagreement_is_the_perspective_left(self):
        # photo 2's "own correction" left the perspective in: the pair shows how far that is from a similarity
        R, reg = pair.best_registration(bgr(self.g), pair.outer_ring(self.rec1), self.rec1,
                                        self.img2, pair.outer_ring(self.rec2), self.rec2)
        got = pair.disagreement_pct(R, pair.outer_ring(self.rec2))
        ring = pair.outer_ring(self.rec2)
        pts = [(ring[0] + ring[2] * u, ring[1] + ring[2] * v) for u in np.linspace(-0.95, 0.95, 9)
               for v in np.linspace(-0.95, 0.95, 9) if u * u + v * v <= 0.95 ** 2]
        want = 100 * hg.distortion([[1, 0, 0], [0, 1, 0], [0, 0, 1]], pair.to_list(np.linalg.inv(self.h2)), pts)
        self.assertGreater(want, 1.0)
        self.assertAlmostEqual(got, want, delta=0.15 * want)

    def test_a_symmetric_design_alone_is_refused(self):
        rec1, rec2 = dict(self.rec1), dict(self.rec2)
        rec1["result"] = dict(rec1["result"], tramlines=[], tramline_even=[])
        rec2["result"] = dict(rec2["result"], tramlines=[], tramline_even=[])
        g, g2 = ground(trams=False), ground(seed=1, trams=False)     # without tramlines in the images either
        img2 = cv2.warpPerspective(g2, self.h2, (N, N))
        _, reg = pair.best_registration(bgr(g), pair.outer_ring(rec1), rec1, bgr(img2), pair.outer_ring(rec2), rec2)
        self.assertEqual(reg["turn_by"], "design")
        self.assertFalse(reg["ok"])

    def test_merge_counts_each_ring_and_tramline_once(self):
        own = pair.carried_marks(self.rec1, np.eye(3))
        carried = pair.carried_marks(self.rec2, np.linalg.inv(self.h2))   # back in photo 1's pixels
        carried[1][0].append([(0.0, TRAM_Y[0] - 300.0), (N - 1.0, TRAM_Y[0] - 300.0)])   # one photo 1 misses
        circles, sets, even, tram_px, merged = pair.merge_marks(self.rec1["result"]["H"], own, carried)
        self.assertEqual(len(circles), 1)
        self.assertEqual(len(circles[0]), 48)
        self.assertEqual(len(sets), 1)
        self.assertEqual(len(sets[0]), 4)
        self.assertEqual(merged["tramlines"]["added"], 1)
        self.assertEqual(len(merged["tramlines"]["same"]), 3)
        self.assertTrue(all(abs(m["offset_px"]) < 0.5 for m in merged["tramlines"]["same"]))

    def test_correct_pair_shares_one_frame(self):
        rep = pair.correct_pair(self.rec1, bgr(self.g), self.rec2, self.img2)
        self.assertTrue(rep["joint"], rep["registration"])
        self.assertEqual(rep["projective"], "full")
        # one ground point lands in the same place from either photo
        pts = [(450.0, 300.0), (600.0, 520.0), (330.0, 610.0)]
        a = pair.apply(rep["h_out1"], pts)
        b = pair.apply(rep["h_out2"], pair.apply(self.h2, pts))
        self.assertLess(float(np.max(np.linalg.norm(a - b, axis=1))), 1.5)
        self.assertLess(rep["after"]["roundness_pct"][0], 0.2)


if __name__ == "__main__":
    unittest.main()
