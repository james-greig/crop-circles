"""A symmetry order must score nearly as well as the best order of all (vectorise.choose_symmetry), and the bench that tested it
(src/benchmark/symmetry_rule_bench.py)."""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    from benchmark import symmetry_bench as sb
    from benchmark import symmetry_rule_bench as rb
    from geometry import shapes as shp
    from geometry import vectorise as vz
except ImportError:
    sb = rb = shp = vz = None


def scores(mirror=0.0, **orders):
    """Scores as symmetry_scores gives them: _2=0.9 is two-fold at 0.9; every order not named is at chance."""
    return {"rotation": {n: orders.get(f"_{n}", 0.0) for n in range(2, 41)}, "mirror": (30.0, mirror), "chance": 0.3}


@unittest.skipIf(rb is None, "needs numpy and OpenCV (the tracing environment)")
class TheRule(unittest.TestCase):
    def order(self, **k):
        s = scores(**k)
        return rb.by_divisors(s)["order"], vz.choose_symmetry(s)["order"]

    def test_an_order_is_held_to_the_best_of_all(self):
        self.assertEqual(self.order(_2=0.915, _3=0.64, _6=0.703), (3, 2))          # two_in_six, where the idea came from
        self.assertEqual(self.order(_3=0.9, _4=0.5, _2=0.5, _6=0.6, _12=0.55), (4, 3))

    def test_the_highest_order_near_the_best_is_still_taken(self):
        self.assertEqual(self.order(_2=0.9, _3=0.88, _6=0.87), (6, 6))
        self.assertEqual(self.order(_5=0.9, _10=0.6), (5, 5))
        self.assertEqual(self.order(_2=0.5, _3=0.41), (3, 3))                      # 0.41 is over 0.8 of 0.5

    def test_the_share_is_met_exactly_at_the_mark(self):
        self.assertEqual(self.order(_2=1.0, _3=vz.SYM_OVER_DIVISORS)[1], 3)
        self.assertEqual(self.order(_2=1.0, _3=vz.SYM_OVER_DIVISORS - 0.001)[1], 2)

    def test_the_mark_has_not_moved(self):
        self.assertEqual(vz.SYM_ACCEPT, 0.4)
        self.assertEqual(self.order(_2=0.39, _3=0.38), (1, 1))
        self.assertIsNone(vz.choose_symmetry(scores(mirror=0.9))["mirror"])        # no mirror without a turn

    def test_never_higher_and_never_on_or_off(self):
        # over scores of every kind: tidied by one rule if by the other, the new order the same or lower and scoring better
        rng = random.Random(4)
        for _ in range(3000):
            s = scores(mirror=rng.random(), **{f"_{n}": round(rng.random() ** 2, 3) for n in rng.sample(range(2, 41), 6)})
            was, now = rb.by_divisors(s), vz.choose_symmetry(s)
            self.assertEqual(was["order"] == 1, now["order"] == 1)
            self.assertLessEqual(now["order"], was["order"])
            if now["order"] == was["order"]:
                self.assertEqual(now, was)
            else:
                self.assertGreater(now["score"], was["score"])
                self.assertEqual(now["mirror"], was["mirror"])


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


@unittest.skipIf(rb is None, "needs numpy and OpenCV (the tracing environment)")
class TheMarks(unittest.TestCase):
    def run_of(self, name, main, rule, iou=(0.9, 0.9), stray=(0.0, 0.0), lost=(0, 0)):
        t = [{"iou": i, "stray_m2": s, "lost_shapes": n} for i, s, n in zip(iou, stray, lost)]
        return {"case": name, "condition": "clean", "seed": 1, "ok": True, "orders": {"main": main, "rule": rule}, "measured": t[0],
                "tidied": {"main": t[0], "rule": t[1]}}

    def test_a_lost_right_order_fails(self):
        self.assertTrue(rb.marks([self.run_of("three_leaves", 3, 3)])["no right order lost"][0])
        self.assertFalse(rb.marks([self.run_of("three_leaves", 3, 2)])["no right order lost"][0])
        self.assertFalse(rb.marks([self.run_of("six_one_square", 6, 2)])["no right order lost"][0])

    def test_two_new_designs_must_be_mended(self):
        old = self.run_of("two_in_six", 3, 2)
        a, b = self.run_of("two_in_twelve", 4, 2), self.run_of("three_in_twelve", 4, 3)
        say = lambda rs: rb.marks(rs)["at least two new designs mended"][0]  # noqa: E731
        self.assertFalse(say([old, old, a]))
        self.assertTrue(say([a, b]))

    def test_each_measure_of_a_drawing_can_fail_it(self):
        for k, bad in (({"iou": (0.9, 0.894)}, True), ({"iou": (0.9, 0.896)}, False), ({"stray": (1.0, 2.1)}, True), ({"stray": (1.0, 1.9)}, False),
                       ({"lost": (0, 1)}, True), ({"lost": (1, 0)}, False)):
            self.assertEqual(rb.marks([self.run_of("two_in_six", 3, 2, **k)])["no tidied layer clearly worse"][0], not bad, k)


if __name__ == "__main__":
    unittest.main()
