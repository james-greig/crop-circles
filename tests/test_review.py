import csv
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ingest import observe, review  # noqa: E402

FIELDS = ["formation_id", "source", "source_ref", "sentence_no", "cue_kind", "item", "decision", "table", "kind",
          "negated", "detail", "who", "stake", "method", "evidence", "evidence_before", "claimed_at", "reason",
          "reviewed_by", "reviewed_at"]


def row(**kw):
    base = {k: "" for k in FIELDS}
    base.update(source="iccra", source_ref="https://iccra.org/x.html", sentence_no="2", item="1",
                reviewed_by="tester", reviewed_at="2026-12-20")
    base.update(kw)
    return base


class Load(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        self.conn.execute("INSERT INTO sources (source, name) VALUES ('vigay_iccdb', 'Vigay')")
        self.conn.execute("INSERT INTO formations (id) VALUES ('CC-2000-US-0001')")
        self.conn.execute("INSERT INTO source_records (formation_id, source, source_ref, url) "
                          "VALUES ('CC-2000-US-0001', 'vigay_iccdb', 'us2000aa', 'https://example.org/us2000aa')")
        self.path = Path(self.tmp.name) / "decisions.csv"
        rows = [
            row(formation_id="CC-2000-US-0001", cue_kind="construction_mark", decision="confirmed",
                table="observations", kind="construction_mark", negated="1", detail="no footprints", who="farmer"),
            row(formation_id="CC-2000-US-0001", source="vigay_iccdb", source_ref="us2000aa#notes",
                cue_kind="hoax", decision="confirmed", table="claims", kind="hoax", who="a newspaper",
                stake="press", evidence="none", evidence_before="maybe"),
            row(formation_id="CC-2000-US-0001", cue_kind="magnetic", decision="rejected", reason="design"),
            row(formation_id="CC-1999-US-0009", cue_kind="hoax", decision="confirmed", table="claims", kind="hoax"),
        ]
        with self.path.open("w", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(rows)

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_confirmed_rows_for_known_formations(self):
        self.assertEqual(review.load(self.conn, self.path), (1, 1, 1))
        obs = self.conn.execute("SELECT kind, negated, reported_by, source_url, reviewed_by FROM observations").fetchall()
        self.assertEqual(obs, [("construction_mark", 1, "farmer", "https://iccra.org/x.html", "tester 2026-12-20")])
        claim = self.conn.execute("SELECT claim, claimant_stake, evidence_dated_before_formation, source_url "
                                  "FROM claims").fetchone()
        self.assertEqual(claim, ("hoax", "press", "unknown", "https://example.org/us2000aa"))

    def test_candidate_status_follows_decisions(self):
        cands = [{"formation_id": "CC-2000-US-0001", "source": "iccra", "source_ref": "https://iccra.org/x.html",
                  "sentence_no": 2, "kind": "magnetic", "status": "unreviewed"},
                 {"formation_id": "CC-2000-US-0001", "source": "iccra", "source_ref": "https://iccra.org/x.html",
                  "sentence_no": 3, "kind": "hoax", "status": "unreviewed"}]
        observe.apply_decisions(cands, self.path)
        self.assertEqual([c["status"] for c in cands], ["rejected", "unreviewed"])


if __name__ == "__main__":
    unittest.main()
