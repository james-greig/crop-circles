"""Photo fetcher: site grouping, image sniffing, sizes and fetch order (offline).

Run: python3 -m unittest discover tests
"""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "ingest"))

import photo_fetch as pf  # noqa: E402


def jpeg(w, h):
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + b"\x00" * 9
    sof = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, h, w, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + sof + b"\xff\xd9"


class SiteKey(unittest.TestCase):
    def test_owners_and_subdomains_share_a_site(self):
        self.assertEqual(pf.site_key("https://www.cropcirclearchives.co.uk/a.jpg"), "cropcircleconnector.com")
        self.assertEqual(pf.site_key("https://www.cropcircleconnector.com/2018/x.jpg"), "cropcircleconnector.com")
        self.assertEqual(pf.site_key("http://cropcircles.lucypringle.co.uk/p.jpg"), "lucypringle.co.uk")
        self.assertEqual(pf.site_key("http://ccdb.cropcircleresearch.com:80/x.jpg"), "cropcircleresearch.com")
        self.assertEqual(pf.site_key("http://home.clara.net/x.jpg"), "clara.net")


class Images(unittest.TestCase):
    def test_sniff(self):
        self.assertEqual(pf.sniff(jpeg(10, 10)), "jpeg")
        self.assertEqual(pf.sniff(b"GIF89a" + b"\x00" * 10), "gif")
        self.assertIsNone(pf.sniff(b"<!DOCTYPE html><html>404</html>"))
        self.assertIsNone(pf.sniff(b""))

    def test_dimensions(self):
        self.assertEqual(pf.dimensions(jpeg(1024, 768), "jpeg"), (1024, 768))
        png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 640, 480)
        self.assertEqual(pf.dimensions(png, "png"), (640, 480))
        gif = b"GIF89a" + struct.pack("<HH", 300, 200)
        self.assertEqual(pf.dimensions(gif, "gif"), (300, 200))
        self.assertEqual(pf.dimensions(b"\xff\xd8\xff", "jpeg"), (None, None))


class Plan(unittest.TestCase):
    def test_first_photos_first_and_no_repeats(self):
        rows = [{"formation_id": f, "photo_url": u} for f, u in [
            ("A", "a1"), ("A", "a2"), ("A", "a3"), ("B", "b1"), ("B", "a2"), ("C", "c1"), ("A", "a1")]]
        # a2 is B's 2nd photo but A's 2nd too; it is fetched once, in the 2nd round
        self.assertEqual(pf.plan(rows), ["a1", "b1", "c1", "a2", "a3"])


if __name__ == "__main__":
    unittest.main()
