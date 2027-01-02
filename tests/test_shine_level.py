"""vectorise.shine_level and shine_map: flattened crop that shines unevenly, told from standing crop by the field round the ring."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2
    import numpy as np
    from geometry import vectorise as vz
except ImportError:
    np = None


@unittest.skipIf(np is None, "needs the tracing environment")
class ShineLevel(unittest.TestCase):
    N, C, R, PPM = 400, (200.0, 200.0), 120.0, 10.0

    def setUp(self):
        y, x = np.mgrid[:self.N, :self.N]
        self.x, self.d, self.turn = x, np.hypot(x - self.C[0], y - self.C[1]), np.arctan2(y - self.C[1], x - self.C[0])
        self.ring, self.field = self.d < self.R * 1.04, (self.d > self.R * vz.FIELD_M[0]) & (self.d < self.R * vz.FIELD_M[1])
        self.grain = np.random.default_rng(1).normal(0, 4, (self.N, self.N))

    def ask(self, c):
        c = c.astype(np.float32)
        flat = vz.threshold(c, self.ring, self.ring | self.field)
        return flat, vz.shine_level(c, flat, self.ring, self.field, self.C, self.R)

    def test_a_disc_in_two_shades_is_all_flattened(self):
        laid = self.d < self.R
        flat, (even, (level, stand), info) = self.ask(60 + self.grain + laid * np.where(self.x < 200, 90, 140))
        self.assertLess(flat[laid].mean(), 0.6)                 # the map of before: the dull half is standing
        m = vz.shine_map(even, level, stand, self.ring | self.field, self.PPM)
        self.assertGreater(m[laid].mean(), 0.98)
        self.assertLess(m[self.field].mean(), 0.01)
        self.assertEqual(info["why"], "flattened crop shines unevenly")

    def test_a_sound_map_is_left_alone(self):
        self.assertIsNone(self.ask(60 + 3 * self.grain + (np.abs(self.d - 90) < 15) * 60)[1])

    def test_blurred_thin_lines_are_no_shine(self):
        """Nothing dull but the blurred edges: the low level would close gaps in them, and add what is not there."""
        laid = (self.d < 20) | (np.abs(self.d - 117) < 3) | (np.abs(self.d - 90) < 1.2) | ((np.abs(self.x - 200) < 1.5) & (self.d < 117))
        c = cv2.GaussianBlur((60 + laid * 65.0).astype(np.float32), (0, 0), 1.3) + self.grain / 6
        q = vz._field_read(c.astype(np.float32), vz.threshold(c, self.ring, self.ring | self.field), self.ring, self.field, self.C, self.R)
        self.assertGreater(q["was"], vz.SHINE_HIGH)              # it looks wrong by the level alone
        self.assertIsNone(self.ask(c)[1])

    def test_light_across_the_field_is_not_its_business(self):
        c = (100 + self.grain + (self.x - 200) * 0.25 + (self.d < self.R * 0.4) * 50).astype(np.float32)
        flat = vz.threshold(c, self.ring, self.ring | self.field)
        self.assertIsNotNone(vz.field_level(c, flat, self.ring, self.field, self.C, self.R))

    def test_a_thin_ring_is_as_wide_where_it_is_bright_as_where_it_is_dull(self):
        """One low level draws blurred bright crop too wide; its edge is half way up to the crop beside it."""
        laid = np.abs(self.d - 90) < 5
        c = cv2.GaussianBlur((60 + laid * np.where(self.x < 200, 40, 160)).astype(np.float32), (0, 0), 2.0)
        m, low = vz.shine_map(c, 70.0, 60.0, self.ring, self.PPM), (c > 70) & self.ring
        wide = lambda a, side: a[side].sum() / laid[side].sum()  # noqa: E731
        for side in (self.x < 190, self.x > 210):
            self.assertAlmostEqual(wide(m, side), 1, delta=0.15)
        self.assertGreater(wide(low, self.x > 210), 1.3)

    def test_dull_crop_inside_an_area_is_not_dropped_beside_bright_strands(self):
        laid = self.d < 80
        c = (60 + laid * np.where(self.x % 20 < 4, 160, 35)).astype(np.float32)
        m = vz.shine_map(c, 75.0, 60.0, self.ring, self.PPM)
        self.assertEqual(m[self.d < 75].mean(), 1)


if __name__ == "__main__":
    unittest.main()
