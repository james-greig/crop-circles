"""The fitting of the map's stated error (src/benchmark/map_error.py)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    import numpy as np
    from benchmark import designs, edge_bench as eb, map_error as me
except ImportError as e:
    raise unittest.SkipTest(f"needs the tracing environment: {e}")

TRUE = np.array([0.2, 0.3, 1.2, 1.6, 0.6])


def made(weights=TRUE, n=20000, seed=1):
    """Points whose errors really follow the rule, from every condition, a quarter of them on thin designs."""
    rng = np.random.default_rng(seed)
    causes = rng.exponential([0.6, 0.3, 0.1, 0.1, 0.15], (n, 5)) * (rng.random((n, 5)) < 0.6)
    return {"causes": causes, "px": rng.standard_t(me.DF, n) * me.stated(causes, np.array(weights)), "sd": np.ones(n),
            "cond": np.arange(n) % 3, "kind": np.where(np.arange(n) % 4 == 0, me.THIN_KIND, 0),
            "design": np.where(np.arange(n) % 4 == 0, "spokes", "flower")}


class Fit(unittest.TestCase):
    def test_finds_the_weights_the_errors_were_made_with(self):
        w, _ = me.fit(made())
        np.testing.assert_allclose(w, TRUE, rtol=0.15)

    def test_the_same_points_give_the_same_weights(self):
        np.testing.assert_array_equal(me.fit(made())[0], me.fit(made())[0])

    def test_each_of_the_six_groups_has_the_same_say(self):
        d = made()
        at = me.draw(d)
        group = d["cond"][at] * 2 + (d["design"][at] == "spokes")
        self.assertEqual(np.bincount(group).tolist(), [me.EACH] * 6)

    def test_the_thin_designs_are_designs(self):
        self.assertLessEqual(set(me.THIN), {c["name"] for c in designs.library() + designs.departures()})


class Factor(unittest.TestCase):
    def test_is_the_least_step_that_covers_every_group(self):
        d = made(TRUE * 1.4)
        k = me.factor(d, TRUE)
        least = lambda f: min(v[0] for v in me.shares(d, TRUE * f).values())  # noqa: E731
        self.assertGreater(k, 1.0)
        self.assertGreaterEqual(least(k), me.LEAST_PCT)
        self.assertLess(least(k - me.STEP), me.LEAST_PCT)

    def test_shares_are_kept_apart_for_thin_paths(self):
        d = made()
        thin = d["kind"] == me.THIN_KIND
        d["px"][thin] *= 10
        got = me.shares(d, TRUE)
        self.assertEqual(len(got), 2 * len(eb.CONDITIONS))
        self.assertLess(got["hard, thin paths"][0], got["hard"][0])

    def test_stated_error_never_falls_below_the_floor(self):
        self.assertAlmostEqual(float(me.stated(np.zeros((1, 5)), TRUE)[0]), me.boundaries.FLOOR_PX)


if __name__ == "__main__":
    unittest.main()
