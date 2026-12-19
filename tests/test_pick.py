"""Photo picker: filename cues, BMP reading, pixel statistics and scoring (offline).

Run: python3 -m unittest discover tests
"""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import pick  # noqa: E402

SKY, FIELD, WHITE, BLACK = (120, 160, 220), (150, 140, 70), (255, 255, 255), (0, 0, 0)


def grid(top, rest, n=24, top_rows=6):
    return [[top] * n for _ in range(top_rows)] + [[rest] * n for _ in range(n - top_rows)]


def bmp(rows, bottom_up=True):
    h, w = len(rows), len(rows[0])
    row_len = ((24 * w + 31) // 32) * 4
    data = b""
    for row in (reversed(rows) if bottom_up else rows):
        line = b"".join(bytes((b, g, r)) for r, g, b in row)
        data += line + b"\x00" * (row_len - len(line))
    header = b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h if bottom_up else -h, 1, 24, 0, len(data), 0, 0, 0, 0)
    return header + info + data


class Cues(unittest.TestCase):
    def test_names(self):
        tt = "https://temporarytemples.co.uk/wp-content/uploads/2014/07/2005_06_12_clatford-bottom-wiltshire-barley-oh.jpg"
        self.assertIn("overhead", pick.name_cues(tt))
        self.assertIn("diagram", pick.name_cues("https://x.co.uk/a/Honeystreet4diagram.jpg"))
        self.assertIn("diagram", pick.name_cues("https://temporarytemples.co.uk/u/GEOM-WH2107-1.jpg"))
        self.assertIn("drone", pick.name_cues("https://www.cropcircleconnector.com/2017/fonthill/DJI_0032.jpg"))
        self.assertTrue({"drone", "pano"} <= pick.name_cues("https://c.com/2019/x/DJI_0282-Pano.jpg"))
        self.assertIn("thumb", pick.name_cues("https://cropcirclearchives.co.uk/a/2012/h/tn_P8260093.jpg"))
        self.assertIn("thumb", pick.name_cues("http://home.clara.net/lucypringle/photos/2000/uk00bxsm.jpg"))
        self.assertIn("resized", pick.name_cues("https://c.com/2026/stone/Avebury-14-07-26.2-768x512.jpg"))
        self.assertIn("ground", pick.name_cues("https://c.com/2016/E/Etchilhampton-ground64.jpg"))
        self.assertNotIn("ground", pick.name_cues("https://c.com/x/background-field.jpg"))
        self.assertIn("drone", pick.name_cues("https://c.com/x/P1.jpg", "Stonehenge Dronescapes Photography"))
        self.assertEqual(pick.name_cues("https://c.com/2005/monkton/P6232561.jpg"), set())


class Pixels(unittest.TestCase):
    def test_read_bmp_both_row_orders(self):
        rows = grid(SKY, FIELD, n=5, top_rows=2)       # odd width: rows are padded
        for bottom_up in (True, False):
            w, h, got = pick.read_bmp(bmp(rows, bottom_up))
            self.assertEqual((w, h), (5, 5))
            self.assertEqual(got, rows)

    def test_horizon_drawing_and_field(self):
        oblique = pick.pixel_stats(grid(SKY, FIELD))
        self.assertTrue(pick.has_horizon(oblique))
        self.assertFalse(pick.drawing_like(oblique))
        field = pick.pixel_stats(grid(FIELD, FIELD))
        self.assertFalse(pick.has_horizon(field))
        drawing = [[BLACK if 8 <= x <= 15 and 8 <= y <= 15 else WHITE for x in range(24)] for y in range(24)]
        st = pick.pixel_stats(drawing)
        self.assertTrue(pick.drawing_like(st))
        self.assertFalse(pick.has_horizon(st))       # white all over, not sky above a field

    def test_average_hash_finds_the_same_picture(self):
        a = pick.pixel_stats(grid(SKY, FIELD))["ahash"]
        b = pick.pixel_stats(grid((118, 158, 222), (152, 141, 72)))["ahash"]
        c = pick.pixel_stats(grid(FIELD, SKY, top_rows=18))["ahash"]
        self.assertLessEqual(pick.hamming(a, b), pick.NEAR_COPY_BITS)
        self.assertGreater(pick.hamming(a, c), pick.NEAR_COPY_BITS)


class Scoring(unittest.TestCase):
    def test_overhead_beats_drone_beats_oblique_beats_ground(self):
        field = pick.pixel_stats(grid(FIELD, FIELD))
        sky = pick.pixel_stats(grid(SKY, FIELD))
        s = {
            "overhead": pick.score({"overhead"}, field, 1200, 800, 1),
            "drone": pick.score({"drone"}, field, 1200, 800, 1),
            "oblique": pick.score(set(), sky, 1200, 800, 1),
            "ground": pick.score({"ground"}, field, 1200, 800, 1),
        }
        self.assertEqual([s[k][0] for k in s], list(s))
        scores = [s[k][1] for k in s]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_size_thumbnails_and_stock_pictures(self):
        big = pick.score(set(), None, 1600, 1200, 1)[1]
        small = pick.score(set(), None, 200, 150, 1)[1]
        thumb = pick.score({"thumb"}, None, 200, 150, 1)[1]
        stock = pick.score(set(), None, 1600, 1200, 5)[1]
        self.assertGreater(big, small)
        self.assertGreater(small, thumb)
        self.assertGreater(big, stock)

    def test_drawings_are_their_own_role(self):
        self.assertEqual(pick.classify({"diagram", "overhead"}, None), "diagram")

    def test_collapse_keeps_the_largest_copy(self):
        h = pick.pixel_stats(grid(SKY, FIELD))["ahash"]
        other = pick.pixel_stats(grid(FIELD, SKY, top_rows=18))["ahash"]
        cands = [{"photo_url": "small", "width": 200, "height": 150, "ahash": h},
                 {"photo_url": "big", "width": 1600, "height": 1200, "ahash": h},
                 {"photo_url": "other", "width": 300, "height": 300, "ahash": other},
                 {"photo_url": "nohash", "width": 100, "height": 100, "ahash": None}]
        self.assertEqual([c["photo_url"] for c in pick.collapse(cands)], ["big", "other", "nohash"])


if __name__ == "__main__":
    unittest.main()
