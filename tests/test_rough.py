"""Tests for the rough synthetic photos (src/benchmark/rough.py)."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2
    import numpy as np
    from benchmark import render, rough
except ImportError:                                   # the tracing environment only (README.md)
    rough = None

Y = (0.114, 0.587, 0.299)


@unittest.skipIf(rough is None, "needs the tracing environment")
class Rough(unittest.TestCase):
    def test_texture_measures_as_the_real_crop_it_is_made_from(self):
        w = np.array(Y)
        for seed in (0, 6, 17):
            for crop in ("stand", "flat"):
                asked = rough.crop(seed)[crop]["bands"]
                t = rough.texture(np.random.default_rng(1), (700, 700), asked)
                got = rough.bands(t, np.ones(t.shape[:2], bool))
                for a, g in list(zip(asked, got))[:4]:                     # the widest bands have few patches to be measured from
                    if a is not None:
                        self.assertAlmostEqual(float(np.sqrt(w @ np.array(g) @ w)) / float(np.sqrt(w @ np.array(a) @ w)), 1, delta=0.12)

    def test_every_real_crop_is_used_in_turn_and_the_faulty_one_is_not(self):
        ids = [rough.crop(s)["id"] for s in range(19)]
        self.assertEqual(len(set(ids)), 19)
        self.assertFalse(set(ids) & set(rough.NOT_USED))
        self.assertEqual(rough.crop(19)["id"], ids[0])

    def test_shade_lies_on_the_side_the_edge_faces(self):
        """A dark line on the standing side of edges with flattened crop to their right, and nothing on the others."""
        rows = [[0.0] * len(rough.RIM_X) for _ in range(rough.RIM_WAYS)]
        rows[0] = [-60.0 if -3 <= x <= -1 else 0.0 for x in rough.RIM_X]
        flat = np.zeros((200, 200), bool)
        flat[60:140, 60:140] = True
        s = rough.shade(flat, rows)
        self.assertLess(s[100, 57], -30)                                    # left edge: standing, then flattened to its right
        self.assertGreater(s[100, 142], -1)
        self.assertGreater(s[142, 100], -1)
        self.assertEqual(float(np.abs(s[100, 80:120]).max()), 0.0)
        self.assertEqual(float(np.abs(rough.shade(flat, [None] * rough.RIM_WAYS)).max()), 0.0)

    def test_crop_is_untidier_at_an_edge_only(self):
        flat = np.zeros((200, 200), bool)
        flat[:, 100:] = True
        u = rough.untidy(flat)
        self.assertAlmostEqual(float(u[100, 100]), 1 + rough.EDGE_MORE, delta=0.03)
        self.assertAlmostEqual(float(u[100, 10]), 1, places=3)
        self.assertEqual(float(np.ptp(rough.untidy(np.zeros((20, 20), bool)))), 0.0)

    def test_the_table_holds_numbers_only(self):
        for row in json.loads(rough.TABLE.read_text()).values():
            self.assertFalse({"photo", "image", "path", "url"} & set(row))

    def test_the_older_conditions_know_nothing_of_it(self):
        self.assertEqual(set(render.CONDITIONS), {"clean", "typical", "hard"})
        for c in render.CONDITIONS:
            self.assertIs(render.settings(c, 5), render.CONDITIONS[c])
        self.assertIn("crop", render.settings("rough", 5))


if __name__ == "__main__":
    unittest.main()
