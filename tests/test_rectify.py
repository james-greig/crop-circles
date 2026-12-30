"""Perspective correction tool: warping, framing, marks and records (offline, no sips needed).

Run: python3 -m unittest discover tests
"""

import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import homography as hg  # noqa: E402
from geometry import rectify as rf  # noqa: E402

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = np = None

IDENTITY = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def image(w, h):
    """A src tuple like read_image's: a gradient so every pixel differs."""
    rows = [bytes(v for x in range(w) for v in (x * 7 % 256, y * 11 % 256, (x + y) % 256)) for y in range(h)]
    return w, h, 3, rows


def circle(cx, cy, r, n=12):
    return [[cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)] for k in range(n)]


class Warp(unittest.TestCase):
    def test_identity_copies_the_interior(self):
        src = image(20, 15)
        out = rf.warp(src, IDENTITY, 20, 15)
        for y in range(1, 13):
            self.assertEqual(bytes(out[y][3:57]), src[3][y][3:57])

    def test_shift_moves_pixels(self):
        src = image(20, 15)
        shift = [[1, 0, 3], [0, 1, 2], [0, 0, 1]]      # output (x, y) shows photo (x + 3, y + 2)
        out = rf.warp(src, shift, 10, 8)
        self.assertEqual(bytes(out[4][3 * 5:3 * 6]), src[3][6][3 * 8:3 * 9])

    def test_outside_the_photo_is_black(self):
        out = rf.warp(image(5, 5), [[1, 0, 100], [0, 1, 0], [0, 0, 1]], 4, 4)
        self.assertEqual(set(b for row in out for b in row), {0})

    def test_bmp_written_is_a_valid_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.bmp"
            rf.write_bmp(p, 5, 3, [bytes(15)] * 3)
            data = p.read_bytes()
            self.assertEqual(data[:2], b"BM")
            self.assertEqual(int.from_bytes(data[2:6], "little"), len(data))
            self.assertEqual(len(data), 54 + 3 * 16)          # rows padded to 4 bytes


class LensWarp(unittest.TestCase):
    LENS = {"k": -0.1, "centre": [10.0, 7.5], "R": 12.5}

    def test_warp_looks_up_through_the_lens(self):
        src = image(20, 15)
        out = rf.warp(src, IDENTITY, 20, 15, lens=self.LENS)
        x, y = 13, 9
        px, py = hg.distort(self.LENS, (x + 0.5, y + 0.5))
        x0, y0 = int(px - 0.5), int(py - 0.5)
        got = out[y][3 * x]
        near = [src[3][yy][3 * xx] for yy in (y0, y0 + 1) for xx in (x0, x0 + 1)]
        self.assertTrue(min(near) - 1 <= got <= max(near) + 1)

    def test_zero_lens_is_the_plain_warp(self):
        src = image(20, 15)
        self.assertEqual(rf.warp(src, IDENTITY, 20, 15, lens=dict(self.LENS, k=0.0)), rf.warp(src, IDENTITY, 20, 15))

    def test_to_corrected_and_back(self):
        rec = {"result": {"H": [[2, 0.1, 5], [0, 2, -3], [0.0001, 0, 1]], "lens": self.LENS}}
        for p in [(1.0, 2.0), (15.0, 12.0), (10.0, 7.5)]:
            q = rf.to_photo(rec, rf.to_corrected(rec, p))
            self.assertAlmostEqual(q[0], p[0], places=6)
            self.assertAlmostEqual(q[1], p[1], places=6)
        plain = {"result": {"H": IDENTITY}}
        self.assertEqual(rf.to_corrected(plain, (3, 4)), (3.0, 4.0))


class Frame(unittest.TestCase):
    def test_largest_circle_keeps_its_size_and_is_centred(self):
        circles = [circle(400, 300, 100), circle(400, 300, 30)]
        t, w, h = rf.output_frame(IDENTITY, 800, 600, circles)
        mapped = [hg.apply(t, p) for p in circles[0]]
        span = max(math.dist(p, q) for p in mapped for q in mapped)
        self.assertAlmostEqual(span, 200, delta=1)
        self.assertEqual((w, h), (round(200 * 2.5), round(200 * 2.5)))
        cx = sum(p[0] for p in mapped) / len(mapped)
        self.assertAlmostEqual(cx, w / 2, delta=1)

    def test_frame_stops_at_the_photo_edge(self):
        t, w, h = rf.output_frame(IDENTITY, 800, 600, [circle(100, 300, 80)])
        self.assertAlmostEqual(hg.apply(t, (0, 300))[0], 0, delta=1)


class Marks(unittest.TestCase):
    def test_clean_rounds_and_rejects_points_outside(self):
        m = rf.clean_marks({"circles": [[[10.04, 20.06]], []], "tramlines": [[[[1, 2], [3, 4]]]]}, 100, 100)
        self.assertEqual(m, {"circles": [[[10.0, 20.1]]], "tramlines": [[[[1.0, 2.0], [3.0, 4.0]]]], "even": [False]})
        with self.assertRaises(ValueError):
            rf.clean_marks({"circles": [[[500, 5]]]}, 100, 100)
        self.assertNotIn("extent", m)
        m = rf.clean_marks({"circles": [], "extent": [[1.04, 2], [50, 2], [50, 60]]}, 100, 100)
        self.assertEqual(m["extent"], [[1.0, 2.0], [50.0, 2.0], [50.0, 60.0]])
        with self.assertRaises(ValueError):
            rf.clean_marks({"extent": [[1, 2], [50, 2]]}, 100, 100)
        with self.assertRaises(ValueError):
            rf.clean_marks({"circles": [[[float("nan"), 5]]]}, 100, 100)

    def test_a_tramline_past_the_edge_is_cut_there_on_the_same_line(self):
        m = rf.clean_marks({"tramlines": [[[[-50, 0], [150, 100]], [[10, 10], [100.5, 20]]]]}, 100, 100)
        self.assertEqual(m["tramlines"][0], [[[0.0, 25.0], [100.0, 75.0]], [[10.0, 10.0], [100.5, 20.0]]])
        with self.assertRaises(ValueError):
            rf.clean_marks({"tramlines": [[[[-50, 5], [-10, 90]]]]}, 100, 100)          # never in the photo

    def test_compact_json_keeps_values(self):
        rec = {"marks": {"circles": [[[1.5, 2.0], [3.0, -4.25]]]}, "H": [[1, 0, 2e-05], [0, 1, 0], [0, 0, 1]]}
        text = rf._compact(json.dumps(rec, indent=1))
        self.assertEqual(json.loads(text), rec)
        self.assertIn("[1.5, 2.0]", text)

    def test_outlines_lie_on_the_marks(self):
        pts = circle(200, 150, 50, n=16)
        squash = [[1, 0, 0], [0, 0.6, 0], [0, 0, 1]]           # a circle seen as an ellipse
        marked = [list(hg.apply(squash, p)) for p in pts]
        res = hg.solve([marked], [], 400, 300)
        rec = {"marks": {"circles": [marked]}, "result": {"H": res["H"]}}
        line = rf.outlines(rec)[0]
        for p in marked:
            self.assertLess(min(math.dist(p, q) for q in line), 3)


class CameraTramlines(unittest.TestCase):
    """What a camera correction passes on to the tracing: the tramlines the camera was fitted to."""
    H = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]

    @staticmethod
    def entry(y, ok=True):
        return {"ok": ok, "line": [[0.0, y], [500.0, y]], "tracks_px": [[[0.0, y - 5]], [[0.0, y + 5]]]}

    def test_all_the_camera_used_though_the_homography_check_kept_none(self):
        snapped = [[self.entry(y) for y in (100.0, 200.0, 400.0)]]
        sets, even, spacing = rf.camera_tramlines({"set": 1, "kept": [1, 2, 3], "even": True}, None, self.H, snapped,
                                                  [], [], None)
        self.assertEqual([ln[0][1] for ln in sets[0]], [100.0, 200.0, 400.0])
        self.assertEqual(even, [True])
        self.assertEqual(spacing[0][1], [1, 2])                      # one tramline missing between the last two

    def test_kept_counts_the_tramlines_that_snapped(self):
        snapped = [[self.entry(100.0), self.entry(150.0, ok=False), self.entry(200.0), self.entry(300.0)]]
        sets, even, _ = rf.camera_tramlines({"set": 1, "kept": [1, 3], "even": True}, None, self.H, snapped, [], [], None)
        self.assertEqual([ln[0][1] for ln in sets[0]], [100.0, 300.0])
        self.assertEqual(even, [False])                              # two lines cannot show an even spacing

    def test_another_set_is_kept_and_the_camera_s_own_not_repeated(self):
        across = [[(100.0, 0.0), (100.0, 500.0)], [(300.0, 0.0), (300.0, 500.0)]]
        own = [[tuple(map(tuple, self.entry(y)["line"])) for y in (100.0, 200.0)], across]
        snapped = [[self.entry(y) for y in (100.0, 200.0, 300.0)], [dict(self.entry(0.0), line=ln) for ln in across]]
        sets, even, _ = rf.camera_tramlines({"set": 1, "kept": [1, 2, 3], "even": False}, None, self.H, snapped,
                                            own, [False, False], None)
        self.assertEqual([len(g) for g in sets], [3, 2])
        self.assertEqual(sets[1], across)


class WhoMadeTheMarks(unittest.TestCase):
    AT = "2026-12-26T10:00:00+00:00"
    MARKS = {"circles": [[], [[1, 2], [3, 4], [5, 6]]], "tramlines": [[[[1, 2], [3, 4]]], []]}

    def test_kept_in_step_with_the_marks(self):
        old = {"points": 2, "by": "unknown", "at": None}
        new = {"points": 1, "by": " James ", "at": [self.AT, self.AT]}
        got = rf.clean_marks(dict(self.MARKS, made={"circles": [[], [old, new]],
                                                    "tramlines": [[{"by": "James", "at": self.AT}], []]}), 100, 100)
        self.assertEqual(got["made"], {"circles": [[old, dict(new, by="James")]],
                                       "tramlines": [[{"by": "James", "at": self.AT}]]})
        self.assertEqual(rf.clean_marks(got, 100, 100), got)                 # the saved marks, solved again

    def test_refused_where_it_does_not_match(self):
        line = [[{"by": "x", "at": self.AT}], []]
        for circles, lines in (([[], [{"points": 2, "by": "x", "at": None}]], line), ([[]], line),
                               ([[], [{"points": 3, "by": "", "at": None}]], line),
                               ([[], [{"points": 3, "by": "x", "at": ["yesterday", "today"]}]], line),
                               ([[], [{"points": 3, "by": "x", "at": None}]], [[], []])):
            with self.assertRaises(ValueError):
                rf.clean_marks(dict(self.MARKS, made={"circles": circles, "tramlines": lines}), 100, 100)

    def test_unknown_where_they_do_not_say(self):
        m = rf.clean_marks(self.MARKS, 100, 100)
        self.assertNotIn("made", m)
        self.assertEqual(rf.made_by(m), {"circles": [[{"points": 3, "by": "unknown", "at": None}]],
                                         "tramlines": [[{"by": "unknown", "at": None}]]})


class ImageTool(unittest.TestCase):
    def test_sips_stays_the_default_where_there_is_one(self):
        with mock.patch.dict(os.environ), mock.patch.object(rf.shutil, "which", lambda n: "/usr/bin/" + n):
            os.environ.pop("CC_IMAGE_TOOL", None)
            self.assertEqual(rf.image_tool(), "sips")
            os.environ["CC_IMAGE_TOOL"] = "opencv"
            self.assertEqual(rf.image_tool(), "opencv")
            os.environ["CC_IMAGE_TOOL"] = "paint"
            with self.assertRaises(ValueError):
                rf.image_tool()

    def test_neither_is_said_plainly(self):
        with mock.patch.dict(os.environ), mock.patch.object(rf.shutil, "which", lambda n: None), \
                mock.patch.dict(sys.modules, {"cv2": None}):
            os.environ.pop("CC_IMAGE_TOOL", None)
            with self.assertRaisesRegex(RuntimeError, "sips, or OpenCV"):
                rf.image_tool()

    def test_the_pixels_hash_leaves_out_alpha(self):
        rows3 = [bytes([1, 2, 3, 4, 5, 6])]
        rows4 = [bytes([1, 2, 3, 255, 4, 5, 6, 0])]
        self.assertEqual(rf.pixels_sha256(2, 1, 3, rows3), rf.pixels_sha256(2, 1, 4, rows4))
        self.assertNotEqual(rf.pixels_sha256(2, 1, 3, rows3), rf.pixels_sha256(1, 2, 3, [b"\1\2\3", b"\4\5\6"]))


# what a Mac's sips does here, done by OpenCV: turns a file into a BMP (made smaller with -Z), a JPEG or a PNG
STAND_IN = """#!{python}
import sys
import cv2
a = sys.argv[1:]
kind, src, out = a[a.index("format") + 1], a[-3], a[-1]
img = cv2.imread(src, cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
if "-Z" in a:
    k = int(a[a.index("-Z") + 1]) / max(img.shape[:2])
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)
ok, data = cv2.imencode({{"bmp": ".bmp", "jpeg": ".jpg", "png": ".png"}}[kind], img)
open(out, "wb").write(data.tobytes())
"""


@unittest.skipIf(cv2 is None, "needs numpy and OpenCV (the tracing environment)")
class OpenCV(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        rng = np.random.default_rng(1)
        self.img = cv2.GaussianBlur(rng.integers(0, 256, (90, 121, 3), np.uint8), (0, 0), 2)
        self.photo = self.dir / "p.png"
        cv2.imwrite(str(self.photo), self.img)

    @staticmethod
    def array(src):
        w, h, bpp, rows = src
        return np.frombuffer(b"".join(bytes(r) for r in rows), np.uint8).reshape(h, w, bpp)

    def test_reads_the_photo_as_stored(self):
        src = rf.read_image(self.photo, None, "opencv")
        self.assertEqual(src[:3], (121, 90, 3))
        np.testing.assert_array_equal(self.array(src), self.img)
        self.assertEqual(rf.photo_size(self.photo, "opencv"), (121, 90))
        with self.assertRaises(ValueError):
            rf.read_image(self.dir / "none.png", None, "opencv")

    def test_a_large_photo_is_made_smaller_without_a_shift(self):
        y, x = np.mgrid[:400, :600]
        cv2.imwrite(str(self.photo), np.repeat((x / 600 * 200 + y / 400 * 50)[..., None], 3, 2).astype(np.uint8))
        w, h, _, rows = rf.read_image(self.photo, 240, "opencv")
        self.assertEqual((w, h), (240, 160))
        a, k = self.array((w, h, 3, rows)).astype(float), 600 / 240
        y, x = np.mgrid[:160, :240]
        want = ((x + 0.5) * k - 0.5) / 600 * 200 + ((y + 0.5) * k - 0.5) / 400 * 50
        self.assertLess(abs(float((a[..., 0] - want).mean()) + 0.5), 0.1)    # the picture's own rounding down is 0.5

    def test_the_corrected_image_keeps_its_colour_at_full_detail(self):
        out = self.dir / "new" / "c.jpg"
        rf.write_image(out, 121, 90, [r.tobytes() for r in self.img], "opencv")
        data = out.read_bytes()
        at = data.index(b"\xff\xc0")
        self.assertEqual([data[at + 11 + 3 * i] for i in range(3)], [0x11] * 3)       # 4:4:4
        self.assertLess(float(np.abs(cv2.imread(str(out)).astype(int) - self.img).mean()), 4)
        with self.assertRaises(ValueError):
            rf.write_image(self.dir / "c.tif", 121, 90, [], "opencv")

    def test_both_tools_draw_the_same_when_they_read_the_same(self):
        """Through the sips branch too, with a stand-in for sips: the arithmetic between reading and saving is one."""
        tool = self.dir / "bin" / "sips"
        tool.parent.mkdir()
        tool.write_text(STAND_IN.format(python=sys.executable))
        tool.chmod(0o755)
        h = [[1.1, 0.05, -4], [-0.03, 0.95, 6], [2e-4, -1e-4, 1]]
        got = {}
        with mock.patch.dict(os.environ, {"PATH": f"{tool.parent}{os.pathsep}{os.environ['PATH']}"}):
            for t in rf.IMAGE_TOOLS:
                got[t] = {}
                rf.render(self.photo, h, 110, 80, 121, 90, self.dir / f"{t}.jpg", tool=t, details=got[t])
            rec = {"photo_size": [121, 90], "result": {"H": h, "out_size": [110, 80], "lens": None}}
            apart = rf.compare_tools(rec, self.photo)
        self.assertEqual(got["sips"]["read"]["tool"], "sips")
        self.assertEqual(got["sips"]["image"]["pixels_sha256"], got["opencv"]["image"]["pixels_sha256"])
        self.assertTrue(apart["photo as read"]["same"] and apart["corrected, as drawn"]["same"])
        self.assertFalse(apart["corrected, as saved"]["same"])           # the stand-in saves as it likes, as sips does


if __name__ == "__main__":
    unittest.main()
