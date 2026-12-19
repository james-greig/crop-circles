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

import math
import random
import sys
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
