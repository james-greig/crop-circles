"""A simplified outline must still enclose what was traced: a disc joined to a flattened band by a neck a few pixels
wide is part of the standing ground's outline, and smooth() drew it over (seen on CC-2022-GB-0012)."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    import cv2
    import numpy as np
    from geometry import shapes as shp, vectorise as vz
except ImportError:
    vz = None


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class OutlineKept(unittest.TestCase):
    N = 900

    def ground(self, ppm, neck, r=3.0, deg=20, square=False):
        """Flattened (1): a band round a middle ring, and a disc or square 1.2 m inside the band, joined by a neck (px)."""
        m, c = np.zeros((self.N, self.N), np.uint8), self.N // 2
        for radius, v in ((36, 1), (30, 0), (12, 1), (6, 0)):
            cv2.circle(m, (c, c), int(radius * ppm), v, -1)
        a = math.radians(deg)
        u = np.array([math.cos(a), math.sin(a)])
        at, end, half = c + u * (30 - r - 1.2) * ppm, c + u * 31 * ppm, np.array([-u[1], u[0]]) * neck / 2
        if square:
            q = [at + r * ppm * np.array([math.cos(a + k * math.pi / 2), math.sin(a + k * math.pi / 2)])
                 for k in (0.5, 1.5, 2.5, 3.5)]
            cv2.fillPoly(m, [np.round(q).astype(np.int32)], 1)
        else:
            cv2.circle(m, tuple(int(v) for v in at), int(r * ppm), 1, -1)
        cv2.fillPoly(m, [np.round([at + half, end + half, end - half, at - half]).astype(np.int32)], 1)
        return m, at

    def drawn(self, m, ppm):
        """The ground as smooth() draws its outlines."""
        loops, fills = [], []
        for edges, val, _, holes in vz.leftover_pieces(m, np.zeros_like(m), ppm, []):
            loops += [edges] + holes
            fills += [val] + [1 - val] * len(holes)
        out = np.zeros_like(m)
        for (kind, geo, _), v in zip(vz.smooth(loops, ppm)[0], fills):
            if kind == "circle":
                cv2.circle(out, tuple(int(round(q)) for q in geo[:2]), int(round(geo[2])), v, -1)
            else:
                Q = shp.outline({"points": [tuple(map(float, q)) for q in geo[0]], "mids": geo[1]}, 1.0)
                cv2.fillPoly(out, [np.round(np.array(Q)).astype(np.int32)], v)
        return out

    def test_a_disc_on_a_neck_is_not_painted_over(self):
        for ppm in (11.0, 14.0):
            for neck in (3, 5, 6):
                for deg in (0, 20, 37):
                    m, at = self.ground(ppm, neck, deg=deg)
                    yy, xx = np.mgrid[:self.N, :self.N]
                    disc = np.hypot(xx - at[0], yy - at[1]) < 2.7 * ppm
                    self.assertGreater(self.drawn(m, ppm)[disc].mean(), 0.95, (ppm, neck, deg))

    def test_nor_is_a_square(self):
        for deg in (20, 37, 63):
            m, at = self.ground(14.0, 6, deg=deg, square=True)
            yy, xx = np.mgrid[:self.N, :self.N]
            self.assertGreater(self.drawn(m, 14.0)[np.hypot(xx - at[0], yy - at[1]) < 1.8 * 14].mean(), 0.95, deg)

    def test_an_arc_goes_the_way_its_points_go(self):
        """Its points cover 175 or 340 degrees; its corners, moved a little, 181 degrees or none at all."""
        c, at = (100.0, 100.0, 50.0), lambda d: (100 + 50 * math.cos(math.radians(d)), 100 + 50 * math.sin(math.radians(d)))
        for cover, sweep in ((175, 181), (-175, -181), (340, 360), (340, 363), (-340, -362), (190, 178), (90, 95),
                             (100, -95), (150, -20)):    # corners past each other: the short way
            pts = np.array([at(d) for d in np.linspace(0, cover, 60)])
            mid = vz.arc_mid(c, at(0), at(sweep), pts, 10.0)
            self.assertLess(math.dist(mid, at(sweep / 2)), 0.5, (cover, sweep))

    def test_strays_counts_ground_not_straightening(self):
        a = np.linspace(0, 2 * math.pi, 400, endpoint=False)
        P = np.c_[300 + 110 * np.cos(a), 300 + 110 * np.sin(a)]
        self.assertEqual(vz.strays(P, "circle", (300.0, 300.0, 110.0), 11.0), 0)
        self.assertEqual(vz.strays(P, "circle", (300.0, 300.0, 113.0), 11.0), 0)              # 0.3 m larger all round
        self.assertAlmostEqual(vz.strays(P, "circle", (300.0, 300.0, 88.0), 11.0), math.pi * 36, delta=6)

    def test_a_plainer_outline_is_counted(self):
        """The count comes back with the supports, for the trace's record (info.outlines_kept_plainer)."""
        m, _ = self.ground(14.0, 5, deg=0)
        loops = [e for e, *_ in vz.leftover_pieces(m, np.zeros_like(m), 14.0, [])]
        real, vz._cornered = vz._cornered, None
        try:
            vz._cornered = lambda edges, sups, ppm, meet=True: real(edges, sups, ppm, meet) if not meet else (
                [(100.0, 100.0), (200.0, 100.0), (200.0, 200.0)], [None] * 3)
            traced, sups = vz.smooth(loops, 14.0)
        finally:
            vz._cornered = real
        self.assertEqual(sum(bool(q.get("plainer")) for q in sups), sum(k == "polygon" for k, *_ in traced))
        for loop, (kind, geo, _) in zip(loops, traced):
            self.assertLess(vz.strays(np.vstack([e["pts"] for e in loop]), kind, geo, 14.0), vz.KEPT_M2)


if __name__ == "__main__":
    unittest.main()
