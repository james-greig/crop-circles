"""The archive check on made-up bundles: which archives count, what is cut, the verdict, and the single holdout look."""

import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from analysis import archive_check as ac  # noqa: E402
from analysis import ledger, split  # noqa: E402
from test_holdout import make_repo  # noqa: E402

# real = formations in the bundle; the baseline sits between the two archives' sizes
SCRIPT = '''
import sqlite3

def run(b):
    n = sqlite3.connect(b / "index.sqlite").execute("SELECT COUNT(*) FROM formations").fetchone()[0]
    return {"p": 0.5, "n": n, "real": n, "baseline": BASE, "ids": "never kept"}
'''


def everyone(bundle):
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    rows = [(r[0], r[0]) for r in conn.execute("SELECT id FROM formations ORDER BY id")]
    conn.close()
    return rows


class ArchiveCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.layout = make_repo(self.tmp, n=400)
        conn = sqlite3.connect(self.layout.db)
        for s in ("big", "half", "tiny"):
            conn.execute("INSERT INTO sources (source, name) VALUES (?, ?)", (s, s))
        ids = [r[0] for r in conn.execute("SELECT id FROM formations ORDER BY id")]
        for k, f in enumerate(ids):
            for s, every in (("big", 1), ("half", 2), ("tiny", 40)):
                if k % every == 0:
                    conn.execute("INSERT INTO source_records (source, source_ref, formation_id) VALUES (?, ?, ?)",
                                 (s, f"{s}-{k}", f))
        conn.commit()
        conn.close()
        split.assign(self.layout)
        self.layout.registered.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def script(self, base):
        p = self.layout.registered / "H0001.py"
        p.write_text(SCRIPT.replace("BASE", str(base)))
        return p

    def bundle(self, side="explore"):
        out = Path(self.tmp) / f"bundle-{side}"
        split.build_bundle(self.layout, side, out)
        return out

    def test_each_archive_gets_only_its_own_formations(self):
        b = self.bundle()
        n, values = ac.check(b, "H0001", self.script(10), find=everyone)
        self.assertEqual(sorted(values), ["big", "half"])            # tiny lists under 30
        self.assertEqual(values["big"]["n"], n)
        conn = sqlite3.connect(b / "index.sqlite")
        half = conn.execute("SELECT COUNT(DISTINCT formation_id) FROM source_records WHERE source='half'").fetchone()[0]
        self.assertEqual(values["half"]["n"], half)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM formations").fetchone()[0], n)   # the bundle is untouched
        conn.close()
        self.assertNotIn("ids", values["big"])                       # numbers only

    def test_verdict(self):
        up, down = {"real": 5, "baseline": 4.0}, {"real": 4, "baseline": 4.0}
        self.assertEqual(ac.verdict({"a": up, "b": up}), "same way")
        self.assertEqual(ac.verdict({"a": up, "b": down}), "depends on the archive")
        self.assertEqual(ac.verdict({}), "does not apply")
        self.assertEqual(ac.verdict({"a": {"not_run": 1, "n": 12, "p": 1.0}}), "does not apply")

    def holdout(self, n):
        with mock.patch.object(ac.score, "confirmed_results", lambda layout: [("H0001", {"n": n})]):
            return ac.holdout(self.layout, "H0001", find=everyone)

    def test_holdout_runs_once_and_keeps_numbers(self):
        self.script(10)
        n = len(everyone(self.bundle("holdout")))
        row = self.holdout(n)
        self.assertEqual((row["status"], row["verdict"], row["n_tested"]), ("ok", "same way", n))
        self.assertEqual(sorted(json.loads(row["values"])), ["big", "half"])
        self.assertNotIn("CC-2001", row["values"])
        self.assertIsNone(ledger.verify(self.layout.analysis / "archive_checks.csv", ac.FIELDS))
        with self.assertRaises(SystemExit):
            self.holdout(n)

    def test_holdout_stops_if_the_members_changed(self):
        self.script(10)
        row = self.holdout(3)
        self.assertEqual(row["status"], "error")
        self.assertEqual(json.loads(row["values"]), {"error": "RuntimeError"})

    def test_holdout_refuses_an_unconfirmed_test(self):
        with mock.patch.object(ac.score, "confirmed_results", lambda layout: []):
            with self.assertRaises(SystemExit):
                ac.holdout(self.layout, "H0001", find=everyone)

    def test_a_holdout_bundle_is_refused_as_exploration(self):
        with self.assertRaises(SystemExit):
            ac.main(["H0008", "--bundle", str(self.bundle("holdout"))])


if __name__ == "__main__":
    unittest.main()
