"""Run: python3 -m unittest discover tests"""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from db import dedupe  # noqa: E402
from db.ids import IdRegistry  # noqa: E402
from db.merge import formation_values, upsert_formation  # noqa: E402


def new_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript((SRC / "db" / "schema.sql").read_text())
    for s in ("a", "b", "c"):
        conn.execute("INSERT INTO sources (source, name) VALUES (?, ?)", (s, s))
    return conn


def add(conn, reg, source, ref, **v):
    fid = reg.assign(source, ref, v.get("date_found", "")[:4], v.get("country", "GB"))
    upsert_formation(conn, fid, {"country": "GB", "date_found_precision": "day", **v})
    conn.execute("INSERT INTO source_records (formation_id, source, source_ref) VALUES (?,?,?)",
                 (fid, source, ref))
    return fid


class Dedupe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.conn = new_db()
        self.reg = IdRegistry(self.dir / "id_map.csv")

    def tearDown(self):
        self.tmp.cleanup()

    def count(self):
        return self.conn.execute("SELECT count(*) FROM formations").fetchone()[0]

    def test_merges_close_in_place_and_date(self):
        a = add(self.conn, self.reg, "a", "1", date_found="2001-07-10", lat=51.4150, lon=-1.8580,
                place="Silbury Hill")
        add(self.conn, self.reg, "b", "x", date_found="2001-07-11", lat=51.4160, lon=-1.8590,
            crop="wheat")
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 1)
        kept = formation_values(self.conn, a)
        self.assertEqual(kept["crop"], "wheat")                  # gap filled from b
        self.assertEqual(kept["date_found"], "2001-07-10")       # a's value kept
        self.assertEqual(self.reg.assign("b", "x", 2001, "GB"), a)

    def test_rebuild_keeps_earlier_merges(self):
        def build():
            conn = new_db()
            reg = IdRegistry(self.dir / "id_map.csv")
            add(conn, reg, "a", "1", date_found="2001-07-10", lat=51.4150, lon=-1.8580)
            add(conn, reg, "b", "x", date_found="2001-07-11", lat=51.4160, lon=-1.8590)
            dedupe.run(conn, reg, self.dir, log=lambda *_: None)
            reg.save()
            return conn
        build()
        first = (self.dir / "matches.csv").read_text()
        self.assertIn(",merged,", first)
        conn = build()          # records now load straight into one formation
        self.assertEqual(conn.execute("SELECT count(*) FROM formations").fetchone()[0], 1)
        self.assertEqual((self.dir / "matches.csv").read_text(), first)

    def test_chained_matches_end_in_one(self):
        # c matches only the merged a+b: a gives the date, b the place
        add(self.conn, self.reg, "a", "1", date_found="2001-07-10", place="Silbury Hill")
        add(self.conn, self.reg, "b", "x", date_found="2001-07-10", place="Silbury Hill",
            lat=51.4150, lon=-1.8580)
        add(self.conn, self.reg, "c", "y", date_found="2001-07-11", lat=51.4155, lon=-1.8585,
            place="Beckhampton")
        n = dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual((n, self.count()), (2, 1))

    def test_coordinates_bring_their_method(self):
        fid = add(self.conn, self.reg, "a", "1", date_found="2001-07-10", place="Silbury Hill",
                  location_method="place_name")
        upsert_formation(self.conn, fid, {"lat": 51.41, "lon": -1.85, "location_precision_m": 100,
                                          "location_method": "os_grid_ref"})
        v = formation_values(self.conn, fid)
        self.assertEqual((v["lat"], v["location_method"], v["location_precision_m"]),
                         (51.41, "os_grid_ref", 100))

    def test_keeps_apart_far_or_late(self):
        add(self.conn, self.reg, "a", "1", date_found="2001-07-10", lat=51.41, lon=-1.85)
        add(self.conn, self.reg, "b", "x", date_found="2001-07-10", lat=51.50, lon=-1.85)   # 10 km
        add(self.conn, self.reg, "c", "y", date_found="2001-07-25", lat=51.41, lon=-1.85)   # 15 days
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 3)

    def test_never_merges_within_one_source(self):
        add(self.conn, self.reg, "a", "1", date_found="2001-07-10", lat=51.41, lon=-1.85)
        add(self.conn, self.reg, "a", "2", date_found="2001-07-10", lat=51.41, lon=-1.85)
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 2)

    def test_names_when_no_coordinates(self):
        add(self.conn, self.reg, "a", "1", date_found="1995-06-19", place="Bishops Sutton, Hampshire")
        add(self.conn, self.reg, "b", "x", date_found="1995-06-20", place="nr Bishops Sutton")
        add(self.conn, self.reg, "c", "y", date_found="1995-06-19", place="Alton Barnes")
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 2)

    def test_numbered_formations_pair_by_number(self):
        def add_raw(source, ref, place):
            fid = add(self.conn, self.reg, source, ref, date_found="2001-08-14", place=place)
            self.conn.execute("UPDATE source_records SET raw=? WHERE source=? AND source_ref=?",
                              (json.dumps({"place": place}), source, ref))
            return fid
        one = add_raw("a", "2001/Huish/Huish2001a", "Huish (1)")
        two = add_raw("a", "2001/Huish2/Huish2001b", "Huish (2)")
        b = add_raw("b", "2001-08-14-huish-2-wiltshire", "Huish")
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 2)                     # b joined (2), not left ambiguous
        self.assertEqual(self.reg.resolve(b), two)
        self.assertNotEqual(self.reg.resolve(one), two)

    def test_year_only_dates_never_match(self):
        add(self.conn, self.reg, "a", "1", date_found="1990", date_found_precision="year", place="Tully")
        add(self.conn, self.reg, "b", "x", date_found="1990", date_found_precision="year", place="Tully")
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 2)

    def overrides(self, *rows):
        with (self.dir / "match_overrides.csv").open("w") as f:
            f.write("source_a,ref_a,source_b,ref_b,decision,note\n")
            for r in rows:
                f.write(",".join(r) + ",\n")

    def tie(self):
        """One record of a, two equally good of b: the rules leave all three apart."""
        v = dict(date_found="2001-07-10", lat=51.4150, lon=-1.8580)
        a = add(self.conn, self.reg, "a", "1", **v)
        x = add(self.conn, self.reg, "b", "x", **v)
        y = add(self.conn, self.reg, "b", "y", **v)
        return a, x, y

    def test_tie_is_left_ambiguous(self):
        self.tie()
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 3)

    def test_override_different_breaks_a_tie(self):
        a, x, y = self.tie()
        self.overrides(("a", "1", "b", "y", "different"))
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 2)
        self.assertEqual(self.reg.resolve(x), min(a, x))

    def test_override_may_name_any_record_of_a_merged_formation(self):
        a, x, y = self.tie()
        self.conn.execute("INSERT INTO source_records (formation_id, source, source_ref) VALUES (?,?,?)",
                          (a, "c", "9"))
        self.overrides(("b", "x", "c", "9", "different"))
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 2)
        self.assertEqual(self.reg.resolve(y), min(a, y))

    def matches(self):
        import csv
        with (self.dir / "matches.csv").open() as f:
            return list(csv.DictReader(f))

    def test_unsure_keeps_a_pair_apart_and_lists_it(self):
        a, x, y = self.tie()
        self.overrides(("a", "1", "b", "y", "different"), ("a", "1", "b", "x", "unsure"))
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.count(), 3)
        self.assertEqual(sorted(m["decision"] for m in self.matches()), ["different", "unsure"])

    def test_override_same_merges_numbered_formations(self):
        v = dict(date_found="2001-07-10", lat=51.4150, lon=-1.8580)
        a = add(self.conn, self.reg, "a", "1", place="Windmill Hill (4)", **v)
        x = add(self.conn, self.reg, "b", "x", place="Windmill Hill (4)", **v)
        add(self.conn, self.reg, "b", "y", place="Windmill Hill (4)", **v)
        for fid, src, ref in ((a, "a", "1"), (x, "b", "x")):
            self.conn.execute("UPDATE source_records SET raw = ? WHERE source = ? AND source_ref = ?",
                              (json.dumps({"place": "Windmill Hill (4)"}), src, ref))
        self.conn.execute("UPDATE source_records SET raw = ? WHERE source = 'b' AND source_ref = 'y'",
                          (json.dumps({"place": "Windmill Hill (4)"}),))
        self.overrides(("a", "1", "b", "x", "same"))
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.assertEqual(self.reg.resolve(x), min(a, x))

    def test_blank_values_never_fill_and_blanks_are_gaps(self):
        from db.merge import fill
        fid = add(self.conn, self.reg, "a", "1", date_found="2001-07-10", crop="unknown", region="")
        fill(self.conn, fid, {"crop": "", "region": "Wiltshire"})
        v = formation_values(self.conn, fid)
        self.assertEqual((v["crop"], v["region"]), ("unknown", "Wiltshire"))

    def test_retired_ids_are_not_reused(self):
        a = add(self.conn, self.reg, "a", "1", date_found="2001-07-10", lat=51.41, lon=-1.85)
        b = add(self.conn, self.reg, "b", "x", date_found="2001-07-10", lat=51.41, lon=-1.85)
        dedupe.run(self.conn, self.reg, self.dir, log=lambda *_: None)
        self.reg.save()
        reg2 = IdRegistry(self.dir / "id_map.csv")
        self.assertEqual(reg2.resolve(b), a)
        self.assertNotIn(reg2.assign("a", "new", 2001, "GB"), (a, b))

    def test_sharper_date_fills_in(self):
        a = add(self.conn, self.reg, "a", "1", date_found="2001-07", date_found_precision="month",
                place="Milk Hill")
        upsert_formation(self.conn, a, {"date_found": "2001-07-12", "date_found_precision": "day"})
        self.assertEqual(formation_values(self.conn, a)["date_found"], "2001-07-12")
        upsert_formation(self.conn, a, {"date_found": "2001-08-02", "date_found_precision": "day"})
        self.assertEqual(formation_values(self.conn, a)["date_found"], "2001-07-12")


if __name__ == "__main__":
    unittest.main()
