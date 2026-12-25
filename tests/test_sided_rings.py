"""Rings with straight sides, which the circle search takes for circles (vectorise.sided_edge, drop_sided).

A circle found on the map used to be kept if drawing it beat drawing nothing there, so a ring with 9 or 12
straight sides came out perfectly round. Its edge is now compared with straight sides, and the circle goes
where they explain it clearly better. A round edge has to stay round however ragged, broken or out of round.

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import trace  # noqa: E402

try:
    import numpy as np
    import cv2
    from geometry import vectorise as vz
except ImportError:
    np = cv2 = vz = None

N, PPM = 640, 10.0
F = {"cx": 320.0 * 8 / PPM, "cy": 320.0 * 8 / PPM, "s": 8 / PPM, "work": 8.0, "A": None, "Ainv": None}


def circle(r, fill="flat", x=0.0, y=0.0):
    return {"type": "circle", "cx": x, "cy": y, "r": r, "fill": fill}


def edge(r, sides=None, rough=0.0, oval=0.0, seed=0, fill="flat"):
    """An outline r metres from the centre at its corners: round, or with straight sides; ragged by rough metres
    (rms), each metre or so on its own; an oval by oval metres either way."""
    n = 720
    a = np.arange(n) / n * 2 * math.pi
    d = np.full(n, float(r))
    if sides:
        half = math.pi / sides
        d = r * math.cos(half) / np.cos((a + 0.2) % (2 * half) - half)
    if rough:
        k = np.arange(n // 2 + 1) / r                       # turns per radian of a metre
        z = np.fft.irfft(np.fft.rfft(np.random.default_rng(seed).normal(size=n)) * np.exp(-(k / 4) ** 2), n)
        d = d + z / z.std() * rough
    d = d + oval * np.cos(2 * a - 1)
    return {"type": "polygon", "fill": fill, "points": [[float(q * math.cos(t)), float(q * math.sin(t))] for q, t in zip(d, a)]}


def photo(truth):
    grey = 105 + 65 * cv2.GaussianBlur(truth.astype(np.float32), (0, 0), 0.8)
    noise = np.random.default_rng(0).normal(0, 5, (N, N, 3))
    return np.clip(np.stack([grey * 0.9, grey * 1.05, grey * 1.05], -1) + noise, 0, 255).astype(np.uint8)


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class SidedEdge(unittest.TestCase):
    """drop_sided on a map holding one edge, given the circle through it."""

    def judge(self, *shapes, r=None, cut=()):
        flat = vz.paint(list(shapes), F, (N, N)).astype(np.uint8)
        x, y = trace.to_px(F, (0, 0))
        for deg, half in cut:                               # sectors laid flat across the edge
            a = np.radians(np.linspace(deg - half, deg + half, 20))
            P = np.r_[[[x, y]], np.c_[x + 300 * np.cos(a), y + 300 * np.sin(a)]]
            cv2.fillPoly(flat, [np.round(P).astype(np.int32)], 1)
        c = (x, y, r * PPM, 360)
        return vz.drop_sided(flat, [c], [c], PPM)

    def through(self, sides, r=10.7):
        h = math.pi / sides
        return r * math.cos(h) * (1 + h * h / 6)

    def test_straight_sides_are_seen(self):
        for sides, rough in ((8, 0.06), (9, 0.0), (9, 0.06), (12, 0.0)):
            for fill in ("flat", "standing"):
                kept, found, straight, told = self.judge(circle(20), edge(10.7, sides, rough, fill=fill), r=self.through(sides)) \
                    if fill == "standing" else self.judge(edge(10.7, sides, rough), r=self.through(sides))
                self.assertEqual((kept, found, len(straight)), ([], [], 1), (sides, rough, fill))
                self.assertEqual(told["circles_sided"][0]["sides"], sides)

    def test_a_round_edge_stays_round(self):
        for r in (4.0, 8.0, 12.0, 25.0):
            for rough in (0.0, 0.05, 0.1, 0.2):
                for seed in range(3):
                    kept, _, straight, told = self.judge(edge(r, rough=rough, seed=seed), r=r)
                    self.assertEqual((len(kept), straight, told), (1, [], {}), (r, rough, seed))

    def test_an_oval_is_not_sided(self):
        for off in (0.15, 0.3, 0.5):
            for rough in (0.0, 0.05):
                self.assertEqual(len(self.judge(edge(12, oval=off, rough=rough), r=12)[0]), 1, (off, rough))

    def test_a_broken_edge(self):
        """Wheel tracks and paths across it do not hide the sides; with half of it gone it is not judged, and says so."""
        r = self.through(9)
        kept, _, _, told = self.judge(edge(10.7, 9), r=r, cut=[(k * 72, 8) for k in range(5)])
        self.assertEqual(kept, [])
        self.assertAlmostEqual(told["circles_sided"][0]["sides"], 9, delta=1)       # some corners are in the breaks
        kept, _, _, told = self.judge(edge(10.7, 9), r=r, cut=[(45, 45), (200, 55)])
        self.assertEqual(len(kept), 1)
        self.assertLess(told["circles_not_judged"][0]["seen"], vz.SIDED_SEEN)

    def test_many_sides_on_a_ragged_edge_stay_a_circle(self):
        """They can't be told from one: the doubt is left with the circle."""
        self.assertEqual(len(self.judge(edge(10.7, 16, 0.1), r=self.through(16))[0]), 1)

    def test_a_thin_rings_other_edge_is_kept(self):
        """A round edge 0.3 m inside a sided one is another edge: the crop changes the other way across it."""
        flat = vz.paint([edge(10.7, 9), circle(9.75, "standing")], F, (N, N)).astype(np.uint8)
        x, y = trace.to_px(F, (0, 0))
        outer, again, inner = (x, y, self.through(9) * PPM, 360), (x, y, (self.through(9) + 0.1) * PPM, 300), (x, y, 97.5, 360)
        kept, found, straight, _ = vz.drop_sided(flat, [outer, inner], [outer, again, inner], PPM)
        self.assertEqual((kept, found, len(straight)), ([inner], [inner], 1))
        self.assertTrue(vz.on_sided(again, straight, PPM, -1))
        self.assertFalse(vz.on_sided(inner, straight, PPM, 1))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class WholeTrace(unittest.TestCase):
    """A standing ring with nine straight sides outside and a round edge inside, a disc within it, a round ragged ring
    beyond: none of the later steps may make the sides round again."""

    @classmethod
    def setUpClass(cls):
        cls.truth = vz.paint([circle(28), circle(27, "standing"), circle(21), edge(15.8, rough=0.08, fill="standing"), circle(14.1),
                              edge(10.7, 9, fill="standing"), circle(8.6), circle(3, "standing")], F, (N, N))
        cls.res = vz.vectorise(photo(cls.truth), F, None, (27.0, 28.0), [])

    def radii(self):
        return sorted(v for s in self.res["shapes"] if s["type"] in ("circle", "ring") for v in (s.get("r"), s.get("r_in"), s.get("r_out")) if v)

    def test_the_sides_are_drawn(self):
        self.assertFalse([r for r in self.radii() if 9.5 < r < 11.2])
        areas = [s for s in self.res["shapes"] if s["type"] == "polygon"]
        self.assertEqual([len(s["points"]) for s in areas], [9])
        self.assertFalse(any(areas[0].get("mids") or []))
        for p in areas[0]["points"]:
            self.assertAlmostEqual(math.hypot(*p), 10.7, delta=0.1)

    def test_the_other_edges_are_kept(self):
        for r in (3.0, 8.6, 14.1, 15.8, 21.0, 27.0, 28.0):
            self.assertLess(min(abs(q - r) for q in self.radii()), 0.06, r)
        self.assertLess((vz.paint(self.res["shapes"], F, (N, N)) != self.truth).mean(), 0.01)

    def test_it_is_written_down(self):
        (note,) = self.res["info"]["circles_sided"]
        self.assertEqual(note["sides"], 9)
        self.assertGreater(note["better"], vz.SIDED_BETTER)
        self.assertAlmostEqual(note["r"], 10.3, delta=0.3)

    def test_a_thin_sided_ring_keeps_its_round_inner_edge(self):
        """1 m wide at the middle of its seven sides, it is found as seven straight paths, which would cut across the round
        edge inside it: that circle is kept, though with the ring no longer painted nothing hangs on it."""
        truth = vz.paint([circle(28), circle(27, "standing"), edge(10.7, 7), circle(8.6, "standing")], F, (N, N))
        res = vz.vectorise(photo(truth), F, None, (27.0, 28.0), [])
        self.assertEqual(sorted(s["type"] for s in res["shapes"]), ["circle", "polygon", "ring"])
        (area,), (hole,) = ([s for s in res["shapes"] if s["type"] == k] for k in ("polygon", "circle"))
        self.assertEqual((len(area["points"]), hole["fill"]), (7, "standing"))
        self.assertAlmostEqual(hole["r"], 8.6, delta=0.06)

    def test_the_tidied_layer_is_judged_on_the_map_as_seen(self):
        """Averaged over the symmetry, a bump of a ragged edge comes back in every repeat and looks like corners."""
        asked, real = [], vz.drop_sided
        with mock.patch.object(vz, "drop_sided", lambda flat, *a: (asked.append(flat), real(flat, *a))[1]):
            discs = [circle(2.5, x=22 * math.cos(k * math.pi / 3), y=22 * math.sin(k * math.pi / 3)) for k in range(6)]
            truth = vz.paint([circle(28), circle(27, "standing"), edge(8, rough=0.1)] + discs, F, (N, N))
            seen = vz.vectorise(photo(truth), F, None, (27.0, 28.0), [])
            tidied = vz.vectorise(photo(truth), F, None, (27.0, 28.0), [], idealise=True)
        self.assertTrue(tidied["info"]["symmetry"]["applied"])
        self.assertTrue((asked[0] == asked[1]).all())
        self.assertNotIn("circles_sided", dict(seen["info"], **tidied["info"]))


if __name__ == "__main__":
    unittest.main()
