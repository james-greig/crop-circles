"""Tests for the check of which photos are let in (src/benchmark/range_bench.py): the counting only."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    from benchmark import range_bench as rb, render
except ImportError:                                   # the tracing environment only (README.md)
    rb = None


@unittest.skipIf(rb is None, "needs the tracing environment")
class Range(unittest.TestCase):
    def photo(self, cond, let, **k):
        return dict({"key": cond, "condition": cond, "photo": {"in_range": let, "why_not": [], "edge_error_m": 0.009, "px_per_m": 9.0, "price": 3.0, "field_m2": 1.0}}, **k)

    def test_only_photos_let_in_count_and_a_turn_of_3_degrees_must_be_read(self):
        row = lambda flaw, size, ok, told: {"flaw": flaw, "size": size, "ok": ok, "told": told}  # noqa: E731
        good = self.photo("typical", True, rows=[row("step", 0.1, True, True), row("bend", 3.0, False, True), row("bend", 1.0, False, True), row("none", 0, True, True)], shapes=[True, False])
        bad = self.photo("hard", False, rows=[row("step", 0.1, False, False)])
        self.assertEqual(list(rb.tally([good]).values()), [(1, 2), (1, 1), (1, 1), (1, 2)])
        text = "\n".join(rb.report([good, bad]))
        self.assertIn("steps and 3 degree turns read | 1 of 2 ✗", text)
        self.assertIn("clean and typical photos let in (all) | 1 of 1 ✓", text)
        self.assertIn("hard photos let in (none) | 0 of 1 ✓", text)

    def test_the_benchmarks_own_conditions_are_left_alone(self):
        self.assertEqual(set(render.CONDITIONS), {"clean", "typical", "hard"})
        self.assertEqual(len(rb.keys([39, 40])), 112)


if __name__ == "__main__":
    unittest.main()
