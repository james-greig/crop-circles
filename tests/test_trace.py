"""Tracing a corrected photo into a vector, on a synthetic design with known geometry (offline).

The design is drawn at the tracer's working scale (8 px per metre) with
noise: two rings and a centre disc, a thick square ring to ring, a second
square drawn only as pieces from its corners in to the first (one pair bent
2.5 degrees off line), thin lines with faint stretches, and a tramline's two
wheel tracks running straight through. The tracer must find every path,
keep each thin line whole across its faint stretches, keep the pieces
apart, and put the wheel tracks in the tramline layer, not the design.

Run: python3 -m unittest discover tests
"""

import json
import math
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import trace as tr  # noqa: E402
from geometry import shapes as sh  # noqa: E402

N, C = 360, (180.0, 180.0)
FIELD, PATH = 90.0, 200.0
R_IN, R_OUT = 150.0, 156.0


def on_ring(deg, r=R_IN):
    a = math.radians(deg)
    return (C[0] + r * math.cos(a), C[1] + r * math.sin(a))


def meet(p1, p2, q1, q2):
    d = (p1[0] - p2[0]) * (q1[1] - q2[1]) - (p1[1] - p2[1]) * (q1[0] - q2[0])
    a, b = p1[0] * p2[1] - p1[1] * p2[0], q1[0] * q2[1] - q1[1] * q2[0]
    return ((a * (q1[0] - q2[0]) - (p1[0] - p2[0]) * b) / d, (a * (q1[1] - q2[1]) - (p1[1] - p2[1]) * b) / d)


def chord_line(deg, offset, ends):
    """Segment of the line (direction deg, offset from C) between its meetings with two given segments."""
    u = (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    n = (-u[1], u[0])
    p = (C[0] + n[0] * offset, C[1] + n[1] * offset)
    q = (p[0] + u[0], p[1] + u[1])
    return [meet(p, q, *ends[0]), meet(p, q, *ends[1])]


# first square: corners on the ring; sides ring to ring, 6 px wide
CORNERS = [on_ring(a) for a in (10, 100, 190, 280)]
SQUARE = [(CORNERS[i], CORNERS[(i + 1) % 4]) for i in range(4)]
# second square: corners at 55, 145, 235, 325 deg; each side drawn only from its corners in to the first square
B = [on_ring(a) for a in (55, 145, 235, 325)]
PIECES = []
for i in range(4):
    a, b = B[i], B[(i + 1) % 4]
    ins = []
    for s in SQUARE:
        q = meet(a, b, *s)
        t = ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2
        if 0 < t < 1:
            ins.append(q)
    ins.sort(key=lambda q: math.dist(q, a))
    end_a, end_b = ins[0], ins[-1]
    if i == 0:                      # bend the piece at corner b by 2.5 degrees about that corner
        ang = math.radians(2.5)
        dx, dy = end_b[0] - b[0], end_b[1] - b[1]
        far = (b[0] + dx * math.cos(ang) - dy * math.sin(ang), b[1] + dx * math.sin(ang) + dy * math.cos(ang))
        side = min(SQUARE, key=lambda s: abs((s[1][0] - s[0][0]) * (end_b[1] - s[0][1]) - (s[1][1] - s[0][1]) * (end_b[0] - s[0][0])))
        end_b = meet(b, far, *side)
    PIECES += [(a, end_a), (b, end_b)]
# thin lines, 2 px, each from one side of the first square to another
def along(side, f):
    (x1, y1), (x2, y2) = side
    return (x1 + (x2 - x1) * f, y1 + (y2 - y1) * f)


THIN = [(along(SQUARE[0], 0.3), along(SQUARE[2], 0.55)), (along(SQUARE[1], 0.2), along(SQUARE[3], 0.65)),
        (along(SQUARE[0], 0.8), along(SQUARE[1], 0.6))]
FAINT = [(0, 0.40, 0.52), (1, 0.30, 0.42)]      # (thin line, from, to): share of its length left almost undrawn
# a tramline: two wheel tracks 1.8 m apart, straight through everything
TRAM_DEG, TRAM_OFF = 80.0, -100.0


def tram_track(shift):
    u = (math.cos(math.radians(TRAM_DEG)), math.sin(math.radians(TRAM_DEG)))
    n = (-u[1], u[0])
    p = (C[0] + n[0] * (TRAM_OFF + shift), C[1] + n[1] * (TRAM_OFF + shift))
    return [(p[0] - u[0] * 400, p[1] - u[1] * 400), (p[0] + u[0] * 400, p[1] + u[1] * 400)]


TRACKS = [tram_track(-7.2), tram_track(7.2)]


def seg_dist(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def draw():
    rnd = random.Random(7)
    segs = [(s, 6.0, PATH, None) for s in SQUARE] + [(s, 4.0, PATH, None) for s in PIECES]
    segs += [(s, 2.0, 180.0, [(f, t) for i, f, t in FAINT if i == k]) for k, s in enumerate(THIN)]
    segs += [(s, 2.0, 160.0, None) for s in TRACKS]
    rows = []
    for y in range(N):
        row = []
        for x in range(N):
            v = FIELD
            d = math.hypot(x - C[0], y - C[1])
            for lo, hi in ((R_IN, R_OUT), (40.0, 46.0), (0.0, 10.0)):
                a = min(d - lo + 0.5, hi - d + 0.5, 1.0) if lo else min(hi - d + 0.5, 1.0)
                if a > 0:
                    v = max(v, FIELD + a * (PATH - FIELD))
            for (a, b), w, bright, faint in segs:
                dd, t = seg_dist(x, y, a, b)
                al = min(1.0, w / 2 + 0.5 - dd)
                if al > 0:
                    c = bright - FIELD
                    if faint and any(f <= t <= g for f, g in faint):
                        c *= 0.08
                    v = max(v, FIELD + al * c)
            row.append(v + rnd.gauss(0, 5))
        rows.append(row)
    return tr.Image(rows)


def marks():
    circles = [[on_ring(a, r) for a in range(0, 360, 15)] for r in (R_IN, R_OUT, 40.0, 46.0)]
    mid = tram_track(0)
    return circles, [mid]


def line_of(points):
    (x1, y1), (x2, y2) = points
    a = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180
    n = (-math.sin(math.radians(a)), math.cos(math.radians(a)))
    return a, (x1 - C[0]) * n[0] + (y1 - C[1]) * n[1]


def match(truth, paths, deg=1.0, px=2.0):
    k = line_of(truth)
    out = []
    for p in paths:
        kp = line_of(p["points"])
        if tr.similar(k, kp, deg, px):
            out.append(p)
    return out


class Traced(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.img = draw()
        circles, trams = marks()
        cls.res = tr.trace_image(cls.img, circles, trams)
        cls.paths = cls.res["paths"]

    def test_rings_and_centre_disc(self):
        rings = [r for r in self.res["rings"] if r["kind"] == "ring"]
        discs = [r for r in self.res["rings"] if r["kind"] == "disc"]
        self.assertEqual(len(rings), 2)
        self.assertEqual(len(discs), 1)
        outer = rings[0]
        self.assertAlmostEqual(outer["r_in"], R_IN, delta=0.8)
        self.assertAlmostEqual(outer["r_out"], R_OUT, delta=0.8)
        self.assertLess(math.hypot(outer["cx"] - C[0], outer["cy"] - C[1]), 0.5)
        self.assertAlmostEqual(discs[0]["r_out"], 10.0, delta=1.0)

    def test_every_path_found_and_nothing_else(self):
        truth = SQUARE + PIECES + THIN
        for t in SQUARE + THIN:
            self.assertEqual(len(match(t, self.paths)), 1, f"path {line_of(t)}")
        self.assertEqual(len(self.paths), len(truth), [line_of(p["points"]) for p in self.paths])

    def test_square_sides_run_ring_to_ring_as_one_path(self):
        for a, b in SQUARE:
            m = match((a, b), self.paths)
            self.assertEqual(len(m), 1)
            ends = m[0]["points"]
            got = sorted(ends, key=lambda q: math.dist(q, a))
            self.assertLess(math.dist(got[0], a), 2.5)
            self.assertLess(math.dist(got[1], b), 2.5)
            self.assertTrue(m[0]["thick"])

    def test_thin_lines_stay_whole_across_faint_stretches(self):
        for k, (a, b) in enumerate(THIN):
            m = match((a, b), self.paths)
            self.assertEqual(len(m), 1, f"thin line {k} came out in {len(m)} pieces")
            got = sorted(m[0]["points"], key=lambda q: math.dist(q, a))
            self.assertLess(math.dist(got[0], a), 3.0, f"thin line {k} start")
            self.assertLess(math.dist(got[1], b), 3.0, f"thin line {k} end")
            self.assertIn(m[0]["ends_on"][0], ("thick", "ring"))
            self.assertIn(m[0]["ends_on"][1], ("thick", "ring"))

    def test_pieces_stay_apart_and_keep_their_own_direction(self):
        for a, b in PIECES:
            ka = line_of((a, b))
            near = [p for p in self.paths if tr.similar(ka, line_of(p["points"]), 3.0, 30.0)
                    and min(math.dist(q, a) for q in p["points"]) < 4.0]
            self.assertEqual(len(near), 1, f"piece {ka}")
            got = sorted(near[0]["points"], key=lambda q: math.dist(q, a))
            kb = line_of(near[0]["points"])
            self.assertLess(min(abs(ka[0] - kb[0]), 180 - abs(ka[0] - kb[0])), 0.6)
            self.assertLess(math.dist(got[0], a), 3.0)
            self.assertLess(math.dist(got[1], b), 3.0)

    def test_tramline_tracks_go_in_their_own_layer(self):
        for p in self.paths:
            k = line_of(p["points"])
            self.assertFalse(tr.similar(k, (TRAM_DEG, TRAM_OFF), 2.0, 20.0), f"tramline traced as design: {k}")
        found = [line_of(t["points"]) for t in self.res["tramlines"] if t["found"] == "traced"]
        for s in (-7.2, 7.2):
            self.assertTrue(any(tr.similar(k, (TRAM_DEG, TRAM_OFF + s), 0.5, 1.5) for k in found), f"track {s}")

    def test_design_in_metres_validates(self):
        d = tr.to_design(self.res, "CC-0000-XX-0000", {"photo": "", "method": "test", "by": "", "reviewed": False},
                         0.3, 0.08)
        sh.validate(d)
        ring = [s for s in d["shapes"] if s["type"] == "ring"][0]
        self.assertAlmostEqual(ring["r_in"], R_IN / tr.WORK, delta=0.1)
        self.assertLess(abs(ring["cx"]) + abs(ring["cy"]), 0.1)
        self.assertTrue(d["tramlines"])


def as_colour(img, flat, crop):
    """RGB rows (BGR bytes, as rectify.read_image gives) from a brightness image: field brightness maps to
    the crop colour, path brightness to the flattened colour, in between linearly."""
    rows = []
    for row in img.g:
        out = bytearray()
        for v in row:
            t = (v - FIELD) / (PATH - FIELD)
            rgb = [max(0, min(255, int(c + t * (f - c)))) for f, c in zip(flat, crop)]
            out += bytes((rgb[2], rgb[1], rgb[0]))
        rows.append(bytes(out))
    return rows


class ColourMap(unittest.TestCase):
    """Oilseed rape: flattened crop green, standing crop yellow, the two about equally bright. Brightness
    hardly tells them apart; the colour map learnt from the ring does, and the design traces the same."""

    @classmethod
    def setUpClass(cls):
        rows = as_colour(draw(), flat=(105, 200, 125), crop=(205, 190, 35))
        circles, cls.trams = marks()
        cls.circles = circles
        cls.img, cls.info = tr.colour_map(N, N, 3, rows, circles)
        cls.res = tr.trace_image(cls.img, circles, cls.trams)

    def test_colour_separates_where_brightness_does_not(self):
        self.assertEqual(self.info["used"], "colour")
        self.assertLess(abs(self.info["brightness_separation_sd"]), 1.0)
        self.assertGreater(self.info["separation_sd"], 3.0)

    def test_flattened_comes_out_bright(self):
        on, off = self.img.at(C[0] + R_IN + 3, C[1]), self.img.at(C[0] + 100, C[1] + 70)
        self.assertGreater(on - off, 60)

    def test_design_traces_the_same(self):
        for t in SQUARE + THIN:
            self.assertEqual(len(match(t, self.res["paths"])), 1, f"path {line_of(t)}")
        self.assertEqual(len(self.res["paths"]), len(SQUARE + PIECES + THIN))
        self.assertEqual(self.res["areas"], [])


# a filled design: two flattened triangles, one with a standing triangle left inside it, a thin line,
# and a tramline whose wheel tracks run through the first triangle
TRI_A = [(95.0, 105.0), (235.0, 95.0), (150.0, 215.0)]
TRI_A_HOLE = [(135.5, 128.0), (182.3, 124.7), (153.9, 164.8)]   # A shrunk about its incentre: 3 m of A all round
TRI_B = [(205.0, 235.0), (285.0, 250.0), (225.0, 300.0)]
LINE = ((60.0, 250.0), (150.0, 322.0))
TRAM2_DEG, TRAM2_OFF = 60.0, -10.0


def in_tri(x, y, tri):
    s = []
    for (x1, y1), (x2, y2) in zip(tri, tri[1:] + tri[:1]):
        s.append((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1))
    return all(v >= 0 for v in s) or all(v <= 0 for v in s)


def draw_filled():
    rnd = random.Random(11)
    u = (math.cos(math.radians(TRAM2_DEG)), math.sin(math.radians(TRAM2_DEG)))
    n = (-u[1], u[0])
    rows = []
    for y in range(N):
        row = []
        for x in range(N):
            v = FIELD
            d = math.hypot(x - C[0], y - C[1])
            if R_IN - 0.5 <= d <= R_OUT + 0.5:
                v = PATH
            flat = (in_tri(x, y, TRI_A) and not in_tri(x, y, TRI_A_HOLE)) or in_tri(x, y, TRI_B)
            if flat:
                v = PATH
            if seg_dist(x, y, *LINE)[0] <= 1.5:
                v = PATH - 20
            off = (x - C[0]) * n[0] + (y - C[1]) * n[1] - TRAM2_OFF
            if any(abs(off - s) <= 1.0 for s in (-7.2, 7.2)):
                v = 120.0 if flat else 160.0          # bare soil: darker than flattened crop, brighter than standing
            row.append(v + rnd.gauss(0, 5))
        rows.append(row)
    return tr.Image(rows)


class Areas(unittest.TestCase):
    """Filled areas come out as polygons with their corners, a standing island as a standing polygon,
    a thin line still as a path, and nothing traced along the areas' edges."""

    @classmethod
    def setUpClass(cls):
        u = (math.cos(math.radians(TRAM2_DEG)), math.sin(math.radians(TRAM2_DEG)))
        n = (-u[1], u[0])
        p = (C[0] + n[0] * TRAM2_OFF, C[1] + n[1] * TRAM2_OFF)
        trams = [[(p[0] - u[0] * 400, p[1] - u[1] * 400), (p[0] + u[0] * 400, p[1] + u[1] * 400)]]
        circles = [[on_ring(a, r) for a in range(0, 360, 15)] for r in (R_IN, R_OUT)]
        cls.res = tr.trace_image(draw_filled(), circles, trams)

    def corners_match(self, poly, tri, tol):
        return all(any(math.dist(c, q) <= tol for q in poly["points"]) for c in tri)

    def test_triangles_are_polygons(self):
        flat = [a for a in self.res["areas"] if a["fill"] == "flat"]
        self.assertEqual(len(flat), 2, [len(a["points"]) for a in flat])
        for tri in (TRI_A, TRI_B):
            hit = [a for a in flat if self.corners_match(a, tri, 4.0)]      # 0.5 m
            self.assertEqual(len(hit), 1, f"triangle {tri}")
            self.assertLessEqual(len(hit[0]["points"]), 4)

    def test_standing_island_inside(self):
        standing = [a for a in self.res["areas"] if a["fill"] == "standing"]
        self.assertEqual(len(standing), 1)
        self.assertTrue(self.corners_match(standing[0], TRI_A_HOLE, 4.0))

    def test_line_is_a_path_and_edges_are_not(self):
        self.assertEqual(len(match(LINE, self.res["paths"])), 1)
        self.assertEqual(len(self.res["paths"]), 1, [p["points"] for p in self.res["paths"]])

    def test_design_has_polygons(self):
        d = tr.to_design(self.res, "CC-0000-XX-0000", {"photo": "", "method": "test", "by": "", "reviewed": False},
                         0.3, 0.08)
        sh.validate(d)
        self.assertEqual(sum(s["type"] == "polygon" for s in d["shapes"]), 3)


# a curved design, at a larger size (R2 = 190 px): a full ring and a broken one round the centre, a centre
# disc with a standing C cut into it (as flattened crop: an arc either side of the C, the disc inside it, the
# gap), an off-centre circle, a lens (two arcs meeting at points), a thin curved path, and a tramline
N2, C2 = 420, (210.0, 210.0)
R2_IN, R2_OUT = 190.0, 196.0
RING2 = (140.0, 148.0)
ARC2 = (112.0, 124.0, 30.0, 250.0)                 # r_in, r_out, from, to (degrees, image angles)
DISC2, C_CUT = 40.0, (20.0, 30.0, 100.0, 400.0)    # the C runs 100 to 400 (= 40) degrees: the gap is 40 to 100
OFF = (247.5, 145.05, 12.0)
LENS = ((133.5, 174.35, 20.0), (145.5, 194.35, 20.0))
CURVE = ((210.0 + 400 * math.cos(math.radians(120)), 210.0 + 400 * math.sin(math.radians(120))), 230.0, 288.0, 312.0, 2.5)
TRAM3_DEG = 75.0


def ang_in(a, a0, a1):
    return (a - a0) % 360 <= (a1 - a0)


def flat_curved(x, y):
    d = math.hypot(x - C2[0], y - C2[1])
    a = math.degrees(math.atan2(y - C2[1], x - C2[0])) % 360
    if R2_IN <= d <= R2_OUT or RING2[0] <= d <= RING2[1]:
        return True
    if d > R2_OUT:
        return False
    if ARC2[0] <= d <= ARC2[1] and ang_in(a, ARC2[2], ARC2[3]):
        return True
    if d <= DISC2:
        return not (C_CUT[0] <= d <= C_CUT[1] and ang_in(a, C_CUT[2], C_CUT[3]))
    if math.hypot(x - OFF[0], y - OFF[1]) <= OFF[2] or all(math.hypot(x - cx, y - cy) <= r for cx, cy, r in LENS):
        return True
    (cx, cy), r, a0, a1, w = CURVE
    return abs(math.hypot(x - cx, y - cy) - r) <= w / 2 and ang_in(math.degrees(math.atan2(y - cy, x - cx)) % 360, a0, a1)


def draw_curved():
    rnd = random.Random(3)
    u = (math.cos(math.radians(TRAM3_DEG)), math.sin(math.radians(TRAM3_DEG)))
    rows = []
    for y in range(N2):
        row = []
        for x in range(N2):
            v = PATH if flat_curved(x + 0.5, y + 0.5) else FIELD
            off = -(x - C2[0]) * u[1] + (y - C2[1]) * u[0]
            if any(abs(off - s) <= 1.0 for s in (-7.2, 7.2)) and math.hypot(x - C2[0], y - C2[1]) < R2_IN:
                v = 140.0
            row.append(v + rnd.gauss(0, 12))
        rows.append(row)
    return tr.Image(rows)


class Curves(unittest.TestCase):
    """Rings and arcs round the centre come out as rings and arcs, an off-centre circle as a circle, a lens
    as two curved edges meeting at its points, and a thin curved path as an arc. The synthetic draws pixel
    centres at +0.5, so positions are compared to within a pixel."""

    @classmethod
    def setUpClass(cls):
        mid = (R2_IN + R2_OUT) / 2
        circles = [[(C2[0] + mid * math.cos(math.radians(a)), C2[1] + mid * math.sin(math.radians(a)))
                    for a in range(0, 360, 30)]]
        u = (math.cos(math.radians(TRAM3_DEG)), math.sin(math.radians(TRAM3_DEG)))
        trams = [((C2[0] - 205 * u[0], C2[1] - 205 * u[1]), (C2[0] + 205 * u[0], C2[1] + 205 * u[1]))]
        cls.res = tr.trace_image(draw_curved(), circles, trams)
        cls.bands = [a["band"] for a in cls.res["areas"] if "band" in a]
        cls.other = [a for a in cls.res["areas"] if "band" not in a]

    def band(self, r_in, r_out, a0=None, sweep=None):
        for b in self.bands:
            if abs(b["r_in"] - r_in) <= 1 and abs(b["r_out"] - r_out) <= 1:
                if a0 is None and "a0" not in b:
                    return b
                if a0 is not None and "a0" in b and abs(math.degrees(b["sweep"]) - sweep) <= 3 and \
                        abs((math.degrees(b["a0"]) - a0 + 180) % 360 - 180) <= 3:
                    return b
        return None

    def test_full_ring(self):
        self.assertIsNotNone(self.band(*RING2), self.bands)

    def test_broken_ring_is_an_arc(self):
        self.assertIsNotNone(self.band(ARC2[0], ARC2[1], ARC2[2], ARC2[3] - ARC2[2]), self.bands)

    def test_c_cut_into_the_disc(self):
        sweep_c = C_CUT[3] - C_CUT[2]
        self.assertIsNotNone(self.band(0, C_CUT[0], C_CUT[2], sweep_c), self.bands)       # inside the C
        self.assertIsNotNone(self.band(C_CUT[1], DISC2, C_CUT[2], sweep_c), self.bands)   # outside it
        self.assertIsNotNone(self.band(0, DISC2, C_CUT[3] % 360, 360 - sweep_c), self.bands)  # the gap
        self.assertEqual(len(self.bands), 5)

    def test_off_centre_circle(self):
        circles = [a["circle"] for a in self.other if "circle" in a]
        self.assertEqual(len(circles), 1)
        x, y, r = circles[0]
        self.assertLess(math.dist((x + 0.5, y + 0.5), OFF[:2]), 1.0)
        self.assertAlmostEqual(r, OFF[2], delta=0.5)

    def test_lens_has_two_curved_edges(self):
        lens = [a for a in self.other if "points" in a]
        self.assertEqual(len(lens), 1)
        (ax, ay, r), (bx, by, _) = LENS
        d = math.dist((ax, ay), (bx, by))
        h = math.sqrt(r * r - d * d / 4)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        tips = [(mx + h * (by - ay) / d, my - h * (bx - ax) / d), (mx - h * (by - ay) / d, my + h * (bx - ax) / d)]
        pts = [(x + 0.5, y + 0.5) for x, y in lens[0]["points"]]
        self.assertEqual(len(pts), 2)
        self.assertTrue(all(min(math.dist(t, p) for p in pts) <= 2.5 for t in tips), (pts, tips))
        self.assertTrue(all(m is not None for m in lens[0]["mids"]))

    def test_curved_path(self):
        self.assertEqual(len(self.res["curves"]), 1)
        cv = self.res["curves"][0]
        (tx, ty), tr_, a0, a1, _ = CURVE
        cx, cy, r = cv["circle"]
        for k in range(11):        # points along the true curve lie on the traced one
            a = math.radians(a0 + (a1 - a0) * k / 10)
            q = (tx + tr_ * math.cos(a) - 0.5, ty + tr_ * math.sin(a) - 0.5)
            self.assertLess(abs(math.hypot(q[0] - cx, q[1] - cy) - r), 1.0)
        self.assertAlmostEqual(math.degrees(cv["sweep"]), a1 - a0, delta=2.0)
        self.assertEqual(self.res["paths"], [])

    def test_design_validates_and_draws(self):
        d = tr.to_design(self.res, "CC-TEST", {}, 0.2, 0.02)
        sh.validate(d)
        kinds = sorted(s["type"] for s in d["shapes"])
        self.assertEqual(kinds.count("arc"), 5)          # three arcs of the C design, the broken ring, the curve
        self.assertIn("A", sh.to_svg(d))


def draw_soft(paths, breaks=()):
    """A ring and straight paths whose sides fade over soft px either side: ((a, b), height, half-width full, soft),
    left undrawn at the shares of their length in breaks (path, from, to)."""
    rnd = random.Random(3)
    rows = []
    for y in range(N):
        row = []
        for x in range(N):
            d = math.hypot(x - C[0], y - C[1])
            v = FIELD + max(0.0, min(d - R_IN + 0.5, R_OUT - d + 0.5, 1.0)) * (PATH - FIELD)
            for k, ((a, b), high, full, soft) in enumerate(paths):
                dd, t = seg_dist(x, y, a, b)
                if not any(k == j and lo <= t <= hi for j, lo, hi in breaks):
                    v = max(v, FIELD + high * max(0.0, min(1.0, (full + soft - dd) / soft)))
            row.append(v + rnd.gauss(0, 1.0))
        rows.append(row)
    return tr.Image(rows)


class NoWidth(unittest.TestCase):
    """A thick path so soft that its two edges show together nowhere along it (edge_width gives None). It is still
    traced, and its width says it is uncertain; a path with sharp edges, in the same photo, says nothing."""
    SOFT, SHARP = (on_ring(20), on_ring(170)), (on_ring(200), on_ring(340))
    ACROSS = [(on_ring(a), on_ring(-a)) for a in (72, 111)]     # they cross SOFT a third of the way along, and two thirds

    def trace(self, sharp, breaks):
        img = draw_soft([(self.SOFT, 40.0, 0.0, 9.0)] + [(s, 110.0, 2.5, 1.0) for s in sharp], breaks)
        got = []
        measure = tr.edge_width

        def edge_width(*a, **k):
            got.append(measure(*a, **k))
            return got[-1]
        with mock.patch.object(tr, "edge_width", edge_width):
            res = tr.trace_image(img, [[on_ring(a, r) for a in range(0, 360, 15)] for r in (R_IN, R_OUT)], [])
        self.assertIn(None, got)                   # the photo does what the test is about
        d = tr.to_design(res, "CC-TEST", {}, 0.2, 0.02)
        sh.validate(d)
        return res["paths"], d

    def check(self, sharp, breaks, pieces):
        paths, d = self.trace(sharp, breaks)
        soft = match(self.SOFT, paths)
        self.assertEqual((len(soft), len(paths)), (pieces, pieces + len(sharp)))      # none dropped, none added
        for p in soft:
            self.assertTrue(p["width_uncertain"])
            self.assertGreater(p["width_px"], tr.THICK_PX)     # its ridge's width at half height, not a made-up one
        for s in sharp:
            self.assertFalse(match(s, paths)[0]["width_uncertain"])
        drawn = [s for s in d["shapes"] if s["type"] == "path"]
        self.assertEqual(sorted(s.get("width_uncertain", False) for s in drawn), [False] * len(sharp) + [True] * pieces)
        self.assertEqual(sum("width_uncertain" in s for s in drawn), pieces)       # a measured width carries no mark
        return soft

    def test_whole_path_is_kept_and_marked(self):
        p = self.check([self.SHARP], (), 1)[0]
        got = sorted(p["points"], key=lambda q: math.dist(q, self.SOFT[0]))
        self.assertLess(max(math.dist(q, e) for q, e in zip(got, self.SOFT)), 3.0)

    def test_pieces_of_one_are_marked_too(self):
        self.check([self.SHARP] + self.ACROSS, [(0, 0.33, 0.67)], 2)


class Pieces(unittest.TestCase):
    def st(self, spans):
        """Stretches from (length px, path rate, control rate)."""
        out, t = [], 0.0
        for L, f, fc in spans:
            out.append({"a": (t, "thin", 0), "b": (t + L, "thin", 0), "f": f, "fc": fc})
            t += L
        return out

    def test_short_clear_stretch_is_bridged(self):
        st = self.st([(60, 0.9, 0.2), (30, 0.1, 0.2), (60, 0.9, 0.2)])
        self.assertEqual(tr.parts_of(st), [(0, 2)])

    def test_long_clear_stretch_splits(self):
        st = self.st([(60, 0.9, 0.2), (40, 0.1, 0.2), (40, 0.05, 0.1), (60, 0.9, 0.2)])
        self.assertEqual(tr.parts_of(st), [(0, 0), (3, 3)])

    def test_faint_is_not_clear(self):
        st = self.st([(60, 0.9, 0.2), (90, 0.4, 0.2), (60, 0.9, 0.2)])
        self.assertEqual(tr.parts_of(st), [(0, 2)])

    def test_resample_keeps_the_mean(self):
        img = tr.Image([[float(x + 2 * y) for x in range(8)] for y in range(8)])
        half = img.resample(0.5)
        self.assertEqual((half.w, half.h), (4, 4))
        self.assertAlmostEqual(half.g[1][2], ((4 + 5) / 2) + 2 * ((2 + 3) / 2), places=9)


# ---------------------------------------------------------------- scale from the wheel gauge

IDENTITY = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
DOUBLE = [[2, 0, 0], [0, 2, 0], [0, 0, 1]]          # a correction that doubles every distance
TILT = [[1, 0.1, 0], [0.05, 1.2, 0], [0.0004, 0.0002, 1]]


def gauge_record(h, entries, used, ring_r=120.0):
    """A solved correction as rectify saves it: H, one set of snapped lines and the ones it used."""
    ring = [[(480 + ring_r * math.cos(2 * math.pi * k / 24), 370 + ring_r * math.sin(2 * math.pi * k / 24))
             for k in range(24)]]
    return {"marks": {"circles": ring},
            "result": {"H": h, "snapped": [entries], "tramlines": [used] if used else []}}


def level(y, half=10.0, ok=True):
    return {"line": [[0.0, y], [999.0, y]], "ok": ok, "half_width_px": half}


class WheelGauge(unittest.TestCase):
    def test_across_the_tracks_in_the_corrected_image(self):
        lines = [level(60.0), level(210.0), level(510.0)]
        used = [e["line"] for e in lines]
        self.assertEqual(tr.wheel_gauge(gauge_record(IDENTITY, lines, used)), (20.0, 3))
        g, n = tr.wheel_gauge(gauge_record(DOUBLE, lines, used))
        self.assertAlmostEqual(g, 40.0, places=9)

    def test_measured_across_the_corrected_line_near_the_formation(self):
        # under a projective correction the gauge varies along the line: it is taken at the point nearest
        # the formation's centre, across the line as corrected
        e = level(370.0)
        g, _ = tr.wheel_gauge(gauge_record(TILT, [e], []))
        f = (480.0, 370.0)
        a, b = tr.hg.apply(TILT, (f[0], f[1] + 10)), tr.hg.apply(TILT, (f[0], f[1] - 10))
        f0, f1 = tr.hg.apply(TILT, f), tr.hg.apply(TILT, (f[0] + 1, f[1]))
        v = (f1[0] - f0[0], f1[1] - f0[1])
        across = abs(v[0] * (a[1] - b[1]) - v[1] * (a[0] - b[0])) / math.hypot(*v)
        self.assertAlmostEqual(g, across, places=9)
        self.assertNotAlmostEqual(g, math.dist(a, b), places=3)   # not merely the distance between the points

    def test_a_lone_tramline_counts(self):
        self.assertEqual(tr.wheel_gauge(gauge_record(IDENTITY, [level(60.0)], [])), (20.0, 1))

    def test_lines_the_check_dropped_do_not(self):
        lines = [level(60.0), level(210.0), level(360.0, half=14.0)]
        self.assertEqual(tr.wheel_gauge(gauge_record(IDENTITY, lines, [e["line"] for e in lines[:2]])), (20.0, 2))

    def test_none_snapped(self):
        self.assertEqual(tr.wheel_gauge(gauge_record(IDENTITY, [level(60.0, ok=False)], [])), (None, 0))


# ---------------------------------------------------------------- rescaling a trace

def a_trace():
    design = {"formation_id": "CC-2020-GB-0001", "units": "m", "north_deg": None, "err_m": 0.3, "scale_rel_err": 0.02,
              "source": {"photo": "https://example.org/p.jpg", "by": "trace.py (automatic draft)", "reviewed": False,
                         "method": "src/geometry/vectorise.py: flattened-crop map; outer diameter given as 75.1 m"},
              "shapes": [{"type": "ring", "cx": 0.4, "cy": -0.2, "r_in": 35.0, "r_out": 37.55, "id": "ring01"},
                         {"type": "path", "points": [[1.0, 2.0], [10.0, -4.0]], "width": 0.9, "id": "path01"},
                         {"type": "polygon", "points": [[0, 0], [4, 0], [4, 4]], "mids": [None, [4.5, 2.0], None],
                          "fill": "flat", "err": 0.2, "id": "area01"}],
              "tramlines": [{"type": "path", "points": [[-80.0, 5.0], [80.0, 6.0]], "width": 0.25, "id": "tramline1"}],
              "idealised": {"rotation": 12, "mirror_deg": None, "centre": [0.4, -0.2], "score": 0.5,
                            "mirror_score": 0.3},
              "measured": {"shapes": [{"type": "circle", "cx": 0.1, "cy": 0.0, "r": 37.5, "id": "ring01"}]}}
    draft = {"formation_id": "CC-2020-GB-0001", "status": "accepted", "note": "",
             "work": {"px_per_m": 8.0, "scale_from_corrected": 0.7, "centre_px": [400.0, 380.0],
                      "round_affine": [[1.01, 0.0, -3.0], [0.0, 0.99, 2.0]],
                      "construction": [{"type": "line", "points": [[1.0, 1.0], [9.0, 3.0]], "used_m": 8.2,
                                        "rms_m": 0.1},
                                       {"type": "circle", "cx": 0.4, "cy": -0.2, "r": 20.0, "used_m": 90.0,
                                        "rms_m": 0.1}],
                      "vectorise": {"circles": [37.55, 35.0], "edge_rms_m": 0.15,
                                    "symmetry": {"order": 12, "centre": [0.4, -0.2]}}},
             "design": design}
    final = dict(design, source=dict(design["source"], reviewed=True, reviewed_at="2026-12-21T07:33:41+00:00",
                                     note="accepted as drafted"))
    return draft, final


class Rescale(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.old = tr.DRAFTS, tr.FINAL
        tr.DRAFTS, tr.FINAL = root / "drafts", root
        tr.DRAFTS.mkdir()
        self.draft, final = a_trace()
        tr.save_draft(self.draft)
        (root / "CC-2020-GB-0001.json").write_text(json.dumps(final))

    def tearDown(self):
        tr.DRAFTS, tr.FINAL = self.old
        self.tmp.cleanup()

    def test_every_length_and_the_frame(self):
        k = 0.83
        before = tr.frame(json.loads(json.dumps(self.draft)))
        d = tr.rescale("CC-2020-GB-0001", k, "wheel gauge assumed 1.9 m", 0.1)
        s = d["design"]["shapes"]
        self.assertAlmostEqual(s[0]["r_out"], 37.55 * k, places=3)
        self.assertAlmostEqual(s[0]["cx"], 0.4 * k, places=3)
        self.assertEqual(s[1]["points"], [[0.83, 1.66], [8.3, -3.32]])
        self.assertAlmostEqual(s[1]["width"], 0.9 * k, places=3)
        self.assertEqual(s[2]["mids"][1], [3.735, 1.66])
        self.assertAlmostEqual(s[2]["err"], 0.2 * k, places=3)
        self.assertEqual(d["design"]["tramlines"][0]["points"][0], [-66.4, 4.15])
        self.assertAlmostEqual(d["design"]["measured"]["shapes"][0]["r"], 37.5 * k, places=3)
        self.assertEqual(d["design"]["idealised"]["centre"], [0.332, -0.166])
        self.assertAlmostEqual(d["design"]["err_m"], 0.3 * k, places=2)
        self.assertEqual(d["work"]["construction"][0]["points"][1], [7.47, 2.49])
        self.assertEqual(d["work"]["construction"][1]["r"], 16.6)
        self.assertEqual(d["work"]["vectorise"]["circles"], [31.17, 29.05])
        # the overlay still lines up: a point of the design lands on the same corrected-photo pixel
        after = tr.frame(d)
        for p in ([0.4, -0.2], [10.0, -4.0], [-30.0, 22.0]):
            q = tr.to_px(before, p)
            r = tr.to_px(after, [p[0] * k, p[1] * k])
            self.assertAlmostEqual(q[0], r[0], places=6)
            self.assertAlmostEqual(q[1], r[1], places=6)

    def test_method_and_uncertainty_and_the_accepted_trace(self):
        tr.rescale("CC-2020-GB-0001", 0.83, "wheel gauge assumed 1.9 m (24.0 px, median of 3 tramlines)", 0.1)
        final = json.loads((tr.FINAL / "CC-2020-GB-0001.json").read_text())
        self.assertEqual(final["source"]["method"], "src/geometry/vectorise.py: flattened-crop map; "
                                                    "wheel gauge assumed 1.9 m (24.0 px, median of 3 tramlines)")
        self.assertEqual(final["scale_rel_err"], 0.1)
        self.assertTrue(final["source"]["reviewed"])                 # the review stands
        self.assertEqual(final["source"]["note"], "accepted as drafted")
        self.assertAlmostEqual(final["shapes"][0]["r_out"], 37.55 * 0.83, places=3)
        self.assertEqual(tr.load_draft("CC-2020-GB-0001")["design"]["source"]["method"], final["source"]["method"])


if __name__ == "__main__":
    unittest.main()
