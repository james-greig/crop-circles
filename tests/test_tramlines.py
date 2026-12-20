"""Tramlines for perspective correction (offline, synthetic photos).

Snapping a rough mark to the middle of its wheel tracks, in brightness or in
colour alone; finding the set's other tramlines from one; retrying a doubtful
line with what the set agrees on; and the correction's agreement check, which
drops a line that disagrees with the others and weights the solve by how
precisely each mark was placed.

Run: python3 -m unittest discover tests
"""

import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "ingest"))

from geometry import homography as hg  # noqa: E402
from geometry import rectify  # noqa: E402
from geometry import tramlines as tl  # noqa: E402

W, H = 900, 640
ANGLE = math.radians(28)
U = (math.cos(ANGLE), math.sin(ANGLE))
N = (-U[1], U[0])
CENTRE = (450, 320)
RADIUS = 80


def field(tramlines, colour_only=False, track_depth=35.0, seed=1):
    """BGR rows of a synthetic field: noisy crop with drill rows, a pair of tracks 16 px apart along each
    tramline (offsets along N from the origin), and a bright disc for the formation."""
    rnd = random.Random(seed)
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            d = x * N[0] + y * N[1]
            v = 2.5 * math.sin(d / 1.7) + rnd.gauss(0, 6)
            t = 0.0
            for c in tramlines:
                for s in (-8, 8):
                    t += math.exp(-((d - c - s) ** 2) / 3.0)
            if colour_only:
                # tan tracks in green wheat, about as bright as the wheat
                b, g, r = 60 + v, 150 + v - track_depth * t, 120 + v + track_depth * t
            else:
                b = g = r = 150 + v - track_depth * t
            if (x - CENTRE[0]) ** 2 + (y - CENTRE[1]) ** 2 < RADIUS ** 2:
                b, g, r = 200 + v, 230 + v, 200 + v
            row += bytes(max(0, min(255, int(c))) for c in (b, g, r))
        rows.append(bytes(row))
    return rows


def ring(n=16):
    return [[(CENTRE[0] + RADIUS * math.cos(2 * math.pi * k / n), CENTRE[1] + RADIUS * math.sin(2 * math.pi * k / n))
             for k in range(n)]]


def mark(offset, shift=0.0, turn_deg=0.0, along=0.0, half=180):
    """A rough click: the tramline at offset, moved and turned."""
    a = ANGLE + math.radians(turn_deg)
    p = (N[0] * (offset + shift) + U[0] * along, N[1] * (offset + shift) + U[1] * along)
    return ((p[0] - half * math.cos(a), p[1] - half * math.sin(a)), (p[0] + half * math.cos(a), p[1] + half * math.sin(a)))


def placed(r):
    (x1, y1), (x2, y2) = r["line"]
    mid = ((x1 + x2) / 2, (y1 + y2) / 2)
    return mid[0] * N[0] + mid[1] * N[1], math.degrees(math.atan2(y2 - y1, x2 - x1))


class Snap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = [-210.0, -70.0, 210.0, 350.0]     # one spacing apart, but for the one under the disc
        cls.chans = tl.channels(W, H, 3, field(cls.lines))
        cls.exclude = tl.formation_area(ring())

    def test_a_rough_mark_snaps_to_the_middle_of_its_tracks(self):
        r = tl.snap(self.chans, mark(210, shift=7, turn_deg=1.2, along=300), self.exclude)
        self.assertTrue(r["ok"], r)
        off, deg = placed(r)
        self.assertAlmostEqual(off, 210, delta=0.15)
        self.assertAlmostEqual(deg, math.degrees(ANGLE), delta=0.05)
        self.assertAlmostEqual(r["half_width_px"], 8, delta=0.3)
        self.assertEqual(r["sign"], -1)
        self.assertGreater(min(r["support"]), 0.8)
        self.assertAlmostEqual(r["moved_px"], 7, delta=0.5)

    def test_no_tracks_no_snap(self):
        r = tl.snap(self.chans, mark(280, along=300), self.exclude)
        self.assertFalse(r["ok"])
        self.assertEqual(r["line"], [list(p) for p in mark(280, along=300)])

    def test_the_rest_of_the_set_is_found_from_one(self):
        ref = tl.snap(self.chans, mark(210, shift=4, along=300), self.exclude)
        found = tl.find_parallel(self.chans, ref, self.exclude)
        offs = sorted(placed(r)[0] for r in found)
        self.assertEqual(len(offs), 3, offs)
        for got, want in zip(offs, [-210, -70, 350]):
            self.assertAlmostEqual(got, want, delta=0.3)
        self.assertTrue(all(r["found"] for r in found))

    def test_a_doubtful_line_is_retried_with_what_the_set_agrees_on(self):
        # the third mark is turned 4 degrees and 14 px off: beyond the search on its own
        marks = [mark(-70, shift=3, along=300), mark(350, shift=-2, along=300),
                 mark(-210, shift=14, turn_deg=4, along=450)]
        res = tl.snap_set(self.chans, marks, self.exclude)
        self.assertTrue(all(r["ok"] for r in res), res)
        self.assertTrue(res[2].get("retried"))
        self.assertAlmostEqual(placed(res[2])[0], -210, delta=0.5)


class Colour(unittest.TestCase):
    def test_tracks_that_differ_only_in_colour(self):
        chans = tl.channels(W, H, 3, field([210.0], colour_only=True))
        r = tl.snap(chans, mark(210, shift=5, along=300), tl.formation_area(ring()))
        self.assertTrue(r["ok"], r)
        self.assertNotEqual(r["channel"], "brightness")
        self.assertAlmostEqual(placed(r)[0], 210, delta=0.3)


# ---------------------------------------------------------------- agreement check

CAMERA = [[9.0, 1.2, 600.0], [0.5, 6.5, 420.0], [0.0009, 0.0042, 1.0]]
CHECK = [(0, 0), (10, 0), (0, 10), (30, 30), (-25, 15), (40, -20), (-30, -30)]


def scale_errors(result):
    total = hg.mat_mul(result["H"], CAMERA)
    pts = [hg.apply(total, p) for p in CHECK]
    ratios = [math.dist(pts[i], pts[j]) / math.dist(CHECK[i], CHECK[j])
              for i in range(len(CHECK)) for j in range(i + 1, len(CHECK))]
    mean = sum(ratios) / len(ratios)
    return max(abs(r / mean - 1) for r in ratios)


def shoot(points, noise, rnd):
    return [(hg.apply(CAMERA, p)[0] + rnd.gauss(0, noise), hg.apply(CAMERA, p)[1] + rnd.gauss(0, noise))
            for p in points]


class Agreement(unittest.TestCase):
    def setUp(self):
        rnd = random.Random(4)
        self.circles = [shoot([(20 * math.cos(2 * math.pi * k / 16), 20 * math.sin(2 * math.pi * k / 16))
                               for k in range(16)], 2.0, rnd)]       # a ring clicked to about 2 px
        self.lines = []
        for x in (-48, -24, 0, 24, 48):                              # tramlines snapped to about 0.2 px
            a, b = shoot([(x, -60), (x, 60)], 0.2, rnd)
            self.lines.append((a, b))

    def test_precise_tramlines_outweigh_a_rough_ring(self):
        plain = hg.solve(self.circles, [self.lines], 1200, 900, [True])
        res, check, *_ = rectify.solve_checked(self.circles, [self.lines], [True], 1200, 900, [0.2])
        self.assertEqual(check["status"], "agree", check)
        self.assertLess(scale_errors(res), scale_errors(plain))
        self.assertLess(scale_errors(res), 0.004)

    def test_a_line_that_disagrees_is_dropped(self):
        bad = list(self.lines)
        (x1, y1), (x2, y2) = bad[3]
        bad[3] = ((x1 + 9, y1), (x2 - 3, y2))     # not on the tramline: shifted and turned
        res, check, sets, *_ = rectify.solve_checked(self.circles, [bad], [True], 1200, 900, [0.2],
                                                     [[f"line {j + 1}" for j in range(5)]])
        self.assertEqual(check["status"], "fixed", check)
        self.assertEqual(check["steps"], ["dropped line 4: the lines agree better without it"])
        self.assertEqual(len(sets[0]), 4)
        self.assertLess(scale_errors(res), 0.006)

    def test_a_set_that_cannot_agree_is_not_used(self):
        rnd = random.Random(9)
        wild = [tuple(shoot([(x + rnd.uniform(-10, 10), -60), (x + rnd.uniform(-10, 10), 60)], 0.2, rnd))
                for x in (-48, -24, 0, 24, 48)]
        res, check, sets, even, *_ = rectify.solve_checked(self.circles, [wild], [True], 1200, 900, [0.2])
        self.assertIn(check["status"], ("partly used", "fixed"), check)
        self.assertTrue(any(st.startswith("set 1:") for st in check["steps"]), check)


if __name__ == "__main__":
    unittest.main()
