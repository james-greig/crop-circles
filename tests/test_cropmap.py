"""The flattened-crop probability map (src/geometry/cropmap.py) against synthetic truth (offline).

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_cropmap
"""

import functools
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import cv2
    from geometry import cropmap, homography as hg
    from geometry import vectorise as vz
    from benchmark import designs, map_bench, render
except ImportError:
    np = cv2 = cropmap = None


def star_ring():
    case = designs.by_name()["star"]
    s = next(s for s in case["design"]["shapes"] if s["type"] == "ring")
    return case, (s["r_in"], s["r_out"])


@functools.lru_cache(maxsize=1)
def star_photo():
    """The clean overhead star: its scene and image (drawn once: it takes seconds)."""
    sc = render.scene(star_ring()[0], "clean", 1)
    return sc, render.overhead(sc)


def truth(sc, ov):
    """True flattened crop and true wheel tracks at each pixel of an overhead image."""
    h, w = ov["image"].shape[:2]
    u, v = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    X, Y = render.frame_to_ground(ov["frame"], u, v)
    g, half = sc["gppm"], sc["half"]
    n = sc["observed_mask"].shape[0]
    gx = np.clip(np.round((X + half) * g - 0.5).astype(int), 0, n - 1)
    gy = np.clip(np.round((half - Y) * g - 0.5).astype(int), 0, n - 1)
    return sc["observed_mask"][gy, gx].astype(bool), render.track_mask(sc["tramlines"], g, half)[gy, gx]


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class CropMapSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        case, cls.ring = star_ring()
        cls.sc, cls.ov = star_photo()
        cls.m = cropmap.crop_map(cls.ov["image"], cls.ov["frame"], None, cls.ring, cls.ov["tramlines"])
        cls.flat, cls.tracks = truth(cls.sc, cls.ov)
        cls.known = np.isfinite(cls.m["p_flat"])

    def test_agrees_with_truth(self):
        p = self.m["p_flat"][self.known]
        self.assertGreater(((p > 0.5) == self.flat[self.known]).mean(), 0.99)

    def test_edges_not_pushed(self):
        # one shared spread and even odds: the flattened area at 50% is the true one, within 1%
        p, t = self.m["p_flat"][self.known], self.flat[self.known]
        self.assertLess(abs((p > 0.5).sum() / t.sum() - 1), 0.01)

    def test_calibrated(self):
        p, t = self.m["p_flat"][self.known], self.flat[self.known]
        bins = np.minimum((p * 10).astype(int), 9)
        ece = sum((bins == b).mean() * abs(p[bins == b].mean() - t[bins == b].mean())
                  for b in range(10) if (bins == b).any())
        self.assertLess(ece, 0.02)

    def test_wheel_tracks_are_unknown(self):
        on = self.m["roi"] & self.tracks
        self.assertGreater((self.m["unknown"][on] == cropmap.TRACK).mean(), 0.95)
        self.assertTrue(np.isnan(self.m["p_flat"][self.m["unknown"] != cropmap.KNOWN]).all())

    def test_two_crops_shown(self):
        i = self.m["info"]
        self.assertGreater(i["two_crops_gain"], cropmap.MIN_GAIN)
        self.assertEqual(i["unknown_pct"]["low contrast"], 0.0)
        self.assertEqual(i["light"], "field")

    def test_local_light(self):
        m = cropmap.crop_map(self.ov["image"], self.ov["frame"], None, self.ring, self.ov["tramlines"], light="local")
        known = np.isfinite(m["p_flat"])
        self.assertGreater(((m["p_flat"][known] > 0.5) == self.flat[known]).mean(), 0.99)
        with self.assertRaises(ValueError):
            cropmap.crop_map(self.ov["image"], self.ov["frame"], None, self.ring, [], light="sun")

    def test_outside_the_photo(self):
        h, w = self.ov["image"].shape[:2]
        seen = np.ones((h, w), bool)
        seen[:, : w // 2] = False
        m = cropmap.crop_map(self.ov["image"], self.ov["frame"], None, self.ring, self.ov["tramlines"], seen)
        self.assertTrue((m["unknown"][:, : w // 2] == cropmap.OUTSIDE).all())
        self.assertTrue(np.isnan(m["p_flat"][:, : w // 2]).all())

    def test_digest_and_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = cropmap.save(self.m, Path(tmp) / "m.npz")
            back = cropmap.load(Path(tmp) / "m.npz")
        self.assertEqual(cropmap.digest(back), h)
        self.assertEqual(back["info"]["version"], cropmap.VERSION)
        other = dict(self.m, p_flat=np.nan_to_num(self.m["p_flat"]))
        self.assertNotEqual(cropmap.digest(other), h)


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class LowContrast(unittest.TestCase):
    def test_one_crop_only_is_low_contrast(self):
        case, ring = star_ring()
        ov = star_photo()[1]
        rng = np.random.default_rng(0)
        noise = cv2.GaussianBlur(np.clip(rng.normal(120, 20, ov["image"].shape), 0, 255).astype(np.uint8), (0, 0), 1.5)
        m = cropmap.crop_map(noise, ov["frame"], None, ring, [])
        self.assertLess(m["info"]["two_crops_gain"], cropmap.MIN_GAIN)
        self.assertEqual(m["info"]["unknown_pct"]["low contrast"], 100.0)
        self.assertIsNone(m["info"]["flat_pct"])

    def test_gain_of_two_crops(self):
        rng = np.random.default_rng(1)
        two = np.concatenate([rng.normal(0, 1, 5000), rng.normal(6, 1, 5000)])
        # far apart, half each: one curve has variance 1 + 9, so the gain is ln(10) / 2 - ln(2)
        self.assertAlmostEqual(cropmap.two_crops_gain(two, 6.0, 0.0, 1.0, 0.5), math.log(10) / 2 - math.log(2), delta=0.03)
        one = rng.normal(0, 1, 10000)
        self.assertLess(cropmap.two_crops_gain(one, 0.8, -0.8, 0.36, 0.5), 0.0)


def ece(p, t):
    """Calibration error over ten bins, as the map benchmark counts it."""
    b = np.minimum((p * 10).astype(int), 9)
    return sum((b == k).mean() * abs(p[b == k].mean() - t[b == k].mean()) for k in range(10) if (b == k).any())


def jpeg(img, quality=75):
    return cv2.imdecode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])[1], cv2.IMREAD_COLOR)


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class Edges(unittest.TestCase):
    """Brightness places a colour mix's edges."""
    MIX = (0.8, -0.6, 0.0)          # what the tracer learns on hard photos: red less green, soft after JPEG
    PPM = 7.0

    @classmethod
    def setUpClass(cls):
        # five rings 0.6 m wide inside a 1 m one, 7 px a metre, half-resolution colour (JPEG's own)
        cls.f = render.overhead_frame(cls.PPM, (560, 560))
        big, k = np.zeros((2240, 2240), np.uint8), 4
        for r, wide in ((30.0, 1.0), (25.0, 0.6), (20.0, 0.6), (15.0, 0.6), (10.0, 0.6), (5.0, 0.6)):
            for q, v in ((r, 1), (r - wide, 0)):
                cv2.circle(big, (1120, 1120), int(round(q * cls.PPM * k)), v, -1)
        share = cv2.resize(big.astype(np.float32), (560, 560), interpolation=cv2.INTER_AREA)
        img = render.STANDING_BGR + share[..., None] * (render.FLAT_BGR - render.STANDING_BGR)
        cls.img = jpeg(np.clip(img + np.random.default_rng(3).normal(0, 8, img.shape), 0, 255).astype(np.uint8))
        cls.flat = share > 0.5
        cls.m = cropmap.crop_map(cls.img, cls.f, cls.MIX, (29.0, 30.0), [])

    def test_thin_features_are_not_widened(self):
        known = np.isfinite(self.m["p_flat"])
        ratio = (self.m["p_flat"][known] > 0.5).sum() / self.flat[known].sum()
        self.assertLess(abs(ratio - 1), 0.1)           # 1.07 here; 1.24 with the mix read as it is
        # the mix read as it is: the fault this mends
        c = vz.colour_image(self.img, self.MIX)
        soft = vz.threshold(c, known)
        self.assertGreater(soft[known].sum() / self.flat[known].sum(), 1.15)

    def test_only_edges_the_brightness_shows_are_placed(self):
        c = vz.colour_image(self.img, self.MIX)
        fit = np.isfinite(self.m["p_flat"])
        flat, bright = vz.threshold(c, fit), self.img.astype(np.float32).mean(axis=2)
        lo, at, info = cropmap.edge_odds(flat, bright, fit, self.PPM)
        reach = 2 * vz.EDGE_BAND_PX + 1
        near = cv2.dilate(flat, np.ones((reach, reach))) != cv2.erode(flat, np.ones((reach, reach)))
        self.assertFalse((at & ~(near & fit)).any())
        self.assertEqual(info["moved_px"], int((np.where(at, lo > 0, flat) != flat).sum()))
        # two crops equally bright: the colour mix's edges stay
        _, at, info = cropmap.edge_odds(flat, bright * 0 + 100, fit, self.PPM)
        self.assertEqual((int(at.sum()), info["moved_px"]), (0, 0))

    def test_edge_probabilities_are_honest(self):
        known = np.isfinite(self.m["p_flat"])
        self.assertLess(ece(self.m["p_flat"][known], self.flat[known]), 0.02)
        near = cv2.dilate(self.flat.astype(np.uint8), np.ones((3, 3))) != cv2.erode(self.flat.astype(np.uint8), np.ones((3, 3)))
        self.assertLess(ece(self.m["p_flat"][known & near], self.flat[known & near]), 0.1)     # 0.07; 0.23 as it is

    def test_brightness_alone_needs_no_placing(self):
        m = cropmap.crop_map(self.img, self.f, None, (29.0, 30.0), [])
        self.assertEqual(m["info"]["edges"], {"placed_by": "the map's own values"})
        self.assertIn("brightness", self.m["info"]["edges"]["placed_by"])


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class ShadedCrop(unittest.TestCase):
    """Laid crop is brighter or darker with the direction it lies, so right round a swirl: its edges are not to move
    with it. Drawn 8 times too large, blurred as a photo is, with noise; read from the true outline."""
    PPM, N, UP = 7.0, 240, 8
    STANDING, LAID, SHEEN = 100.0, 170.0, 0.18

    def setUp(self):
        y, x = (np.mgrid[:self.N * self.UP, :self.N * self.UP] + 0.5) / self.UP - 0.5
        self.x, self.y = x - 119.6, y - 119.8

    def read(self, inside, shade, seed=1):
        """The odds from a picture whose crop is laid where inside, shade (-1 to 1) saying how it catches the light."""
        small = lambda a: a.reshape(self.N, self.UP, self.N, self.UP).mean((1, 3)).astype(np.float32)  # noqa: E731
        img = self.STANDING + inside * (self.LAID * (1 + self.SHEEN * shade) - self.STANDING)
        bright = cv2.GaussianBlur(small(img), (0, 0), 0.9)
        bright += np.random.default_rng(seed).normal(0, 5, bright.shape).astype(np.float32)
        flat = (small(inside.astype(float)) > 0.5).astype(np.uint8)
        fit = np.ones(flat.shape, bool)
        lo, at, _ = cropmap.edge_odds(flat, bright, fit, self.PPM)
        old, _ = vz.place_edges(flat, bright, fit, self.PPM)
        return np.where(at, lo > 0, flat), old, small(inside.astype(float))

    def test_a_swirl_reads_neither_small_nor_oval(self):
        """Discs of 3 m: how far out the edge is read (px), from the area over it, in the dark and the bright quarters."""
        shade = np.cos(2 * np.arctan2(self.y, self.x))
        quarter = shade[self.UP // 2::self.UP, self.UP // 2::self.UP]
        r = 3 * self.PPM
        got = {"new": [], "old": []}
        for seed in range(4):
            new, old, true = self.read(np.hypot(self.x, self.y) < r, shade, seed)
            for k, m in (("new", new), ("old", old)):
                got[k].append([(m - true)[q].sum() / (math.pi * r / 2) for q in (quarter < -0.707, quarter > 0.707)])
        (dark, light), (was_dark, was_light) = (np.mean(got[k], axis=0) for k in ("new", "old"))
        self.assertLess(abs(dark + light) / 2, 0.1)
        self.assertLess(light - dark, 0.6 * (was_light - was_dark))
        self.assertLess(was_dark, -0.3)                         # the fault this mends

    def test_a_narrow_path_laid_dark_keeps_its_width(self):
        """5 px across: no pixel clear of its edges. The broad crop near by is laid bright."""
        broad, path = np.abs(self.y + 40) < 15, np.abs(self.y - 10) < 2.5
        new, old, true = self.read(broad | path, np.where(path, -1.0, 1.0))
        wide = lambda m: float(m[120:140, 20:-20].sum(0).mean())  # noqa: E731
        self.assertAlmostEqual(wide(true), 5.0, delta=0.05)
        self.assertLess(abs(wide(new) - 5.0), 0.4)
        self.assertLess(wide(old), 4.3)                         # the fault this mends

    def test_crop_too_narrow_to_show_its_own_brightness_is_not_read_for_it(self):
        flat = np.zeros((60, 60), np.uint8)
        flat[10:11], flat[25:30], flat[40:55] = 1, 1, 1
        shown = cropmap.narrow_crop(flat)
        self.assertEqual(float(shown[10].max()), 0)             # a pixel wide: width or brightness, it cannot be told
        self.assertGreater(float(shown[27, 30]), 0.9)
        self.assertEqual(float(shown[44:51].max()), 0)          # broad: read from its own clear pixels instead


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class Grain(unittest.TestCase):
    """Grain half as strong as the step between the crops: the colour mix misreads specks of each crop as the other.
    Read for their own brightness they confirm themselves and grow; a true path is to be read for its own all the same."""
    N, PPM = 300, 10.0

    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(4)
        noise = lambda px: (lambda a: a / a.std())(cv2.GaussianBlur(rng.normal(0, 1, (cls.N,) * 2), (0, 0), px))  # noqa: E731
        cls.true = np.zeros((cls.N,) * 2, bool)
        cls.true[:, :120] = cls.true[40:44, 120:] = True                # broad crop, and a path 0.4 m wide
        grain = noise(0.6)
        cls.bright = (110 + 75 * cls.true + 36 * grain).astype(np.float32)
        c = 80 + 12 * cls.true + 3.5 * grain + 3.5 * noise(1.0)         # the colour mix: the same grain, and its own
        cls.flat, cls.fit = (c > 86).astype(np.uint8), np.ones((cls.N,) * 2, bool)
        cls.grain = cropmap.opposite_grain(c, 92.0, 80.0)

    def false_flat(self, grain):
        lo, at, _ = cropmap.edge_odds(self.flat, self.bright, self.fit, self.PPM, grain)
        return int((np.where(at, lo > 0, self.flat).astype(bool) & ~self.true)[60:, 130:].sum())

    def test_specks_do_not_confirm_themselves(self):
        by_trace = vz.place_edges(self.flat, self.bright, self.fit, self.PPM)[0].astype(bool)
        base = int((by_trace & ~self.true)[60:, 130:].sum())
        self.assertGreater(self.false_flat(None), base + 200)           # the fault this mends
        self.assertLess(self.false_flat(self.grain), base + 20)

    def test_a_path_is_told_from_the_grain_and_the_specks_are_not(self):
        out = cropmap.doubtful(self.flat, self.grain[0], self.fit)
        specks = self.flat.astype(bool) & ~self.true
        self.assertLess(out[40:44, 130:][self.flat[40:44, 130:] > 0].mean(), 0.1)
        self.assertGreater(out[60:, 130:][specks[60:, 130:]].mean(), 0.9)

    def test_without_grain_every_piece_counts(self):
        self.assertFalse(cropmap.doubtful(self.flat, np.zeros_like(self.flat), self.fit).any())


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class NotReadByTheTracer(unittest.TestCase):
    def test_both_layers_are_drawn_with_the_map_out_of_reach(self):
        """The map is evidence only: with cropmap.py made impossible to load, a corrected image
        still becomes shapes, measured and tidied. A change to the map cannot change a drawing while this holds."""
        code = """
import sys
sys.path.insert(0, "src")
sys.modules["geometry.cropmap"] = None                  # any import of it now fails
from benchmark import designs, render
from benchmark import run as bench
from geometry import rectify, trace, vectorise
layers, info = bench.stage_a(render.scene(designs.by_name()["ring_5_discs"], "clean", 1))
assert sorted(layers) == ["idealised", "measured"] and all(shapes for shapes, _ in layers.values()), layers
"""
        r = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class Shadow(unittest.TestCase):
    """Low contrast is decided per area: a deep shadow is unknown, the rest of the design is read as before."""
    @classmethod
    def setUpClass(cls):
        case, cls.ring = star_ring()
        cls.maps = {}
        for cond in ("typical", "shadow_40"):
            sc = map_bench.scene(case, cond, 1)
            ov = render.overhead(sc)
            h, w = ov["image"].shape[:2]
            X, Y = render.frame_to_ground(ov["frame"], *np.meshgrid(np.arange(w, dtype=float), np.arange(h, dtype=float)))
            t = map_bench._ground_truth(sc, X, Y, np.ones((h, w), bool))
            for light in map_bench.LIGHTS:
                m = cropmap.crop_map(ov["image"], ov["frame"], None, cls.ring, ov["tramlines"], light=light)
                cls.maps[cond, light] = map_bench.score(m, t)

    def test_the_shadow_is_unknown_and_the_rest_is_read(self):
        for light in map_bench.LIGHTS:
            s = self.maps["shadow_40", light]
            with self.subTest(light=light):
                self.assertGreater(s["shade_low_pct"], 95)
                self.assertLess(s["lit_low_pct"], 10)
                self.assertLess(s["lit_err_pct"], 1)           # 80-90% before: light and shade were the "crops"

    def test_grainy_crop_in_good_light_is_read(self):
        """Two crops 1.6 noise sd apart, so a pixel is often misread, but in the field's own light: how unsure
        each pixel is belongs in p_flat. The first version blanked 93% of CC-2021-GB-0007 for this. The same
        crops at 40% of the light are still unknown."""
        rnd = np.random.default_rng(1)
        flat = np.zeros((240, 240), np.float32)
        flat[60:180, 60:180] = 1
        whole = np.ones(flat.shape, bool)
        levels = (34.0, 20.0, 130.0, 100.0)

        def look(light, sd):
            c = light * (20 + 14 * flat) + rnd.normal(0, sd, flat.shape).astype(np.float32)
            a = (c, flat, light * (100 + 30 * flat), whole)
            return (*cropmap.contrast(*a, whole, 34.0, 20.0, 20.0, levels=levels),
                    cropmap.poor_light(whole, *a, 34.0, 20.0, 20.0, levels=levels))
        for light in (1.0, 0.9, 0.4):
            margin, seen, poor = look(light, 14 / 1.6)
            with self.subTest(light=light):
                self.assertAlmostEqual(float(np.median(seen)), light, delta=0.02)
                self.assertLess(float(np.median(margin)), cropmap.MIN_MARGIN)
                self.assertEqual(poor.mean(), 1.0 if light == 0.4 else 0.0)
        # a shadow's soft edge goes with it, though the light there is not far off; the lit side is read
        x = np.arange(240, dtype=np.float32)
        margin, seen, poor = look(1 - 0.6 / (1 + np.exp((120 - x) / 12))[None, :], 2.0)
        edge = (margin < cropmap.MIN_MARGIN) & (seen > cropmap.LIGHT_OFF)
        self.assertGreater(edge.sum(), 100)
        self.assertTrue(poor[edge].all())
        self.assertFalse(poor[:, :60].any())

    def test_nothing_is_low_contrast_without_a_shadow(self):
        for light in map_bench.LIGHTS:
            self.assertEqual(self.maps["typical", light]["unknown_pct"]["low contrast"], 0.0)
            self.assertNotIn("shade_read_pct", self.maps["typical", light])


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class LocalLight(unittest.TestCase):
    """Local light follows the light, not the crop, where only one crop is near by."""
    def test_open_field_past_a_thin_ring_is_not_read_as_flattened(self):
        """CC-2021-GB-0017's fault: faint, grainy crop, and nothing but field past the ring."""
        maps, t = map_bench.stage_a(map_bench.scene(designs.by_name()["thin_outer_ring"], "faint", 1))
        s = {light: map_bench.score(m, t) for light, m in maps.items()}
        self.assertLess(s["local"]["open_err_pct"], 1)                              # 28 before
        self.assertLess(s["local"]["astray_pct"], 1)                                # 24 before
        self.assertLess(s["local"]["uncertain_pct"], s["field"]["uncertain_pct"])   # 44 before, against 15

    def test_grain_alone_does_not_move_the_levels(self):
        """Two crops 4 sd apart, one patch of flattened crop: far from it the flattened level stays near the
        field's, in the light found there. (Under 3.5 sd apart it still sinks to the grain's, as it did before.)"""
        rnd = np.random.default_rng(2)
        flat = np.zeros((300, 900), np.float32)
        flat[:, 20:120] = 1
        light = np.linspace(1.0, 1.1, 900, dtype=np.float32)[None, :]
        c = light * (100 + 40 * flat) + rnd.normal(0, 10, flat.shape).astype(np.float32)
        whole = np.ones(flat.shape, bool)
        p, m1, m0, _ = cropmap._em(c, c, c > 120, whole, "local", 40.0)
        far = np.s_[:, 500:]
        self.assertGreater(float(np.median((m1 / light)[far])), 128)                    # 140 in truth; 106 before
        self.assertAlmostEqual(float(np.median((m0 / light)[far])), 100, delta=2)
        self.assertLess(float((p[far] > 0.5).mean()), 0.06)                             # 2% at best; 49% before


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class WholeDesign(unittest.TestCase):
    def test_a_design_with_no_outer_ring_is_covered(self):
        case = designs.by_name()["pictogram"]
        sc = map_bench.scene(case, "clean", 1)
        maps, t = map_bench.stage_a(sc)
        for light, m in maps.items():
            s = map_bench.score(m, t)
            self.assertGreater(s["design_cover_pct"], 99, light)
            self.assertLess(s["err_pct"], 1, light)
            self.assertLess(m["roi"].mean(), 0.5, light)         # the design's surroundings, not the whole photo

    def test_a_sunlit_field_is_not_followed_from_a_disc_in_shade(self):
        """At 60% light, flattened crop in shade looks like standing crop in sun: the map must not spread over it."""
        maps, t = map_bench.stage_a(map_bench.scene(designs.by_name()["pictogram"], "shadow_60", 1))
        for light, m in maps.items():
            self.assertTrue(m["info"]["field_reads_flat"], light)
            self.assertTrue((m["roi"] == m["core"]).all(), light)
            self.assertLess(map_bench.score(m, t)["err_pct"], 3, light)     # 87 when it was followed

    def test_a_ringed_design_keeps_its_area(self):
        case, ring = star_ring()
        ov = star_photo()[1]
        m = cropmap.crop_map(ov["image"], ov["frame"], None, ring, ov["tramlines"])
        self.assertTrue((m["roi"] == m["core"]).all())

    def test_unmarked_wheel_tracks(self):
        flat, ppm = np.zeros((400, 400), np.uint8), 10.0
        marked = [((50.0, 0.0), (50.0, 399.0)), ((69.0, 0.0), (69.0, 399.0))]
        flat[:, 200:205] = flat[:, 219:224] = 1                  # an unmarked pair, 1.9 m apart, along the marked one
        flat[:, 320:325] = 1                                     # a line on its own: it may be the design's
        flat[100:105, :] = 1                                     # and one across
        got = cropmap.unmarked_tracks(flat, marked, ppm)
        self.assertGreater(got[150:250, 200:224].sum(), 0.9 * flat[150:250, 200:224].sum())
        self.assertFalse(got[:, 300:].any())
        self.assertFalse(got[:, :150].any())

    def test_tramlines_nobody_marked_are_not_followed(self):
        """CC-2020-GB-0007's fault: pale tramlines, none of them in the trace, led the map out into the field."""
        for cond in map_bench.UNMARKED:
            maps, t = map_bench.stage_a(map_bench.scene(designs.by_name()["thin_outer_ring"], cond, 1))
            for light, m in maps.items():
                with self.subTest(cond=cond, light=light):
                    s = map_bench.score(m, t)
                    self.assertLess(s["astray_pct"], 1)                             # 17 to 18 before
                    self.assertEqual(s["design_cover_pct"], 100)
                    self.assertGreaterEqual(len(m["info"]["field_lines"]), 5)       # the map says what it left

    def test_lines_across_the_field(self):
        """A line right across the photo is the field's; a path that ends, or has crop beside it, is not."""
        ppm, roi, shown = 10.0, np.zeros((600, 800), bool), np.ones((600, 800), bool)
        roi[200:400, 100:300] = True

        def lines(*boxes):
            flat = np.zeros(roi.shape, np.uint8)
            for y0, y1, x0, x1 in boxes:
                flat[y0:y1, x0:x1] = 1
            return cropmap.field_lines(flat, roi, shown, ppm)
        across = (290, 316, 0, 800)
        got = lines(across)
        self.assertEqual(len(got), 1)
        (_, ya), (_, yb) = got[0]
        self.assertAlmostEqual(ya, 302.5, delta=4)
        self.assertAlmostEqual(yb, 302.5, delta=4)
        self.assertEqual(lines((290, 300, 300, 700), (240, 360, 600, 720)), [])     # out to a disc, and no farther
        self.assertEqual(lines((290, 300, 300, 800)), [])                           # out of the photo on one side
        self.assertEqual(lines((240, 390, 0, 800)), [])                             # broad: not a line
        self.assertEqual(lines(), [])

    def test_loose_grain_is_not_a_line(self):
        """Grainy field read as flattened here and there, more of it towards one corner, holds no lines."""
        ppm, roi = 10.0, np.zeros((900, 1200), bool)
        roi[300:600, 400:800] = True
        shown, (Y, X) = np.ones(roi.shape, bool), np.mgrid[:900, :1200]
        for seed in range(3):
            grain = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, roi.shape), (0, 0), 1.5)
            flat = grain / grain.std() > 0.3 + np.hypot(1200 - X, Y) / 300
            with self.subTest(seed=seed):
                self.assertEqual(cropmap.field_lines(flat.astype(np.uint8), roi, shown, ppm), [])

    def test_a_designs_own_path_is_not_a_line_across_the_field(self):
        """Cropped to one disc, a design's paths leave the photo on both sides (pictogram, hard, seed 5)."""
        ppm, roi, shown = 10.0, np.zeros((600, 800), bool), np.ones((600, 800), bool)
        cv2.circle(disc := np.zeros(roi.shape, np.uint8), (400, 300), 60, 1, -1)
        roi[200:400, 300:500] = True

        def lines(flat, tracks=()):
            return cropmap.field_lines(flat, roi, shown, ppm, tracks)

        def across(*ys, slope=0.0):
            flat = disc.copy()
            for y in ys:
                cv2.line(flat, (0, int(y - 400 * slope)), (799, int(y + 399 * slope)), 1, 10)
            return flat
        path = across(300)
        for name, tracks in (("none marked", []), ("marked another way", [((100.0, 0.0), (200.0, 599.0))])):
            with self.subTest(name):
                self.assertEqual(lines(path, tracks), [])
        self.assertEqual(len(lines(path, [((0.0, 100.0), (799.0, 100.0))])), 1)     # runs with a marked tramline
        self.assertEqual(len(lines(across(290, 310))), 2)                           # a wheel track beside it
        self.assertEqual(len(lines(across(300) - disc)), 1)                         # nothing broad for it to lead to
        for slope in (0.0, 0.3, -0.3):                                              # tramlines, whichever way they run
            with self.subTest(slope=slope):
                self.assertEqual(len(lines(across(280, 400, slope=slope))), 2)

    def test_the_marked_circle_stands_in_for_a_lost_ring(self):
        f = {"cx": 400.0, "cy": 300.0, "s": 1.0, "work": 8.0, "A": None, "Ainv": None}
        circle = [[400.0 + 160 * math.cos(a), 300.0 + 160 * math.sin(a)] for a in np.arange(12) * math.pi / 6]
        rec = {"marks": {"circles": [circle]}, "result": {"H": np.eye(3).tolist(), "lens": None}}
        ring = {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": 19.0, "r_out": 20.1}
        disc = {"type": "circle", "cx": 0.0, "cy": 0.0, "r": 4.0}
        self.assertEqual(cropmap.formation_ring(rec, {"design": {"shapes": [disc, ring]}}, f)[0], (19.0, 20.1))
        for shapes in ([disc], []):
            (r_in, r_out), centre = cropmap.formation_ring(rec, {"design": {"shapes": shapes}}, f)
            self.assertAlmostEqual(r_out, 20.0, places=2)
            self.assertAlmostEqual(r_in, 20.0 - cropmap.MARKED_BAND_M, places=2)
            self.assertLess(math.hypot(*centre), 0.01)
        # rough marks, and the ring's edge found in the photo: the edge counts, as in the trace
        rough = [[x * 0.8, y * 0.8] for x, y in circle]
        rec["marks"]["circles"] = [rough]
        rec["result"].update(ring={"found": True, "outline": circle}, circles=[circle[:7]])
        (_, r_out), _ = cropmap.formation_ring(rec, {"design": {"shapes": [disc]}}, f)
        self.assertAlmostEqual(r_out, 20.0, places=2)


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class Report(unittest.TestCase):
    def test_shadows_unscored_and_failed_runs(self):
        base = {"case": "star", "stage": "A", "light": "field", "ok": True, "design_cover_pct": 100.0}
        read = {k: 1.0 for k in ("err_pct", "threshold_err_pct", "confident_wrong_pct", "ece", "area_ratio",
                                 "track_cover_pct")}
        shade = {"shade_read_pct": 97.0, "shade_err_pct": 60.0, "lit_read_pct": 98.0, "lit_err_pct": 0.5}
        md = map_bench.summary_md([
            dict(base, condition="clean", seed=1, **read), dict(base, condition="shadow_40", seed=1, **read, **shade),
            dict(base, condition="shadow_40", seed=2, unknown_low_contrast_pct=95.0),       # nothing left to score
            {"case": "star", "stage": "B", "condition": "hard", "seed": 1, "ok": False, "error": "no ring"}])
        self.assertIn("| A | shadow_40 | field | 2 | 97.0 | 60.00 (1 of 1) | 98.0 | 0.50 (0 of 1) |", md)
        self.assertIn("47.5 / 95.0", md)
        self.assertIn("star/hard/B/1: no ring", md)


@unittest.skipIf(cropmap is None, "needs numpy and OpenCV")
class Seen(unittest.TestCase):
    def test_identity(self):
        m = cropmap.seen(np.eye(3), None, (100, 80), (120, 90))
        self.assertTrue(m[:79, :99].all())
        self.assertFalse(m[:, 100:].any())
        self.assertFalse(m[80:, :].any())

    def test_lens_agrees_with_homography_distort(self):
        lens = {"centre": [50.0, 40.0], "R": 64.0, "k": -0.08}
        H = np.array([[1.1, 0.05, 6.0], [-0.03, 0.95, 4.0], [0.0002, 0.0001, 1.0]])
        m = cropmap.seen(H, lens, (100, 80), (130, 100))
        inv = np.linalg.inv(H)
        for x, y in ((5, 5), (60, 40), (120, 95), (100, 10), (20, 90), (110, 60)):
            q = inv @ np.array([x + 0.5, y + 0.5, 1.0])
            p = hg.distort(lens, (q[0] / q[2], q[1] / q[2]))
            inside = p is not None and 0 <= p[0] - 0.5 < 99 and 0 <= p[1] - 0.5 < 79
            self.assertEqual(bool(m[y, x]), inside, (x, y))


if __name__ == "__main__":
    unittest.main()
