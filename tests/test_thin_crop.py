"""Features only a few pixels wide in the photo (vectorise.thin_crop, thin_arcs, measure_widths), and the
benchmark's ladder of them (offline, synthetic).

The photo: a flattened ring and disc in noisy standing crop at 10 px a metre, blurred as a lens and JPEG
blur it, with lines of known width drawn at a fraction of a pixel. Lines the photo shows must be kept
where they are, at their own width, with their breaks; what is no made line (a wandering trampled path,
wheel tracks, streaks in the crop, a shadow's edge) must not come out as one.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import designs  # noqa: E402
from geometry import shapes as shp, trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from benchmark import render, run
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = render = run = None

N, PPM = 600, 10.0
F = {"cx": 300.0 * 8 / PPM, "cy": 300.0 * 8 / PPM, "s": 8 / PPM, "work": 8.0, "A": None, "Ainv": None}
RING, DISC = (24.0, 25.0), 5.0
BLUR = 0.8                               # the photo's blur, sd in px: a hair shows 1.9 px wide, half way up
SOFT = lambda d: 0.5 * (1 + np.vectorize(math.erf)(d / (BLUR * 2 ** 0.5)))  # noqa: E731  (a blurred edge)


def grid():
    x, y = np.meshgrid(np.arange(N, dtype=float), np.arange(N, dtype=float))
    cx, cy = trace.to_px(F, (0, 0))
    return (x - cx) / PPM, -(y - cy) / PPM


def band(d, width):
    """How flattened the crop looks where d (m) is the distance from a line's middle."""
    near = np.abs(d) * PPM < width * PPM / 2 + 5
    out = np.zeros(d.shape)
    out[near] = SOFT((width / 2 - np.abs(d[near])) * PPM) * SOFT((width / 2 + np.abs(d[near])) * PPM)
    return out


def segment(p, q, width):
    X, Y = grid()
    p, q = np.array(p, float), np.array(q, float)
    L = np.hypot(*(q - p))
    u = (q - p) / L
    along = (X - p[0]) * u[0] + (Y - p[1]) * u[1]
    return band((Y - p[1]) * u[0] - (X - p[0]) * u[1], width) * ((along > 0) & (along < L))


def polyline(points, width):
    out = np.zeros((N, N))
    for p, q in zip(points, points[1:]):
        out = np.maximum(out, segment(p, q, width))
    return out


def base():
    X, Y = grid()
    r = np.hypot(X, Y)
    return np.maximum(band(r - sum(RING) / 2, RING[1] - RING[0]), SOFT((DISC - r) * PPM))


def photo(flat, seed=0, light=1.0, darker=False, noise=5.0):
    """BGR photo of a flattened map (0 to 1): flattened crop 170 bright (or 60, darker), standing 105."""
    rng = np.random.default_rng(seed)
    grey = (105 + ((60 if darker else 170) - 105) * flat) * light
    img = np.stack([grey * 0.9, grey * 1.05, grey * 1.05], -1) + rng.normal(0, noise, (N, N, 3))
    return np.clip(img, 0, 255).astype(np.uint8)


def trace_of(flat, tram=(), **kw):
    return vz.vectorise(photo(flat, **kw), F, None, RING, list(tram))


def flat_at(res, p):
    m = vz.paint(res["shapes"], F, (N, N))
    x, y = (int(round(v)) for v in trace.to_px(F, p))
    return int(m[y, x])


def shown(res, points):
    return float(np.mean([flat_at(res, p) for p in points]))


def spoke(deg, r):
    return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinFeaturesKept(unittest.TestCase):
    """The map's cleaning opens it by 3 px and drops pieces under 1 m2: these are what it took out."""

    @classmethod
    def setUpClass(cls):
        flat = base()
        cls.widths = {20: 0.24, 80: 0.3, 140: 0.4, 200: 0.6, 260: 0.1}
        for deg, w in cls.widths.items():
            flat = np.maximum(flat, segment(spoke(deg, 4.9), spoke(deg, 24.1), w))
        X, Y = grid()
        flat = np.maximum(flat, band(np.hypot(X, Y) - 21.0, 0.24) * (np.abs(np.degrees(np.arctan2(Y, X)) + 50) > 10))
        cls.res = trace_of(flat)
        shp.validate({"formation_id": "CC-2099-GB-0001", "units": "m", "shapes": cls.res["shapes"]})

    def path(self, deg):
        def off(s):
            return max(abs(math.sin(math.atan2(p[1], p[0]) - math.radians(deg))) + (p[0] * spoke(deg, 1)[0]
                       + p[1] * spoke(deg, 1)[1] < 0) for p in s["points"])
        return [s for s in self.res["shapes"] if s["type"] == "path" and off(s) < 0.03]

    def test_every_spoke_is_kept_whole(self):
        for deg in self.widths:
            self.assertGreater(shown(self.res, [spoke(deg, r) for r in np.arange(5.5, 23.8, 0.2)
                                                if abs(r - 21) > 0.5]), 0.95, f"spoke at {deg}")
            if self.widths[deg] * PPM > 2:      # the hair comes in two touching pieces, cut where the thin ring crosses
                self.assertEqual(len(self.path(deg)), 1, f"spoke at {deg} in pieces")

    def test_their_own_widths(self):
        for deg, w in self.widths.items():
            s = max(self.path(deg), key=lambda s: math.dist(*s["points"]))
            if w * PPM < 2:             # 1 px wide in a photo that shows a hair 1.9 px wide
                self.assertTrue(s.get("width_uncertain"), s)
                self.assertGreaterEqual(s["width"], w)
            else:
                self.assertNotIn("width_uncertain", s, f"{w} m")
                self.assertAlmostEqual(s["width"], w, delta=0.05)

    def test_thin_ring_kept_with_its_gap(self):
        on = [spoke(a, 21.0) for a in range(0, 360, 2) if not 295 < a < 325 and min(abs(a - d) for d in self.widths) > 3]
        self.assertGreater(shown(self.res, on), 0.95)
        self.assertEqual(shown(self.res, [spoke(a, 21.0) for a in range(303, 318)]), 0.0)

    def test_nothing_else_added(self):
        X, Y = grid()
        r = np.hypot(X, Y)
        m = vz.paint(self.res["shapes"], F, (N, N)) > 0
        clear = (r > DISC + 0.4) & (r < 23.6) & (np.abs(r - 21) > 0.4)
        for deg in self.widths:
            along = X * spoke(deg, 1)[0] + Y * spoke(deg, 1)[1]
            clear &= (np.abs(Y * spoke(deg, 1)[0] - X * spoke(deg, 1)[1]) > 0.6) | (along < 0)
        self.assertEqual(int((m & clear).sum()), 0)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinCurvesAndLight(unittest.TestCase):
    def test_a_thin_curve_is_one_arc(self):
        X, Y = grid()
        c, r = (17.0, 0.0), 20.0                    # from the ring to the disc
        d = np.hypot(X - c[0], Y - c[1])
        inside = (np.hypot(X, Y) < 24.2) & (np.hypot(X, Y) > 4.8) & (Y > 0)
        res = trace_of(np.maximum(base(), band(d - r, 0.3) * inside))
        arcs = [s for s in res["shapes"] if s["type"] == "arc"]
        self.assertEqual(len(arcs), 1, [s["type"] for s in res["shapes"]])
        self.assertLess(math.dist((arcs[0]["cx"], arcs[0]["cy"]), c), 0.3)
        self.assertAlmostEqual((arcs[0]["r_in"] + arcs[0]["r_out"]) / 2, r, delta=0.3)
        self.assertAlmostEqual(arcs[0]["r_out"] - arcs[0]["r_in"], 0.3, delta=0.05)
        self.assertFalse([s for s in res["shapes"] if s["type"] == "path"], "drawn as straight pieces too")

    def test_in_a_shadow_and_where_flattened_crop_is_darker(self):
        line = segment(spoke(20, 4.9), spoke(20, 24.1), 0.24)
        X, _ = grid()
        shade = 1 - 0.35 / (1 + np.exp(-(X - 14) * 4))        # the line runs into a shadow with a sharpish edge
        for kw in ({"light": shade}, {"darker": True}):
            res = trace_of(np.maximum(base(), line), **kw)
            self.assertGreater(shown(res, [spoke(20, r) for r in np.arange(5.5, 23.8, 0.2)]), 0.9, list(kw))

    def test_a_shadows_edge_is_no_line(self):
        X, _ = grid()
        light = 1 - 0.35 / (1 + np.exp(-(X - 10) * 6))
        got = []
        real = vz.thin_crop
        try:
            vz.thin_crop = lambda *a: got.append(real(*a)) or got[-1]
            trace_of(base(), light=light)
        finally:
            vz.thin_crop = real
        added = got[0][1] > 0                           # the ring itself, where the threshold lost it in the shade
        self.assertEqual(int((added & (base() < 0.05)).sum()), 0)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class NothingInvented(unittest.TestCase):
    """What stands out as a thin line and is not a made one."""

    def added(self, flat, tram=(), **kw):
        return trace_of(flat, tram, **kw)["info"]["thin_crop"]["added_px"]

    def test_a_wandering_path(self):
        rng = np.random.default_rng(5)
        p, pts = np.array([-20.0, 9.0]), []
        while p[0] < 20:
            pts.append(tuple(p))
            p = p + [0.8, 0] + rng.normal(0, 0.5, 2)
        line = polyline(pts, 0.25)
        self.assertLess(self.added(np.maximum(base(), line)), 0.12 * (line > 0.5).sum())

    def test_bright_wheel_tracks(self):
        tracks = np.zeros((N, N))
        for off in (-0.95, 0.95):
            tracks = np.maximum(tracks, segment((-29, 12 + off), (29, 12 + off), 0.25))
        marked = {"id": "tramline1", "type": "path", "points": [[-29.0, 12.0], [29.0, 12.0]], "width": 0.25}
        beside = dict(marked, points=[[-29.0, -12.0], [29.0, -12.0]])
        both = np.maximum(tracks, tracks[::-1])
        self.assertGreater((tracks > 0.5).sum(), 1000)
        self.assertEqual(self.added(np.maximum(base(), tracks), [marked]), 0, "a marked tramline's tracks")
        self.assertEqual(self.added(np.maximum(base(), both), [beside]), 0, "a tramline nobody marked")

    def test_streaky_crop(self):
        """Streaks as long and as strong as a thin path: the crop has as many dark ones as bright ones."""
        rng = np.random.default_rng(2)
        k = np.zeros((61, 61), np.float32)
        yy, xx = np.mgrid[:61, :61] - 30
        k = np.exp(-0.5 * ((0.8 * xx + 0.6 * yy) / 14.0) ** 2 - 0.5 * ((0.8 * yy - 0.6 * xx) / 1.2) ** 2)
        s = cv2.filter2D(rng.normal(0, 1, (N, N)).astype(np.float32), -1, (k / np.sqrt((k ** 2).sum())).astype(np.float32))
        self.assertEqual(self.added(base(), light=1 + 0.12 * s), 0)
        # crop is drilled along its tramlines: streaks that way must not escape the comparison
        n = np.array([0.6, 0.8])                    # the streaks run along (0.8, -0.6) on the ground
        line = [[float(v) for v in 12 * n + k * np.array([0.8, -0.6])] for k in (-27, 27)]
        tram = {"id": "tramline1", "type": "path", "points": line, "width": 0.25}
        self.assertEqual(self.added(base(), [tram], light=1 + 0.12 * s), 0)

    def test_nothing_looked_for_where_brightness_cannot_tell(self):
        flat = np.zeros((N, N), np.uint8)
        flat[100:200, 100:200] = 1
        rng = np.random.default_rng(1)
        bright = (120 + rng.normal(0, 5, (N, N))).astype(np.float32)
        out, added, lines, _, info = vz.thin_crop(flat, flat, bright, np.ones((N, N), bool), [], [], PPM)
        self.assertEqual((int(added.sum()), len(lines), int((out != flat).sum())), (0, 0, 0))
        self.assertIn("not looked for", info["thin_crop"])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class Widths(unittest.TestCase):
    def test_blur_taken_off_or_the_width_not_told(self):
        blur = 2.355 * BLUR
        for w in (3.0, 4.0, 6.0):
            x = np.arange(-8, 8, 0.01)
            v = SOFT(w / 2 - x) * SOFT(w / 2 + x)
            seen = float((v > v.max() / 2).sum()) * 0.01
            self.assertAlmostEqual(vz.unblurred(seen, blur), w, delta=0.1)
        self.assertIsNone(vz.unblurred(1.05 * blur, blur))
        self.assertIsNone(vz.unblurred(4.0, None))

    def measured(self, width, map_width, clump, seed=0):
        """One straight path measured in a photo whose crop comes in clumps 0.3 m or so across, clump (sd, grey
        levels) strong; the path itself is 65 levels brighter than the crop."""
        flat = segment((-20.0, 0.0), (20.0, 0.0), width)
        rng = np.random.default_rng(seed)
        grain = cv2.GaussianBlur(rng.normal(0, 1, (N, N)), (0, 0), 1.2)
        bright = (105 + 65 * flat + clump * grain / grain.std()).astype(np.float32)
        s = {"type": "path", "points": [[-19.0, 0.0], [19.0, 0.0]], "width": map_width}
        vz.measure_widths([s], F, bright, 2.355 * BLUR, PPM)
        return s

    def test_coarse_crop_does_not_pass_a_clump_off_as_the_path(self):
        for seed in range(6):
            s = self.measured(0.9, 0.8, clump=60, seed=seed)
            self.assertTrue(s.get("width_uncertain") or abs(s["width"] - 0.9) < 0.27, s)
            if s.get("width_uncertain"):
                self.assertEqual(s["width"], 0.8)          # the map's own, untouched

    def test_ordinary_grain_still_gives_a_width(self):
        for seed in range(6):
            s = self.measured(0.6, 0.85, clump=8, seed=seed)
            self.assertNotIn("width_uncertain", s)
            self.assertAlmostEqual(s["width"], 0.6, delta=0.06)

    def test_the_photos_blur(self):
        got = vz.photo_blur((base() > 0.5).astype(np.uint8), photo(base()).astype(np.float32).mean(2), PPM)
        self.assertAlmostEqual(got, 2.355 * BLUR, delta=0.5)

    def test_grain_level(self):
        self.assertEqual(vz._above_chance([(50, 9.0), (40, 7.0)], []), 0.0)
        self.assertAlmostEqual(vz._above_chance([(50, 9.0), (40, 7.0)], [(45, 6.5)]), vz.THIN_MARGIN * 6.5)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class CopiesShareAMeasuredWidth(unittest.TestCase):
    """The idealised layer paints in a spoke the design lacks; the width read there, from standing crop, must
    not become every spoke's (found on spokes_one_missing: twelve spokes of 0.23 m for eleven of 0.6 m)."""

    def spokes(self, odd):
        out = []
        for k in range(6):
            c, s = math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))
            out.append({"type": "path", "points": [[5 * c, 5 * s], [20 * c, 20 * s]], "width": 0.6 + 0.01 * (k % 3)})
        out[4].update(odd)
        return out

    def test_the_odd_copy_does_not_stand_for_the_rest(self):
        for odd in ({"width": 0.23, "width_uncertain": True}, {"width": 0.23}):
            sh = self.spokes(odd)
            # a map that would rather have them narrow
            vz.replicate(sh, (0.0, 0.0), 6, score=lambda q: sum(s["width"] for s in q))
            for s in sh:
                self.assertAlmostEqual(s["width"], 0.61, delta=0.011)
                self.assertNotIn("width_uncertain", s)

    def test_no_copy_told_none_told(self):
        sh = [dict(s, width=0.2, width_uncertain=True) for s in self.spokes({})]
        vz.replicate(sh, (0.0, 0.0), 6)
        self.assertTrue(all(s["width_uncertain"] and s["width"] == 0.2 for s in sh))

    def test_thin_arcs(self):
        arcs = [{"type": "arc", "cx": 0.0, "cy": 0.0, "r_in": 9.8, "r_out": 10.2, "a0": 120.0 * k, "a1": 120.0 * k + 40}
                for k in range(3)]
        arcs[1].update(r_in=9.95, r_out=10.05, width_uncertain=True)
        self.assertEqual(vz.exact_arcs(arcs, (0.0, 0.0), 3), 3)
        for s in arcs:
            self.assertAlmostEqual(s["r_out"] - s["r_in"], 0.4, delta=0.002)
            self.assertNotIn("width_uncertain", s)


class Ladder(unittest.TestCase):
    def test_kept_apart_from_the_suite(self):
        names = {c["name"] for c in designs.library()}
        self.assertEqual(len(names), 20)
        self.assertFalse(names & {c["name"] for c in designs.thin_widths()})
        for c in designs.thin_widths():
            shp.validate(c["design"])
            self.assertEqual({t["width"] for t in c["thin"]}, set(designs.THIN_LADDER))
            self.assertIs(type(designs.by_name()[c["name"]]), dict)

    @unittest.skipIf(run is None, "needs numpy and OpenCV (the tracing environment)")
    def test_the_truth_is_shown_whole_and_a_lost_or_stray_line_is_counted(self):
        case = designs.by_name()["thin_paths"]
        sc = render.scene(case, "hard", 1)
        true = case["design"]["shapes"]
        same = lambda X, Y: (np.asarray(X, float), np.asarray(Y, float))  # noqa: E731
        sc["to_photo"] = lambda X, Y: (7.0 * X, -7.0 * Y)
        for t in run.thin_features(sc, true, same):
            self.assertEqual(t["shown"], 1.0)
            self.assertAlmostEqual(t["width_m"], t["true_m"], delta=0.1)
            self.assertEqual(t["width_known"], 1.0)
        got = run.stray(sc, true, same)
        self.assertEqual((got["stray_m2"], got["lost_m2"]), (0.0, 0.0))
        extra = [designs.path([designs.polar(8, 20), designs.polar(26, 20)], 0.3)]
        fewer = [dict(s, width_uncertain=True) if i == 3 else s for i, s in enumerate(true) if i != 2]
        got = run.stray(sc, fewer + extra, same)
        self.assertGreater(got["stray_m2"], 3.0)        # 18 m of a line 0.3 m wide: score.py counts none of it
        self.assertGreater(got["lost_m2"], 5.0)
        rows = {t["shape"]: t for t in run.thin_features(sc, fewer + extra, same)}
        self.assertEqual((rows[2]["shown"], rows[2]["width_m"]), (0.0, None))
        self.assertEqual(rows[3]["width_known"], 0.0)

    @unittest.skipIf(run is None, "needs numpy and OpenCV (the tracing environment)")
    def test_the_report_counts_stray_lost_and_unknown_widths(self):
        t = {"photo_px": [1.5, 2.0], "true_m": 0.24, "gap_m": 0.5, "off_m": 0.0, "type": "path"}
        thin = [dict(t, shape=2, width=0.2, shown=1.0, width_m=0.4, width_known=0.0),
                dict(t, shape=3, width=0.2, shown=0.0, width_m=None, width_known=None),
                dict(t, shape=4, width=0.3, shown=0.9, width_m=0.21, width_known=1.0)]
        layer = {"stray_m2": 3.0, "stray_on_tracks_m2": 1.0, "damage_m2": 2.0, "lost_m2": 4.0, "thin": thin}
        rs = [{"case": "thin_paths", "stage": "B", "condition": "hard", "seed": k, "ok": True, "layers": {"measured": layer}}
              for k in (1, 2)]
        self.assertIn("| B | hard | measured | 2 | 6.0 | 2.0 | 3.0 (thin_paths, seed 1) | 4.0 | 8.0 |", run.stray_md(rs))
        got = run.thin_md(rs)
        self.assertIn("| B | hard | 0.2 | 1.5 to 2.0 | 2 of 4 | 50% | 0.5 | – | 2 of 2 |", got)
        self.assertIn("| B | hard | 0.3 | 1.5 to 2.0 | 2 of 2 | 90% | 0.5 | -0.03 | 0 of 2 |", got)
        self.assertEqual(run.stray_md([dict(rs[0], layers={"measured": {}})]), [])


if __name__ == "__main__":
    unittest.main()
