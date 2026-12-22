"""The flattened-crop probability map (src/geometry/cropmap.py) against synthetic truth (offline).

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_cropmap
"""

import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import cv2
    from geometry import cropmap, homography as hg
    from benchmark import designs, render
except ImportError:
    np = cv2 = cropmap = None


def star_ring():
    case = designs.by_name()["star"]
    s = next(s for s in case["design"]["shapes"] if s["type"] == "ring")
    return case, (s["r_in"], s["r_out"])


def truth(sc, ov):
    """True flattened crop and true wheel tracks at each pixel of an overhead image."""
    h, w = ov["image"].shape[:2]
    u, v = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    X, Y = render.frame_to_ground(ov["frame"], u, v)
    g, half = sc["gppm"], sc["half"]
    n = sc["observed_mask"].shape[0]
    gx = np.clip(np.round((X + half) * g - 0.5).astype(int), 0, n - 1)
    gy = np.clip(np.round((half - Y) * g - 0.5).astype(int), 0, n - 1)
    return sc["observed_mask"][gy, gx].astype(bool), render.track_mask(sc["tramlines"], g, half)[gy, gx]


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class CropMapSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        case, cls.ring = star_ring()
        cls.sc = render.scene(case, "clean", 1)
        cls.ov = render.overhead(cls.sc)
        cls.m = cropmap.crop_map(cls.ov["image"], cls.ov["frame"], None, cls.ring, cls.ov["tramlines"])
        cls.flat, cls.tracks = truth(cls.sc, cls.ov)
        cls.known = np.isfinite(cls.m["p_flat"])

    def test_agrees_with_truth(self):
        p = self.m["p_flat"][self.known]
        self.assertGreater(((p > 0.5) == self.flat[self.known]).mean(), 0.99)

    def test_edges_not_pushed(self):
        # one shared spread and even odds: the flattened area at 50% is the true one, within 1%
        p, t = self.m["p_flat"][self.known], self.flat[self.known]
        self.assertLess(abs((p > 0.5).sum() / t.sum() - 1), 0.01)

    def test_calibrated(self):
        p, t = self.m["p_flat"][self.known], self.flat[self.known]
        bins = np.minimum((p * 10).astype(int), 9)
        ece = sum((bins == b).mean() * abs(p[bins == b].mean() - t[bins == b].mean())
                  for b in range(10) if (bins == b).any())
        self.assertLess(ece, 0.02)

    def test_wheel_tracks_are_unknown(self):
        on = self.m["roi"] & self.tracks
        self.assertGreater((self.m["unknown"][on] == cropmap.TRACK).mean(), 0.95)
        self.assertTrue(np.isnan(self.m["p_flat"][self.m["unknown"] != cropmap.KNOWN]).all())

    def test_two_crops_shown(self):
        i = self.m["info"]
        self.assertGreater(i["two_crops_gain"], cropmap.MIN_GAIN)
        self.assertEqual(i["unknown_pct"]["low contrast"], 0.0)
        self.assertEqual(i["light"], "field")

    def test_local_light(self):
        m = cropmap.crop_map(self.ov["image"], self.ov["frame"], None, self.ring, self.ov["tramlines"], light="local")
        known = np.isfinite(m["p_flat"])
        self.assertGreater(((m["p_flat"][known] > 0.5) == self.flat[known]).mean(), 0.99)
        with self.assertRaises(ValueError):
            cropmap.crop_map(self.ov["image"], self.ov["frame"], None, self.ring, [], light="sun")

    def test_outside_the_photo(self):
        h, w = self.ov["image"].shape[:2]
        seen = np.ones((h, w), bool)
        seen[:, : w // 2] = False
        m = cropmap.crop_map(self.ov["image"], self.ov["frame"], None, self.ring, self.ov["tramlines"], seen)
        self.assertTrue((m["unknown"][:, : w // 2] == cropmap.OUTSIDE).all())
        self.assertTrue(np.isnan(m["p_flat"][:, : w // 2]).all())

    def test_digest_and_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = cropmap.save(self.m, Path(tmp) / "m.npz")
            back = cropmap.load(Path(tmp) / "m.npz")
        self.assertEqual(cropmap.digest(back), h)
        self.assertEqual(back["info"]["version"], cropmap.VERSION)
        other = dict(self.m, p_flat=np.nan_to_num(self.m["p_flat"]))
        self.assertNotEqual(cropmap.digest(other), h)


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class LowContrast(unittest.TestCase):
    def test_one_crop_only_is_low_contrast(self):
        case, ring = star_ring()
        ov = render.overhead(render.scene(case, "clean", 1))
        rng = np.random.default_rng(0)
        noise = cv2.GaussianBlur(np.clip(rng.normal(120, 20, ov["image"].shape), 0, 255).astype(np.uint8), (0, 0), 1.5)
        m = cropmap.crop_map(noise, ov["frame"], None, ring, [])
        self.assertLess(m["info"]["two_crops_gain"], cropmap.MIN_GAIN)
        self.assertEqual(m["info"]["unknown_pct"]["low contrast"], 100.0)
        self.assertIsNone(m["info"]["flat_pct"])

    def test_gain_of_two_crops(self):
        rng = np.random.default_rng(1)
        two = np.concatenate([rng.normal(0, 1, 5000), rng.normal(6, 1, 5000)])
        # far apart, half each: one curve has variance 1 + 9, so the gain is ln(10) / 2 - ln(2)
        self.assertAlmostEqual(cropmap.two_crops_gain(two, 6.0, 0.0, 1.0, 0.5), math.log(10) / 2 - math.log(2), delta=0.03)
        one = rng.normal(0, 1, 10000)
        self.assertLess(cropmap.two_crops_gain(one, 0.8, -0.8, 0.36, 0.5), 0.0)


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class Seen(unittest.TestCase):
    def test_identity(self):
        m = cropmap.seen(np.eye(3), None, (100, 80), (120, 90))
        self.assertTrue(m[:79, :99].all())
        self.assertFalse(m[:, 100:].any())
        self.assertFalse(m[80:, :].any())

    def test_lens_agrees_with_homography_distort(self):
        lens = {"centre": [50.0, 40.0], "R": 64.0, "k": -0.08}
        H = np.array([[1.1, 0.05, 6.0], [-0.03, 0.95, 4.0], [0.0002, 0.0001, 1.0]])
        m = cropmap.seen(H, lens, (100, 80), (130, 100))
        inv = np.linalg.inv(H)
        for x, y in ((5, 5), (60, 40), (120, 95), (100, 10), (20, 90), (110, 60)):
            q = inv @ np.array([x + 0.5, y + 0.5, 1.0])
            p = hg.distort(lens, (q[0] / q[2], q[1] / q[2]))
            inside = p is not None and 0 <= p[0] - 0.5 < 99 and 0 <= p[1] - 0.5 < 79
            self.assertEqual(bool(m[y, x]), inside, (x, y))


if __name__ == "__main__":
    unittest.main()
