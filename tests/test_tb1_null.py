"""The check of T-B1's baseline (src/analysis/tb1_null.py): invented dates only."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

try:
    import numpy as np
    from analysis import tb1_null
except ImportError:
    tb1_null = None


@unittest.skipUnless(tb1_null, "needs numpy")
class Counting(unittest.TestCase):
    def hits(self, stories, about, drop_own, days=((100, 200),), forms=((3, -1),)):
        return tb1_null.count(np.array(days), np.array(forms), np.array(stories), np.array(about), drop_own).tolist()

    def test_window_is_0_to_14_days_after(self):
        self.assertEqual(self.hits([99, 100, 114, 115], [5, 5, 5, 5], True), [2])

    def test_a_story_near_two_events_counts_once(self):
        self.assertEqual(self.hits([105], [5], True, days=((100, 101),)), [1])

    def test_own_stories_are_dropped_only_for_their_own_formation(self):
        self.assertEqual(self.hits([105, 205], [3, 3], False), [2])
        self.assertEqual(self.hits([105, 205], [3, 3], True), [1])


@unittest.skipUnless(tb1_null, "needs numpy")
class Baselines(unittest.TestCase):
    def test_frozen_baseline_passes_without_a_link_and_the_swap_does_not(self):
        got = tb1_null.rates(40, nulls=("year", "swap 42"), draws=200, follow=True, bursts=0.5)
        self.assertGreater(got["year"][2], 0.5)
        self.assertLess(got["swap 42"][2], 0.15)

    def test_the_swap_still_finds_a_real_link(self):
        got = tb1_null.rates(40, nulls=("swap 42",), draws=200, follow=True, bursts=0.5, linked=0.33)
        self.assertGreater(got["swap 42"][2], 0.7)


if __name__ == "__main__":
    unittest.main()
