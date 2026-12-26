"""The bench for the symmetry mark (src/benchmark/symmetry_bench.py): it moves the mark in both places the tracer keeps it, its
designs have the symmetry it says they have, and its outcomes and costs are counted as the note says."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2
    import numpy as np
    from benchmark import symmetry_bench as sb
    from geometry import shapes as shp
    from geometry import vectorise as vz
except ImportError:
    cv2 = np = sb = shp = vz = None

PPM, R_M = 11.0, 30.0


def disc_map(discs, half=34.0):
    """A ring and discs (x, y, r in metres) as a map, with its centre and radius in px."""
    n = int(2 * half * PPM)
    C = (n / 2 - 0.5, n / 2 - 0.5)
    m = np.zeros((n, n), np.uint8)
    at = lambda x, y: (int(round(C[0] + x * PPM)), int(round(C[1] - y * PPM)))  # noqa: E731
    cv2.circle(m, at(0, 0), int(R_M * PPM), 1, -1)
    cv2.circle(m, at(0, 0), int(29 * PPM), 0, -1)
    for x, y, r in discs:
        cv2.circle(m, at(x, y), int(round(r * PPM)), 1, -1)
    return m, C, R_M * PPM


def turned(n, r, size, start=0.0):
    return [(r * math.cos(2 * math.pi * k / n + start), r * math.sin(2 * math.pi * k / n + start), size) for k in range(n)]


@unittest.skipIf(sb is None, "needs numpy and OpenCV (the tracing environment)")
class TheMark(unittest.TestCase):
    """SYM_ACCEPT is read in two places; both must move, and both must go back."""

    def test_choose_symmetry_takes_the_new_mark(self):
        scores = {"rotation": {n: 0.5 if n == 5 else 0.0 for n in range(2, 41)}, "mirror": (0.0, 0.0)}
        self.assertEqual(vz.choose_symmetry(scores)["order"], 5)
        with sb.accept_at(0.6):
            self.assertEqual(vz.choose_symmetry(scores)["order"], 1)
        scores["rotation"][5] = 0.3
        self.assertEqual(vz.choose_symmetry(scores)["order"], 1)
        with sb.accept_at(0.2):
            self.assertEqual(vz.choose_symmetry(scores)["order"], 5)

    def test_setting_the_constant_alone_would_not_do(self):
        # why accept_at exists: the default argument was bound when the module loaded
        scores = {"rotation": {n: 0.5 if n == 5 else 0.0 for n in range(2, 41)}, "mirror": (0.0, 0.0)}
        with sb.mock.patch.object(vz, "SYM_ACCEPT", 0.6):
            self.assertEqual(vz.choose_symmetry(scores)["order"], 5)

    def test_band_symmetries_takes_the_new_mark(self):
        # two discs in the middle of an eight-fold design: the inner ring is given two-fold only while that passes the mark
        flat, C, R = disc_map(turned(8, 21.5, 3.6) + turned(2, 5.5, 3.0))
        sym = {"order": 8, "mirror": None}
        bands = [(0.0, R / 3, C), (R / 3, 2 * R / 3, C), (2 * R / 3, R, C)]
        self.assertEqual(vz.band_symmetries(flat, sym, bands, PPM)[0]["order"], 2)
        with sb.accept_at(1.01):
            self.assertEqual(vz.band_symmetries(flat, sym, bands, PPM)[0]["order"], 8)

    def test_both_go_back_even_after_an_error(self):
        was = vz.SYM_ACCEPT
        with self.assertRaises(ZeroDivisionError):
            with sb.accept_at(0.77):
                self.assertEqual((vz.SYM_ACCEPT, vz.choose_symmetry.__defaults__), (0.77, (0.77,)))
                1 / 0
        self.assertEqual((vz.SYM_ACCEPT, vz.choose_symmetry.__defaults__), (was, (was,)))

    def test_today_is_the_tracers_own_mark(self):
        # when the tracer's mark is changed, the bench's idea of today must follow
        self.assertEqual(vz.SYM_ACCEPT, sb.TODAY)
        self.assertIn(sb.TODAY, sb.GRID)

    def test_answers_follow_the_scores(self):
        flat, C, R = disc_map(turned(6, 18.0, 4.0)[:5])           # five of six discs: a middling score
        s = vz.symmetry_scores(flat, C, R, PPM)
        got = [a["order"] for a in sb.answers(s, flat, C, R, PPM)]
        six = s["rotation"][6]
        self.assertTrue(sb.GRID[0] < six < sb.GRID[-1], six)
        self.assertEqual(got, [6 if t <= six else 1 for t in sb.GRID])


@unittest.skipIf(sb is None, "needs numpy and OpenCV (the tracing environment)")
class TheDesigns(unittest.TestCase):
    def test_every_design_has_a_truth(self):
        self.assertEqual(set(sb.cases()), set(sb.TRUTH))
        for c in sb.extra():
            shp.validate(c["design"])

    def test_the_truth_is_true(self):
        # a turn by a design's exact order moves none of it, and by any order that does not divide its layout order, some
        for name, c in sb.cases().items():
            layout, exact = sb.TRUTH[name]
            k = sb.kind(name)
            with self.subTest(name):
                if k == "round":
                    self.assertLess(max(sb.turn_mismatch(c, n) for n in range(2, 13)),
                                    0.01 if exact == sb.ROUND else 0.04)          # the twins with a hole off centre: nearly
                    continue
                if k in ("symmetric", "mixed"):
                    self.assertLess(sb.turn_mismatch(c, layout if k == "symmetric" else exact), 0.002)
                if k == "mixed":
                    self.assertGreater(sb.turn_mismatch(c, layout), 0.1)
                others = [n for n in range(2, 41) if layout % n]
                if "_sides" not in name:              # those three are nearly round
                    self.assertGreater(min(sb.turn_mismatch(c, n) for n in others), 0.03)
                if k == "flawed":                     # nearer its layout order than any order that is not a divisor of it
                    self.assertLess(sb.turn_mismatch(c, layout), min(sb.turn_mismatch(c, n) for n in others))


@unittest.skipIf(sb is None, "needs numpy and OpenCV (the tracing environment)")
class Counting(unittest.TestCase):
    def test_outcomes(self):
        for name, order, want in (
                ("star", 5, "right"), ("star", 1, "refused"), ("star", 2, "false"), ("star", 10, "false"),
                ("spokes", 6, "low"), ("two_in_six", 6, "right"), ("two_in_six", 2, "right"), ("two_in_six", 3, "low"),
                ("missing_disc", 6, "flaw averaged"), ("missing_disc", 1, "flaw kept"), ("missing_disc", 4, "false"),
                ("pictogram", 1, "right"), ("pictogram", 2, "false"), ("close_rings", 7, "round"), ("close_rings", 1, "round refused"),
                ("out_of_round", 6, "right")):
            self.assertEqual(sb.outcome(name, order), want, (name, order))

    def run_of(self, name, scores, orders, grid=(0.3, 0.4, 0.5), seed=1):
        s = {"iou": 0.9, "stray_m2": 0.0, "invented_m2": 0.0, "lost_shapes": 0, "probes_passed": 0}
        tidy = dict(s, iou=0.5, stray_m2=10.0, lost_shapes=2)
        return {"case": name, "seed": seed, "grid": list(grid), "ok": True, "scores": scores, "measured": s,
                "answers": [{"order": n, "rings": [n] * 3 if n > 1 else []} for n in orders],
                "tidied": [dict(tidy, order=n, rings=[n] * 3) for n in set(orders) - {1}]}

    def test_cost_and_the_layer_drawn(self):
        rs = [self.run_of("pictogram", {"2": 0.45}, [2, 2, 1]), self.run_of("star", {"2": 0.1}, [5, 1, 1])]
        at = {t: sb.at_mark(rs, t) for t in (0.3, 0.4, 0.5)}
        self.assertEqual([at[t]["cost"] for t in (0.3, 0.4, 0.5)], [3, 4, 1])
        self.assertEqual([at[t]["lost_shapes"] for t in (0.3, 0.4, 0.5)], [4, 2, 0])      # none tidied: the measured one is drawn
        self.assertEqual(at[0.4]["stray_m2"], 10.0)

    def test_a_mark_for_two_fold_alone(self):
        rs = [self.run_of("pictogram", {"2": 0.45}, [2, 2, 1]), self.run_of("star", {"2": 0.1}, [5, 5, 1])]
        m = sb.at_mark(rs, 0.4, 0.5)
        self.assertEqual((m["false"], m["refused"], m["cost"]), (0, 0, 0))
        self.assertEqual(sb.at_mark(rs, 0.4, 0.45)["false"], 1)                           # a score at the mark passes, as in the tracer

    def test_the_suggested_rule(self):
        self.assertEqual(sb.near_best({"2": 0.915, "3": 0.64, "6": 0.703}), (3, 2))        # two_in_six
        self.assertEqual(sb.near_best({"2": 0.9, "3": 0.88, "6": 0.87}), (6, 6))
        self.assertEqual(sb.near_best({"2": 0.1, "3": 0.2}), (1, 1))

    def test_ties_take_the_middle_of_the_longest_run(self):
        self.assertEqual(sb.middle_best({0.2: 3, 0.3: 1, 0.4: 2, 0.5: 1, 0.6: 1, 0.7: 1}), 0.6)
        self.assertEqual(sb.middle_best({0.2: 3, 0.3: 1, 0.4: 2}), 0.3)

    def test_the_rules(self):
        rs = [self.run_of(n, {"2": 0.45}, [2, 2, 1], seed=s) for s in (1, 2) for n in ("pictogram", "crescent", "keyhole")]
        self.assertTrue(all(ok for ok, _ in sb.passes(rs, (0.5, None)).values()))
        self.assertFalse(sb.passes(rs[:2] + rs[3:5], (0.5, None))["designs"][0])          # two designs are too few

    def test_sealed_seeds_are_refused(self):
        with self.assertRaises(SystemExit):
            sb.run_one("star", "clean", 101, Path("/nonexistent"))


if __name__ == "__main__":
    unittest.main()
