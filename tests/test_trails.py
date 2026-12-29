"""Trodden trails that touch a ring (docs/notes/false-trails-2026-12.md): the short crooked ones are no straight paths, and a
true path is never taken for one. Made-up maps whose right answer is known.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import cv2
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

PPM, N = 10.0, 500


@unittest.skipIf(vz is None, "needs numpy and OpenCV")
class Trails(unittest.TestCase):
    def ring(self, rough=0.0):
        """A disc's paint, and a map of it whose edge strays that far (m), slowly round it."""
        painted, flat = np.zeros((N, N), np.uint8), np.zeros((N, N), np.uint8)
        cv2.circle(painted, (250, 250), 100, 1, -1)
        a = np.linspace(0, 2 * np.pi, 720, endpoint=False)
        r = (10 + rough * 1.41 * np.sin(23 * a)) * PPM
        cv2.fillPoly(flat, [np.round(250 + np.stack([r * np.cos(a), r * np.sin(a)], 1)).astype(np.int32)], 1)
        return flat, painted

    def band(self, flat, length, swing):
        """A 0.6 m band out from the disc's edge, swinging from side to side this far (m); and the straight path on it."""
        x = np.arange(0, length + 0.01, 0.1)
        y = swing * np.sin(2 * np.pi * x / 3.2)
        pts = np.round(np.stack([(35 + x) * PPM, (25 + y) * PPM], 1)).astype(np.int32)
        cv2.polylines(flat, [pts], False, 1, int(0.6 * PPM))
        return np.array([350.0, 250.0]), np.array([(35 + length) * PPM, 250.0]), 6.0

    def judged(self, length, swing, rough=0.0, paint=True):
        flat, painted = self.ring(rough)
        path = self.band(flat, length, swing)
        kept, trails = vz.leave_trails([path], flat, painted if paint else 0 * painted, PPM)
        self.assertEqual(len(kept) + len(trails), 1)
        return len(kept) == 1

    def test_a_crooked_trail_on_a_ring_is_no_path(self):
        self.assertFalse(self.judged(6, 0.4))

    def test_a_straight_path_on_a_ring_stays(self):
        for length in (3, 6, 12):
            self.assertTrue(self.judged(length, 0))
            self.assertTrue(self.judged(length, 0.15))

    def test_a_long_path_stays_however_crooked(self):
        self.assertTrue(self.judged(14.9 + 0.2, 0.4))

    def test_nothing_is_told_from_straying_in_rough_crop(self):
        self.assertTrue(self.judged(6, 0.4, rough=0.25))

    def test_nothing_is_left_out_where_no_circle_shows_the_roughness(self):
        self.assertTrue(self.judged(6, 0.4, paint=False))

    def test_how_rough_an_edge_is(self):
        self.assertLess(vz.edge_rough(*self.ring(), PPM), 0.07 * PPM)
        self.assertGreater(vz.edge_rough(*self.ring(0.25), PPM), 0.2 * PPM)


if __name__ == "__main__":
    unittest.main()
