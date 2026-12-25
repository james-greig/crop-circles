"""Tests for the joint fit's scorer (src/benchmark/fit_bench.py): given edges that are exactly true it must find no error,
and given a fitted shape that is wrong by a known amount it must say so."""

import copy
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

try:
    import numpy as np
    from benchmark import fit_bench as fb
    from benchmark import render
    from geometry import fit
except ImportError:                                   # the tracing environment only, or no boundaries.py or propose.py
    np = None

ABOUT = {"H": [[1.096275575, 0.1442353322, 30.45548255], [-5.987512401e-05, 1.247056176, 23.72293377], [-2.935848842e-08, 0.0002096436749, 1.0]],
         "lens": {"k": -0.04043872226004046, "centre": [600.0, 450.0], "R": 750.0},
         "frame": {"cx": 499.4694589385315, "cy": 387.9122200724794, "s": 0.7253891148375795, "work": 8.0},
         "camera": {"H": [[-8.02128293278926, 7.625469076417281, 600.0], [7.425305391231075, 6.257026040685322, 450.0],
                          [-0.0015550797473153125, -0.0013104073114332947, 1.0]], "k": -0.04, "centre": [600.0, 450.0],
                    "diag": 750.0, "size": [1200, 900]},
         "condition": "typical", "seed": 1, "gppm": 10.0, "half": 70.0}


def photo_of(name):
    """What a prepared photo of a design holds, with every true edge measured exactly, a point about every 3 px."""
    about = dict(copy.deepcopy(ABOUT), case=name)
    n = render.ground_frame(about["gppm"], about["half"])[1]
    kept = {"about": about, "edges": [], "proposals": {"proposals": []}, "damage": np.zeros((n, n), bool)}
    tr = fb.Truth(kept)
    for k, e in enumerate(tr.edges):
        i = np.nonzero(e["see"])[0]
        i = np.arange(i[0], i[-1] + 1)
        P = np.stack(render.ground_to_photo(tr.cam, *e["P"][i].T), -1)
        F = np.stack(render.ground_to_photo(tr.cam, *(e["P"][i] + 0.05 * e["N"][i]).T), -1) - P
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        t = np.arange(0, s[-1], 3.0)
        Q = np.stack([np.interp(t, s, P[:, j]) for j in (0, 1)], 1)
        T = P[1] - P[0]
        px = Q.tolist()
        kept["edges"].append({"id": f"e{k}", "closed": e["base"] == "circle", "flattened_on": "left" if F[0] @ [T[1], -T[0]] > 0 else "right",
                              "map_px": px, "map_sd_px": [0.2] * len(px), "photo_px": px, "photo_sd_px": [0.1] * len(px), "unseen": []})
    return tr


@unittest.skipIf(np is None, "needs the tracing environment")
class Scorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discs = photo_of("departing_discs")
        cls.discs_run = cls.fitted(cls.discs)

    @staticmethod
    def fitted(tr):
        starts = tr.starts(np.random.default_rng(3))
        return fit.fit(tr.kept["edges"], tr.camera, starts), {k: e["id"] for k, e in enumerate(tr.edges)}

    def test_true_edges_score_no_error(self):
        doc, which = self.discs_run
        rows = fb.read_fit(self.discs, doc, which)
        self.assertEqual(len(rows), len(self.discs.edges))
        for r in rows:
            self.assertTrue(r["fitted"], r)
            self.assertLess(abs(r["z"]["radius_own"][0]), 0.003, r)
            if not r["off_true"]:
                self.assertLess(r["apart"], 0.005, r)

    def test_planted_waves_are_read_with_their_direction(self):
        rows = [r["planted"] for r in fb.read_fit(self.discs, *self.discs_run) if r.get("planted")]
        self.assertEqual(len(rows), len([p for p in self.discs.case["planted"] if p["kind"] == "wave"]))
        for p in rows:
            self.assertLess(p["err"], 0.01, p)

    def test_a_wrong_radius_and_centre_are_told(self):
        doc, which = self.discs_run
        doc = copy.deepcopy(doc)
        k = next(k for k, e in enumerate(self.discs.edges) if e["base"] == "circle" and not e["off"])
        s = next(s for s in doc["shapes"] if s["id"] == which[k])
        s["r"] += 0.10
        r = fb.read_fit(self.discs, doc, which)[k]
        self.assertAlmostEqual(r["dr"], 0.10, delta=0.006)
        self.assertAlmostEqual(r["apart"], 0.10, delta=0.006)
        s["r"] -= 0.10
        s["cx"] += 0.10
        r = fb.read_fit(self.discs, doc, which)[k]
        self.assertAlmostEqual(r["dc"], 0.10, delta=0.006)
        self.assertLess(abs(r["dr"]), 0.006)

    def test_planted_bows_are_read(self):
        tr = photo_of("departing_edges")
        doc, which = self.fitted(tr)
        got = fb.bows(tr, fb.read_fit(tr, doc, which))
        self.assertEqual(len(got), len([p for p in tr.case["planted"] if p["kind"] == "bow"]))
        for b in got:
            self.assertIsNotNone(b["err"], b)
            self.assertLess(b["err"], 0.015, b)

    def test_a_neat_and_a_flawed_twin_are_read_apart(self):
        for name, size in (("twin_band", 0.0), ("twin_centre_10cm", 0.10)):
            tr = photo_of(name)
            doc, which = self.fitted(tr)
            got = [t for t in fb.read_twins(tr, doc, fb.read_fit(tr, doc, which)) if t["flaw"] == "centres apart"]
            self.assertTrue(got, name)
            for t in got:
                if t["side"] == "flawed" or not size:
                    self.assertAlmostEqual(t["value"], size, delta=0.006)

    def test_widths_are_read(self):
        tr = photo_of("spokes")
        doc, which = self.fitted(tr)
        got = fb.widths(tr, doc, which)
        shapes = [s for s in tr.case["design"]["shapes"] if s["type"] in ("ring", "path")]
        self.assertEqual(len(got), sum(1 if s["type"] == "ring" else 2 for s in shapes))
        for off, sd in got:
            self.assertLess(abs(off), 0.006)
            self.assertGreater(sd, 0)

    def test_the_sealed_seeds_are_refused(self):
        for seed in (101, 108):
            with self.assertRaises(SystemExit):
                fb.prepare_one("ring_6_discs", "typical", seed)


if __name__ == "__main__":
    unittest.main()
