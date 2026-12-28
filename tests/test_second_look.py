"""Tests for the second look at a trace (src/geometry/second_look.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from geometry import second_look as sl
except ImportError:                                   # the tracing environment only (README.md)
    sl = None


@unittest.skipIf(sl is None, "needs the tracing environment")
class SecondLook(unittest.TestCase):
    def setUp(self):
        self.P = np.stack([np.arange(0, 10, 0.25), np.zeros(40)], 1)
        self.N = np.tile([0.0, 1.0], (40, 1))

    def test_a_line_facing_the_other_way_is_no_support(self):
        same, other = [(self.P + [0, 0.1], self.N)], [(self.P + [0, 0.1], -self.N)]
        self.assertTrue((sl.nearest(self.P, self.N, same) < 0.11).all())
        self.assertTrue(np.isinf(sl.nearest(self.P, self.N, other)).all())
        self.assertTrue((sl.nearest(self.P, self.N, [(self.P, None)]) == 0).all())

    def test_the_four_states_in_order(self):
        far, near = np.inf, 0.1
        got = sl.states(np.array([near, far, far, far]), np.array([near, near, far, far]), np.array([True, False, False, True]))
        self.assertEqual(list(got), ["supported", "undecided", "unreadable", "nothing"])

    def test_short_stretches_are_not_flagged_and_long_ones_are(self):
        s = ["supported"] * 10 + ["nothing"] * 3 + ["supported"] * 10 + ["nothing"] * 8
        self.assertEqual(list(sl.smooth(s, 0.25, 1.0)), ["supported"] * 23 + ["nothing"] * 8)

    def test_a_line_too_short_for_any_stretch_is_one_state(self):
        self.assertEqual(set(sl.smooth(["nothing", "supported", "supported"], 0.25, 1.0)), {"supported"})

    def test_two_sides_of_a_path_are_one_place(self):
        P = np.concatenate([self.P, self.P + [0, 0.8], self.P + [0, 9]])
        got = sl.places(P, np.array(["nothing"] * 120, dtype=object))
        self.assertEqual(sorted(len(i) for _, i in got), [40, 80])
        self.assertEqual(sl.places(P, np.array(["supported"] * 120, dtype=object)), [])


if __name__ == "__main__":
    unittest.main()
