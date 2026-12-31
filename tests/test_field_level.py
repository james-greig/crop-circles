"""vectorise.field_level: the field round the ring, known standing crop, tells when the level between the crops is wrong."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from geometry import vectorise as vz
except ImportError:
    np = None


@unittest.skipIf(np is None, "needs the tracing environment")
class FieldLevel(unittest.TestCase):
    N, C, R = 400, (200.0, 200.0), 120.0

    def setUp(self):
        y, x = np.mgrid[:self.N, :self.N]
        self.x, self.d = x, np.hypot(x - self.C[0], y - self.C[1])
        self.ring, self.field = self.d < self.R * 1.04, (self.d > self.R * vz.FIELD_M[0]) & (self.d < self.R * vz.FIELD_M[1])
        self.grain = np.random.default_rng(1).normal(0, 4, (self.N, self.N))

    def ask(self, c, field=None):
        c = c.astype(np.float32)
        flat = vz.threshold(c, self.ring, self.ring | self.field)
        return flat, vz.field_level(c, flat, self.ring, self.field if field is None else field, self.C, self.R)

    def test_all_flattened_in_two_shades_is_left_alone(self):
        """The level parts light flattened crop from dark, and the field could tell; mending that did harm on other photos, so it is not done."""
        laid = self.d < self.R
        flat, got = self.ask(60 + self.grain + laid * np.where(self.x < 200, 90, 140))
        self.assertLess(flat[laid].mean(), 0.6)
        self.assertLess(flat[self.field].mean(), 0.05)
        self.assertIsNone(got)

    def test_light_across_the_field(self):
        laid = self.d < self.R * 0.4
        flat, got = self.ask(100 + self.grain + (self.x - 200) * 0.25 + laid * 50)
        self.assertGreater(flat[self.field].mean(), vz.FIELD_OVER)
        even, level, info = got
        self.assertLess((even[self.field] > level).mean(), 0.05)
        self.assertGreater((even[laid] > level).mean(), 0.99)
        self.assertEqual(info["why"], "light changes across the field")

    def test_a_sound_map_is_left_alone(self):
        flat, got = self.ask(60 + 3 * self.grain + (np.abs(self.d - 90) < 15) * 60)
        self.assertIsNone(got)

    def test_too_little_field_in_the_photo(self):
        c = 100 + self.grain + (self.x - 200) * 0.25 + (self.d < self.R * 0.4) * 50
        half = self.field & (self.x > 200)                  # the light half: called flattened, but too little of the field to go by
        flat, got = self.ask(c, half)
        self.assertGreater(flat[half].mean(), vz.FIELD_OVER)
        self.assertIsNone(got)

    def test_pale_tracks_must_be_left_out_by_the_caller(self):
        """Why vectorise() gives the ring and field clear of wheel tracks: paler tracks, counted as flattened crop, pull the level down on a sound map."""
        tracks = np.abs((self.x % 60) - 30) < 5
        c = (60 + 3 * self.grain + np.where(tracks, 40, 0) + (np.abs(self.d - 90) < 5) * 80).astype(np.float32)
        flat = vz.threshold(c, self.ring, self.ring | self.field)
        got = vz.field_level(c, flat, self.ring & ~tracks, self.field & ~tracks, self.C, self.R)
        self.assertIsNone(got)


if __name__ == "__main__":
    unittest.main()
