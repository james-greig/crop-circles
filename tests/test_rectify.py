"""Perspective correction tool: warping, framing, marks and records (offline, no sips needed).

Run: python3 -m unittest discover tests
"""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import homography as hg  # noqa: E402
from geometry import rectify as rf  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
