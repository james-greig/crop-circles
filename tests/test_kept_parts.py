"""Parts the tidied layer's last steps used to drop although they had been found (docs/notes/kept-parts-2026-12.md):

- a thin ring away from the centre, its two edges given one radius (CC-2023-GB-0023);
- paths painted over by an area that hides all of them but an end (CC-2024-GB-0007).

Needs numpy and OpenCV (the tracing environment, README.md); skipped otherwise.
"""

import copy
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import trace  # noqa: E402

try:
    import numpy as np
    from geometry import vectorise as vz
except ImportError:
    np = vz = None

N, K = 800, 10.0                       # photo px, px per metre
F = {"cx": 400.0 * 8 / K, "cy": 400.0 * 8 / K, "s": 8 / K, "work": 8.0, "A": None, "Ainv": None}


def disc(r, fill="flat", x=0.0, y=0.0):
    return {"type": "circle", "cx": x, "cy": y, "r": r, "fill": fill}


def at(d, deg):
    return d * math.cos(math.radians(deg)), d * math.sin(math.radians(deg))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class RadiiOfCopies(unittest.TestCase):
    def test_one_ring_drawn_as_two_circles_stays_a_ring(self):
        """Only one of three repeats was read as circles, a few centimetres apart in centre."""
        shapes = [disc(9.9, x=0.2, y=15.86), disc(9.2, "standing", x=0.23, y=15.83)]
        vz.exact_symmetry(shapes, (0, 0), 3)
        self.assertEqual([s["r"] for s in shapes], [9.9, 9.2])
        self.assertEqual(shapes[0]["cx"], shapes[1]["cx"])

    def test_two_centres_a_little_apart_are_one_place(self):
        """Near a mirror line the two may be put on opposite sides of it, millimetres apart."""
        shapes = [disc(7.33), disc(6.67, "standing")]
        for s, (x, y) in zip(shapes, ((-4.563, 13.245), (-4.559, 13.246))):
            s.update(cx=x, cy=y)
        self.assertEqual(vz._one_radius(shapes, [0, 1]), [[0], [1]])

    def test_each_edge_shares_with_its_own_copies(self):
        """Three rings, each edge read a little differently: the outer edges get one radius and the inner ones another, and the disc
        within that one repeat has as well keeps its own."""
        shapes = []
        for k, (a, b) in enumerate(((9.9, 9.2), (10.0, 9.1), (10.1, 9.3))):
            x, y = at(16, 90 + 120 * k)
            shapes += [disc(a, x=x, y=y), disc(b, "standing", x=x, y=y)]
        x, y = at(16, 90)
        shapes.append(disc(2.0, x=x, y=y))
        vz.exact_symmetry(shapes, (0, 0), 3)
        self.assertEqual([s["r"] for s in shapes], [10.0, 9.2, 10.0, 9.2, 10.0, 9.2, 2.0])

    def test_single_circles_share_as_before(self):
        shapes = [disc(r, x=x, y=y) for r, (x, y) in zip((2.0, 2.2, 2.4), (at(16, 90 + 120 * k) for k in range(3)))]
        vz.exact_symmetry(shapes, (0, 0), 3)
        self.assertEqual([s["r"] for s in shapes], [2.2, 2.2, 2.2])


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class PathsPartlyHidden(unittest.TestCase):
    def setUp(self):
        self.C, self.R = trace.to_px(F, (0, 0)), 30 * trace.px_per_m(F)
        self.area = {"type": "polygon", "fill": "standing", "points": [at(24 if k % 2 else 15, 45 * k) for k in range(8)]}
        # from the middle past the notches, a metre out of the area
        self.paths = [{"type": "path", "points": [[0, 0], list(at(16, 90 * k))], "width": 0.8} for k in range(4)]
        self.map = lambda ps: vz.paint([disc(26), self.area] + ps, F, (N, N))
        self.drawn = [disc(26)] + self.paths + [self.area]

    def test_paths_that_stick_out_are_drawn_again(self):
        truth = self.map(self.paths)
        shapes, moved = vz.repaint_covered(copy.deepcopy(self.drawn), F, truth, self.C, self.R, each=True)
        self.assertEqual(moved, 4)
        self.assertEqual(int((vz.paint(shapes, F, (N, N)) != truth).sum()), 0)

    def test_a_path_the_map_does_not_show_stays_covered(self):
        truth = self.map(self.paths[:3])
        shapes, moved = vz.repaint_covered(copy.deepcopy(self.drawn), F, truth, self.C, self.R, each=True)
        self.assertEqual(moved, 3)
        self.assertEqual(int((vz.paint(shapes, F, (N, N)) != truth).sum()), 0)

    def test_the_measured_layer_is_asked_as_before(self):
        got = vz.repaint_covered(copy.deepcopy(self.drawn), F, self.map(self.paths), self.C, self.R)
        self.assertEqual(got, (self.drawn, 0))


@unittest.skipIf(vz is None, "needs numpy and OpenCV (the tracing environment)")
class TheBenchmark(unittest.TestCase):
    def test_designs_and_runs(self):
        from benchmark import kept_parts_bench as kb
        self.assertEqual(len(set(kb.runs())), len(kb.runs()))
        self.assertTrue({c for c, _, _ in kb.runs()} <= set(kb.cases()))
        self.assertTrue(all(s in kb.SEEDS_OPEN for _, _, s in kb.runs()))


if __name__ == "__main__":
    unittest.main()
