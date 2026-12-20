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
KEY_IN = [(16.7, -0.8), (18.3, -0.8), (18.3, 0.8), (16.7, 0.8)]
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


if __name__ == "__main__":
    unittest.main()
