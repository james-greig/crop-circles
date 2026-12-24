import csv
import sqlite3
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import split  # noqa: E402
from ingest import evidence  # noqa: E402


def claim(**kw):
    base = {"formation_id": "CC-2000-GB-0001", "claim": "hoax", "claimant": "a farmer", "claimant_stake": "landowner",
            "claimed_at": "2000-07-02", "evidence_offered": "none", "evidence_dated_before_formation": "unknown",
            "source": "x", "source_url": "https://example.org/a", "detail": "", "reviewed_by": "tester",
            "reviewed_at": "2026-12-25"}
    return {**base, **kw}


def press(**kw):
    base = {"formation_id": "CC-2000-GB-0001", "publication": "A Paper", "published_at": "2000-07-02",
            "says_origin": "", "source": "x", "source_url": "https://example.org/a", "detail": "",
            "reviewed_by": "tester", "reviewed_at": "2026-12-25"}
    return {**base, **kw}


class Rules(unittest.TestCase):
    def test_good_rows_pass(self):
        self.assertEqual(evidence.claim_problems(claim()), [])
        self.assertEqual(evidence.claim_problems(claim(claimed_at="2000-07")), [])
        self.assertEqual(evidence.claim_problems(claim(claimed_at="")), [])
        self.assertEqual(evidence.press_problems(press()), [])

    def test_a_row_needs_its_source_reviewer_and_known_values(self):
        for bad in ({"source_url": ""}, {"reviewed_by": ""}, {"claim": "fake"}, {"claimant_stake": "farmer"},
                    {"claimed_at": "July 2000"}, {"claimed_at": "2000-13"}, {"claimant": ""},
                    {"evidence_dated_before_formation": ""}, {"evidence_offered": "a film"}):
            self.assertTrue(evidence.claim_problems(claim(**bad)), bad)

    def test_a_press_report_needs_a_full_date_and_an_outlet(self):
        self.assertTrue(evidence.press_problems(press(published_at="2000-07")))
        self.assertTrue(evidence.press_problems(press(publication="")))


class Load(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        self.conn.execute("INSERT INTO formations (id) VALUES ('CC-2000-GB-0001')")
        self.path = Path(self.tmp.name) / "dated_claims.csv"

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def write(self, *rows):
        with self.path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def test_loads_after_existing_claims_and_skips_merged_formations(self):
        self.conn.execute("INSERT INTO claims (formation_id, claim) VALUES ('CC-2000-GB-0001', 'hoax')")
        self.write(claim(), claim(formation_id="CC-1999-GB-9999"))
        self.assertEqual(evidence.load_claims(self.conn, self.path), (1, 1))
        got = self.conn.execute("SELECT claim_id, claimed_at, source_url, reviewed_by FROM claims "
                                "ORDER BY claim_id").fetchall()
        self.assertEqual(got[1], (2, "2000-07-02", "https://example.org/a", "tester 2026-12-25"))

    def test_a_bad_row_stops_the_build(self):
        self.write(claim(source_url=""))
        with self.assertRaisesRegex(ValueError, "line 2: no source URL"):
            evidence.load_claims(self.conn, self.path)

    def test_no_file_loads_nothing(self):
        self.assertEqual(evidence.load_claims(self.conn, Path(self.tmp.name) / "none.csv"), (0, 0))
        self.assertEqual(evidence.load_press(self.conn, Path(self.tmp.name) / "none.csv"), (0, 0))

    def test_press_reports_load_and_the_earliest_is_the_first_known(self):
        self.write(press(published_at="2000-07-09"), press(), press(formation_id="CC-1999-GB-9999"))
        self.assertEqual(evidence.load_press(self.conn, self.path), (2, 1))
        first = self.conn.execute("SELECT formation_id, MIN(published_at) FROM press_reports GROUP BY 1").fetchall()
        self.assertEqual(first, [("CC-2000-GB-0001", "2000-07-02")])

    def test_a_press_report_without_a_day_stops_the_build(self):
        self.write(press(published_at="2000-07"))
        with self.assertRaisesRegex(ValueError, "line 2: publication date must be a full day"):
            evidence.load_press(self.conn, self.path)


class Seal(unittest.TestCase):
    def test_every_table_about_formations_is_split(self):
        """A table left out of FORMATION_TABLES would put holdout rows in the exploration bundle."""
        conn = sqlite3.connect(":memory:")
        conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        about = {t for t in tables if any(c[1] == "formation_id" for c in conn.execute(f"PRAGMA table_info({t})"))}
        conn.close()
        self.assertIn("press_reports", about)
        self.assertEqual(about - set(split.FORMATION_TABLES), set())


class Files(unittest.TestCase):
    """The committed rows keep the collection rules (docs/evidence-collection.md)."""

    def test_every_row_keeps_the_rules(self):
        for path, check in ((evidence.CLAIMS, evidence.claim_problems), (evidence.PRESS, evidence.press_problems)):
            for n, row in enumerate(evidence.read(path), 2):
                self.assertEqual(check(row), [], f"{path.name} line {n}")

    def test_no_claim_or_report_is_entered_twice(self):
        for path, keys in ((evidence.CLAIMS, ("formation_id", "claim", "claimant")),
                           (evidence.PRESS, ("formation_id", "publication", "published_at"))):
            seen = Counter(tuple(r[k] for k in keys) for r in evidence.read(path))
            self.assertEqual([k for k, n in seen.items() if n > 1], [], path.name)

    def test_a_claimant_has_one_stake(self):
        stakes = {}
        for r in evidence.read(evidence.CLAIMS):
            stakes.setdefault(r["claimant"], set()).add(r["claimant_stake"])
        self.assertEqual({k: v for k, v in stakes.items() if len(v) > 1}, {})


if __name__ == "__main__":
    unittest.main()
