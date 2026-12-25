"""The sealed holdout: split, bundles, registration, single runs, tamper checks.

Run: python3 -m unittest discover tests
"""

import csv
import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import bundle, confirm, ledger, split  # noqa: E402
from db.ids import IdRegistry  # noqa: E402

TEST_SCRIPT = '''
from analysis import bundle

def run(b):
    rows = bundle.rows(b, "formations")
    return {"p": 0.01, "n": len(rows), "leak": [r["id"] for r in rows], "label": "text"}
'''


def make_repo(tmp, n=80):
    """A tiny repo: index.sqlite with n formations ~10 km apart, a derived CSV and geometry files."""
    repo = Path(tmp)
    (repo / "data" / "index").mkdir(parents=True)
    (repo / "data" / "analysis").mkdir(parents=True)
    (repo / "data" / "geometry").mkdir(parents=True)
    conn = sqlite3.connect(repo / "data" / "index" / "index.sqlite")
    conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
    conn.execute("INSERT INTO sources (source, name) VALUES ('test', 'Test archive')")
    add(conn, range(1, n + 1))
    conn.close()
    with (repo / "data" / "analysis" / "sky.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["formation_id", "dark_hours_sun"])
        w.writerows([[fid(i), 7.0] for i in range(1, n + 1)])
    for i in range(1, n + 1):
        (repo / "data" / "geometry" / f"{fid(i)}.json").write_text('{"shapes": []}')
    return split.Layout(repo)


def fid(i):
    return f"CC-2001-GB-{i:04d}"


def add(conn, numbers, lat=None, lon=None):
    for i in numbers:
        conn.execute("INSERT INTO formations (id, date_found, date_found_precision, country, place, lat, lon) "
                     "VALUES (?, '2001-07-01', 'day', 'GB', ?, ?, ?)",
                     (fid(i), f"Place {i}", 50 + i * 0.1 if lat is None else lat, -1.0 if lon is None else lon))
        conn.execute("INSERT INTO observations (formation_id, kind) VALUES (?, 'other')", (fid(i),))
        conn.execute("INSERT INTO photos (formation_id, source, source_ref, photo_url) "
                     "VALUES (?, 'test', ?, ?)", (fid(i), str(i), f"https://example.org/{i}.jpg"))
    conn.commit()


class Split(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.layout = make_repo(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def sides(self):
        return {r["formation_id"]: r["split"] for r in ledger.read(self.layout.split)}

    def test_assignment_follows_public_rule_and_is_stable(self):
        split.assign(self.layout)
        first = self.sides()
        self.assertEqual(len(first), 80)
        self.assertTrue(0 < sum(s == "holdout" for s in first.values()) < 80)
        for f, s in first.items():
            self.assertEqual(s, split.rule_split(f))
        split.assign(self.layout)                 # running again adds nothing and moves nothing
        self.assertEqual(self.sides(), first)
        self.assertIsNone(ledger.verify(self.layout.split, split.SPLIT_FIELDS))

    def test_new_formation_joins_its_neighbours_side(self):
        split.assign(self.layout)
        held = next(f for f, s in self.sides().items() if s == "holdout")
        i = int(held[-4:])
        conn = sqlite3.connect(self.layout.db)
        add(conn, [500], lat=50 + i * 0.1 + 0.005, lon=-1.0)      # ~550 m away, same year
        conn.close()
        split.assign(self.layout)
        self.assertEqual(self.sides()[fid(500)], "holdout")

    def test_group_on_both_sides_is_excluded_from_holdout(self):
        split.assign(self.layout)
        sides = self.sides()
        held = next(f for f, s in sides.items() if s == "holdout")
        seen = next(f for f, s in sides.items() if s == "explore")
        with self.layout.matches.open("w", newline="") as f:      # dedupe later links them
            w = csv.writer(f)
            w.writerow(["formation_a", "formation_b", "score", "reason", "decision", "refs_a", "refs_b"])
            w.writerow([held, seen, 0.9, "", "ambiguous", "", ""])
        m = split.membership(self.layout)
        self.assertEqual((m[held], m[seen]), ("excluded", "explore"))

    def merge(self, old, new):
        """Retire old into new, as dedupe does: its row leaves the index and id_map.csv redirects it."""
        conn = sqlite3.connect(self.layout.db)
        for table in ("observations", "photos"):
            conn.execute(f"DELETE FROM {table} WHERE formation_id = ?", (old,))
        conn.execute("DELETE FROM formations WHERE id = ?", (old,))
        conn.commit()
        conn.close()
        reg = IdRegistry(self.layout.id_map)
        reg.merge(old, new)
        reg.save()

    def test_holdout_formation_that_absorbs_an_explored_record_is_excluded(self):
        split.assign(self.layout)
        sides = self.sides()
        held, kept = [f for f, s in sides.items() if s == "holdout"][:2]
        seen, seen2 = [f for f, s in sides.items() if s == "explore"][:2]
        self.merge(seen, held)
        m = split.membership(self.layout)
        self.assertEqual((m[held], m[kept], m[seen2]), ("excluded", "holdout", "explore"))
        self.assertNotIn(seen, m)
        self.assertEqual(split.labels(self.layout, list(m))[held], "excluded")
        for side in ("explore", "holdout"):
            out = Path(self.tmp) / side
            split.build_bundle(self.layout, side, out)
            self.assertNotIn(held, {r["id"] for r in bundle.rows(out, "formations")})

    def test_merges_that_do_not_bring_exploration_into_the_holdout_change_nothing(self):
        split.assign(self.layout)
        sides = self.sides()
        held = [f for f, s in sides.items() if s == "holdout"]
        seen = [f for f, s in sides.items() if s == "explore"]
        self.merge(held[1], held[0])        # both sealed
        self.merge(held[2], seen[0])        # a sealed record joins an explored formation
        m = split.membership(self.layout)
        self.assertEqual((m[held[0]], m[seen[0]]), ("holdout", "explore"))
        self.assertEqual(split.labels(self.layout, list(m)), m)

    def test_side_is_followed_through_two_merges(self):
        split.assign(self.layout)
        sides = self.sides()
        a, b = [f for f, s in sides.items() if s == "holdout"][:2]
        seen = next(f for f, s in sides.items() if s == "explore")
        self.merge(seen, b)
        self.merge(b, a)
        self.assertEqual(split.membership(self.layout)[a], "excluded")

    def test_new_neighbour_of_a_mixed_formation_goes_to_exploration(self):
        split.assign(self.layout)
        sides = self.sides()
        held = next(f for f, s in sides.items() if s == "holdout")
        self.merge(next(f for f, s in sides.items() if s == "explore"), held)
        conn = sqlite3.connect(self.layout.db)
        add(conn, [500], lat=50 + int(held[-4:]) * 0.1 + 0.005, lon=-1.0)
        conn.close()
        split.assign(self.layout)
        self.assertEqual(self.sides()[fid(500)], "explore")

    def test_explore_bundle_holds_no_holdout(self):
        split.assign(self.layout)
        out = Path(self.tmp) / "explore"
        n = split.build_bundle(self.layout, "explore", out)
        held = {f for f, s in self.sides().items() if s == "holdout"}
        ids = {r["id"] for r in bundle.rows(out, "formations")}
        self.assertEqual(len(ids), n)
        self.assertFalse(ids & held)
        self.assertFalse({r["formation_id"] for r in bundle.rows(out, "observations")} & held)
        self.assertFalse({r["formation_id"] for r in bundle.rows(out, "photos")} & held)
        self.assertEqual(len(bundle.rows(out, "photos")), n)
        self.assertFalse({r["formation_id"] for r in bundle.rows(out, "sky")} & held)
        self.assertFalse({p for p, _ in bundle.designs(out)} & held)
        conn = bundle.connect(out)
        self.assertEqual(conn.execute("SELECT count(*) FROM formations").fetchone()[0], n)
        self.assertEqual(bundle.manifest(out)["split"], "explore")
        grouped = {r["formation_id"] for r in bundle.rows(out, "groups")}
        self.assertEqual(grouped, ids)


class Confirm(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.layout = make_repo(self.tmp)
        split.assign(self.layout)
        split.build_bundle(self.layout, "explore", self.layout.explore)
        self.script = Path(self.tmp) / "my_test.py"
        self.script.write_text(TEST_SCRIPT)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def register(self):
        return confirm.register(self.layout, self.script, "idea", "random formations", 0.05)

    def test_register_freezes_and_runs_on_explore(self):
        r = self.register()
        self.assertEqual(r["test_id"], "H0001")
        n_explore = sum(s == "explore" for s in split.membership(self.layout).values())
        self.assertEqual(json.loads(r["explore_values"])["n"], n_explore)
        self.assertTrue((self.layout.repo / r["script"]).exists())

    def test_run_once_and_only_numbers_leave(self):
        self.register()
        r = confirm.run(self.layout, "H0001")
        values = json.loads(r["values"])
        n_holdout = sum(s == "holdout" for s in split.membership(self.layout).values())
        self.assertEqual(values, {"n": n_holdout, "p": 0.01})       # the ID list and text are dropped
        with self.assertRaises(SystemExit):
            confirm.run(self.layout, "H0001")
        self.assertFalse(any(Path(tempfile.gettempdir()).glob("cc-holdout-*")))

    def test_changed_script_is_refused(self):
        r = self.register()
        frozen = self.layout.repo / r["script"]
        frozen.write_text(frozen.read_text().replace("0.01", "0.001"))
        with self.assertRaises(SystemExit):
            confirm.run(self.layout, "H0001")

    def test_edited_record_is_refused(self):
        self.register()
        text = self.layout.registry.read_text().replace("0.05", "0.5")
        self.layout.registry.write_text(text)
        self.assertTrue(confirm._check_chains(self.layout))
        with self.assertRaises(SystemExit):
            confirm.run(self.layout, "H0001")

    def test_failing_test_records_only_error_type(self):
        self.script.write_text("def run(b):\n    raise ValueError('secret holdout value 42')\n")
        frozen = self.layout.registered / "H0001.py"
        with self.assertRaises(SystemExit):          # fails on explore: not registered at all
            self.register()
        self.assertFalse(frozen.exists())
        self.script.write_text(
            "from analysis import bundle\n"
            "def run(b):\n"
            "    if bundle.manifest(b)['split'] == 'holdout':\n"
            "        raise ValueError('secret holdout value 42')\n"
            "    return {'p': 0.5}\n")
        self.register()
        r = confirm.run(self.layout, "H0001")
        self.assertEqual((r["status"], r["values"]), ("error", '{"error": "ValueError"}'))

    def test_log_and_report(self):
        confirm.log_idea(self.layout, "weekend effect", "weekday counts", "p=0.4", "dropped")
        self.register()
        confirm.run(self.layout, "H0001")
        text = confirm.report(self.layout)
        self.assertIn("ideas logged: 1", text)
        self.assertIn("H0001  CONFIRMED", text)

    def test_benjamini_hochberg(self):
        self.assertEqual(confirm.benjamini_hochberg([0.01, 0.04, 0.03, 0.5], 0.05),
                         [True, False, False, False])
        self.assertEqual(confirm.benjamini_hochberg([0.01, 0.02, 0.03, 0.04], 0.05), [True] * 4)


if __name__ == "__main__":
    unittest.main()
