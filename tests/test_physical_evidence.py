"""Checks on the T-D2 audit tables (data/review/physical_claims.csv, physical_evidence.csv)."""
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "data" / "review"
TRACE_KINDS = {"magnetic", "radiation", "node_changes", "soil_sample", "equipment_failure", "stem_bending"}
DECISIONS = {"does_not_hold_up", "holds_up", "not_an_anomaly", "no_result"}


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


class PhysicalEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = read(REVIEW / "physical_evidence.csv")
        cls.claims = {r["claim_id"]: r for r in read(REVIEW / "physical_claims.csv")}
        cls.obs = {r["obs_id"]: r for r in read(ROOT / "data" / "index" / "observations.csv")}
        cls.split = {r["formation_id"]: r["split"] for r in read(ROOT / "data" / "analysis" / "split.csv")}

    def test_every_trace_observation_audited_once(self):
        ids = [r["obs_id"] for r in self.items]
        self.assertEqual(len(ids), len(set(ids)))
        traces = {k for k, o in self.obs.items() if o["kind"] in TRACE_KINDS}
        self.assertLessEqual(traces, set(ids))

    def test_rows_match_observations_and_split(self):
        for r in self.items:
            o = self.obs[r["obs_id"]]
            for f in ("formation_id", "kind", "negated", "source_url"):
                self.assertEqual(r[f], o[f], (r["obs_id"], f))
            self.assertEqual(r["split"], self.split[r["formation_id"]], r["obs_id"])

    def test_decisions_and_claims(self):
        for r in self.items:
            self.assertIn(r["decision"], DECISIONS)
            self.assertTrue(r["reviewed_by"] and r["reviewed_at"])
            ids = [c for c in r["claim_ids"].split(";") if c]
            if r["item_type"] == "anomaly":
                self.assertTrue(ids, r["obs_id"])
                self.assertEqual(r["negated"], "0")
            else:
                self.assertFalse(ids, r["obs_id"])
            for c in ids:
                self.assertIn(c, self.claims)
                # an item holds up only if its claim does
                if r["decision"] == "holds_up":
                    self.assertEqual(self.claims[c]["decision"], "holds_up")

    def test_claim_counts_and_sources(self):
        for cid, c in self.claims.items():
            mine = [r for r in self.items if cid in r["claim_ids"].split(";")]
            self.assertEqual(int(c["items_explore"]), sum(r["split"] == "explore" for r in mine), cid)
            self.assertEqual(int(c["items_holdout"]), sum(r["split"] == "holdout" for r in mine), cid)
            self.assertTrue(c["sources"].strip(), cid)
            self.assertIn(c["decision"], {"holds_up", "does_not_hold_up"})


if __name__ == "__main__":
    unittest.main()
