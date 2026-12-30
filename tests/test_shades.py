"""A standing piece that is only a shade in flattened crop is left out; standing crop, plain or in rows, is kept."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2
    import numpy as np
    from geometry import vectorise as vz
except ImportError:
    cv2 = None

PPM = 8.0


@unittest.skipIf(cv2 is None, "needs OpenCV")
class Shades(unittest.TestCase):
    def setUp(self):
        n = 400
        rng = np.random.default_rng(3)
        self.inside = np.ones((n, n), np.uint8)
        self.true = np.zeros((n, n), np.uint8)
        self.true[40:360, 40:360] = 1
        self.noise = cv2.GaussianBlur(rng.normal(0, 1, (n, n)).astype(np.float32), (0, 0), 1.5) * 0.35
        self.patch = np.zeros((n, n), np.uint8)
        self.patch[160:240, 150:260] = 1                # 10 m by 14 m

    def pieces(self, colour):
        """The pieces of a field drawn as one flattened square, its patch read as standing."""
        flat = self.true & (1 - self.patch)
        dropped = {}
        got = vz.leftover_pieces(flat, self.true, PPM, [], colour=colour, dropped=dropped,
                                 colours=vz.crop_colours(colour, flat, self.inside, PPM))
        return got, dropped

    def colour(self, patch):
        c = self.true.astype(np.float32)
        c[self.patch > 0] = patch[self.patch > 0] if isinstance(patch, np.ndarray) else patch
        return cv2.GaussianBlur(c, (0, 0), 2) + self.noise

    def test_a_shade_is_left_out_and_said(self):
        got, dropped = self.pieces(self.colour(0.6))
        self.assertEqual(got, [])
        (x, y, m2), = dropped["shades"]
        self.assertAlmostEqual(x, 204.5, delta=3)
        self.assertAlmostEqual(y, 199.5, delta=3)
        self.assertAlmostEqual(m2, 80 * 110 / PPM ** 2, delta=10)

    def test_standing_crop_is_kept(self):
        got, dropped = self.pieces(self.colour(0.0))
        self.assertEqual([p[1] for p in got], [0])
        self.assertNotIn("shades", dropped)

    def test_rows_of_standing_crop_are_kept(self):
        """As dark as a shade on average, but in rows 1 m apart (CC-2021-GB-0017's cells)."""
        yy = np.mgrid[:400, :400][0]
        rows = (np.sin(2 * np.pi * yy / PPM / 2) > -0.2).astype(np.float32)
        got, dropped = self.pieces(self.colour(rows))
        self.assertEqual([p[1] for p in got], [0])
        self.assertNotIn("shades", dropped)

    def test_a_shaded_hole_is_left_out(self):
        colour = self.colour(0.6)
        flat = self.true & (1 - self.patch)
        holes = lambda c: vz.leftover_pieces(flat, np.zeros_like(flat), PPM, [], colour=colour, colours=c)[0][3]  # noqa: E731
        self.assertEqual(len(holes(None)), 1)
        self.assertEqual(holes(vz.crop_colours(colour, flat, self.inside, PPM)), [])

    def test_no_crop_of_one_kind_no_judgement(self):
        self.assertIsNone(vz.crop_colours(self.noise, self.inside, self.inside, PPM))

    def test_what_the_measured_layer_left_out_stays_in_the_record(self):
        """The saved record is the tidied trace's, which leaves no shade out."""
        ring = {"type": "circle", "x": 0.0, "y": 0.0, "r": 10.0, "fill": "flat"}
        gone = [{"at": [1.0, 2.0], "m2": 3.0}]

        def traced(*a, idealise=False, **k):
            info = {"symmetry": {"order": 6, "mirror": None, "centre": [0, 0], "score": 1, "mirror_score": 0, "applied": idealise}}
            if not idealise:
                info["shades_dropped"] = gone
            return {"shapes": [ring], "tramlines": [], "info": info, "round_affine": None, "construction": None}
        draft = {"formation_id": "CC-2000-GB-0001", "design": {"shapes": [ring]}, "work": {}}
        with mock.patch.object(vz, "vectorise", traced), mock.patch.object(vz, "outer_ring", lambda d: (9, 10)), \
                mock.patch.object(vz.cv2, "imread", lambda p: np.zeros((4, 4, 3), np.uint8)), \
                mock.patch.object(vz.trace, "frame", lambda d: {}), mock.patch("geometry.shapes.validate"):
            vz.revectorise(draft, "x.jpg")
        self.assertIn("measured", draft["design"])
        self.assertEqual(draft["work"]["vectorise"]["shades_dropped"], gone)


if __name__ == "__main__":
    unittest.main()
