"""T-M4a on drawings (embed.ink_only, drawing_checks.py): cleaning a drawing, hands, the variants.

Needs the separate environment (README.md); skipped otherwise. Made-up data only, no model is loaded.
"""

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from PIL import Image, ImageDraw
    from analysis import drawing_checks as dc, embed, series
except ImportError:
    np = None


def picture(paper, ink, caption=False, frame=False):
    im = Image.new("RGB", (400, 400), paper)
    g = ImageDraw.Draw(im)
    g.ellipse((100, 100, 300, 300), outline=ink, width=12)
    g.ellipse((180, 180, 220, 220), fill=ink)
    if caption:
        g.rectangle((150, 380, 250, 388), fill=(200, 30, 30))
        g.rectangle((360, 340, 385, 365), fill=(200, 30, 30))
    if frame:
        g.rectangle((3, 3, 396, 396), outline=ink)
    return im


@unittest.skipUnless(np, "needs numpy, Pillow and scipy")
class Drawings(unittest.TestCase):
    def test_style_is_removed(self):
        want = np.asarray(embed.ink_only(picture("white", "black"), 200), float)
        for im in (picture("black", "white"), picture("white", (190, 190, 190)), picture("white", (0, 150, 20)),
                   picture("white", "black", caption=True), picture("white", "black", frame=True)):
            self.assertLess(np.abs(np.asarray(embed.ink_only(im, 200), float) - want).mean(), 4)

    def test_blank_drawing(self):
        self.assertEqual(np.asarray(embed.ink_only(Image.new("RGB", (300, 200), "white"), 100)).min(), 255)

    def test_plain_drawing(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "x.png"
            picture("white", "green").save(f)
            self.assertTrue(embed.plain_drawing(f))
            rng = np.random.default_rng(1)
            Image.fromarray(rng.integers(0, 255, (300, 300, 3), dtype=np.uint8)).save(f)
            self.assertFalse(embed.plain_drawing(f))

    def test_views(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "x.png"
            picture("white", "black").save(f)
            self.assertEqual([i.size for i in embed.view_images(f, "plain")], [(448, 448)])
            self.assertEqual([i.size for i in embed.view_images(f, "turned")], [(224, 224)] * 8)

    def test_hands(self):
        self.assertEqual(dc.hand("Bertold Zugelder"), dc.hand("www.cropcirclecenter.com"))
        self.assertEqual(dc.hand("www.maya48.etsy.com"), dc.hand("www.solarstar48.etsy.com"))
        self.assertEqual(dc.hand(None), "")
        self.assertNotEqual(dc.hand("Allan Brown"), dc.hand("Tommy Borms"))
        rows = [{"formation_id": f, "credit": c} for f, c in (("A", "x"), ("A", "y"), ("A", "y"), ("B", "z"), ("B", "x"))]
        self.assertEqual(dc.main_hand(rows), {"A": "y", "B": "x"})

    def test_style_in_time_vanishes_within_hands_and_near_pairs_can_be_left_out(self):
        """Two hands, each active in its own weeks, whose style is all that is alike: only the plain shuffle is fooled."""
        rng = np.random.default_rng(3)
        rows, vec, hands = [], {}, {}
        for i in range(80):
            h = i % 2
            f = f"F{i:03d}"
            rows.append({"id": f, "group": f, "day": date(2001, 5 + 2 * h, 1 + i % 10), "country": "GB",
                         "lat": 51.0 + 0.2 * h, "lon": -1.8 + 0.001 * i})
            v = np.eye(6)[h] * 2 + rng.normal(0, 1, 6)
            vec[f], hands[f] = v / np.linalg.norm(v), str(h)
        with mock.patch.object(series, "sample", return_value=(rows, {})):
            plain = dc.t_m4a(None, vec, set(), draws=300)
            within = dc.t_m4a(None, vec, set(), hands=hands, draws=300)
            apart = dc.t_m4a(None, vec, set(), apart_km=50.0, draws=50)
        self.assertGreater(plain["ratio"], 1.5)
        self.assertLess(plain["p"], 0.05)
        self.assertLess(abs(within["ratio"] - 1), 0.1)
        self.assertEqual(apart["close_pairs"], 0)


if __name__ == "__main__":
    unittest.main()
