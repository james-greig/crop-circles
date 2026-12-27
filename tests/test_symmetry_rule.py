"""A symmetry order must score nearly as well as the best order of all (vectorise.choose_symmetry), and the bench that tested it
(src/benchmark/symmetry_rule_bench.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    from benchmark import symmetry_bench as sb
    from benchmark import symmetry_rule_bench as rb
    from geometry import shapes as shp
except ImportError:
    sb = rb = shp = None


@unittest.skipIf(rb is None, "needs numpy and OpenCV (the tracing environment)")
class TheNewDesigns(unittest.TestCase):
    def test_the_truth_is_true(self):
        for name, (c, layout, exact) in rb.new().items():
            with self.subTest(name):
                shp.validate(c["design"])
                self.assertNotIn(name, sb.TRUTH)
                if exact > 1:
                    self.assertLess(sb.turn_mismatch(c, exact), 0.002)
                if layout != exact:
                    self.assertGreater(sb.turn_mismatch(c, layout), 0.01)
                self.assertGreater(min(sb.turn_mismatch(c, n) for n in range(2, 41) if exact % n), 0.01)

    def test_verdicts(self):
        for name, order, want in (("twelve_rays", 12, "right"), ("twelve_rays", 4, "too low"), ("twelve_rays", 5, "untrue"), ("twelve_rays", 1, "refused"),
                                  ("two_in_six", 2, "right"), ("two_in_six", 6, "right"), ("two_in_six", 3, "untrue"), ("four_in_twelve", 2, "too low"),
                                  ("six_one_square", 6, "right"), ("six_one_square", 1, "right"), ("six_one_square", 2, "untrue"),
                                  ("leaning_fan", 1, "right"), ("leaning_fan", 2, "untrue")):
            self.assertEqual(rb.verdict(name, order), want, (name, order))

    def test_sealed_and_spoken_for_seeds_are_refused(self):
        for seed in (15, 101):
            with self.assertRaises(SystemExit):
                rb.run_one("two_horns", "clean", seed, Path("/nonexistent"))


if __name__ == "__main__":
    unittest.main()
