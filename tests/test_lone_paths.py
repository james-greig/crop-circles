"""Straight paths that meet no ring and no other path (docs/notes/missed-shapes-2026-12.md), each on a made-up map whose
right answer is known. What must not become a straight path is as much the test as what must.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import math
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


def px(*pts):
    return np.round(np.array(pts, float) * PPM).astype(np.int32)


def found(flat, alone=True):
    """The paths found, as (p, q, width) in metres."""
    ones = np.ones_like(flat)
    c = cv2.GaussianBlur(flat.astype(np.float32), (0, 0), 1.0)
    return [(p / PPM, q / PPM, w / PPM) for p, q, w in vz.thin_paths(c, flat, 0 * flat, PPM, ones, alone=alone)]


def length(r):
    return math.dist(r[0], r[1])


@unittest.skipIf(vz is None, "needs numpy and OpenCV")
class LonePaths(unittest.TestCase):
    def strip(self, *pts, width=0.8):
        flat = np.zeros((N, N), np.uint8)
        cv2.polylines(flat, [px(*pts)], False, 1, int(width * PPM))
        return flat

    def test_a_path_that_meets_nothing_is_one_path(self):
        got = found(self.strip((10, 12), (34, 30)))
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(length(got[0]), 30, delta=1.5)
        self.assertAlmostEqual(got[0][2], 0.8, delta=0.25)

    def test_a_ragged_edge_does_not_break_it(self):
        flat, rng = self.strip((8, 25), (42, 25)), np.random.default_rng(3)
        for x in np.arange(9, 42, 1.5):         # bites and tufts of 0.2 m, on both edges
            cv2.circle(flat, tuple(int(v) for v in px((x, 25 + rng.choice([-0.45, 0.45])))[0]), 2, int(rng.integers(2)), -1)
        got = found(flat)
        self.assertEqual(len(got), 1)
        self.assertGreater(length(got[0]), 31)

    def test_only_when_asked_for(self):
        self.assertEqual(found(self.strip((10, 12), (34, 30)), alone=False), [])

    def test_a_short_streak_is_not_a_path(self):
        self.assertEqual(found(self.strip((10, 12), (13, 15))), [])

    def test_a_trodden_trail_is_not_a_path(self):
        # swings 0.3 m to either side every few metres, as the trails on the synthetic photos do
        x = np.arange(10, 24, 1.5)
        self.assertEqual(found(self.strip(*[(a, 25 + (0.3 if k % 2 else -0.3)) for k, a in enumerate(x)], width=0.6)), [])

    def test_a_piece_of_a_ring_is_not_straightened(self):
        # as long, wide and round as the pieces between the spokes of CC-2020-GB-0007
        t = np.radians(np.linspace(-10, 10, 60))
        self.assertEqual(found(self.strip(*np.stack([25 + 30 * np.sin(t), 50 - 30 * np.cos(t)], 1))), [])

    def test_a_neck_between_two_wide_areas_is_theirs(self):
        flat = self.strip((15, 25), (35, 25))
        for x in (10, 40):
            cv2.rectangle(flat, *[tuple(int(v) for v in q) for q in px((x - 5, 18), (x + 5, 32))], 1, -1)
        self.assertEqual(found(flat), [])

    def test_a_path_from_one_wide_area_is_kept(self):
        flat = self.strip((15, 25), (42, 25))
        cv2.rectangle(flat, *[tuple(int(v) for v in q) for q in px((5, 18), (15, 32))], 1, -1)
        self.assertEqual(len(found(flat)), 1)

    def test_a_small_disc_on_it_is_not_hidden(self):
        flat = self.strip((8, 25), (42, 25))
        cv2.circle(flat, tuple(int(v) for v in px((25, 25))[0]), int(1.0 * PPM), 1, -1)
        self.assertEqual(found(flat), [])

    def test_a_small_disc_where_two_paths_end_is_not_hidden(self):
        flat = self.strip((8, 25), (24.5, 25)) | self.strip((25.5, 25.2), (42, 25.2))
        cv2.circle(flat, tuple(int(v) for v in px((25, 25))[0]), int(1.0 * PPM), 1, -1)
        self.assertEqual(found(flat), [])

    def test_a_small_disc_at_a_free_end_is_not_hidden(self):
        flat = self.strip((8, 25), (42, 25))
        cv2.circle(flat, tuple(int(v) for v in px((42, 25))[0]), int(1.0 * PPM), 1, -1)
        self.assertEqual(found(flat), [])

    def test_a_tuft_on_one_side_is_not_a_disc(self):
        flat = self.strip((8, 25), (42, 25))
        cv2.circle(flat, tuple(int(v) for v in px((25, 25.4))[0]), int(0.6 * PPM), 1, -1)
        self.assertEqual(len(found(flat)), 1)

    def test_a_path_that_crosses_it_is_not_a_disc(self):
        flat = self.strip((8, 25), (42, 25)) | self.strip((25, 10), (25, 40))
        self.assertAlmostEqual(max(map(length, found(flat))), 34, delta=1)


if __name__ == "__main__":
    unittest.main()
