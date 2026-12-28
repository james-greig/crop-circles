"""The designs of paths that meet (src/benchmark/meeting.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from benchmark import meeting
    from benchmark import run as bench
except ImportError:                                   # the tracing environment only (README.md)
    meeting = None


@unittest.skipIf(meeting is None, "needs the tracing environment")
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

    def test_the_benchmark_knows_them_and_leaves_them_out_of_the_suite(self):
        self.assertEqual(bench.case_named("meeting_step_20cm")["name"], "meeting_step_20cm")
        self.assertFalse({k[0] for k in bench.suite()} & set(meeting.FLAWS))


if __name__ == "__main__":
    unittest.main()
