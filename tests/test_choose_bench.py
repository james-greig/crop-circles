"""Tests for the scorer of the choice of shapes (src/benchmark/choose_bench.py): shapes that are exactly true are all found, and shapes
wrong by a known amount are not, or are called invented."""

import copy
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tests"))

try:
    import numpy as np
    from benchmark import choose_bench as cb
    from test_fit_bench import photo_of
except ImportError:                                   # the tracing environment only (README.md)
    np = None


@unittest.skipIf(np is None, "needs the tracing environment")
class Scorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tr = photo_of("ring_6_discs")
        cls.tr.about["tramlines"] = []
        cls.true = cls.tr.starts()

    def read(self, shapes):
        lines = cb.ground_lines(self.tr, shapes)
        edges = [dict({k: e[k] for k in ("shape", "seen_m")}, found=q["by"] is not None, **{k: q[k] for k in ("any", "twice", "pieces")})
                 for e, q in zip(self.tr.edges, cb.read_edges(self.tr, lines, [s["kind"] for s in shapes]))]
        return edges, cb.under(self.tr, lines)

    def test_true_shapes_are_all_found_and_nothing_is_invented(self):
        edges, under = self.read(self.true)
        self.assertTrue(all(e["found"] for e in edges))
        self.assertTrue(all(a and b for a, b in cb.shapes_found({"edges": edges}, "found")))
        self.assertEqual({cb._mostly(u) for u in under}, {"design"})
        self.assertEqual(sum(u["nothing"] for u in under), 0)

    def test_a_shape_a_metre_off_is_missed_and_invented(self):
        wrong = copy.deepcopy(self.true)
        k = max(range(len(wrong)), key=lambda i: wrong[i]["r"] < 6 and wrong[i]["r"])
        wrong[k]["r"] += 1.0
        edges, under = self.read(wrong)
        self.assertEqual([i for i, e in enumerate(edges) if not e["found"]], [k])
        self.assertGreater(under[k]["nothing"], 0.8 * 6.28 * wrong[k]["r"])

    def test_the_wrong_way_round_is_not_found(self):
        wrong = copy.deepcopy(self.true)
        wrong[0]["flattened_on"] = "inside" if wrong[0]["flattened_on"] == "outside" else "outside"
        self.assertFalse(self.read(wrong)[0][0]["found"])

    def test_half_an_edge_is_not_an_edge_but_two_halves_are_pieces(self):
        c = self.true[0]
        half = [dict(c, kind="arc", a0=a, a1=a + 180.0) for a in (0.0, 180.0)]
        one, both = self.read(half[:1] + self.true[1:])[0][0], self.read(half + self.true[1:])[0][0]
        self.assertFalse(one["found"] or both["found"])
        self.assertLess(one["pieces"], 0.6)
        self.assertGreater(both["pieces"], 0.95)

    def test_damage_is_told_from_nothing(self):
        tr = copy.copy(self.tr)
        a = tr.about
        hurt = np.zeros_like(tr.kept["damage"])
        i, j = int((a["half"] - 45) * a["gppm"]), int((45 + a["half"]) * a["gppm"])
        hurt[i - 30:i + 30, j - 30:j + 30] = True                       # a square of 6 m about (45, 45)
        tr.kept = dict(tr.kept, damage=hurt)
        P = np.stack([np.linspace(43, 47, 17), np.full(17, 45.0)], 1)
        far = P + [0, 20.0]
        self.assertEqual([cb._mostly(u) for u in cb.under(tr, [(P, P), (far, far)])], ["damage", "nothing"])

    def test_the_same_answer(self):
        c = {"id": "a", "kind": "circle", "cx": 0.0, "cy": 0.0, "r": 5.0, "flattened_on": "inside"}
        ln = {"id": "b", "kind": "line", "x0": 0.0, "y0": 0.0, "x1": 9.0, "y1": 0.0, "flattened_on": "left"}
        self.assertTrue(cb.same_shape(c, dict(c, cx=0.03)))
        self.assertFalse(cb.same_shape(c, dict(c, r=5.1)))
        back = {"id": "b", "kind": "line", "x0": 9.0, "y0": 0.0, "x1": 0.0, "y1": 0.0, "flattened_on": "right"}
        self.assertTrue(cb.same_shape(ln, back))
        self.assertFalse(cb.same_shape(ln, dict(back, flattened_on="left")))
        self.assertFalse(cb.same_shape(ln, dict(ln, x1=8.0)))
        self.assertEqual(cb.came_back([c, ln], [dict(c, cx=0.01)]), (2, 3))

    def test_moved_proposals_keep_what_they_are(self):
        got = cb.moved(self.true, np.random.default_rng(1))
        self.assertEqual(sorted(s["id"] for s in got), sorted(s["id"] for s in self.true))
        by = {s["id"]: s for s in self.true}
        self.assertLess(max(abs(s["r"] - by[s["id"]]["r"]) for s in got), 0.3)

    def test_the_sealed_seeds_are_refused(self):
        with self.assertRaises(SystemExit):
            cb.fb.open_seed(101)


if __name__ == "__main__":
    unittest.main()
