"""Construction lines and circles (src/geometry/construct.py) on synthetic flattened-crop maps.

A star of two overlapping squares (eight flattened triangles round a standing octagon) inside a ring
must give back the squares' eight sides as eight lines and the ring's two edges as circles, each within
a few centimetres; a crescent (one circle minus another) must give back both circles; and the
vectoriser's smoothing must put edges of different triangles that lie on one side onto that one line.

Needs numpy, OpenCV and SciPy (the tracing environment, README.md); skipped otherwise:

    ~/research/crop-circles-env/bin/python -m unittest tests.test_construct
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    import cv2
    from geometry import construct, vectorise as vz
except ImportError:
    np = cv2 = construct = vz = None

N, K = 800, 10.0                       # px, px per metre
C = (400.0, 400.0)
SQUARE_R = 22.0                        # the squares' corners lie this far out (m)
RING = (27.0, 28.5)


def square_lines(rot):
    """The four sides of a square of corner radius SQUARE_R rotated by rot: (unit normal, offset m)."""
    a = SQUARE_R * math.cos(math.pi / 4)
    out = []
    for k in range(4):
        th = rot + k * math.pi / 2
        out.append(((math.cos(th), math.sin(th)), a))
    return out


def star_map():
    yy, xx = np.mgrid[:N, :N].astype(float)
    x, y = (xx - C[0]) / K, (yy - C[1]) / K          # px centres at whole numbers, as OpenCV
    inside = lambda rot: np.all([x * n[0] + y * n[1] < off for n, off in square_lines(rot)], axis=0)  # noqa: E731
    r = np.hypot(x, y)
    flat = (inside(0.0) ^ inside(math.pi / 4)) | ((r > RING[0]) & (r < RING[1]))
    return flat.astype(np.uint8)


def crescent_map():
    yy, xx = np.mgrid[:N, :N].astype(float)
    x, y = (xx - C[0]) / K, (yy - C[1]) / K          # px centres at whole numbers, as OpenCV
    r = np.hypot(x, y)
    flat = ((np.hypot(x - 0, y - 0) < 12) & ~(np.hypot(x - 4, y - 0) < 10)) | ((r > RING[0]) & (r < RING[1]))
    return flat.astype(np.uint8)


def as_m(e):
    """A found line as (unit normal, offset m) about C with offset >= 0, or a circle as (cx, cy, r) m."""
    if e["kind"] == "line":
        n = np.array([-e["d"][1], e["d"][0]])
        off = float((e["m"] - np.array(C)) @ n) / K
        if off < 0:
            n, off = -n, -off
        return tuple(n), off
    cx, cy, r = e["c"]
    return ((cx - C[0]) / K, (cy - C[1]) / K, r / K)


@unittest.skipIf(np is None, "needs numpy, OpenCV and SciPy (the tracing environment)")
class Star(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = star_map()
        cls.elems = construct.find_elements(cls.flat, C, RING[1] * K, K)

    def test_eight_lines(self):
        lines = [as_m(e) for e in self.elems if e["kind"] == "line"]
        self.assertEqual(len(lines), 8, lines)
        for n, off in square_lines(0.0) + square_lines(math.pi / 4):
            best = min(lines, key=lambda l: abs(l[1] - off) + 10 * (1 - abs(l[0][0] * n[0] + l[0][1] * n[1])))
            ang = math.degrees(math.acos(min(1.0, abs(best[0][0] * n[0] + best[0][1] * n[1]))))
            self.assertLess(ang, 0.2)
            self.assertLess(abs(best[1] - off), 0.05)

    def test_ring_edges(self):
        circles = sorted(as_m(e)[2] for e in self.elems if e["kind"] == "circle")
        self.assertEqual(len(circles), 2, circles)
        self.assertAlmostEqual(circles[0], RING[0], delta=0.05)
        self.assertAlmostEqual(circles[1], RING[1], delta=0.05)

    def test_triangles_share_sides(self):
        """Two star points whose outer sides lie on one square side get that side as one support."""
        ppm = K
        painted = np.zeros_like(self.flat)
        pieces = vz.leftover_pieces(self.flat, painted, ppm, [])
        loops = [edges for edges, val, _, _ in pieces if val == 1]
        traced, sups = vz.smooth(loops, ppm, given=self.elems)
        given_lines = [s for s in sups if s.get("given") and s["kind"] == "line"]
        self.assertEqual(sum(1 for s in given_lines if len(s["pts"]) >= 2), 8)
        # every triangle corner lies where two of the found lines cross, to within 5 cm
        crossings = []
        L = [e for e in self.elems if e["kind"] == "line"]
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                q = construct.meet(L[i], L[j], np.array(C))
                if q is not None:
                    crossings.append(q)
        crossings = np.array(crossings)
        for kind, geo, _ in traced:
            if kind != "polygon":
                continue
            for p in geo[0]:
                if math.hypot(p[0] - C[0], p[1] - C[1]) > (RING[0] - 1) * K:
                    continue
                self.assertLess(np.hypot(*(crossings - np.asarray(p)).T).min() / K, 0.05)


@unittest.skipIf(np is None, "needs numpy, OpenCV and SciPy (the tracing environment)")
class Crescent(unittest.TestCase):
    def test_both_circles(self):
        elems = construct.find_elements(crescent_map(), C, RING[1] * K, K)
        circles = [as_m(e) for e in elems if e["kind"] == "circle"]
        for cx, cy, r in ((0, 0, 12), (4, 0, 10)):
            best = min(circles, key=lambda c: math.hypot(c[0] - cx, c[1] - cy) + abs(c[2] - r))
            self.assertLess(math.hypot(best[0] - cx, best[1] - cy), 0.05, circles)
            self.assertLess(abs(best[2] - r), 0.05, circles)
        self.assertEqual(sum(e["kind"] == "line" for e in elems), 0)


if __name__ == "__main__":
    unittest.main()
