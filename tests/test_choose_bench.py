"""Tests for the scorer of the choice of shapes (src/benchmark/choose_bench.py): shapes that are exactly true are all found, and shapes
wrong by a known amount are not, or are called invented."""

import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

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

    @staticmethod
    def result(case, rows, today, condition="clean"):
        """A photo's result with only what round_marks reads: rows and today's are {edge: (shape, kind, dr, apart)}, true radius from the design."""
        of = lambda v: dict(zip(("shape", "kind", "dr", "apart"), v))  # noqa: E731
        true = [(s["r_in"], s["r_out"]) if "r_out" in s else (s.get("r"),) for s in cb.bench.case_named(case)["design"]["shapes"]]
        return {"case": case, "condition": condition, "today": {"edges": {str(k): of(v) for k, v in today.items()}},
                "runs": [{"rows": [dict(of(v), edge=k, off_true=False, r_true=true[v[0]][0]) for k, v in rows.items()]}]}

    def arcs(self):
        return [k for k, s in enumerate(cb.bench.case_named("pinwheel")["design"]["shapes"]) if s["type"] == "arc"]

    def test_short_arcs_are_judged_by_their_edge_not_their_radius(self):
        a, b = self.arcs()[:2]
        r = self.result("pinwheel", {0: (a, "arc", 0.50, 0.002), 1: (b, "arc", 0.50, 0.060)}, {0: (a, "arc", 0.001, 0.004), 1: (b, "arc", 0.001, 0.070)})
        m = cb.round_marks([r], "clean")
        self.assertAlmostEqual(m["arc_apart"][0], 0.031)
        self.assertAlmostEqual(m["arc_apart"][1], 0.037)
        self.assertEqual(m["arc_near"], (0.5, 2))
        self.assertGreater(m["arc_radius"][0], 100 * m["arc_radius"][1])              # still reported, and far worse than today's
        self.assertEqual((m["longer"], m["longer_radius"]), (0, [None, None]))        # and no part of the radius mark
        self.assertEqual(cb.round_marks([r], "hard")["arc_near"], (1.0, 2))           # 10 cm there

    def test_an_arc_only_one_tracer_found(self):
        a, b = self.arcs()[:2]
        m = cb.round_marks([self.result("pinwheel", {0: (a, "arc", 0.1, 0.01)}, {1: (b, "arc", 0.1, 0.01)})], "clean")
        self.assertEqual((m["arcs_both"], m["arc_near"]), (0, (1.0, 1)))

    def test_half_a_circle_or_more_keeps_the_radius(self):
        a = self.arcs()[0]
        case = copy.deepcopy(cb.bench.case_named("pinwheel"))
        r = self.result("pinwheel", {0: (a, "arc", 0.09, 0.2)}, {0: (a, "arc", 0.18, 0.1)})
        for wide, longer in ((179.9, 0), (180.0, 1), (300.0, 1)):
            s = case["design"]["shapes"][a]
            s["a1"] = (s["a0"] + wide) % 360
            with mock.patch.object(cb.bench, "case_named", return_value=case):
                m = cb.round_marks([r], "clean")
            self.assertEqual((m["longer"], m["arcs_both"]), (longer, 1 - longer))

    def test_the_sweep_of_a_circle_and_a_line(self):
        self.assertEqual(cb.sweep({"case": "ring_6_discs"}, {"kind": "circle", "shape": 0}), 360.0)
        self.assertIsNone(cb.sweep({"case": "ring_6_discs"}, {"kind": "line", "shape": 0}))

    def test_the_sealed_seeds_are_refused(self):
        with self.assertRaises(SystemExit):
            cb.fb.open_seed(101)


if __name__ == "__main__":
    unittest.main()
