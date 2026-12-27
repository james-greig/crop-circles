"""The designs of paths that meet, and how a photo's choices are read (src/benchmark/meeting.py)."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from benchmark import meeting, propose_bench


def line(p, q, side):
    """An accepted line from p to q, facing into the path from this side of it."""
    n = int(math.dist(p, q) / 0.25) + 1
    X = np.linspace(p, q, n)
    u = (np.array(q) - p) / math.dist(p, q)
    return {"kind": "line", "X": X, "M": np.tile(-side * np.array([-u[1], u[0]]), (n, 1)), "ends": [p, q],
            "covariance": [[0.01 ** 2, 0], [0, math.radians(0.1) ** 2]]}


class Designs(unittest.TestCase):
    def test_alike_but_for_the_flaw(self):
        neat, *rest = meeting.cases()
        self.assertEqual(len(rest), 4)
        for c in rest:
            same = [a == b for a, b in zip(neat["design"]["shapes"], c["design"]["shapes"])]
            self.assertEqual(len(same), len(neat["design"]["shapes"]))
            self.assertEqual({k for k, ok in enumerate(same) if not ok}, {j["b"] for j in c["joints"]})

    def test_inside_the_ring_and_apart(self):
        for c in meeting.cases():
            P = [np.array(s["points"]) for s in c["design"]["shapes"] if s["type"] == "path"]
            self.assertLess(max(np.hypot(*p.T).max() for p in P), 27.0)


class Reading(unittest.TestCase):
    def sides(self, name):
        """The true edges of the first pair (touching, flaw to the left), on its left side, and its place."""
        c = next(c for c in meeting.cases() if c["name"] == name)
        j, (_, n) = c["joints"][0], meeting._frame()
        out = []
        for k in ("a", "b"):
            e = next(e for e in propose_bench.shape_edges(c["design"]["shapes"][j[k]]) if e["N"][0] @ n < 0)
            out.append(dict(e, see=np.ones(len(e["P"]), bool)))
        return j, out

    def test_a_flaw_drawn_as_it_is(self):
        for name, value in (("meeting_bend_1", 1.0), ("meeting_bend_3", 3.0), ("meeting_step_10cm", 0.1), ("meeting_step_20cm", 0.2)):
            j, (a, b) = self.sides(name)
            got = meeting.read_side(a, b, [line(e["P"][0], e["P"][-1], 1) for e in (a, b)], np.array(j["at"]), j["flaw"], j["size"])
            self.assertEqual((got["as"], got["ok"]), ("two lines", True), name)
            self.assertAlmostEqual(got["value"], value, places=2)

    def test_one_line_through_two_paths(self):
        for name, ok in (("meeting_neat", True), ("meeting_bend_1", False), ("meeting_step_10cm", False)):
            j, (a, b) = self.sides(name)
            got = meeting.read_side(a, b, [line(a["P"][0], b["P"][-1], 1)], np.array(j["at"]), j["flaw"], j["size"])
            self.assertEqual((got["as"], got["ok"]), ("one line", ok), name)

    def test_a_false_bend_in_a_neat_pair_and_a_path_not_found(self):
        j, (a, b) = self.sides("meeting_neat")
        _, (_, bent) = self.sides("meeting_bend_1")
        draw = lambda e: line(e["P"][0], e["P"][-1], 1)  # noqa: E731
        self.assertIs(meeting.read_side(a, b, [draw(a), draw(bent)], np.array(j["at"]), "none", 0.0)["ok"], False)
        self.assertIs(meeting.read_side(a, b, [draw(a), draw(b)], np.array(j["at"]), "none", 0.0)["ok"], True)
        got = meeting.read_side(a, b, [draw(a)], np.array(j["at"]), "none", 0.0)
        self.assertEqual((got["as"], got["ok"]), ("not found", None))

    def test_marks(self):
        r = {"flaw": "bend", "as": "two lines", "ok": True, "told": True}
        one = dict(r, ok=False, told=False, **{"as": "one line"})
        neat = {"flaw": "none", "as": "one line", "ok": True}
        self.assertTrue(all(ok for _, ok in meeting.marks([r] * 19 + [one] + [neat]).values()))
        self.assertFalse(meeting.marks([r] * 18 + [one] * 2 + [neat])["flaw read within two of its errors"][1])


if __name__ == "__main__":
    unittest.main()
