"""Arcs that are not in the field, which the tracer used to draw (docs/notes/false-arcs-2026-12.md), each on a made-up
photo whose right answer is known. A missing true arc is as bad as a false one, so each has true arcs beside it.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import math
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

N, K = 800, 10.0                       # photo px, px per metre
F = {"cx": 400.0 * 8 / K, "cy": 400.0 * 8 / K, "s": 8 / K, "work": 8.0, "A": None, "Ainv": None}
RING = (29.0, 30.0)
GAIN = 0.2                             # a thin curve shows this share of what wide flattened crop does
WAY = math.radians(28)                 # the tramlines' direction
LINES = (-14.0, 9.0)                   # ... and how far each one's middle passes from the design's centre


def curve(k, n=6):
    """A thin curve of the design from the middle disc to the ring, as points (m): the k-th of n."""
    a, r = 2 * math.pi * k / n, 18.0
    t = np.radians(np.linspace(0, 360, 3601))
    x, y = 18.0 + r * np.cos(t), 9.0 + r * np.sin(t)
    q = np.hypot(x, y)
    on = np.nonzero((q > 4.5) & (q < 29.5) & (x * 9 - y * 18 < 0))[0]
    run = max(np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1), key=len)
    x, y = x[run], y[run]
    return np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)], 1)


def tramlines():
    u, n = np.array([math.cos(WAY), math.sin(WAY)]), np.array([-math.sin(WAY), math.cos(WAY)])
    return [{"id": f"tramline{i + 1}", "type": "path", "width": 0.25,
             "points": [list(map(float, d * n - 45 * u)), list(map(float, d * n + 45 * u))]} for i, d in enumerate(LINES)]


def photo(curves=(), discs=6, seed=0):
    """A ring, a middle disc, discs round it, thin curves (points, m), and two tramlines, brighter than the crop."""
    px = lambda p: np.round((np.asarray(p, float) * [K, -K] + 400 - 0.5) * 16).astype(np.int32)  # noqa: E731
    m = np.zeros((N, N), np.uint8)
    for r, v in ((RING[1], 1), (RING[0], 0), (5.0, 1)):
        cv2.circle(m, (6392, 6392), int(r * K * 16), v, -1, cv2.LINE_8, 4)
    for k in range(discs):
        a = 2 * math.pi * k / discs + 0.96
        cv2.circle(m, tuple(int(v) for v in px((18 * math.cos(a), 18 * math.sin(a)))), int(4 * K * 16), 1, -1, cv2.LINE_8, 4)
    rng = np.random.default_rng(seed)
    flat, standing = np.array([110, 190, 200.0]), np.array([50, 115, 95.0])     # BGR
    soft = m.astype(np.float32)
    if curves:
        thin = np.zeros_like(m)
        for c in curves:
            cv2.polylines(thin, [px(c)], False, 1, 2, cv2.LINE_8, 4)
        soft = np.maximum(soft, GAIN * thin)
    soft = cv2.GaussianBlur(soft, (0, 0), 0.8)[..., None]
    img = standing * (1 - soft) + flat * soft
    track = np.zeros_like(m)
    n = np.array([-math.sin(WAY), math.cos(WAY)])
    for t in tramlines():
        for side in (-0.9, 0.9):
            a, b = (px(np.asarray(p) + side * n) for p in t["points"])
            cv2.line(track, tuple(int(v) for v in a), tuple(int(v) for v in b), 1, 4, cv2.LINE_8, 4)
    on = (track > 0) & (m == 0)
    img[on] = img[on] * 0.4 + flat * 0.6
    img += rng.normal(0, 10, (N, N, 3))
    return np.clip(img, 0, 255).astype(np.uint8)


def arcs(res):
    return [s for s in res["shapes"] if s["type"] == "arc"]


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class TracksInTheAverage(unittest.TestCase):
    """Wheel tracks averaged over a six-fold design are fainter lines six times round it, which the curve search used to
    join into arcs, in the tidied layer only."""

    def test_no_arc_is_drawn_from_them(self):
        res = vz.vectorise(photo(), F, None, RING, tramlines(), idealise=True)
        self.assertEqual(res["info"]["symmetry"]["order"], 6)
        self.assertEqual([(s["r_out"], s["a0"], s["a1"]) for s in arcs(res)], [])

    def test_true_curves_are_all_kept(self):
        true = [curve(k) for k in range(6)]
        res = vz.vectorise(photo(true), F, None, RING, tramlines(), idealise=True)
        got = arcs(res)
        self.assertEqual(res["info"]["symmetry"]["order"], 6)
        self.assertEqual(len(got), 6)
        for c in true:
            mid = c[len(c) // 4:3 * len(c) // 4]
            off = min(np.abs(np.hypot(*(mid - [s["cx"], s["cy"]]).T) - (s["r_in"] + s["r_out"]) / 2).max() for s in got)
            self.assertLess(off, 0.6)

    def test_faint_true_curves_are_kept_too(self):
        # turned between its places, a curve passes the edges of the discs, and the bright spots there hid one of these
        with unittest.mock.patch(f"{__name__}.GAIN", 0.12):
            img = photo([curve(k) for k in range(6)], seed=1)
        res = vz.vectorise(img, F, None, RING, tramlines(), idealise=True)
        self.assertEqual(len(arcs(res)), 6)
        self.assertGreater(res["info"]["curves_not_in_photo"], 0)       # mirror images, not drawn: and it is said


def ridge(m, p, q, gain, wide=3):
    """Add a line from p to q (px) to the map m."""
    on = np.zeros(m.shape, np.uint8)
    cv2.line(on, tuple(int(round(v * 16)) for v in p), tuple(int(round(v * 16)) for v in q), 1, wide, cv2.LINE_8, 4)
    m[on > 0] += gain


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class TracksOutOfPlace(unittest.TestCase):
    """A wheel track the photo did not show where it was looked for, or that was found in the wrong place, is not read as
    a curve of the design."""

    def setUp(self):
        self.ppm, self.C = trace.px_per_m(F), np.array(trace.to_px(F, (0, 0)))
        self.c = np.random.default_rng(3).normal(0, 6, (N, N)).astype(np.float32)
        yy, xx = np.mgrid[:N, :N]
        d = np.hypot(xx - self.C[0], yy - self.C[1]) / self.ppm
        self.flat = ((d < 5) | ((d > 29) & (d < 30))).astype(np.uint8)
        self.c[self.flat > 0] = 100

    def arc(self, r, x, y, half):
        """An arc of radius r (m) bowing towards +x, its middle x metres right of the centre and y below: points, px."""
        s = np.linspace(-half / r, half / r, 80)
        return self.C + self.ppm * np.stack([x - r + r * np.cos(s), y + r * np.sin(s)], 1)

    def curves(self, pts, **k):
        c = self.c.copy()
        on = np.zeros((N, N), np.uint8)
        cv2.polylines(on, [np.round(pts * 16).astype(np.int32)], False, 1, 3, cv2.LINE_8, 4)
        c[(on > 0) & (self.flat == 0)] += 35
        inside = (np.hypot(*(np.mgrid[:N, :N] - self.C[::-1, None, None])) < 31 * self.ppm).astype(np.uint8)
        return vz.thin_curves(c, self.flat, self.flat, self.ppm, inside, k.pop("tracks", k.get("loose", [])), **k)

    def test_a_track_beside_its_usual_place_is_no_curve(self):
        pts = self.arc(65.0, 12.0, 18.0, 9.0)                              # slightly bent, as a faint track reads
        up = self.C + self.ppm * np.array([[13.5, -40.0], [13.5, 40.0]])        # where it was thought to be
        self.assertEqual(len(self.curves(pts)), 1)
        dropped = []
        self.assertEqual(self.curves(pts, loose=[tuple(up)], dropped=dropped), [])
        self.assertGreaterEqual(len(dropped), 1)                       # ... and it is said

    def test_a_curve_across_a_track_is_kept(self):
        pts = self.C + self.ppm * curve(0) * [1, -1]
        over = self.C + self.ppm * np.array([[-40.0, -9.0], [40.0, 9.0]])
        self.assertEqual(len(self.curves(pts, loose=[tuple(over)])), 1)

    def test_the_edge_of_a_track_that_was_found_is_no_curve(self):
        pts = self.arc(65.0, 12.0, 18.0, 9.0)
        beside = self.C + self.ppm * np.array([[12.7, -40.0], [12.7, 40.0]])     # 0.7 to 1.3 m off, all along the ridge
        dropped = []
        self.assertEqual(self.curves(pts, tracks=[tuple(beside)], dropped=dropped), [])
        self.assertGreaterEqual(len(dropped), 1)
        away = beside + [4.0 * self.ppm, 0]                            # the same ridge, clear of the track: a curve
        self.assertEqual(len(self.curves(pts, tracks=[tuple(away)])), 1)

    def test_a_curve_across_a_found_track_is_kept(self):
        pts = self.C + self.ppm * curve(0) * [1, -1]
        over = self.C + self.ppm * np.array([[-40.0, -9.0], [40.0, 9.0]])
        self.assertEqual(len(self.curves(pts, tracks=[tuple(over)])), 1)

    def test_a_line_found_alone_in_another_direction_is_looked_for_again(self):
        c = self.c * 0 + np.random.default_rng(4).normal(0, 6, (N, N)).astype(np.float32)
        lines = [(np.array([10.0, y]), np.array([790.0, y])) for y in (180.0, 390.0, 600.0)]
        for a, b in lines:
            for s in (-9, 9):
                ridge(c, a + [0, s], b + [0, s], 16)
        k = math.tan(math.radians(4))                                  # two bright spokes across the middle one
        for s in (-9, 9):
            ridge(c, (0, 390 - 400 * k + s), (N, 390 + 400 * k + s), 45)
        self.assertGreater(abs(self.way(vz.find_tracks(c, lines[1], self.C, 300, self.ppm))), 3)
        found, doubt, again = vz.all_tracks(c, lines, self.C, 300, self.ppm)
        self.assertEqual((doubt, again), ([], 1))
        for tr in found:
            self.assertLess(abs(self.way(tr)), 0.6)

    def way(self, tr):
        return math.degrees(math.atan2(tr[0][1][1] - tr[0][0][1], tr[0][1][0] - tr[0][0][0]))

    def test_lines_that_do_not_agree_are_left_as_found(self):
        turns = iter([0.0, 3.0])

        def pair(c, line, *a, **k):
            d = math.tan(math.radians(next(turns))) * 780
            return [(line[0], line[1] + [0, d]), (line[0] + [0, 18], line[1] + [0, d + 18])]
        lines = [(np.array([10.0, y]), np.array([790.0, y])) for y in (180.0, 600.0)]
        with unittest.mock.patch.object(vz, "find_tracks", pair):
            _, doubt, again = vz.all_tracks(self.c, lines, self.C, 300, self.ppm)
        self.assertEqual((doubt, again), ([], 0))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class ArcBench(unittest.TestCase):
    """The measure itself (src/benchmark/arc_bench.py)."""

    def test_a_disc_is_nudged_by_centimetres(self):
        from benchmark import arc_bench
        find = arc_bench.nudged(lambda flat, painted, ppm: [(1.0, 2.0, 30.0)], -2)
        self.assertEqual(find(None, None, 10.0), [(1.0, 2.0, 29.8)])

    def test_an_arc_on_the_design_is_true_and_one_on_bare_crop_false(self):
        from benchmark import arc_bench, run, render
        sc = render.scene(run.case_named("pinwheel"), "clean", 1)
        arc = {"type": "arc", "cx": 0.0, "cy": 0.0, "r_in": 9.0, "r_out": 13.0, "a0": 0.0, "a1": 40.0}
        got = arc_bench.arcs(sc, [arc, dict(arc, r_in=14.8, r_out=15.2)], lambda x, y: (x, y), {"ring_arcs": 1})
        self.assertEqual([arc_bench.false(q) for q in got], [False, True])
        self.assertEqual([q["step"] for q in got], ["ring", "curve"])

    def test_the_swing_is_the_largest_less_the_smallest(self):
        from benchmark import arc_bench
        rs = [{"case": "a", "condition": "hard", "seed": 1, "layer": "measured", "invented_m2": v, "stray_m2": 0, "arcs": 0,
               "false_arcs": 0} for v in (2.0, 9.5, 4.0)]
        self.assertEqual(arc_bench.swings(rs)[("a", "hard", 1, "measured")]["invented_m2"], 7.5)

    def test_an_answer_is_not_shared_between_versions_that_differ(self):
        from benchmark import arc_bench
        with unittest.mock.patch.object(vz, "THIN_LINE_M", 9.9):
            other = arc_bench.rests_on(vz.thin_crop)
        self.assertNotEqual(arc_bench.rests_on(vz.thin_crop), other)


if __name__ == "__main__":
    unittest.main()
