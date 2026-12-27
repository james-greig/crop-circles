"""A mirror line is refused where the turns' own average contradicts it (vectorise.mirror_denied)."""

import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

READY = all(importlib.util.find_spec(m) for m in ("cv2", "numpy", "scipy", "skimage"))
if READY:
    import cv2
    import numpy as np
    from benchmark import mirror_bench as mb, render, tidied_gap_bench as tb
    from geometry import vectorise as vz

PPM, HALF = 8.0, 32.0


@unittest.skipUnless(READY, "the tracing packages are not installed")
class MirrorLines(unittest.TestCase):

    def read(self, name, harm=None):
        m = render.paint_design(mb.cases()[name]["design"]["shapes"], PPM, HALF).astype(np.uint8)
        if harm:
            harm(m)
        P, R = (m.shape[1] / 2 - 0.5, m.shape[0] / 2 - 0.5), 30 * PPM
        sym = vz.choose_symmetry(vz.symmetry_scores(m, P, R, PPM))
        return m, P, R, sym, vz.true_mirror(m, P, R, PPM, sym)

    def test_leaning_designs_lose_the_mirror_line_they_do_not_have(self):
        for name in [n for n, k in mb.NEW.items() if k == "leans"]:
            with self.subTest(name):
                _, _, _, was, now = self.read(name)
                self.assertIsNotNone(was["mirror"])         # the fault: a line was taken
                self.assertIsNone(now["mirror"])
                self.assertEqual(now["mirror_refused"]["deg"], was["mirror"])
                self.assertGreaterEqual(now["mirror_refused"]["patch_m2"], vz.MIRROR_PATCH_M2)
                self.assertEqual({k: now[k] for k in ("order", "score", "mirror_score")}, {k: was[k] for k in ("order", "score", "mirror_score")})

    def test_mirrored_designs_keep_theirs(self):
        for name in [n for n, k in mb.NEW.items() if k == "mirrored"]:
            with self.subTest(name):
                _, _, _, was, now = self.read(name)
                self.assertIsNotNone(was["mirror"])
                self.assertEqual(now, was)

    def test_damage_to_one_copy_does_not_refuse_a_true_mirror_line(self):
        def harm(m):
            cv2.circle(m, (int(m.shape[1] * 0.62), int(m.shape[0] * 0.33)), 20, 1, -1)      # 2.5 m across, flattened
            cv2.circle(m, (int(m.shape[1] * 0.25), int(m.shape[0] * 0.45)), 16, 0, -1)      # and a piece put upright
        for name in ("two_fans", "three_kites"):
            with self.subTest(name):
                _, _, _, was, now = self.read(name, harm)
                self.assertIsNotNone(was["mirror"])
                self.assertEqual(now["mirror"], was["mirror"])

    def test_a_line_up_to_a_degree_out_is_not_refused_for_that(self):
        m, P, R, sym, _ = self.read("six_thin_vees")
        for off in (-0.8, 0.8):
            self.assertLess(vz.mirror_denied(m, P, R, PPM, 6, sym["mirror"] + off), vz.MIRROR_PATCH_M2)
        self.assertGreater(vz.mirror_denied(m, P, R, PPM, 6, sym["mirror"] + 7), vz.MIRROR_PATCH_M2)

    def test_only_the_ring_asked_about_counts(self):
        m, P, R, sym, _ = self.read("four_leaning_in_twelve")
        self.assertGreater(vz.mirror_denied(m, P, R, PPM, 4, sym["mirror"]), vz.MIRROR_PATCH_M2)
        self.assertLess(vz.mirror_denied(m, P, R, PPM, 4, sym["mirror"], lo=20 * PPM), vz.MIRROR_PATCH_M2)     # the twelve discs alone

    def test_no_mirror_line_is_left_as_it_is(self):
        s = {"order": 3, "mirror": None}
        self.assertIs(vz.true_mirror(None, None, None, None, s), s)


@unittest.skipUnless(READY, "the tracing packages are not installed")
class TheCheck(unittest.TestCase):

    def test_the_kinds_are_what_the_shapes_say(self):
        for name, kind in mb.NEW.items():
            with self.subTest(name):
                self.assertEqual(tb.has_mirror(mb.cases()[name]["design"]["shapes"]), kind == "mirrored")

    def test_the_runs(self):
        runs = mb.runs()
        self.assertEqual((len(runs), len(set(runs))), (153, 153))
        self.assertEqual({s for _, _, s in runs}, {8, 9})
        with self.assertRaises(SystemExit):
            mb.run_one("two_fans", "clean", 101, None)

    def test_the_marks(self):
        def r(case, cond, old, new, iou=(0.8, 0.9), mirror=False, order=None):
            w = lambda m, i: dict(iou=i, stray_m2=0.0, lost_shapes=0, order=order or mb.order(case)[0], mirrors=m)  # noqa: E731
            return {"case": case, "condition": cond, "seed": 8, "ok": True, "has_mirror": mirror, "patches": [], "tidied": {"old": w(old, iou[0]), "new": w(new, iou[1])}}
        good = [r("three_thin_swirl", c, [10.0], []) for c in ("clean", "hard")] + [r("two_fans", "clean", [10.0], [10.0], (0.9, 0.9), True)]
        self.assertTrue(all(ok for _, ok, _ in mb.marks(good)))
        held = lambda more: [i + 1 for i, (_, ok, _) in enumerate(mb.marks(good + [more])) if not ok]  # noqa: E731
        self.assertEqual(held(r("three_thin_swirl", "typical", [10.0], [10.0], (0.9, 0.9))), [1])
        self.assertEqual(held(r("two_fans", "typical", [10.0], [], (0.9, 0.9), True)), [2])
        self.assertEqual(held(r("two_fans", "typical", [10.0], [10.0], (0.9, 0.87), True)), [3])
        self.assertEqual(held(r("two_fans", "hard", [10.0], [10.0], (0.9, 0.87), True)), [4])
        self.assertEqual(held(r("eight_with_a_speck", "clean", [10.0], [10.0], (0.9, 0.9))), [])           # reported, not marked


if __name__ == "__main__":
    unittest.main()
