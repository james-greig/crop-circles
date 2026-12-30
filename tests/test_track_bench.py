"""The tramline benchmark's own measures: a photo cut close round the ring, and found tracks against true ones."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    import cv2  # noqa: F401
    import numpy as np
    from benchmark import track_bench as tb
except ImportError:
    np = None


@unittest.skipIf(np is None, "needs numpy and OpenCV (the tracing environment)")
class TrackBench(unittest.TestCase):
    def test_a_photo_cut_close_keeps_its_points_where_they_are_seen(self):
        img = np.zeros((900, 1200, 3), np.uint8)
        img[397:404, 497:504] = 255                                       # a spot centred on (500, 400)
        a = np.linspace(0, 2 * np.pi, 90)
        out, there = tb.cut_close(img, np.column_stack([600 + 250 * np.cos(a), 450 + 250 * np.sin(a)]))
        self.assertEqual(max(out.shape[:2]), tb.CLOSE_PX)
        v = out[..., 0].astype(float)
        Y, X = np.mgrid[:v.shape[0], :v.shape[1]]
        np.testing.assert_allclose(there([500.0, 400.0]), [(X * v).sum() / v.sum(), (Y * v).sum() / v.sum()], atol=0.05)

    @staticmethod
    def pair(y, gauge=20.0):
        x = np.linspace(0, 1000, 2001)
        return tuple(np.column_stack([x, np.full_like(x, y + s * gauge / 2)]) for s in (-1, 1))

    def entry(self, y, gauge):
        return {"tracks_px": [t[::20].tolist() for t in self.pair(y, gauge)], "half_width_px": gauge / 2}

    def test_stray_ones_are_told_from_ones_placed_a_little_off(self):
        area = [[(400, 400), (600, 400), (600, 600), (400, 600)]]
        got = tb.compare([self.entry(100, 20), self.entry(300, 24), self.entry(203, 20), self.entry(212, 20)],
                         [self.pair(100), self.pair(300), self.pair(200)], area, 1000)
        self.assertEqual((got["right"], got["wrong"], got["stray"]), (1, 3, 1))
        self.assertAlmostEqual(got["gauge_err_pct"], 20.0, delta=0.1)     # the one 24 px wide


if __name__ == "__main__":
    unittest.main()
