"""The field's tramlines found all together: drawn fields whose tracks are known, in perspective."""
import math
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    import cv2
    import numpy as np
    from geometry import rectify, wheeltracks as wt
except ImportError:
    np = None

W, H = 1200, 900
RING = (600.0, 450.0, 230.0)
OFFSETS = (-420.0, -210.0, 0.0, 210.0, 420.0)      # tramlines, px off the centre line at the photo's middle
TURN = 0.25 / 1200                                 # lines meet far off: a tilted camera
GAUGE = 20.0


def track(offset, angle, n=400):
    """Points of a line `offset` off the centre line at the middle, all lines meeting at one far point."""
    t = np.linspace(-900, 900, n)
    x = offset * (1 + TURN * t)
    a = math.radians(angle)
    return np.column_stack([W / 2 + t * math.cos(a) - x * math.sin(a), H / 2 + t * math.sin(a) + x * math.cos(a)])


def field(angle=28.0, offsets=OFFSETS, extra=(), seed=0, size=1.0):
    """Crop with tramlines (pairs GAUGE apart) at the offsets, extra lone lines [(points, darkness)], and a pale
    round formation with dark straight paths of its own."""
    img = np.random.default_rng(seed).normal(0, 9, (H, W, 3)).astype(np.float32)
    img = cv2.GaussianBlur(img, (0, 0), 0.7) + np.array([60, 125, 105], np.float32)
    m = np.zeros((H, W), np.float32)
    for pts, dark in extra:
        cv2.polylines(m, [np.round(np.asarray(pts) * 16).astype(np.int32)], False, float(dark), 5, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(m, (0, 0), 0.8)
    a = math.radians(angle)                        # the tramlines exactly, not to the nearest px as OpenCV draws
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (X - W / 2) * math.cos(a) + (Y - H / 2) * math.sin(a)
    x = ((Y - H / 2) * math.cos(a) - (X - W / 2) * math.sin(a)) / (1 + TURN * t)
    for o in offsets:
        for s in (-GAUGE / 2, GAUGE / 2):
            m = np.maximum(m, np.exp(-((x - o - s) / 2.0) ** 2))
    img -= 45 * m[..., None]
    disc = np.zeros((H, W), np.uint8)
    cv2.circle(disc, (int(RING[0]), int(RING[1])), int(RING[2]), 1, -1)
    img[disc > 0] += 55
    for k in range(-4, 5):
        y = int(RING[1] + 45 * k)
        half = int(math.sqrt(max(0, RING[2] ** 2 - (45 * k) ** 2)))
        cv2.line(img, (int(RING[0]) - half, y), (int(RING[0]) + half, y), (20, 60, 50), 6)
    img = np.clip(img, 0, 255).astype(np.uint8)
    return cv2.resize(img, None, fx=size, fy=size, interpolation=cv2.INTER_AREA) if size != 1 else img


def ring(size=1.0):
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    return [[((RING[0] + RING[2] * math.cos(t)) * size, (RING[1] + RING[2] * math.sin(t)) * size) for t in a]]


def away(points, line):
    """How far points lie off a drawn line in the middle of their scatter, px."""
    d = np.linalg.norm(np.asarray(points)[:, None] - line[None], axis=2)
    j = d.argmin(1).clip(1, len(line) - 2)
    v, d = line[j + 1] - line[j - 1], np.asarray(points) - line[j]
    return abs(float(np.median((v[:, 0] * d[:, 1] - v[:, 1] * d[:, 0]) / np.linalg.norm(v, axis=1))))


@unittest.skipIf(np is None, "needs numpy, OpenCV and SciPy (the tracing environment)")
class WholeField(unittest.TestCase):
    ANGLE = 28.0

    @classmethod
    def setUpClass(cls):
        cls.got = wt.find(field(cls.ANGLE), ring())

    def ok(self, got):
        return [e for e in got["tramlines"] if e["ok"]]

    def check(self, got, offsets, angle, size=1.0, within=0.4):
        ok = self.ok(got)
        left = set(offsets)
        for e in ok:
            pairs = {o: max(min(away(tr, track(o + s, angle) * size) for s in (-GAUGE / 2, GAUGE / 2))
                            for tr in e["tracks_px"]) for o in offsets}
            o = min(pairs, key=pairs.get)
            self.assertLess(pairs[o], within, f"a tramline not on any drawn one: {e['line']}")
            self.assertIn(o, left, "the same tramline twice")
            left.discard(o)
        return left

    def test_every_tramline_once_on_its_own_tracks(self):
        self.assertEqual(self.check(self.got, OFFSETS, self.ANGLE), set())

    def test_the_two_tracks_are_different_ones(self):
        for e in self.ok(self.got):
            self.assertAlmostEqual(2 * e["half_width_px"], GAUGE, delta=0.2 * GAUGE)     # perspective: +-20%

    def test_nothing_is_read_inside_the_formation(self):
        for e in self.ok(self.got):
            for x, y in e["tracks_px"][0] + e["tracks_px"][1]:
                self.assertGreater(math.hypot(x - RING[0], y - RING[1]), RING[2])

    def test_a_stray_line_beside_a_track_does_not_draw_it_off(self):
        # the fault this replaces: a line half a gauge off at one end only, darker than the track there
        a = track(210 + GAUGE / 2, self.ANGLE)
        stray = a[250:] + np.linspace(0, 1, 150)[:, None] * np.array([-math.sin(math.radians(28)), math.cos(math.radians(28))]) * 9
        got = wt.find(field(self.ANGLE, extra=[(stray, 0.8)]), ring())
        self.check(got, OFFSETS, self.ANGLE, within=0.8)

    def test_a_missing_tramline_is_not_made_up(self):
        some = (-420.0, 0.0, 420.0)
        got = wt.find(field(self.ANGLE, some), ring())
        self.assertEqual(self.check(got, some, self.ANGLE), set())
        self.assertEqual(len(self.ok(got)), 3)

    def test_bare_crop_has_none(self):
        got = wt.find(field(offsets=()), ring())
        self.assertEqual(self.ok(got), [])
        self.assertTrue(got["why"])

    def test_tracks_close_together_are_not_pushed_apart(self):
        # a high photo: with a gauge of 9 px each track lies in the strip of crop the other is compared with
        img = np.random.default_rng(5).normal(0, 5, (H, W, 3)).astype(np.float32) + np.array([60, 125, 105], np.float32)
        a = math.radians(self.ANGLE)
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        x = (Y - H / 2) * math.cos(a) - (X - W / 2) * math.sin(a)
        for o in (-330, -110, 110, 330):
            for s in (-4.5, 4.5):
                img -= 45 * np.exp(-((x - o - s) / 1.6) ** 2)[..., None]
        got = self.ok(wt.find(np.clip(img, 0, 255).astype(np.uint8), ring()))
        self.assertEqual(len(got), 4)
        for e in got:
            self.assertAlmostEqual(2 * e["half_width_px"], 9.0, delta=0.12)

    def close(self, crop, soil, gauge, seed=5):
        """Tramlines `gauge` px apart in a field saved as most JPEGs are, its colour at half the detail."""
        rng = np.random.default_rng(seed)
        a = math.radians(self.ANGLE)
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        x = (Y - H / 2) * math.cos(a) - (X - W / 2) * math.sin(a)
        m = np.zeros((H, W), np.float32)
        for o in (-330, -110, 110, 330):
            for s in (-gauge / 2, gauge / 2):
                m = np.maximum(m, np.exp(-((x - o - s) / 1.4) ** 2))
        crop, soil = np.array(crop, np.float32), np.array(soil, np.float32)
        img = crop + (soil - crop) * m[..., None] + rng.normal(0, 8, (H, W, 3))
        ok, buf = cv2.imencode(".jpg", np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 75])
        return cv2.imdecode(buf, cv2.IMREAD_COLOR)

    def test_coarse_colour_does_not_push_close_tracks_apart(self):
        img = self.close((62, 128, 118), (70, 98, 128), 9.5)
        got = self.ok(wt.find(img, ring(), coarse=True))
        self.assertEqual(len(got), 4)
        self.assertEqual({e["placed_by"] for e in got}, {"brightness"})
        self.assertAlmostEqual(np.mean([2 * e["half_width_px"] for e in got]), 9.5, delta=0.06)

    def test_tracks_brightness_does_not_show_are_placed_by_colour(self):
        got = self.ok(wt.find(self.close((60, 120, 100), (60, 101.4, 136.5), 10.5), ring(), coarse=True))
        self.assertGreaterEqual(len(got), 4)                                # one brightness, two colours
        self.assertEqual({e["placed_by"] for e in got}, {"colour"})

    def test_the_file_says_how_its_colour_is_kept(self):
        img = self.close((62, 128, 118), (70, 98, 128), 20)[:64, :64]
        with tempfile.TemporaryDirectory() as tmp:
            for name, sampling, coarse in (("a.jpg", cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420, True),
                                           ("b.jpg", cv2.IMWRITE_JPEG_SAMPLING_FACTOR_422, True),
                                           ("c.jpg", cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444, False),
                                           ("d.png", None, False)):
                path = Path(tmp) / name
                cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_SAMPLING_FACTOR, sampling] if sampling else [])
                self.assertEqual(wt.coarse_colour(path), coarse, name)

    def test_a_pair_that_looks_nothing_alike_is_refused(self):
        real = wt._alike
        far = OFFSETS[-1]
        def alike(raw, noise, tr):                           # the last tramline's two tracks as unlike as false pairs are
            return 0.1 if away(tr[0]["xy"][tr[0]["use"]], track(far, self.ANGLE)) < GAUGE else real(raw, noise, tr)
        with unittest.mock.patch.object(wt, "_alike", alike):
            got = wt.find(field(self.ANGLE), ring())["tramlines"]
        self.assertEqual(sum(e["ok"] for e in got), len(OFFSETS) - 1)
        self.assertIn("do not look alike", " ".join(e.get("why", "") for e in got))

    def test_the_same_again(self):
        again = wt.find(field(self.ANGLE), ring())
        self.assertEqual(again["tramlines"], self.got["tramlines"])

    def test_a_larger_photo_is_measured_in_its_own_px(self):
        img = cv2.resize(field(self.ANGLE), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        got = wt.find(img, ring(2.0))
        for e in self.ok(got):
            self.assertAlmostEqual(e["half_width_px"], GAUGE, delta=0.2 * GAUGE)
            x, y = np.array(e["tracks_px"][0]).max(0)
            self.assertGreater(max(x, y), 1200)
        self.assertGreaterEqual(len(self.ok(got)), 4)


@unittest.skipIf(np is None, "needs numpy, OpenCV and SciPy (the tracing environment)")
class Marks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / "field.png"
        cv2.imwrite(str(cls.path), field())
        search, known = wt._direction, {}

        def once(img, area, seed=0, hint=None):            # the same photo's directions, searched for once
            key = hash((img.tobytes(), seed, hint))
            if key not in known:
                known[key] = search(img, area, seed, hint)
            return known[key]
        cls.patch = unittest.mock.patch.object(wt, "_direction", once)
        cls.patch.start()

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.tmp.cleanup()

    def snap(self, lines, **k):
        return rectify.snap_tramlines(self.path, W, H, ring(), [lines], [True], **k)[0]

    @staticmethod
    def mark(offset, shift=0.0):
        p = track(offset, 28.0)
        p = p[((p > 0) & (p < [W, H])).all(1)]
        return [tuple(p[0] + shift), tuple(p[-1] + shift)]

    def test_marks_are_matched_and_moving_them_moves_nothing(self):
        a = self.snap([self.mark(-210), self.mark(210)])
        b = self.snap([self.mark(-210, 6), self.mark(210, -5)])
        self.assertEqual([e["source"] for e in a[:2]], ["marked", "marked"])
        self.assertTrue(all(e["ok"] for e in a[:2]))
        self.assertGreaterEqual(sum(e["ok"] and e["source"] == "found" for e in a), 2)
        self.assertEqual([e["line"] for e in a], [e["line"] for e in b])
        self.assertGreater(max(e["mark_off_px"] for e in b[:2]), 2)     # but it says how far off they were

    def test_a_mark_on_bare_crop_is_reported_not_used(self):
        a = self.snap([self.mark(-210), self.mark(100)])
        self.assertFalse(a[1]["ok"])
        self.assertEqual(a[1]["source"], "marked")
        self.assertIn("no pair of wheel tracks", a[1]["why"])

    def test_two_marks_on_one_tramline(self):
        a = self.snap([self.mark(-210, -4), self.mark(-210, 4)])
        self.assertEqual([e["ok"] for e in a[:2]], [True, False])
        self.assertIn("same tramline", a[1]["why"])

    def test_only_the_marked_ones_when_told_not_to_look(self):
        a = self.snap([self.mark(-210)], find=False)
        self.assertEqual([e["source"] for e in a if e["ok"]], ["marked"])

    def test_marks_choose_between_two_directions(self):
        # a road's pair of tracks crosses the corner, longer and darker than any one tramline
        road = [(np.array([[700.0 + s, 899.0], [1199.0, 330.0 + s]]), 1.6) for s in (0, 26)]
        path = Path(self.tmp.name) / "road.png"
        cv2.imwrite(str(path), field(extra=road))
        a = rectify.snap_tramlines(path, W, H, ring(), [[self.mark(-210)]], [True])[0]
        for e in a:
            if e["ok"]:
                (x1, y1), (x2, y2) = e["line"]
                self.assertLess(abs(math.degrees(math.atan2(y2 - y1, x2 - x1)) - 28), 12)
        self.assertTrue(a[0]["ok"])


@unittest.skipIf(np is None, "needs numpy, OpenCV and SciPy (the tracing environment)")
class RingFillsThePhoto(unittest.TestCase):
    """A formation nearly as large as its photo: a tramline through it is two stubs outside, too short to be scored."""
    S, R = 1200, 480.0

    @classmethod
    def photo(cls, offsets, outside=True, design=(), seed=3):
        """Tracks at the offsets, seen in standing crop (outside=False: those only inside the ring), under a ring 40 px
        wide of pale flattened crop, and the design's own straight paths [(offset, half width)], which end at the ring."""
        img = np.random.default_rng(seed).normal(0, 9, (cls.S, cls.S, 3)).astype(np.float32)
        img = cv2.GaussianBlur(img, (0, 0), 0.7) + np.array([60, 125, 105], np.float32)
        Y, X = np.mgrid[0:cls.S, 0:cls.S].astype(np.float32)
        x, r = Y - cls.S / 2, np.hypot(X - cls.S / 2, Y - cls.S / 2)
        m = np.zeros((cls.S, cls.S), np.float32)
        for o in offsets:
            for s in (-GAUGE / 2, GAUGE / 2):
                m = np.maximum(m, np.exp(-((x - o - s) / 2.0) ** 2))
        img -= 45 * (m if outside else m * (r < cls.R))[..., None]
        for o in design:
            for s in (-GAUGE / 2, GAUGE / 2):
                img -= 45 * (np.exp(-((x - o - s) / 2.0) ** 2) * (r < cls.R))[..., None]
        img[(r < cls.R) & (r > cls.R - 40)] = np.array([115, 195, 205], np.float32)
        return np.clip(img, 0, 255).astype(np.uint8)

    @classmethod
    def ring(cls):
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        return [[(cls.S / 2 + cls.R * math.cos(t), cls.S / 2 + cls.R * math.sin(t)) for t in a]]

    def find(self, img, marked=None):
        # the direction is not what is tested here, and its search is slow
        with unittest.mock.patch.object(wt, "_direction", lambda im, area, seed=0, hint=None: [wt.Pencil(im.shape, 0.0, 0.0)]):
            return [e for e in wt.find(img, self.ring(), marked)["tramlines"] if e["ok"]]

    def at(self, got, offsets):
        """The tramlines found are those at the offsets, and no other."""
        self.assertEqual(len(got), len(offsets))
        for y, o in zip(sorted(np.mean([np.mean([p[1] for p in t]) for t in e["tracks_px"]]) for e in got), offsets):
            self.assertAlmostEqual(y - self.S / 2, o, delta=0.3)

    def test_a_tramline_through_it_is_found_from_its_stubs(self):
        with unittest.mock.patch.object(wt, "OPEN_ALONG", 9.0):          # as it was: only what is outside is read
            self.assertEqual(self.find(self.photo((0.0,))), [])
        got = self.find(self.photo((0.0,)))
        self.at(got, [0.0])
        self.assertAlmostEqual(2 * got[0]["half_width_px"], GAUGE, delta=0.3)

    def test_it_is_measured_outside_only(self):
        for e in self.find(self.photo((0.0,))):
            self.assertEqual(e["crossing"], "measured outside")
            for x, y in e["tracks_px"][0] + e["tracks_px"][1]:
                self.assertGreater(math.hypot(x - self.S / 2, y - self.S / 2), self.R)

    def test_two_paths_of_the_design_are_not_a_tramline(self):
        got = self.find(self.photo((0.0,), design=(150.0, -170.0)))
        self.at(got, [0.0])

    def test_a_mark_vouches_for_one_seen_only_inside(self):
        img = self.photo((0.0,), outside=False)
        self.assertEqual(self.find(img), [])
        mark = [[(0.0, self.S / 2 + 6), (self.S - 1.0, self.S / 2 + 6)]]
        got = self.find(img, mark)
        self.at(got, [0.0])                          # where the photo has it, not the mark
        self.assertIn("mark", got[0]["crossing"])
        self.assertEqual(self.find(img, [[(0.0, self.S / 2 + 200), (self.S - 1.0, self.S / 2 + 200)]]), [])

    def test_a_dark_strip_and_the_shadow_beside_a_pale_track_are_not_a_pair(self):
        # both are dark lines, but the distance between them is not the gauge
        n = 200
        xy = [np.column_stack([np.linspace(100, 1100, n), np.full(n, y)]) for y in (200.0, 230.0)]
        tr = [{"xy": q, "use": np.ones(n, bool)} for q in xy]
        Y = np.mgrid[0:400, 0:W][0].astype(np.float32)
        def line(y, by, wide=2.0):
            return by * np.exp(-((Y - y) / wide) ** 2)
        def alike(img):
            return wt._alike(np.dstack([img] * 3), np.ones(3), tr)
        dark = line(200, -30) + line(230, -30)
        self.assertGreater(alike(dark), 0.95)
        self.assertGreater(alike(dark + line(194, 40) + line(224, 40)), 0.95)     # both pale, both with the shadow
        self.assertLess(alike(line(200, -25, 4) + line(230, -20) + line(224, 40)), wt.ALIKE)


@unittest.skipIf(np is None, "needs numpy, OpenCV and SciPy (the tracing environment)")
class LookedForAtAMark(unittest.TestCase):
    """A tramline the look at the whole field cannot see: it runs far from the others' direction, as in a photo taken low."""
    TURNED = math.radians(25.0)

    @classmethod
    def photo(cls, turned=True, rows=False):
        img = np.random.default_rng(4).normal(0, 9, (H, W, 3)).astype(np.float32)
        img = cv2.GaussianBlur(img, (0, 0), 0.7) + np.array([60, 125, 105], np.float32)
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        across = (Y - 620) * math.cos(cls.TURNED) - (X - W / 2) * math.sin(cls.TURNED)
        m = np.zeros((H, W), np.float32)
        for x in [Y - 120 - s for s in (-GAUGE / 2, GAUGE / 2)] + ([across - s for s in (-GAUGE / 2, GAUGE / 2)] if turned else []):
            m = np.maximum(m, np.exp(-(x / 2.0) ** 2))
        if rows:
            m = np.maximum(m, 0.5 * (np.cos(2 * np.pi * across / GAUGE) > 0.7))
        return np.clip(img - 45 * m[..., None], 0, 255).astype(np.uint8)

    @classmethod
    def mark(cls, off=0.0):
        d = np.array([math.cos(cls.TURNED), math.sin(cls.TURNED)])
        c = np.array([W / 2, 620.0]) + off * np.array([-d[1], d[0]])
        return [tuple(c - 500 * d), tuple(c + 500 * d)]

    def find(self, img, *marks):
        with unittest.mock.patch.object(wt, "_direction", lambda im, area, seed=0, hint=None: [wt.Pencil(im.shape, 0.0, 0.0)]), \
                unittest.mock.patch.object(wt, "_agrees", lambda pencil, lines: True):
            return [e for e in wt.find(img, None, list(marks))["tramlines"] if e["ok"]]

    def test_it_is_found_at_its_mark_and_measured_from_the_photo(self):
        img = self.photo()
        self.assertEqual(len(self.find(img)), 1)
        for off in (0.0, 9.0):                           # where the mark lies does not say where the tracks lie
            got = [e for e in self.find(img, self.mark(off)) if e.get("looked_for")]
            self.assertEqual(len(got), 1)
            self.assertAlmostEqual(2 * got[0]["half_width_px"], GAUGE, delta=0.3)
            line = [np.array(p) for p in self.mark()]
            for tr, s in zip(got[0]["tracks_px"], (-1, 1)):
                d = (line[1] - line[0]) / np.linalg.norm(line[1] - line[0])
                o = (np.array(tr) - line[0]) @ np.array([-d[1], d[0]])
                self.assertAlmostEqual(abs(float(np.median(o))), GAUGE / 2, delta=0.4)

    def test_a_mark_on_bare_crop_or_on_drilled_rows_finds_nothing(self):
        for rows in (False, True):
            got = self.find(self.photo(turned=False, rows=rows), self.mark())
            self.assertEqual([e for e in got if e.get("looked_for")], [])

    def test_the_gauge_changes_steadily_across_the_photo(self):
        def at(y, half):
            return {"line": [[0, y], [1000, y + 20]], "half_width_px": half}
        self.assertTrue(wt._between(at(300, 9), [at(100, 8), at(500, 10)]))
        self.assertFalse(wt._between(at(300, 6), [at(100, 9), at(500, 9)]))      # two lines, but not a tramline's
        self.assertTrue(wt._between(at(300, 6), [at(500, 9), at(700, 12)]))      # beyond the others nothing says

    def test_tramlines_neither_cross_nor_overlap(self):
        a = {"line": [[0, 100], [1000, 120]], "half_width_px": 10}
        self.assertTrue(wt._clear_of({"line": [[0, 200], [1000, 260]], "half_width_px": 10}, a))
        self.assertFalse(wt._clear_of({"line": [[0, 200], [1000, 20]], "half_width_px": 10}, a))
        self.assertFalse(wt._clear_of({"line": [[0, 112], [1000, 132]], "half_width_px": 10}, a))


if __name__ == "__main__":
    unittest.main()
