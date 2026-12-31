"""The mask-first vectoriser on a synthetic photo with known geometry (offline).

The photo: a flattened ring, a flattened disc with a standing C cut into it and a flattened disc at
its centre, a square key shape (a flattened path round a square) between disc and ring, field noise
and uneven light, and a tramline's two wheel tracks running straight through: bright in standing
crop, dark in flattened. The vector must give back the circles and the key, leave the tracks out,
and agree with the true map almost everywhere. Squashing the photo 1.5% must be found and undone.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_vectorise
"""

import math
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import shapes as shp, trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

N, K = 800, 10.0                       # photo px, px per metre
F = {"cx": 400.0 * 8 / K, "cy": 400.0 * 8 / K, "s": 8 / K, "work": 8.0, "A": None, "Ainv": None}
RING = (24.0, 25.0)
KEY = [(15.5, -2.0), (19.5, -2.0), (19.5, 2.0), (15.5, 2.0)]        # outer square of the key path
KEY_IN = [(17.0, -0.5), (18.0, -0.5), (18.0, 0.5), (17.0, 0.5)]  # bars 1.5 m wide: clearly wider than a path
                                        # (vectorise.THIN_M, 1.3 m), so the outline's corners are what is tested
TRACK_Y = -5.0                          # the tramline's midline; tracks 0.9 m either side
TRAM = [{"id": "tramline1", "type": "path", "points": [[-40.0, TRACK_Y], [40.0, TRACK_Y]], "width": 0.25}]


def truth_mask(f=F):
    """The true flattened map, 1 flattened, drawn at 4x subpixel precision."""
    m = np.zeros((N, N), np.uint8)
    P = lambda p: tuple(int(round(v * 16)) for v in trace.to_px(f, p))  # noqa: E731
    R = lambda r: int(round(r * K * 16))  # noqa: E731
    cv2.circle(m, P((0, 0)), R(RING[1]), 1, -1, cv2.LINE_8, 4)
    cv2.circle(m, P((0, 0)), R(RING[0]), 0, -1, cv2.LINE_8, 4)
    cv2.circle(m, P((0, 0)), R(14.0), 1, -1, cv2.LINE_8, 4)
    c = np.zeros_like(m)                                     # the standing C: 7-10 m, open on the right
    cv2.circle(c, P((0, 0)), R(10.0), 1, -1, cv2.LINE_8, 4)
    cv2.circle(c, P((0, 0)), R(7.0), 0, -1, cv2.LINE_8, 4)
    yy, xx = np.mgrid[:N, :N]
    cx, cy = trace.to_px(f, (0, 0))
    ang = np.degrees(np.arctan2(-(yy - cy), xx - cx))
    c[np.abs(ang) < 50] = 0
    m[c > 0] = 0
    cv2.fillPoly(m, [np.array([P(p) for p in KEY])], 1, cv2.LINE_8, 4)
    cv2.fillPoly(m, [np.array([P(p) for p in KEY_IN])], 0, cv2.LINE_8, 4)
    return m


def photo(m, f=F, seed=0):
    rng = np.random.default_rng(seed)
    flat, standing = np.array([110, 190, 200.0]), np.array([50, 115, 95.0])     # BGR
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)[..., None]
    img = standing * (1 - soft) + flat * soft
    track = np.zeros((N, N), np.uint8)                       # wheel tracks: lighter in standing, darker in flat
    for dy in (-0.9, 0.9):
        a, b = trace.to_px(f, (-40, TRACK_Y + dy)), trace.to_px(f, (40, TRACK_Y + dy))
        cv2.line(track, tuple(int(v) for v in a), tuple(int(v) for v in b), 1, 4)
    t = track.astype(bool)
    img[t & (m == 0)] = (img[t & (m == 0)] * 0.4 + flat * 0.6)
    img[t & (m == 1)] = (img[t & (m == 1)] * 0.6 + standing * 0.4)
    img += rng.normal(0, 14, (N, N, 3))
    img += cv2.GaussianBlur(rng.normal(0, 30, (N, N)).astype(np.float32), (0, 0), 10)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def raster(shapes, f):
    """The vector drawn back as a map, in order: flattened shapes add, standing ones cut out."""
    m = np.zeros((N, N), np.uint8)
    for s in shapes:
        v = 1 if s.get("fill", "flat") == "flat" else 0
        if s["type"] in ("circle", "ring", "polygon"):
            pts = shp.outline(s, 0.1) if s["type"] == "polygon" and s.get("mids") else None
            if s["type"] == "polygon":
                poly = np.array([trace.to_px(f, p) for p in (pts or s["points"])]) * 16
                cv2.fillPoly(m, [np.round(poly).astype(np.int32)], v, cv2.LINE_8, 4)
            else:
                ring = np.array([trace.to_px(f, (s["cx"] + r * math.cos(a), s["cy"] + r * math.sin(a)))
                                 for r in [s.get("r", s.get("r_out"))] for a in np.linspace(0, 2 * math.pi, 400)]) * 16
                cv2.fillPoly(m, [np.round(ring).astype(np.int32)], v, cv2.LINE_8, 4)
                if s["type"] == "ring":
                    hole = np.array([trace.to_px(f, (s["cx"] + s["r_in"] * math.cos(a), s["cy"] + s["r_in"] * math.sin(a)))
                                     for a in np.linspace(0, 2 * math.pi, 400)]) * 16
                    cv2.fillPoly(m, [np.round(hole).astype(np.int32)], 0, cv2.LINE_8, 4)
    return m


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class Vectorise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.truth = truth_mask()
        cls.res = vz.vectorise(photo(cls.truth), F, None, RING, TRAM)
        shp.validate({"formation_id": "CC-2099-GB-0001", "units": "m", "shapes": cls.res["shapes"],
                      "tramlines": cls.res["tramlines"]})

    def inside(self):
        yy, xx = np.mgrid[:N, :N]
        return np.hypot(xx - 400, yy - 400) < RING[1] * K * 1.02

    def test_circles(self):
        got = self.res["info"]["circles"]
        for r in (25.0, 24.0, 14.0, 10.0, 7.0):
            self.assertLess(min(abs(g - r) for g in got), 0.15, f"{r} m not among {got}")
        rings = [s for s in self.res["shapes"] if s["type"] == "ring"]
        self.assertTrue(any(abs(s["r_out"] - 25) < 0.15 and abs(s["r_in"] - 24) < 0.15 for s in rings))

    def test_agrees_with_the_true_map(self):
        got = raster(self.res["shapes"], F)
        wrong = ((got != self.truth) & self.inside()).sum() / self.inside().sum()
        self.assertLess(wrong, 0.02)

    def test_tracks_left_out(self):
        got = raster(self.res["shapes"], F)
        for dy in (-0.9, 0.9):           # along the tracks, between ring and disc (standing crop)
            for x in (-20.0, -17.0, 17.0, 20.0):
                if 15.5 <= abs(x) <= 19.5:
                    continue
                px = [int(round(v)) for v in trace.to_px(F, (x, TRACK_Y + dy))]
                self.assertEqual(got[px[1], px[0]], 0, f"track at {x}, {TRACK_Y + dy} drawn as design")

    def test_key_corners(self):
        polys = [s for s in self.res["shapes"] if s["type"] == "polygon" and s["fill"] == "flat"
                 and all(15 < p[0] < 20 for p in s["points"])]
        self.assertEqual(len(polys), 1)
        for p in KEY:
            self.assertLess(min(math.dist(p, q) for q in polys[0]["points"]), 0.25)
        holes = [s for s in self.res["shapes"] if s["type"] == "polygon" and s["fill"] == "standing"
                 and all(16 < p[0] < 19 for p in s["points"])]
        self.assertEqual(len(holes), 1)

    def test_squashed_photo_made_round(self):
        A = np.array([[1.0, 0, 0], [0, 0.985, 400 * 0.015]])     # 1.5% shorter top to bottom, about the centre
        img = cv2.warpAffine(photo(self.truth, seed=1), A, (N, N), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        res = vz.vectorise(img, F, None, RING, TRAM)
        self.assertAlmostEqual(res["info"]["out_of_round_pct"], 1.52, delta=0.3)
        self.assertIsNotNone(res["round_affine"])
        for r in (25.0, 14.0, 10.0):
            self.assertLess(min(abs(g - r) for g in res["info"]["circles"]), 0.25)
        f = dict(F, A=res["round_affine"], Ainv=trace.affine_inverse(res["round_affine"]))
        got = raster(res["shapes"], f)                         # drawn back onto the squashed photo
        want = cv2.warpAffine(self.truth, A, (N, N), flags=cv2.INTER_NEAREST)
        wrong = ((got != want) & self.inside()).sum() / self.inside().sum()
        self.assertLess(wrong, 0.03)


@unittest.skipIf(vz is None, "needs numpy and OpenCV")
class Extent(unittest.TestCase):
    """Parts outside the main ring: read only within an outline marked round the whole design."""
    OUT = [(-31.0, 8.0, 3.0), (31.0, 8.0, 2.5)]              # two discs clear of the ring (x, y, r)

    @classmethod
    def setUpClass(cls):
        m = truth_mask()
        for x, y, r in cls.OUT:
            c = tuple(int(round(v * 16)) for v in trace.to_px(F, (x, y)))
            cv2.circle(m, c, int(round(r * K * 16)), 1, -1, cv2.LINE_8, 4)
        box = [trace.to_px(F, q) for q in ((-36, 20), (0, 28), (36, 20), (36, -20), (0, -28), (-36, -20))]
        img = photo(m)
        cls.without = vz.vectorise(img, F, None, RING, TRAM)
        cls.within = vz.vectorise(img, F, None, RING, TRAM, extent=box)
        cls.bare = vz.vectorise(photo(truth_mask()), F, None, RING, TRAM, extent=box)

    def discs(self, res):
        return [s for s in res["shapes"] if s["type"] == "circle" and math.hypot(s["cx"], s["cy"]) > 26]

    def test_discs_outside_found_in_the_extent(self):
        got = self.discs(self.within)
        self.assertEqual(len(got), 2)
        for x, y, r in self.OUT:
            near = min(got, key=lambda s: math.dist((s["cx"], s["cy"]), (x, y)))
            self.assertLess(math.dist((near["cx"], near["cy"]), (x, y)), 0.15)
            self.assertAlmostEqual(near["r"], r, delta=0.15)
        self.assertAlmostEqual(self.within["info"]["beyond_ring"]["reach_m"], 35, delta=0.5)

    def test_nothing_read_outside_without_one(self):
        self.assertEqual(self.discs(self.without), [])
        self.assertNotIn("beyond_ring", self.without["info"])

    def test_bare_field_stays_bare(self):
        """Nothing outside the ring, a wheel track and uneven light there: nothing is drawn there."""
        drawn = vz.paint(self.bare["shapes"], F, (N, N)).astype(bool)
        yy, xx = np.mgrid[:N, :N]
        cx, cy = trace.to_px(F, (0, 0))
        self.assertEqual(int((drawn & (np.hypot(xx - cx, yy - cy) > 26.5 * K)).sum()), 0)


class Frame(unittest.TestCase):
    def test_round_trip_with_rounding(self):
        A = [[1.01, 0.002, -3.0], [0.002, 0.99, 2.5]]
        f = dict(F, A=A, Ainv=trace.affine_inverse(A))
        for p in ((0, 0), (12.5, -3.25), (-30, 28)):
            self.assertEqual(trace.to_m(f, trace.to_px(f, p)), [round(p[0], 3), round(p[1], 3)])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class Order(unittest.TestCase):
    """Circles inside an area traced after them are drawn after it, not painted out by it."""

    def test_inner_circles_drawn_over_the_area_round_them(self):
        f = dict(F)
        hw = (N, N)
        square = {"type": "polygon", "points": [[-12.0, -12.0], [12.0, -12.0], [12.0, 12.0], [-12.0, 12.0]],
                  "fill": "standing"}
        ring = {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": 6.0, "r_out": 8.0}
        disc = {"type": "circle", "cx": 0.0, "cy": 0.0, "r": 3.0, "fill": "flat"}
        outer = {"type": "circle", "cx": 0.0, "cy": 0.0, "r": 20.0, "fill": "flat"}
        truth = vz.paint([outer, square, ring, disc], f, hw)
        ppm, C = trace.px_per_m(f), trace.to_px(f, (0, 0))
        shapes, moved = vz.repaint_covered([outer, ring, disc, square], f, truth, C, 21 * ppm)
        self.assertEqual(moved, 2)
        self.assertEqual([s["type"] for s in shapes], ["circle", "polygon", "ring", "circle"])
        self.assertEqual(int((vz.paint(shapes, f, hw) != truth).sum()), 0)

    def test_nothing_moved_when_the_order_is_right(self):
        f = dict(F)
        outer = {"type": "circle", "cx": 0.0, "cy": 0.0, "r": 20.0, "fill": "flat"}
        disc = {"type": "circle", "cx": 0.0, "cy": 0.0, "r": 3.0, "fill": "standing"}
        truth = vz.paint([outer, disc], f, (N, N))
        shapes, moved = vz.repaint_covered([outer, disc], f, truth, trace.to_px(f, (0, 0)), 21 * trace.px_per_m(f))
        self.assertEqual(moved, 0)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class CurveInAnArea(unittest.TestCase):
    """A thin curved path in the standing middle of a wide flattened area that no circle tells: drawn over that middle, not painted out
    by it (an arm of CC-2021-GB-0009 was)."""

    def test_curve_is_seen(self):
        m = np.zeros((N, N), np.uint8)
        P = lambda p: tuple(int(round(v * 16)) for v in trace.to_px(F, p))  # noqa: E731
        for r, v in ((RING[1], 1), (RING[0], 0)):
            cv2.circle(m, P((0, 0)), int(r * K * 16), v, -1, cv2.LINE_8, 4)
        for q, v in (([(-18, -13), (16, -15), (19, 9), (-3, 20), (-20, 8)], 1), ([(-14, -9), (12, -11), (14.5, 7), (-3, 15.5), (-16, 6)], 0)):
            cv2.fillPoly(m, [np.array([P(p) for p in q])], v, cv2.LINE_8, 4)
        a = np.radians(np.linspace(25, 155, 100))
        line = np.stack([8 * np.cos(a), 8 * np.sin(a) - 2], 1)
        cv2.polylines(m, [np.array([P(p) for p in line])], False, 1, int(0.9 * K), cv2.LINE_8, 4)
        res = vz.vectorise(photo(m), F, None, RING, TRAM)
        self.assertEqual(res["info"].get("curved_paths"), 1)
        drawn = vz.paint(res["shapes"], F, (N, N))
        at = np.array([trace.to_px(F, p) for p in line[5:-5]]).round().astype(int)
        self.assertGreater(drawn[at[:, 1], at[:, 0]].mean(), 0.95)

    def test_the_search_for_faint_curves_is_not_disturbed(self):
        """Tidied layer: that search goes by chance, so it must be given the same whether curved paths are read or not (loose_curves,
        hard, seed 398: a false curve found by the shifted luck was copied round the design)."""
        m = np.zeros((N, N), np.uint8)
        P = lambda p: tuple(int(round(v * 16)) for v in trace.to_px(F, p))  # noqa: E731
        for r, v in ((RING[1], 1), (RING[0], 0), (4, 1)):
            cv2.circle(m, P((0, 0)), int(r * K * 16), v, -1, cv2.LINE_8, 4)
        for k in range(5):                              # arms that bend, from the disc to the ring
            r = np.linspace(4, RING[0], 80)
            a = 2 * math.pi * k / 5 + (r - 4) * 0.05
            line = np.stack([r * np.cos(a), r * np.sin(a)], 1)
            cv2.polylines(m, [np.array([P(p) for p in line])], False, 1, int(0.9 * K), cv2.LINE_8, 4)
        given, real, read = {}, vz.thin_curves, vz.curved_paths
        for way in ("read", "not read"):
            got = given[way] = []

            def spy(c, flat, painted, *rest, **k):
                got.append((flat.copy(), painted.copy()))
                return real(c, flat, painted, *rest, **k)
            with mock.patch.multiple(vz, thin_curves=spy, curved_paths=read if way == "read" else lambda *a, **k: []):
                res = vz.vectorise(photo(m), F, None, RING, TRAM, idealise=True)
            self.assertTrue(res["info"]["symmetry"]["applied"])
            self.assertEqual(res["info"].get("curved_paths", 0) > 0, way == "read")
        self.assertEqual(len(given["read"]), 2)
        for one, two in zip(given["read"], given["not read"]):
            self.assertTrue((one[0] == two[0]).all() and (one[1] == two[1]).all())


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinRings(unittest.TestCase):
    """A thin ring whose outer edge was found from edge points: its inner edge, broken where paths join it,
    is found about the same centre; a disc far inside it is not taken for part of it."""

    def test_other_edge_of_a_joined_ring(self):
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        flat = np.zeros((N, N), np.uint8)
        c = (int(round(C[0])), int(round(C[1])))
        cv2.circle(flat, c, int(round(21.0 * ppm)), 1, -1)
        cv2.circle(flat, c, int(round(20.0 * ppm)), 0, -1)
        for k in range(24):                 # radial walls from the ring inwards, 0.6 m wide
            a = 2 * math.pi * k / 24
            p = (C[0] + 12 * ppm * math.cos(a), C[1] + 12 * ppm * math.sin(a))
            q = (C[0] + 20.2 * ppm * math.cos(a), C[1] + 20.2 * ppm * math.sin(a))
            cv2.line(flat, tuple(int(round(v)) for v in p), tuple(int(round(v)) for v in q), 1, int(round(0.6 * ppm)))
        cv2.circle(flat, c, int(round(5.0 * ppm)), 1, -1)       # a disc well inside: a circle of its own
        cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        pts = np.concatenate([q[:, 0, :].astype(np.float64) for q in cs])
        tol = lambda r: max(1.2, min(0.012 * r, 0.25 * ppm))  # noqa: E731
        outer = [(C[0], C[1], 21.0 * ppm, 360)]
        added = sorted(float(r) / ppm for _, _, r, _ in vz.concentric_edges(flat, outer, ppm, 25 * ppm, pts, tol))
        self.assertEqual(len(added), 1, added)
        self.assertAlmostEqual(added[0], 20.0, delta=0.25)
        both = outer + vz.concentric_edges(flat, outer, ppm, 25 * ppm, pts, tol)
        kept = vz.choose_circles(flat, both, np.ones_like(flat), ppm)
        self.assertEqual(len(kept), 2)

    @staticmethod
    def TOL(ppm):
        return lambda r: max(1.2, min(0.012 * r, 0.25 * ppm))  # find_circles' own

    def _ring(self, r_in, r_out):
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        flat = np.zeros((N, N), np.uint8)
        c = (int(round(C[0])), int(round(C[1])))
        cv2.circle(flat, c, int(round(r_out * ppm)), 1, -1)
        if r_in:
            cv2.circle(flat, c, int(round(r_in * ppm)), 0, -1)
        return flat, ppm, C

    def _points(self, flat):
        cs, _ = cv2.findContours(flat, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        pts = vz.edge_out(flat)(np.concatenate([q[:, 0, :] for q in cs]))
        return pts, vz.mask_normals(flat)(pts)

    def test_a_circle_down_the_middle_is_split(self):
        """A circle down the middle of a ring 0.5 m wide, its centre 0.2 m off, takes the inner edge on
        one side and the outer on the other: its points are split into the ring's two edges."""
        flat, ppm, C = self._ring(20.0, 20.5)
        pts, nrm = self._points(flat)
        cx, cy, r = C[0] + 0.2 * ppm, C[1], 20.25 * ppm
        inl = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) < 0.25 * ppm
        two = vz.two_edges(pts, nrm, np.ones(len(pts), bool), inl, cx, cy, r, ppm, self.TOL(ppm))
        self.assertIsNotNone(two)
        radii = sorted(e[2] / ppm for e in two)
        self.assertAlmostEqual(radii[0], 20.0, delta=0.1)
        self.assertAlmostEqual(radii[1], 20.5, delta=0.1)
        for ex, ey, _, _ in two:
            self.assertLess(math.hypot(ex - C[0], ey - C[1]), 0.1 * ppm)

    def test_one_edge_is_not_split(self):
        flat, ppm, C = self._ring(0, 20.0)
        pts, nrm = self._points(flat)
        inl = np.abs(np.hypot(pts[:, 0] - C[0], pts[:, 1] - C[1]) - 20.0 * ppm) < 0.25 * ppm
        self.assertIsNone(vz.two_edges(pts, nrm, np.ones(len(pts), bool), inl, C[0], C[1], 20.0 * ppm, ppm, self.TOL(ppm)))

    def test_crop_changing_both_ways_on_one_circle_is_not_split(self):
        """Flattened inside the circle along half of it and outside along the other half: one circle."""
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        yy, xx = np.mgrid[:N, :N]
        d = np.hypot(xx - C[0], yy - C[1])
        flat = (((d < 20.0 * ppm) & (yy < C[1])) | ((d >= 20.0 * ppm) & (d < 23.0 * ppm) & (yy >= C[1]))).astype(np.uint8)
        pts, nrm = self._points(flat)
        inl = np.abs(d[np.clip(np.round(pts[:, 1]).astype(int), 0, N - 1),
                       np.clip(np.round(pts[:, 0]).astype(int), 0, N - 1)] - 20.0 * ppm) < 0.25 * ppm
        self.assertIsNone(vz.two_edges(pts, nrm, np.ones(len(pts), bool), inl, C[0], C[1], 20.0 * ppm, ppm, self.TOL(ppm)))

    def _oval(self, e, gap_deg=0.0):
        """A ring 0.5 m wide about an oval 20.25 m across on average, its radius 20.25 (1 + (e - 1) cos 2t):
        a thin ring as a correction a little off leaves it. A gap gap_deg wide about t = 1 rad."""
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        yy, xx = np.mgrid[:N, :N]
        t = np.arctan2(yy - C[1], xx - C[0])
        mid = lambda a: 20.25 * (1 + (e - 1) * np.cos(2 * a))  # noqa: E731
        flat = (np.abs(np.hypot(xx - C[0], yy - C[1]) / ppm - mid(t)) < 0.25).astype(np.uint8)
        if gap_deg:
            flat[np.abs(np.angle(np.exp(1j * (t - 1.0)))) < math.radians(gap_deg / 2)] = 0
        rings = []
        found = vz.find_circles(flat, ppm, 25 * ppm, rings=rings)
        kept = vz.choose_circles(flat, found, np.ones_like(flat), ppm)
        pairs = vz.thin_ring_pairs(flat, found, kept, ppm, rings)
        return flat, ppm, C, mid, kept, pairs

    def test_round_thin_ring_kept_as_circles(self):
        flat, ppm, C, mid, kept, pairs = self._oval(1.0)
        self.assertEqual(sorted(round(k[2] / ppm, 1) for k in kept), [20.0, 20.5])
        self.assertEqual(pairs, [])

    def test_oval_thin_ring_traced_as_arcs(self):
        """1% out of round: two circles do not explain it and are dropped; it is traced as arcs all the
        way round, each on the ring where it lies."""
        flat, ppm, C, mid, kept, pairs = self._oval(1.01)
        self.assertFalse([k for k in kept if k[2] > 15 * ppm])
        self.assertEqual(len(pairs), 1)
        cx, cy = pairs[0][:2]
        self.assertLess(math.hypot(cx - C[0], cy - C[1]), 0.1 * ppm)
        arcs = vz.ring_arcs(flat, pairs[0], ppm)
        self.assertAlmostEqual(sum(math.degrees(a[5] - a[4]) for a in arcs), 360, delta=1)
        for _, _, ri, ro, t0, t1 in arcs:
            self.assertLessEqual(math.degrees(t1 - t0), vz.RING_ARC_DEG + 0.5)
            m = mid((t0 + t1) / 2)
            self.assertAlmostEqual(ri / ppm, m - 0.25, delta=0.1)
            self.assertAlmostEqual(ro / ppm, m + 0.25, delta=0.1)

    def test_arcs_leave_a_gap_open(self):
        """A 20-degree gap in the ring is left open: no arc runs across it."""
        flat, ppm, C, mid, kept, pairs = self._oval(1.006, gap_deg=20)
        self.assertEqual(len(pairs), 1)
        arcs = vz.ring_arcs(flat, pairs[0], ppm)
        self.assertTrue(arcs)
        cx, cy = pairs[0][:2]
        g = math.atan2(C[1] + 20 * ppm * math.sin(1.0) - cy, C[0] + 20 * ppm * math.cos(1.0) - cx)
        for a in arcs:
            self.assertFalse((g - a[4]) % (2 * math.pi) < a[5] - a[4], a)
        self.assertAlmostEqual(sum(math.degrees(a[5] - a[4]) for a in arcs), 340, delta=4)

    def test_ring_arc_pieces_keep_the_rings_radius(self):
        """A ring piece in metres is about the ring's centre with the ring's radii, however short it is:
        a piece a ray long (a fraction of a degree) included, which has no circle of its own to fit."""
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        M = lambda q: trace.to_m(F, q)  # noqa: E731
        for t0, t1 in ((0.2, 0.2 + math.radians(15)), (2.0, 2.0 + math.radians(0.3)), (4.0, 4.001)):
            s = vz.ring_arc_shape((C[0], C[1], 20.0 * ppm, 20.5 * ppm, t0, t1), M, ppm)
            self.assertAlmostEqual(s["cx"], 0, delta=0.01)
            self.assertAlmostEqual(s["cy"], 0, delta=0.01)
            self.assertAlmostEqual(s["r_in"], 20.0, delta=0.002)
            self.assertAlmostEqual(s["r_out"], 20.5, delta=0.002)
            self.assertAlmostEqual(s["a1"] - s["a0"], math.degrees(t1 - t0), delta=0.02)
            # y is up in metres: the piece's px angles t0..t1 are -t1..-t0 there
            self.assertAlmostEqual((s["a0"] + math.degrees(t1) + 180) % 360, 180, delta=0.05)

    def test_ragged_broken_thin_ring_found(self):
        """Both edges of a ring 0.5 m wide (5 px), its edges ragged by about a pixel and broken in twelve
        places, as a map of real crop is: on every ring drawn and every seed of the search. (The search
        before the edges were told apart found both in 2 of these 12.)"""
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        yy, xx = np.mgrid[:N, :N]
        d, a = np.hypot(xx - C[0], yy - C[1]), np.arctan2(yy - C[1], xx - C[0])
        k = np.arange(1, 25)
        for ring in range(4):
            rng = np.random.default_rng(ring)
            ph = rng.uniform(0, 2 * np.pi, (2, 24))
            amp = 0.06 * ppm / np.sqrt(k)
            wob = [(amp[:, None, None] * np.cos(k[:, None, None] * a[None] + ph[j][:, None, None])).sum(0) for j in (0, 1)]
            m = (d > 20.0 * ppm + wob[0]) & (d < 20.5 * ppm + wob[1])
            for g in range(12):
                a0 = 2 * np.pi * g / 12 + rng.uniform(0, 0.1)
                m &= np.abs(np.angle(np.exp(1j * (a - a0)))) >= 0.03
            flat = m.astype(np.uint8)
            for seed in range(3):
                radii = [r / ppm for _, _, r, _ in vz.find_circles(flat, ppm, 25 * ppm, seed=seed)]
                self.assertTrue(any(abs(r - 20.0) < 0.15 for r in radii), (ring, seed, radii))
                self.assertTrue(any(abs(r - 20.5) < 0.15 for r in radii), (ring, seed, radii))



@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class PlaceEdges(unittest.TestCase):
    """Colour decides the crop, brightness places the edge: a colour map a pixel too wide all round (as
    JPEG's half-resolution colour makes it) is brought back to the true edges, under uneven light too, and
    nothing changes where brightness can't tell the crops apart or away from the colour map's edges."""

    def setUp(self):
        self.ppm = 10.0
        t = np.zeros((300, 300), np.uint8)
        cv2.circle(t, (150, 150), 120, 1, -1)
        cv2.circle(t, (150, 150), 114, 0, -1)          # a ring 0.6 m wide
        cv2.circle(t, (150, 150), 40, 1, -1)           # a disc
        cv2.line(t, (40, 150), (100, 150), 1, 4)       # a thin path
        self.truth = t
        self.wide = cv2.dilate(t, np.ones((3, 3), np.uint8))   # one pixel too wide all round
        self.inside = np.ones_like(t, bool)
        rng = np.random.default_rng(3)
        self.noise = rng.normal(0, 4, t.shape).astype(np.float32)

    def wrong(self, m):
        return int((m != self.truth).sum())

    def test_wide_map_brought_back(self):
        bright = 90 + 60 * self.truth.astype(np.float32) + self.noise
        out, info = vz.place_edges(self.wide, bright, self.inside, self.ppm)
        self.assertLess(self.wrong(out), 0.15 * self.wrong(self.wide), info)
        self.assertLess(info["net_px"], 0)

    def test_under_a_shadow(self):
        light = np.linspace(0.35, 1.0, 300, dtype=np.float32)[None, :]   # dark on the left, bright on the right
        bright = (90 + 60 * self.truth.astype(np.float32)) * light + self.noise
        out, _ = vz.place_edges(self.wide, bright, self.inside, self.ppm)
        self.assertLess(self.wrong(out), 0.15 * self.wrong(self.wide))
        self.assertEqual(out[150, 45], 1)              # the thin path in the shadow is kept

    def test_unchanged_where_brightness_cannot_tell(self):
        bright = 120 + self.noise                      # the crops equally bright (they differ only in hue)
        out, info = vz.place_edges(self.wide, bright, self.inside, self.ppm)
        self.assertEqual(self.wrong(out), self.wrong(self.wide))
        self.assertEqual(info["moved_px"], 0)

    def test_only_near_edges(self):
        m = self.wide.copy()
        m[150, 250] = 1 - m[150, 250]                   # a stray pixel the colour map got wrong, an edge of its own
        m[60:63, 150] = 1 - m[60:63, 150]
        bright = 90 + 60 * self.truth.astype(np.float32) + self.noise
        far = np.zeros_like(m, bool)
        far[self.truth == 0] = True
        far &= cv2.dilate(self.wide, np.ones((7, 7), np.uint8)) == 0
        far &= cv2.dilate((m != self.wide).astype(np.uint8), np.ones((7, 7), np.uint8)) == 0
        out, _ = vz.place_edges(m, bright, self.inside, self.ppm)
        self.assertTrue((out[far] == m[far]).all())


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinPaths(unittest.TestCase):
    """Walls 0.6 m wide between a ring and an inner disc, broken in the map: each comes out as one
    straight path, joined where the photo still shows it and carried on to the ring and disc; a break
    the photo does not show stays; a streak that meets nothing is not a path."""

    def setUp(self):
        self.ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        self.C = np.array(C)
        ppm = self.ppm
        c = np.zeros((N, N), np.float32)            # the map: 100 flattened, 0 standing
        flat = np.zeros((N, N), np.uint8)
        cc = (int(round(C[0])), int(round(C[1])))
        painted = np.zeros((N, N), np.uint8)
        cv2.circle(painted, cc, int(round(25 * ppm)), 1, -1)
        cv2.circle(painted, cc, int(round(24 * ppm)), 0, -1)
        cv2.circle(painted, cc, int(round(6 * ppm)), 1, -1)
        self.walls = []
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.2
            u = np.array([math.cos(a), math.sin(a)])
            p, q = self.C + 6 * ppm * u, self.C + 24 * ppm * u
            self.walls.append((p, q))
            line = np.zeros((N, N), np.uint8)
            cv2.line(line, tuple(int(v) for v in p), tuple(int(v) for v in q), 1, int(round(0.6 * ppm)))
            c[line > 0] = 100
            flat[line > 0] = 1
            # the map loses it in places the photo still shows faintly: near each end (where it meets
            # the ring and disc), and a 1.5 m break in the middle
            for t0, t1, faint in ((6, 7.2, 60), (22.8, 24, 60), (14, 15.5, 60)):
                gap = np.zeros((N, N), np.uint8)
                g0, g1 = self.C + t0 * ppm * u, self.C + t1 * ppm * u
                cv2.line(gap, tuple(int(v) for v in g0), tuple(int(v) for v in g1), 1, int(round(0.6 * ppm)))
                flat[gap > 0] = 0
                c[gap > 0] = faint
        # a wall with a 3 m break the photo does not show: two paths
        a = 2 * math.pi * 0.5 / 6 + 0.2
        u = np.array([math.cos(a), math.sin(a)])
        for t0, t1 in ((6.5, 13.5), (16.5, 23.5)):
            p, q = self.C + t0 * ppm * u, self.C + t1 * ppm * u
            cv2.line(flat, tuple(int(v) for v in p), tuple(int(v) for v in q), 1, int(round(0.6 * ppm)))
        c[flat > 0] = np.maximum(c[flat > 0], 100)
        self.broken = u
        # a streak between two walls, meeting nothing
        a = 2 * math.pi * 3.5 / 6 + 0.2
        p = self.C + 13 * ppm * np.array([math.cos(a), math.sin(a)])
        q = p + 4 * ppm * np.array([math.cos(a + 1.2), math.sin(a + 1.2)])
        cv2.line(flat, tuple(int(v) for v in p), tuple(int(v) for v in q), 1, int(round(0.6 * ppm)))
        c[flat > 0] = np.maximum(c[flat > 0], 100)
        self.streak = (p + q) / 2
        flat[painted > 0] = 1
        c[painted > 0] = 100
        self.c, self.flat, self.painted = c, flat, painted
        self.paths = vz.thin_paths(c, flat, painted, ppm, np.ones_like(flat))

    def _near(self, x, p, q):
        u = (q - p) / np.hypot(*(q - p))
        t = np.clip((x - p) @ u, 0, np.hypot(*(q - p)))
        return float(np.hypot(*(x - (p + t * u))))

    def test_each_wall_is_one_path_ring_to_disc(self):
        ppm = self.ppm
        for p, q in self.walls:
            on = [(a, b, w) for a, b, w in self.paths if self._near((p + q) / 2, a, b) < 0.3 * ppm
                  and self._near(p, a, b) < 0.6 * ppm]
            self.assertEqual(len(on), 1, f"wall at {p} has {len(on)} paths")
            a, b, w = on[0]
            ends = sorted(np.hypot(*(e - self.C)) / ppm for e in (a, b))
            self.assertAlmostEqual(ends[0], 6.0, delta=0.6)      # carried on to the disc
            self.assertAlmostEqual(ends[1], 24.0, delta=0.6)     # ... and to the ring
            self.assertAlmostEqual(w / ppm, 0.6, delta=0.25)

    def test_a_break_the_photo_does_not_show_stays(self):
        ppm = self.ppm
        on = [(a, b) for a, b, _ in self.paths
              if abs(((a + b) / 2 - self.C) @ np.array([-self.broken[1], self.broken[0]])) < 0.3 * ppm]
        self.assertEqual(len(on), 2, on)

    def test_a_streak_that_meets_nothing_is_not_a_path(self):
        self.assertFalse(any(self._near(self.streak, a, b) < 0.5 * self.ppm for a, b, _ in self.paths))



@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class Symmetry(unittest.TestCase):
    """A six-fold design (six blades in a ring) with one blade broken and a stray patch, marked 0.6 m off
    its centre: the centre is found, six-fold is chosen (not 2, 3 or 12), and averaging over the six
    turns mends the broken blade and removes the patch. A design with no rotation gets none."""

    def blades(self, n=6, broken=True):
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        flat = np.zeros((N, N), np.uint8)
        cc = (int(round(C[0])), int(round(C[1])))
        cv2.circle(flat, cc, int(round(30 * ppm)), 1, -1)
        cv2.circle(flat, cc, int(round(29 * ppm)), 0, -1)
        cv2.circle(flat, cc, int(round(4 * ppm)), 1, -1)
        for k in range(n):
            a = 2 * math.pi * k / n
            pts = [(C[0] + r * ppm * math.cos(a + da), C[1] + r * ppm * math.sin(a + da))
                   for r, da in ((8, -0.15), (26, 0.05), (26, 0.32), (8, 0.1))]   # a slanted blade: no mirror
            cv2.fillPoly(flat, [np.round(np.array(pts)).astype(np.int32)], 1)
        if broken:
            a = 0.1
            g0 = (C[0] + 14 * ppm * math.cos(a), C[1] + 14 * ppm * math.sin(a))
            cv2.circle(flat, tuple(int(v) for v in g0), int(round(2.5 * ppm)), 0, -1)     # a hole in one blade
            cv2.circle(flat, (int(C[0] - 18 * ppm), int(C[1] + 3 * ppm)), int(round(1.5 * ppm)), 1, -1)  # a stray patch
        return flat, ppm, np.array(C)

    def test_six_fold_found_and_mended(self):
        flat, ppm, C = self.blades()
        R = 30 * ppm
        P = vz.symmetry_centre(flat, C + [0.6 * ppm, -0.3 * ppm], R, ppm)
        self.assertLess(math.hypot(P[0] - C[0], P[1] - C[1]) / ppm, 0.35)
        sym = vz.choose_symmetry(vz.symmetry_scores(flat, P, R, ppm))
        self.assertEqual(sym["order"], 6)
        self.assertIsNone(sym["mirror"])
        mended = (vz.symmetrise(flat, P, sym) >= 0.5).astype(np.uint8)
        truth, _, _ = self.blades(broken=False)
        hole = (truth == 1) & (flat == 0)
        stray = (truth == 0) & (flat == 1)
        self.assertGreater(mended[hole].mean(), 0.95)          # the broken blade is whole again
        self.assertLess(mended[stray].mean(), 0.05)            # the stray patch is gone
        # elsewhere edges move by a pixel or so (the centre is found to 0.1 m), no more
        edge = cv2.dilate(cv2.Canny(truth * 255, 50, 150), np.ones((5, 5), np.uint8)) > 0
        self.assertLess(float(((mended != truth) & ~edge & ~hole & ~stray).mean()), 0.001)

    def test_no_rotation(self):
        ppm, C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)))
        flat = np.zeros((N, N), np.uint8)
        cv2.circle(flat, (int(C[0]), int(C[1])), int(round(30 * ppm)), 1, -1)
        cv2.circle(flat, (int(C[0]), int(C[1])), int(round(29 * ppm)), 0, -1)
        for x, y, r in ((8, 3, 5), (-12, -9, 4), (3, -15, 3), (-6, 14, 6)):        # unrelated circles
            cv2.circle(flat, (int(C[0] + x * ppm), int(C[1] + y * ppm)), int(r * ppm), 1, -1)
        R = 30 * ppm
        sym = vz.choose_symmetry(vz.symmetry_scores(flat, vz.symmetry_centre(flat, C, R, ppm), R, ppm))
        self.assertEqual(sym["order"], 1)



@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class BrokenRing(unittest.TestCase):
    """A round ring, broken, round standing pieces whose tips come close to its outer edge (CC-2020-GB-0023): the
    outline runs in through the break and past the tips, and an ellipse through those would stretch the design."""

    def outline(self, squash=1.0, broken=False, r=25.0):
        ppm, C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)))
        yy, xx = np.mgrid[:N, :N]
        x, y = (xx - C[0]) / ppm, (yy - C[1]) / ppm / squash
        flat = (np.hypot(x, y) < r).astype(np.uint8)
        if broken:
            tips = []
            for k in range(40):                                 # tips further out to the left and right than up and down
                a = 2 * math.pi * k / 40
                q = 20.5 if k % 2 else (1 - 0.04 * math.sin(a) ** 2) * 23.6
                tips.append(C + q * ppm * np.array([math.cos(a), math.sin(a)]))
            cv2.fillPoly(flat, [np.round(np.array(tips)).astype(np.int32)], 0)
            flat[(np.abs(y - 6) < 0.5) | (np.abs(y + 6) < 0.5)] = 0                 # wheel tracks break the ring
        return flat, ppm, C

    def helps(self, **k):
        flat, ppm, C = self.outline(**k)
        A, out = vz.round_up(flat, C, 25 * ppm)
        self.assertIsNotNone(A)
        return vz.rounding_helps(flat, A, C, 25 * ppm, ppm)[0], out

    def test_a_round_ring_is_not_stretched_by_what_is_inside_it(self):
        helps, out = self.helps(broken=True)
        self.assertGreater(out, 1.01)                           # the ellipse would stretch it by over 1%
        self.assertFalse(helps)

    def test_a_ring_out_of_round_is_still_made_round(self):
        for squash in (0.99, 0.98, 0.96):
            helps, out = self.helps(squash=squash)
            self.assertAlmostEqual(out, 1 / squash, delta=0.003)
            self.assertTrue(helps, f"squash {squash}")

    def test_roundness(self):
        flat, ppm, C = self.outline()
        tol = vz.ROUND_ON_M * ppm
        self.assertGreater(vz.roundness(vz.outline_points(flat, C, 25 * ppm), tol), 0.98)
        flat[:, int(C[0]):] = 0                                 # half a ring is half round, not all of what is left
        self.assertAlmostEqual(vz.roundness(vz.outline_points(flat, C, 25 * ppm), tol), 0.5, delta=0.04)
        self.assertEqual(vz.roundness(np.zeros((0, 2)), tol), 0.0)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinCropKept(unittest.TestCase):
    """A design whose thin paths the averaging would mostly drop gets no tidied layer."""

    def star(self, shown=range(10), paths=True):
        ppm, C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)))
        flat = np.zeros((N, N), np.uint8)
        at = lambda r, a: tuple(int(round(v)) for v in C + r * ppm * np.array([math.cos(a), math.sin(a)]))  # noqa: E731
        for k in range(10):
            a = 2 * math.pi * k / 10
            cv2.circle(flat, at(18, a), int(3 * ppm), 1, -1)
            if paths and k in shown:
                cv2.line(flat, at(4, a), at(16, a), 1, int(0.8 * ppm))
        return flat, ppm, C

    def kept(self, **k):
        flat, ppm, C = self.star(**k)
        avg = (vz.symmetrise(flat, C, {"order": 10, "mirror": None}) >= 0.5).astype(np.uint8)
        return vz.thin_kept(flat, avg, ppm)

    def test_paths_hidden_in_most_turns_are_lost(self):
        self.assertLess(self.kept(shown=(0, 1, 5, 6)), vz.TIDY_KEEPS)

    def test_a_path_or_two_missing_is_mended(self):
        self.assertGreater(self.kept(shown=(0, 1, 2, 3, 5, 6, 7, 9)), 0.95)

    def test_no_thin_crop_no_answer(self):
        self.assertIsNone(self.kept(paths=False))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class RingCentres(unittest.TestCase):
    """A six-fold design whose inner triangles turn about a point 0.6 m from the outer blades' centre:
    the inner ring gets its own centre, the outer rings keep the design's, and averaging about those
    keeps the inner triangles sharp where one centre would blur them."""

    def test_inner_ring_own_centre(self):
        ppm, C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)))
        flat = np.zeros((N, N), np.uint8)
        cc = (int(round(C[0])), int(round(C[1])))
        cv2.circle(flat, cc, int(round(30 * ppm)), 1, -1)
        cv2.circle(flat, cc, int(round(29 * ppm)), 0, -1)
        D = C + np.array([0.6 * ppm, 0.0])
        for k in range(6):
            a = 2 * math.pi * k / 6
            outer = [(C[0] + r * ppm * math.cos(a + da), C[1] + r * ppm * math.sin(a + da))
                     for r, da in ((14, -0.15), (26, 0.05), (26, 0.32), (14, 0.1))]
            inner = [(D[0] + r * ppm * math.cos(a + da), D[1] + r * ppm * math.sin(a + da))
                     for r, da in ((3, -0.2), (8, 0.1), (3, 0.3))]
            cv2.fillPoly(flat, [np.round(np.array(outer)).astype(np.int32)], 1)
            cv2.fillPoly(flat, [np.round(np.array(inner)).astype(np.int32)], 1)
        sym = {"order": 6, "mirror": None}
        R = 30 * ppm
        bands = vz.band_centres(flat, tuple(C), R, ppm, sym)
        self.assertLess(math.hypot(*(np.array(bands[0][2]) - D)) / ppm, 0.25)
        for b in bands[1:]:
            self.assertEqual(b[2], tuple(C))
        yy, xx = np.mgrid[:N, :N]
        disc = np.hypot(xx - C[0], yy - C[1]) < 10 * ppm
        miss = lambda m: float((((m >= 0.5).astype(np.uint8) != flat) & disc).mean())  # noqa: E731
        self.assertLess(miss(vz.symmetrise_bands(flat, tuple(C), sym, bands, ppm)),
                        0.5 * miss(vz.symmetrise(flat, tuple(C), sym)))

def _rot(p, a):
    return [p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)]


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ExactShapes(unittest.TestCase):
    """Once a symmetry is chosen, the shapes are made exact: repeated shapes become exact copies of one
    of them, corners sit exactly where the symmetry puts them, and corners on a straight edge go."""

    def test_straight_corner_dropped(self):
        sh = [{"type": "polygon", "points": [[0, 0], [5, 0.05], [10, 0], [10, 10], [0, 10]]}]
        vz.drop_straight(sh)
        self.assertEqual(sh[0]["points"], [[0, 0], [10, 0], [10, 10], [0, 10]])
        sh = [{"type": "polygon", "points": [[0, 0], [5, 1.0], [10, 0], [10, 10], [0, 10]]}]
        vz.drop_straight(sh)
        self.assertEqual(len(sh[0]["points"]), 5)       # a real corner stays

    def test_corners_put_exactly_round(self):
        rng = [0.2, -0.15, 0.1, 0.0, -0.2, 0.18]
        pts = [_rot([10 + d, d], 2 * math.pi * k / 6) for k, d in enumerate(rng)]
        sh = [{"type": "polygon", "points": pts}, {"type": "circle", "cx": 0.2, "cy": -0.1, "r": 3.0}]
        ex = vz.exact_symmetry(sh, (0.0, 0.0), 6)
        self.assertEqual(ex["distinct"], 2)             # one corner turned round, and the centre
        r = [math.hypot(*p) for p in sh[0]["points"]]
        self.assertLess(max(r) - min(r), 0.002)
        a = [math.degrees(math.atan2(p[1], p[0])) % 60 for p in sh[0]["points"]]
        self.assertLess(max(a) - min(a), 0.02)
        self.assertEqual((sh[1]["cx"], sh[1]["cy"]), (0.0, 0.0))

    def test_copies_made_exact(self):
        tri = [[12, -1.5], [18, 0], [12, 1.5]]
        true = [{"type": "polygon", "points": [_rot(p, 2 * math.pi * k / 5) for p in tri]} for k in range(5)]
        seen = [{"type": "polygon", "points": [list(p) for p in t["points"]]} for t in true]
        seen[2]["points"][1] = [seen[2]["points"][1][0] + 0.4, seen[2]["points"][1][1] - 0.3]   # one point off
        seen[4]["points"].insert(1, [(seen[4]["points"][0][0] + seen[4]["points"][1][0]) / 2 + 0.2,
                                     (seen[4]["points"][0][1] + seen[4]["points"][1][1]) / 2])  # a stray corner
        score = lambda sh: sum(vz._apart(vz._samples(a), vz._samples(b)) for a, b in zip(sh, true))  # noqa: E731
        made = vz.replicate(seen, (0.0, 0.0), 5, score=score)
        self.assertEqual(made, 1)
        for k, t in enumerate(seen):
            self.assertEqual(len(t["points"]), 3)
            for p, q in zip(t["points"], true[k]["points"]):
                self.assertLess(math.hypot(p[0] - q[0], p[1] - q[1]), 0.01)

    def test_round_outline_rebuilt_from_one_repeat(self):
        tooth = [[10, 0], [13, 0.5], [10, 1.5]]          # a six-toothed gear: each tooth in one sixth
        true = [_rot(p, 2 * math.pi * k / 6) for k in range(6) for p in tooth]
        seen = [list(p) for p in true]
        seen[7] = [seen[7][0] + 0.6, seen[7][1] + 0.4]   # one tooth bent
        sh = [{"type": "polygon", "fill": "standing", "points": seen}]
        T = {"type": "polygon", "points": true}
        made = vz.replicate(sh, (0.0, 0.0), 6, score=lambda s: vz._apart(vz._samples(s[0]), vz._samples(T)))
        self.assertEqual(made, 1)
        pts = sh[0]["points"]
        self.assertEqual(len(pts) % 6, 0)
        m = len(pts) // 6
        for k in range(1, 6):                            # each sixth is the first turned round exactly
            for p, q in zip(pts[k * m:(k + 1) * m], pts[:m]):
                q = _rot(q, 2 * math.pi * k / 6)
                self.assertLess(math.hypot(p[0] - q[0], p[1] - q[1]), 0.01)
        self.assertLess(vz._apart(vz._samples(sh[0]), vz._samples(T)), 0.15)

    def test_worse_fit_refused(self):
        a = [[12, -1.5], [18, 0], [12, 1.5]]
        b = [_rot(p, math.pi) for p in [[12, -1.5], [17, 0], [12, 1.5]]]   # a shorter one opposite
        sh = [{"type": "polygon", "points": a}, {"type": "polygon", "points": b}]
        keep = [[list(p) for p in a], [list(p) for p in b]]
        score = lambda s: sum(vz._apart(vz._samples(x), vz._samples({"type": "polygon", "points": y}))  # noqa: E731
                              for x, y in zip(s, keep))
        self.assertEqual(vz.replicate(sh, (0.0, 0.0), 2, score=score), 0)
        self.assertEqual([t["points"] for t in sh], keep)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ThinCurves(unittest.TestCase):
    """Three curved paths 0.3 m wide, too thin for the flattened-crop map, run across standing crop
    from an inner disc out to the ring, one of them crossed by a wheel track: each comes out as one arc
    on its circle, carried on to the disc and the ring, across the track. A bright halo round a small
    flattened circle is not a curve."""

    RHO, D = 26.0, 28.0                 # each curve: radius RHO about a point D from the design's centre

    def setUp(self):
        ppm, C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)))
        self.ppm, self.C = ppm, C
        rng = np.random.default_rng(3)
        c = rng.normal(0, 6, (N, N)).astype(np.float32)        # the map: standing crop and its noise
        flat = np.zeros((N, N), np.uint8)
        painted = np.zeros((N, N), np.uint8)
        cc = (int(round(C[0])), int(round(C[1])))
        cv2.circle(painted, cc, int(round(25 * ppm)), 1, -1)
        cv2.circle(painted, cc, int(round(24 * ppm)), 0, -1)
        cv2.circle(painted, cc, int(round(6 * ppm)), 1, -1)
        self.centres = []
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.3
            Q = C + self.D * ppm * np.array([math.cos(a), math.sin(a)])
            self.centres.append(Q)
            t = np.linspace(0, 2 * math.pi, 4000)
            P = Q + self.RHO * ppm * np.stack([np.cos(t), np.sin(t)], 1)
            d = np.hypot(*(P - C).T)
            side = (C - Q)[0] * (P - Q)[:, 1] - (C - Q)[1] * (P - Q)[:, 0]     # the circle's piece on one side
            P = P[(d > 6 * ppm) & (d < 24 * ppm) & (side > 0)]
            line = np.zeros((N, N), np.uint8)
            for p, q in zip(P, P[1:]):
                if np.hypot(*(q - p)) < 2:
                    cv2.line(line, (int(round(p[0] * 16)), int(round(p[1] * 16))),
                             (int(round(q[0] * 16)), int(round(q[1] * 16))), 1, 3, cv2.LINE_8, 4)
            c[line > 0] += 35
        # a small flattened circle with a bright halo round its edge
        self.halo = C + 15 * ppm * np.array([math.cos(-2.1), math.sin(-2.1)])
        hc = (int(round(self.halo[0])), int(round(self.halo[1])))
        cv2.circle(flat, hc, int(round(3.0 * ppm)), 1, -1)
        cv2.circle(c, hc, int(round(3.5 * ppm)), 35.0, 3)
        # a wheel track straight across the first curve
        Q0 = self.centres[0]
        b = math.atan2(*(C - Q0)[::-1])
        # the point of the first curve 15 m from the centre, on its kept side
        cands = [Q0 + self.RHO * ppm * np.array([math.cos(b + s * e), math.sin(b + s * e)])
                 for s in (1, -1) for e in np.linspace(0, math.pi, 2000)]
        cands = [x for x in cands if (C - Q0)[0] * (x - Q0)[1] - (C - Q0)[1] * (x - Q0)[0] > 0]
        x = min(cands, key=lambda x: abs(np.hypot(*(x - C)) - 15 * ppm))
        tdir = np.array([0.3, 1.0]) / np.hypot(0.3, 1.0)
        self.track = (x - 30 * ppm * tdir, x + 30 * ppm * tdir)
        self.cross = x
        tl = np.zeros((N, N), np.uint8)
        cv2.line(tl, tuple(int(v) for v in self.track[0]), tuple(int(v) for v in self.track[1]), 1, int(round(0.3 * ppm)))
        c[tl > 0] += 40
        flat[painted > 0] = 1
        c[flat > 0] = 100
        self.curves = vz.thin_curves(c, flat, painted, ppm, np.ones_like(flat), [self.track])

    def test_each_curve_one_arc_ring_to_disc(self):
        ppm = self.ppm
        self.assertEqual(len(self.curves), 3)
        for Q in self.centres:
            on = [a for a in self.curves if self._off(a, Q).max() < 0.2]
            self.assertEqual(len(on), 1, "one arc lying on each curve, within 0.2 m all along")
            cx, cy, r, t0, t1, w = on[0]
            self.assertLess(w / ppm, 0.6)
            ends = sorted(np.hypot(cx + r * math.cos(t) - self.C[0], cy + r * math.sin(t) - self.C[1]) / ppm
                          for t in (t0, t1))
            self.assertAlmostEqual(ends[0], 6.0, delta=0.6)      # carried on to the disc
            self.assertAlmostEqual(ends[1], 24.0, delta=0.6)     # ... and to the ring

    def _off(self, arc, Q):
        """How far (m) points along an arc found lie from the true curve about Q."""
        cx, cy, r, t0, t1, _ = arc
        t = np.linspace(t0, t1, 50)
        return np.abs(np.hypot(cx + r * np.cos(t) - Q[0], cy + r * np.sin(t) - Q[1]) - self.RHO * self.ppm) / self.ppm

    def test_carried_across_the_track(self):
        cx, cy, r, t0, t1, w = min(self.curves, key=lambda a: self._off(a, self.centres[0]).max())
        a = math.atan2(self.cross[1] - cy, self.cross[0] - cx)
        self.assertTrue(t0 <= a <= t1 or t0 <= a + 2 * math.pi <= t1)

    def test_halo_is_not_a_curve(self):
        for cx, cy, r, t0, t1, w in self.curves:
            mid = np.array([cx + r * math.cos(0.5 * (t0 + t1)), cy + r * math.sin(0.5 * (t0 + t1))])
            self.assertGreater(np.hypot(*(mid - self.halo)) / self.ppm, 5.0)

    def test_arc_shape_in_metres(self):
        """curve_shape gives an arc in metres lying on the curve found (y up in metres)."""
        M = lambda q: trace.to_m(F, q)  # noqa: E731
        for a in self.curves:
            s = vz.curve_shape(a, M, self.ppm)
            shp.validate({"shapes": [s]})
            cx, cy, r = a[:3]
            sw = shp.sweep(s)
            rm = 0.5 * (s["r_in"] + s["r_out"])
            for k in range(11):
                t = math.radians(s["a0"] + sw * k / 10)
                p = trace.to_px(F, (s["cx"] + rm * math.cos(t), s["cy"] + rm * math.sin(t)))
                self.assertLess(abs(math.hypot(p[0] - cx, p[1] - cy) - r) / self.ppm, 0.05)
            self.assertLess(abs(sw - math.degrees(a[4] - a[3])), 0.5)

    def test_short_curve_stays_where_it_was_seen(self):
        """However short, a curve keeps its ends, middle and width in metres. (Refitted through nine points
        of itself, a 0.3 degree piece of a 20 m ring had a radius of about a metre, and shorter ones an
        inner radius below zero.)"""
        ppm, C = trace.px_per_m(F), trace.to_px(F, (3.0, -2.0))
        M = lambda q: trace.to_m(F, q)  # noqa: E731
        for r, w in ((20.0, 0.5), (3.0, 1.3)):
            for t0 in (0.2, 2.0, 4.0, 6.2):
                for deg in (0.06, 0.1, 0.3, 1.0, 15.0, 200.0):
                    t1 = t0 + math.radians(deg)
                    s = vz.curve_shape((C[0], C[1], r * ppm, t0, t1, w * ppm), M, ppm)
                    shp.validate({"shapes": [s]})
                    self.assertAlmostEqual(s["r_out"] - s["r_in"], w, delta=0.002)
                    rm = 0.5 * (s["r_in"] + s["r_out"])
                    # y is up in metres, so the arc runs from the curve's t1 end to its t0 end
                    for share, t in ((0, t1), (0.5, 0.5 * (t0 + t1)), (1, t0)):
                        a = math.radians(s["a0"] + share * shp.sweep(s))
                        got = (s["cx"] + rm * math.cos(a), s["cy"] + rm * math.sin(a))
                        want = (3.0 + r * math.cos(t), -2.0 - r * math.sin(t))
                        self.assertLess(math.dist(got, want), 0.006, (r, t0, deg))

    def test_curve_whose_ends_pass_each_other(self):
        """A curve carried on past its own start is the whole circle, not the few degrees it overlaps by."""
        ppm, C = trace.px_per_m(F), trace.to_px(F, (0, 0))
        s = vz.curve_shape((C[0], C[1], 20.0 * ppm, 0.3, 0.3 + math.radians(365), 0.5 * ppm),
                           lambda q: trace.to_m(F, q), ppm)
        self.assertEqual(shp.sweep(s), 360)
        self.assertNotEqual(s["a0"], s["a1"])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ExactArcs(unittest.TestCase):
    def test_copies_made_exact(self):
        """Three arcs a third of a turn apart, one 0.4 m off, become exact copies of their mean."""
        base = {"type": "arc", "cx": 0.0, "cy": 28.0, "r_in": 25.8, "r_out": 26.2, "a0": 250.0, "a1": 300.0,
                "fill": "flat"}
        arcs = []
        for k in range(3):
            s = shp.transform(base, shp.rotation(120 * k), (0.0, 0.0))
            arcs.append({**s, "a1": s["a0"] + 50.0})
        arcs[1]["cx"] += 0.4
        made = vz.exact_arcs(arcs, (0.0, 0.0), 3)
        self.assertEqual(made, 3)
        for k in (1, 2):
            back = shp.transform(arcs[k], shp.rotation(-120 * k), (0.0, 0.0))
            for key in ("cx", "cy", "r_in", "r_out"):
                self.assertAlmostEqual(back[key], arcs[0][key], delta=0.01)
            self.assertAlmostEqual(back["a0"] % 360, arcs[0]["a0"] % 360, delta=0.05)

    # Short pieces of a ring 20 m in radius and 0.5 m wide, given by their middles and lengths in degrees
    def _pieces(self, *mid_len, r=20.0):
        return [{"type": "arc", "cx": 0.0, "cy": 0.0, "r_in": r - 0.25, "r_out": r + 0.25, "a0": m - d / 2,
                 "a1": m + d / 2, "fill": "flat"} for m, d in mid_len]

    def _middle(self, s):
        return (s["a0"] + shp.sweep(s) / 2) % 360

    def test_short_arcs_either_side_of_a_mirror_line(self):
        """A mirror image runs the other way round: averaged end to start, two short arcs' chords cancelled,
        leaving a circle of almost no radius and an inner radius below zero."""
        arcs = self._pieces((40, 1.0), (320, 0.8), (160, 1.0), (280, 0.8), (200, 1.0), (80, 0.8))
        self.assertEqual(vz.exact_arcs(arcs, (0.0, 0.0), 3, (1.0, 0.0)), 6)
        shp.validate({"shapes": arcs})
        for s, m in zip(arcs, (40, 320, 160, 280, 200, 80)):
            self.assertAlmostEqual(s["r_in"], 19.75, delta=0.002)
            self.assertAlmostEqual(s["r_out"], 20.25, delta=0.002)
            self.assertAlmostEqual(self._middle(s), m, delta=0.02)
            self.assertAlmostEqual(shp.sweep(s), 0.9, delta=0.02)

    def test_short_arcs_of_different_lengths_keep_their_radius(self):
        """The circle through the averaged ends and middle of a 1.7 m piece and two of 0.03 m has a radius
        of 7.2 m; the arcs were all measured at 20 m."""
        arcs = self._pieces((40, 5.0), (160, 0.1), (280, 0.1))
        self.assertEqual(vz.exact_arcs(arcs, (0.0, 0.0), 3), 3)
        for s, m in zip(arcs, (40, 160, 280)):
            self.assertAlmostEqual(s["r_in"], 19.75, delta=0.002)
            self.assertAlmostEqual(self._middle(s), m, delta=0.02)
            self.assertAlmostEqual(shp.sweep(s), 5.2 / 3, delta=0.02)

    def test_two_short_arcs_side_by_side_stay_two(self):
        """Pieces either side of a short gap, nearer each other than copies need be, are not copies of each
        other: they were averaged into one place, losing one and closing the gap."""
        mids = (39, 41, 161, 159, 279, 281)
        arcs = self._pieces(*((m, 1.0) for m in mids))
        self.assertEqual(vz.exact_arcs(arcs, (0.0, 0.0), 3), 6)
        for s, m in zip(arcs, mids):
            self.assertAlmostEqual(self._middle(s), m, delta=0.02)
            self.assertAlmostEqual(shp.sweep(s), 1.0, delta=0.02)

    def test_arcs_bending_opposite_ways_are_not_averaged(self):
        """Arcs of 74 and 79 m radius with much the same ends, one bending out and one in, averaged to an all
        but straight one of over 1000 m, a bend neither has (star, typical, overhead seed 3)."""
        def arc(r, way, turn):                              # 17 m from end to end, its ends 20 m out
            half = math.degrees(math.asin(8.5 / r))
            mid = 0 if way > 0 else 180
            s = {"type": "arc", "cx": 20 - way * r * math.cos(math.radians(half)), "cy": 0.0, "r_in": r - 0.35,
                 "r_out": r + 0.35, "a0": mid - half, "a1": mid + half, "fill": "flat"}
            s = shp.transform(s, shp.rotation(turn), (0.0, 0.0))
            return dict(s, a1=s["a0"] + 2 * half)
        arcs = [arc(74.0, 1, 0), arc(79.0, -1, 120)]
        was = [dict(s) for s in arcs]
        made = vz.exact_arcs(arcs, (0.0, 0.0), 3)
        self.assertLess(max(s["r_out"] for s in arcs), 80)
        self.assertEqual(made, 0)
        self.assertEqual(arcs, was)

    def test_an_arc_with_no_copy_is_left_alone(self):
        arcs = self._pieces((40, 0.1), (100, 30.0)) + [dict(self._pieces((0, 1))[0], a0=0.0, a1=360.0)]
        was = [dict(s) for s in arcs]
        self.assertEqual(vz.exact_arcs(arcs, (0.0, 0.0), 3), 0)
        self.assertEqual(arcs, was)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class SmallDiscs(unittest.TestCase):
    """Six discs sitting on a ring (painted), reaching in from it as CC-2020-GB-0005's twelve do, and
    one disc on its own, come out as whole circles; two walls crossing, and a stretch of ring the map
    shows wider than the circle painted for it, do not."""

    def setUp(self):
        ppm = self.ppm = trace.px_per_m(F)
        C = self.C = np.array(trace.to_px(F, (0, 0)))
        px = lambda m: (int(round((C[0] + m[0] * ppm) * 16)), int(round((C[1] + m[1] * ppm) * 16)))  # noqa: E731
        painted = np.zeros((N, N), np.uint8)
        cv2.circle(painted, px((0, 0)), int(round(25 * ppm * 16)), 1, -1, cv2.LINE_8, 4)
        cv2.circle(painted, px((0, 0)), int(round(24 * ppm * 16)), 0, -1, cv2.LINE_8, 4)
        flat = painted.copy()
        self.discs = []
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            m = (23.0 * math.cos(a), 23.0 * math.sin(a))
            self.discs.append((m, 2.0))
        self.discs.append(((-9.0, 7.0), 1.8))
        for m, r in self.discs:
            cv2.circle(flat, px(m), int(round(r * ppm * 16)), 1, -1, cv2.LINE_8, 4)
        # two walls 1 m wide crossing
        self.cross = (9.0, -9.0)
        for d in ((1, 0), (0, 1)):
            cv2.line(flat, px((9 - 4 * d[0], -9 - 4 * d[1])), px((9 + 4 * d[0], -9 + 4 * d[1])), 1,
                     int(round(1.0 * ppm)), cv2.LINE_8, 4)
        # the ring's band, 3.8 m wide in the map over a stretch, where the circle painted is 1 m
        self.band = 3.6
        band = np.zeros((N, N), np.uint8)
        cv2.circle(band, px((0, 0)), int(round(26.4 * ppm * 16)), 1, -1, cv2.LINE_8, 4)
        cv2.circle(band, px((0, 0)), int(round(22.6 * ppm * 16)), 0, -1, cv2.LINE_8, 4)
        yy, xx = np.mgrid[:N, :N]
        ang = np.arctan2(yy - C[1], xx - C[0])
        flat[(band > 0) & (abs(ang - self.band) < 0.25)] = 1
        self.found = vz.small_discs(flat, painted, ppm, np.ones_like(flat))

    def _at(self, m, tol):
        x, y = self.C[0] + m[0] * self.ppm, self.C[1] + m[1] * self.ppm
        return [d for d in self.found if math.hypot(d[0] - x, d[1] - y) < tol * self.ppm]

    def test_discs_found_whole(self):
        for m, r in self.discs:
            on = self._at(m, 0.4)
            self.assertEqual(len(on), 1, f"disc at {m}: {on}")
            self.assertAlmostEqual(on[0][2] / self.ppm, r, delta=0.25)

    def test_walls_crossing_are_not_a_disc(self):
        self.assertEqual(self._at(self.cross, 2.0), [])

    def test_wider_ring_is_not_a_disc(self):
        m = (24.5 * math.cos(self.band), 24.5 * math.sin(self.band))
        self.assertEqual(self._at(m, 3.0), [])
        self.assertEqual(len(self.found), len(self.discs))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class LargeDiscs(unittest.TestCase):
    """Three large discs touching in a row, each edge ragged by about 0.2 m (as laid discs' are in the
    map, CC-2021-GB-0007's eight), come out as circles; a hexagon and a square of about their size, and
    the specks along a disc's rim, do not."""

    def setUp(self):
        ppm = self.ppm = trace.px_per_m(F)
        C = self.C = np.array(trace.to_px(F, (0, 0)))
        rng = np.random.default_rng(3)
        flat = np.zeros((N, N), np.uint8)
        self.discs = [((-14.0, -15.0), 7.2), ((0.0, -15.0), 7.2), ((14.0, -15.0), 7.2)]
        t = np.linspace(0, 2 * math.pi, 720, endpoint=False)
        for m, r in self.discs:
            rr = r + sum(0.05 * np.cos(k * t + rng.uniform(0, 2 * math.pi)) for k in range(14, 41))
            pts = np.stack([C[0] + (m[0] + rr * np.cos(t)) * ppm, C[1] + (m[1] + rr * np.sin(t)) * ppm], 1)
            cv2.fillPoly(flat, [np.round(pts * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
        self.hexagon, self.square = (-15.0, 16.0), (15.0, 16.0)
        a6 = 6.0 / math.cos(math.pi / 6)
        for m, n, rad in ((self.hexagon, 6, a6), (self.square, 4, 5.5 * math.sqrt(2))):
            pts = [(C[0] + (m[0] + rad * math.cos(2 * math.pi * k / n + math.pi / n)) * ppm,
                    C[1] + (m[1] + rad * math.sin(2 * math.pi * k / n + math.pi / n)) * ppm) for k in range(n)]
            cv2.fillPoly(flat, [np.round(np.array(pts) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
        self.flat = flat
        self.found = vz.large_discs(flat, np.zeros_like(flat), ppm, np.ones_like(flat))

    def _at(self, m, tol):
        x, y = self.C[0] + m[0] * self.ppm, self.C[1] + m[1] * self.ppm
        return [d for d in self.found if math.hypot(d[0] - x, d[1] - y) < tol * self.ppm]

    def test_touching_discs_found(self):
        for m, r in self.discs:
            on = self._at(m, 0.5)
            self.assertEqual(len(on), 1, f"disc at {m}: {self.found}")
            self.assertAlmostEqual(on[0][2] / self.ppm, r, delta=0.3)

    def test_polygons_are_not_discs(self):
        self.assertEqual(self._at(self.hexagon, 3.0), [])
        self.assertEqual(self._at(self.square, 3.0), [])
        self.assertEqual(len(self.found), len(self.discs))

    def test_rim_specks_dropped(self):
        ppm = self.ppm
        painted = np.zeros_like(self.flat)
        for cx, cy, r in self.found:
            cv2.circle(painted, (int(round(cx)), int(round(cy))), int(round(r)), 1, -1)
        flat = self.flat.copy()
        cx, cy, r = self.found[0]
        cv2.circle(flat, (int(cx), int(cy - r - 0.6 * ppm)), int(0.7 * ppm), 1, -1)     # a spike of its rim
        cv2.circle(flat, (int(cx + 2 * ppm), int(cy)), int(0.8 * ppm), 0, -1)          # a hole in its lay
        yy, xx = np.mgrid[:N, :N]
        rims = (np.zeros((N, N), bool), np.zeros((N, N), bool))
        for x, y, rd in self.found:
            dd = np.hypot(xx - x, yy - y) - rd
            rims[0][:] |= np.abs(dd) < vz.LARGE_RIM_M * ppm
            rims[1][:] |= dd < vz.LARGE_RIM_M * ppm
        # left over without the rims: the hexagon, the square, the spike, the hole and the discs' ragged
        # edges; with them, the hexagon and the square only
        self.assertGreater(len(vz.leftover_pieces(flat, painted, ppm, [])), 2)
        left = vz.leftover_pieces(flat, painted, ppm, [], rims=rims)
        self.assertEqual(sorted(v for _, v, _, _ in left), [1, 1], [a / ppm ** 2 for _, _, a, _ in left])
        self.assertGreater(min(a for _, _, a, _ in left) / ppm ** 2, 60)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class DiscSizes(unittest.TestCase):
    """The two disc searches read a disc's radius right, at any size and wherever its centre falls among
    the pixels: on average within a tenth of a pixel. Both read 0.14 px small until 2026-12-25, as some
    pixels they took for its edge lie further into the disc than edge_out allows for."""

    def _mean_error(self, find, ppm, radii_m):
        rng = np.random.default_rng(1)
        errs = []
        for r_m in radii_m:
            for _ in range(8):
                r = r_m * ppm
                n = int(2 * r + 8 * ppm)
                cx, cy = n / 2 + rng.uniform(-0.5, 0.5, 2)
                yy, xx = np.mgrid[:n, :n]
                flat = (np.hypot(xx - cx, yy - cy) <= r).astype(np.uint8)
                found = find(flat, np.zeros_like(flat), ppm, np.ones_like(flat))
                self.assertEqual(len(found), 1, f"{r_m} m at {ppm} px/m: {found}")
                errs.append(found[0][2] - r)
        return float(np.mean(errs))

    def test_small_discs(self):
        for ppm in (7.0, 11.0):
            self.assertLess(abs(self._mean_error(vz.small_discs, ppm, (1.8, 2.5, 3.2))), 0.1)

    def test_large_discs(self):
        for ppm in (7.0, 11.0):
            self.assertLess(abs(self._mean_error(vz.large_discs, ppm, (4.0, 5.0, 7.0))), 0.1)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class WallsInFlattenedCrop(unittest.TestCase):
    """CC-2022-GB-0012's kind: the outline a flattened disc painted whole, a standing band in it with
    small flattened discs (r 1.1 m) along it, and standing walls in a V between band and outline. The
    discs come out as circles and the walls as standing paths, not as ragged areas."""

    ANGLES = (40, 70, 110, 140, 230, 310)
    V = [(-7.0, -22.0), (0.0, -19.0), (7.0, -22.0)]

    @classmethod
    def setUpClass(cls):
        m = np.zeros((N, N), np.uint8)
        P = lambda p: tuple(int(round(v * 16)) for v in trace.to_px(F, p))  # noqa: E731
        R = lambda r: int(round(r * K * 16))  # noqa: E731
        cv2.circle(m, P((0, 0)), R(25.0), 1, -1, cv2.LINE_8, 4)
        cv2.circle(m, P((0, 0)), R(17.0), 0, -1, cv2.LINE_8, 4)
        cv2.circle(m, P((0, 0)), R(12.0), 1, -1, cv2.LINE_8, 4)
        cls.discs = [(14.5 * math.cos(math.radians(a)), 14.5 * math.sin(math.radians(a))) for a in cls.ANGLES]
        for d in cls.discs:
            cv2.circle(m, P(d), R(1.1), 1, -1, cv2.LINE_8, 4)
        for a, b in zip(cls.V, cls.V[1:]):
            cv2.line(m, P(a), P(b), 0, int(round(0.9 * K)), cv2.LINE_8, 4)
        cls.truth = m
        cls.res = vz.vectorise(photo(m), F, None, (24.5, 25.0), TRAM)

    def test_small_discs_are_circles(self):
        circles = [s for s in self.res["shapes"] if s["type"] == "circle" and s["fill"] == "flat"]
        for d in self.discs:
            on = [s for s in circles if math.dist(d, (s["cx"], s["cy"])) < 0.4]
            self.assertEqual(len(on), 1, f"disc at {d}")
            self.assertAlmostEqual(on[0]["r"], 1.1, delta=0.2)

    def test_walls_are_standing_paths(self):
        walls = [s for s in self.res["shapes"] if s["type"] == "path" and s.get("fill") == "standing"]
        self.assertEqual(len(walls), 2, walls)
        for (a, b) in zip(self.V, self.V[1:]):
            w = min(walls, key=lambda s: math.dist(s["points"][0], a) + math.dist(s["points"][1], b)
                    if math.dist(s["points"][0], a) < math.dist(s["points"][1], a)
                    else math.dist(s["points"][1], a) + math.dist(s["points"][0], b))
            ends = sorted(w["points"], key=lambda p: math.dist(p, a))
            # an end may run on past the V's point by about a wall's width, where the other wall's crop is
            self.assertLess(math.dist(ends[0], a), 1.25)
            self.assertLess(math.dist(ends[1], b), 1.25)
            self.assertAlmostEqual(w["width"], 1.1, delta=0.2)    # drawn 0.9 m thick, it is 1.09 m in the map

    def test_agrees_with_the_true_map(self):
        yy, xx = np.mgrid[:N, :N]
        inside = np.hypot(xx - 400, yy - 400) < 24.5 * K
        got = vz.paint(self.res["shapes"], F, (N, N))
        self.assertLess(((got != self.truth) & inside).sum() / inside.sum(), 0.02)

    def test_small_discs_found_in_a_circle_painted_whole(self):
        # directly: the smoothing after it fits these clean discs as circles anyway, a ragged map's not
        ppm = trace.px_per_m(F)
        painted = np.zeros((N, N), np.uint8)
        cv2.circle(painted, (400, 400), int(round(25 * ppm)), 1, -1)
        flat = (self.truth > 0).astype(np.uint8)
        found = vz.small_discs(flat, painted, ppm, np.ones_like(flat))
        C = np.array(trace.to_px(F, (0, 0)))
        got = sorted((round(float(x - C[0]) / ppm, 1), round(float(y - C[1]) / ppm, 1), round(r / ppm, 2)) for x, y, r in found)
        self.assertEqual(len(found), len(self.discs), got)
        for x, y, r in found:
            m = trace.to_m(F, (x, y))
            self.assertLess(min(math.dist(m, d) for d in self.discs), 0.3)
            self.assertAlmostEqual(r / ppm, 1.1, delta=0.2)

    def test_disc_on_a_wheel_track_is_not_one(self):
        ppm = trace.px_per_m(F)
        C = np.array(trace.to_px(F, (0, 0)))
        flat = np.zeros((N, N), np.uint8)
        for x in (-10.0, 10.0):
            cv2.circle(flat, (int(C[0] + x * ppm), int(C[1])), int(round(1.1 * ppm)), 1, -1)
        track = (C + [-40 * ppm, 0.5 * ppm], C + [-2 * ppm, 0.5 * ppm])     # past the left one only
        found = vz.small_discs(flat, np.zeros_like(flat), ppm, np.ones_like(flat), tracks=[track])
        self.assertEqual([round((x - C[0]) / ppm) for x, _, _ in found], [10])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class BandSpecks(unittest.TestCase):
    """A flattened ring painted as found, faint along part of it (CC-2021-GB-0007's outer ring): where the
    map's threshold splits the band, the pieces it leaves read mid-way between standing and flattened
    and are dropped; a patch as standing as the field round it is kept, however small."""

    def test_specks_dropped_standing_kept(self):
        ppm = trace.px_per_m(F)
        yy, xx = np.mgrid[:N, :N]
        d = np.hypot(xx - 400, yy - 400) / ppm
        band = (d > 20) & (d < 25)
        colour = np.where(band, 100.0, 0.0)
        rng = np.random.default_rng(1)
        colour += rng.normal(0, 3, colour.shape)
        painted = band.astype(np.uint8)
        flat = painted.copy()
        ang = np.arctan2(yy - 400, xx - 400)
        speck = band & (np.abs(ang) < 0.06) & (np.abs(d - 22.5) < 0.8)            # faint: reads 50
        stand = band & (np.abs(ang - math.pi / 2) < 0.04) & (np.abs(d - 22.5) < 0.8)  # standing: reads 0
        colour[speck] = 50 + rng.normal(0, 3, speck.sum())
        colour[stand] = 0 + rng.normal(0, 3, stand.sum())
        flat[speck | stand] = 0
        for z in (speck, stand):
            self.assertGreater(z.sum() / ppm ** 2, 2.0)
        dropped = {}
        left = vz.leftover_pieces(flat, painted, ppm, [], colour=colour, dropped=dropped)
        self.assertEqual(len(vz.leftover_pieces(flat, painted, ppm, [])), 2)
        self.assertEqual(len(left), 1)
        self.assertEqual(dropped, {"specks": 1})
        self.assertEqual(left[0][1], 0)
        self.assertAlmostEqual(left[0][2] / stand.sum(), 1.0, delta=0.25)            # the standing one


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class SeenCircles(unittest.TestCase):
    """CC-2023-XX-0002: standing segments between a ring and an eight-sided figure, and a circle through their middles."""

    def test_a_circle_through_standing_pieces_is_no_edge(self):
        n, ppm = 700, 10.0
        c = n / 2
        yy, xx = np.mgrid[:n, :n]
        d, a = np.hypot(xx - c, yy - c), np.arctan2(yy - c, xx - c)
        side = np.max([d * np.cos(a - k * math.pi / 4) for k in range(8)], 0)
        flat = ((side < 30 * ppm) | ((d > 32.6 * ppm) & (d < 33.5 * ppm))).astype(np.uint8)
        inside = np.ones_like(flat)
        ring = [(c, c, 33.5 * ppm, 360), (c, c, 32.6 * ppm, 360)]
        false = (c, c, 31.6 * ppm, 360)
        self.assertLess(vz.circle_seen(flat, false, ppm), vz.CIRCLE_SEEN)
        self.assertIn(false, vz.choose_circles(flat, ring + [false], inside, ppm))
        kept = vz.seen_circles(flat, ring + [false], inside, ppm)
        self.assertNotIn(false, kept)
        self.assertIn(ring[0], kept)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class StandingWalls(unittest.TestCase):
    """Which standing walls are kept, and the bits along them dropped."""

    def test_short_arm_meeting_a_wall_kept(self):
        ppm = 10.0
        P = lambda *v: np.array(v, float) * ppm  # noqa: E731
        found = [(P(0, 0), P(8, 0), 10.0),       # a long wall
                 (P(8, 0.5), P(10, 3), 10.0),    # a short arm from its end: a chevron's
                 (P(10, 3.5), P(10, 6.4), 10.0), # a short one from that arm's end
                 (P(20, 20), P(23, 20), 10.0)]   # a short one meeting nothing: a speck
        kept = vz.standing_walls(found, ppm)
        self.assertEqual(len(kept), 3)
        self.assertFalse(any(np.allclose(p, P(20, 20)) for p, _, _ in kept))

    def test_no_wall_across_flattened_crop_on_the_averaged_map(self):
        """CC-2021-GB-0004: standing triangles about a flattened middle, joined across the gap between two of them."""
        ppm = 10.0
        P = lambda *v: np.array(v, float) * ppm  # noqa: E731
        flat = np.ones((200, 200), np.uint8)
        flat[95:106, 20:50] = 0
        flat[95:106, 63:90] = 0                         # 1.3 m flattened between two pieces of about 3 m
        false = (P(2, 10), P(9, 10), 10.0)
        self.assertEqual(len(vz.standing_walls([false], ppm)), 1)
        self.assertEqual(vz.standing_walls([false], ppm, flat), [])
        flat[95:106, 20:80] = 0
        flat[95:106, 80:90] = 1                         # the same line, standing for 6 m: that much of it is a wall
        (p, q, _), = vz.standing_walls([false], ppm, flat)
        self.assertTrue(np.allclose(p, P(2, 10)) and np.hypot(*(q - P(8, 10))) < 2)

    def test_a_wall_thin_or_ragged_in_places_is_kept_whole(self):
        ppm = 10.0
        flat = np.ones((200, 200), np.uint8)
        flat[95:106, 20:60] = 0
        flat[99:102, 60:90] = 0                         # tapering, as CC-2021-GB-0015's does
        flat[95:106, 40:44] = 1                         # 0.4 m lost by the map
        wall = (np.array([20.0, 100.0]), np.array([90.0, 100.0]), 10.0)
        (p, q, _), = vz.standing_walls([wall], ppm, flat)
        self.assertTrue(np.allclose(p, wall[0]) and np.allclose(q, wall[1]))

    def test_bits_along_a_wall_dropped(self):
        ppm = 10.0
        flat = np.ones((200, 200), np.uint8)
        painted = np.ones_like(flat)
        on_walls = np.zeros_like(flat)
        on_walls[95:105, 20:180] = 1                    # a wall 1 m wide, painted standing
        painted[on_walls > 0] = 0
        flat[on_walls > 0] = 0
        flat[105:113, 60:80] = 0                        # its ragged edge: 1.6 m2 beside it
        flat[150:170, 60:80] = 0                        # a standing patch of its own, 4 m2
        ks = int(round(vz.WALL_SIDE_M * ppm)) * 2 + 1
        sides = cv2.dilate(on_walls, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ks, ks))) > 0
        before = vz.leftover_pieces(flat, painted, ppm, [], keep_standing=on_walls)
        after = vz.leftover_pieces(flat, painted, ppm, [], keep_standing=on_walls, wall_sides=sides)
        self.assertEqual(len(before), 2)
        self.assertEqual([round(a / ppm ** 2) for _, v, a, _ in after if v == 0], [4])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class JoinCorners(unittest.TestCase):
    """A square of walls 0.8 m wide whose corners are rounder and wider than a wall (as a ring of
    blocks' corners are in the map): the centre lines stop short of every corner, and each end runs
    into crop too wide to be a path, so without joining no wall would meet anything. Joined, there
    are four paths meeting at the corners. A T and a crossing over standing crop, directly."""

    def test_square_of_walls(self):
        ppm = trace.px_per_m(F)
        C = np.array(trace.to_px(F, (0, 0)))
        corners = [C + ppm * np.array(v) for v in ((-6, -6), (6, -6), (6, 6), (-6, 6))]
        flat = np.zeros((N, N), np.uint8)
        c = np.zeros((N, N), np.float32)
        for a, b in zip(corners, corners[1:] + corners[:1]):
            cv2.line(flat, tuple(int(v) for v in a), tuple(int(v) for v in b), 1, int(round(0.8 * ppm)))
        for a in corners:
            cv2.circle(flat, tuple(int(v) for v in a), int(round(1.1 * ppm)), 1, -1)
        c[flat > 0] = 100
        paths = vz.thin_paths(c, flat, np.zeros_like(flat), ppm, np.ones_like(flat))
        self.assertEqual(len(paths), 4, paths)
        for p, q, w in paths:
            for e in (p, q):
                self.assertLess(min(np.hypot(*(e - k)) for k in corners) / ppm, 0.3)

    def test_t_and_standing(self):
        ppm = 10.0
        flat = np.zeros((200, 200), bool)
        flat[95:106, 20:180] = True                # a wall along y = 100
        flat[20:100, 95:106] = True                # one running into it from above
        out = [[np.array([20.0, 100.0]), np.array([180.0, 100.0]), 8.0, 1.0],
               [np.array([100.0, 20.0]), np.array([100.0, 88.0]), 8.0, 1.0],
               [np.array([150.0, 20.0]), np.array([150.0, 85.0]), 8.0, 1.0]]   # over standing crop
        joined = vz.join_corners(out, {(1, 1), (2, 1)}, flat, ppm)
        self.assertEqual(joined, {0, 1})
        self.assertLess(np.hypot(*(out[1][1] - [100, 100])), 0.5)
        self.assertEqual(list(out[2][1]), [150.0, 85.0])


class NoNameTwice(unittest.TestCase):
    """No module-level name in the vectoriser is set twice: a second constant of the same name silently
    changes what the first one's users read."""

    def test_names(self):
        import ast
        from collections import Counter
        src = (Path(__file__).resolve().parents[1] / "src" / "geometry" / "vectorise.py").read_text()
        names = Counter()
        for node in ast.parse(src).body:
            if isinstance(node, ast.Assign):
                names.update(t.id for t in node.targets if isinstance(t, ast.Name))
            elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                names[node.name] += 1
        self.assertEqual([n for n, k in names.items() if k > 1], [])


if __name__ == "__main__":
    unittest.main()
