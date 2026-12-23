"""The outer ring's edge found from rough marks: drawn photos whose edges are known."""
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    import cv2
    import numpy as np
    from geometry import rectify, ringedge
except ImportError:
    np = None

W, H, C, SS = 640, 480, (320.0, 240.0), 4


def outline(a, b, n=720, bump=0.0):
    """An ellipse about C, with a bump (px outwards) over one eighth of it: a ring that is not round."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = 1 + bump / a * np.where(np.abs(t - 1.0) < math.pi / 8, np.cos((t - 1.0) * 4) ** 2, 0)
    return np.column_stack([C[0] + a * r * np.cos(t), C[1] + b * r * np.sin(t)])


def photo(shapes, seed=0, noise=9.0, hide=None):
    """Crop with flattened shapes [(outline, flattened?)] drawn in order, softened and noisy like a photo."""
    m = np.zeros((H * SS, W * SS), np.float32)
    for pts, flat in shapes:
        cv2.fillPoly(m, [np.round((pts + 0.5) * SS - 0.5).astype(np.int32)], 1.0 if flat else 0.0)
    m = cv2.GaussianBlur(cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA), (0, 0), 0.8)[..., None]
    if hide:
        m[:, hide[0]:hide[1]] = 0
    img = np.array([60, 110, 90.0]) * (1 - m) + np.array([120, 170, 160.0]) * m
    img += cv2.GaussianBlur(np.random.default_rng(seed).normal(0, noise * 2, (H, W, 3)), (0, 0), 0.8)
    return np.clip(img, 0, 255).astype(np.uint8)


def rough(T, seed=0, n=60):
    rng = np.random.default_rng(seed)
    c = T.mean(0)
    return c + (T[rng.integers(0, len(T), n)] - c) * (1 + rng.normal(0.02, 0.04, n))[:, None] + rng.normal(0, 2, 2)


def off(P, T):
    """Distance of each point outside the outline (negative inside), about C."""
    P = np.asarray(P, float)
    j = np.linalg.norm(P[:, None] - T[None], axis=2).argmin(1)
    N = T[j] - np.array(C)
    return ((P - T[j]) * N).sum(1) / np.linalg.norm(N, axis=1)


@unittest.skipIf(np is None, "needs the tracing environment (numpy, OpenCV)")
class TestFindRingEdge(unittest.TestCase):
    def test_a_ring_from_rough_marks(self):
        T = outline(190, 150)
        got = ringedge.find(photo([(T, 1), (outline(170, 134), 0), (outline(60, 47), 1)]), rough(T))
        self.assertTrue(got["ok"], got["why"])
        e = off(got["points"], T)
        self.assertLess(math.sqrt((e ** 2).mean()), 0.4)
        self.assertGreater(got["seen"], 0.95)

    def test_a_thin_rings_outer_edge_not_its_inner_one(self):
        T = outline(190, 150)
        for k in range(3):
            got = ringedge.find(photo([(T, 1), (outline(185, 146), 0), (outline(120, 95), 1)], seed=k), rough(T, k))
            self.assertTrue(got["ok"], got["why"])
            self.assertLess(np.abs(off(got["points"], T)).max(), 1.5)

    def test_a_ring_that_is_not_round_stays_so(self):
        T = outline(190, 150, bump=2.5)
        got = ringedge.find(photo([(T, 1), (outline(150, 118), 0)]), rough(T))
        self.assertTrue(got["ok"], got["why"])
        P = np.array(got["points"])
        away = off(P, outline(190, 150))
        t = np.arctan2((P[:, 1] - C[1]) / 150, (P[:, 0] - C[0]) / 190)
        self.assertGreater(away[np.abs(t - 1.0) < 0.12].mean(), 1.5)       # the bump is in the points
        self.assertLess(np.abs(away[np.abs(t - 1.0) > 0.8]).mean(), 0.7)

    def test_no_points_where_nothing_shows(self):
        T = outline(190, 150)
        got = ringedge.find(photo([(T, 1), (outline(160, 126), 0)], hide=(430, 640)), rough(T))
        self.assertTrue(got["ok"], got["why"])
        self.assertLess(got["seen"], 0.85)
        self.assertLess(max(x for x, _ in got["points"]), 440)
        self.assertGreater(max(x for x, _ in got["outline"]), 490)         # the closed curve has no gap

    def test_refuses_where_there_is_no_ring(self):
        T = outline(190, 150)
        for k in range(3):
            got = ringedge.find(photo([], seed=k), rough(T, k))
            self.assertFalse(got["ok"])
            self.assertTrue(got["why"])
            self.assertNotIn("points", got)

    def test_the_same_every_time(self):
        T = outline(190, 150)
        img = photo([(T, 1), (outline(160, 126), 0)])
        self.assertEqual(ringedge.find(img, rough(T)), ringedge.find(img, rough(T)))


@unittest.skipIf(np is None, "needs the tracing environment (numpy, OpenCV)")
class TestSnapRing(unittest.TestCase):
    def setUp(self):
        self.T = outline(190, 150)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "p.png"
        cv2.imwrite(str(self.path), photo([(self.T, 1), (outline(172, 136), 0), (outline(60, 47), 1)]))
        self.ring = rough(self.T).tolist()

    def test_marks_on_the_same_ring_are_replaced_and_others_kept(self):
        inner_edge, disc = outline(172, 136, 16).tolist(), outline(60, 47, 12).tolist()
        rec, used = rectify.snap_ring(self.path, [disc, inner_edge, self.ring])
        self.assertTrue(rec["found"], rec.get("why"))
        self.assertEqual(len(used), 2)
        self.assertLess(np.abs(off(used[0], self.T)).max(), 1.5)
        self.assertEqual(used[1], disc)
        self.assertNotIn("points", rec)

    def test_marks_are_used_where_no_edge_is_found(self):
        cv2.imwrite(str(self.path), photo([]))
        rec, used = rectify.snap_ring(self.path, [self.ring])
        self.assertFalse(rec["found"])
        self.assertTrue(rec["why"])
        self.assertEqual(used, [self.ring])

    def test_records_keep_points_and_outline_apart(self):
        ring, used = rectify.snap_ring(self.path, [self.ring])
        rec = {"marks": {"circles": [self.ring]}, "result": {"ring": ring, "circles": used}}
        self.assertEqual(rectify.used_circles(rec), used)
        self.assertEqual(rectify.formation_circles(rec), [ring["outline"]])
        old = {"marks": {"circles": [self.ring]}, "result": {}}            # saved before the edge was looked for
        self.assertEqual(rectify.used_circles(old), [self.ring])
        self.assertEqual(rectify.formation_circles(old), [self.ring])


if __name__ == "__main__":
    unittest.main()
