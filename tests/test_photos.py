"""Photo URL extraction from cached archive pages.

Run: python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "ingest"))

from ingest import photos  # noqa: E402

PAGE = """
<img alt="sup" src="b.gif" style="width: 319px; height: 1px"/>
<IMG height=5 src="../Ohio/images/line.jpg">
<img src="../../webs/ikonka.jpg" width="88" height="31">
<img alt="Crop circle" src="crop-circle-photo-1289.jpg" />
<img src="http://toplist.cz/dot.jpg?id=1" width="1" height="1">
<img src='/i/logo.png'>
<a href="http://home.clara.net/lucypringle/photos/2000/uk00bx.jpg"><img src="uk00bxsm.jpg" width=150></a>
<a href="other-page.htm">next</a>
<img src="crop-circle-photo-1289.jpg">
<img src="http://[broken/x.jpg">
"""


class Extract(unittest.TestCase):
    def test_keeps_photos_drops_furniture(self):
        got = photos.extract(PAGE, "https://www.cropcirclesonline.com/archive/ph/crop-circle-photo-1289.htm")
        self.assertEqual(got, [
            ("https://www.cropcirclesonline.com/archive/ph/crop-circle-photo-1289.jpg", "img"),
            ("http://home.clara.net/lucypringle/photos/2000/uk00bx.jpg", "link"),
            ("https://www.cropcirclesonline.com/archive/ph/uk00bxsm.jpg", "img"),
        ])

    def test_site_name_is_not_decoration(self):
        # "line." inside cropcirclesonline.com once matched the layout-graphic filter
        self.assertIsNone(photos.DECOR.search("/archive/2008/online.jpg"))
        self.assertIsNotNone(photos.DECOR.search("/Ohio/images/line.jpg"))

    def test_vigay_photo_id(self):
        self.assertEqual(photos.vigay_photo_id("http://x/photos/1995/uk1995eosm.jpg"), "uk1995eo")
        self.assertEqual(photos.vigay_photo_id("http://x/database/p/us00aesm.jpg"), "us2000ae")
        self.assertEqual(photos.vigay_photo_id("http://x/cc-photos/uk2001df2sm.jpg"), "uk2001df")
        self.assertEqual(photos.vigay_photo_id("http://x/photos/2000/uk00bx.JPG"), "uk2000bx")
        self.assertIsNone(photos.vigay_photo_id("http://x/images/mbcc.jpg"))


if __name__ == "__main__":
    unittest.main()
