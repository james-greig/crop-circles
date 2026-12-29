"""Run: python3 -m unittest discover tests"""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import store  # noqa: E402
from publish import build, coast  # noqa: E402

SCHEMA = Path(__file__).resolve().parents[1] / "src" / "db" / "schema.sql"
DESIGN = {"formation_id": "CC-2001-GB-0001", "units": "m",
          "source": {"photo": "https://example.invalid/p.jpg", "method": "hand_traced", "reviewed": True},
          "shapes": [{"type": "ring", "cx": 0, "cy": 0, "r_in": 20, "r_out": 23},
                     {"type": "circle", "cx": 0, "cy": 0, "r": 8}]}


def index(tmp):
    """A tiny index: two formations, one archive record (with raw text), one trace on disk."""
    db = Path(tmp) / "index.sqlite"
    conn = sqlite3.connect(db)
    conn.executescript(SCHEMA.read_text())
    conn.execute("INSERT INTO sources (source, name) VALUES ('connector', 'Connector')")
    for fid, name in (("CC-2001-GB-0001", "Avebury"), ("CC-2001-GB-0002", "Silbury Hill")):
        conn.execute("INSERT INTO formations (id, name, date_found, date_found_precision, country, "
                     "lat, lon, location_precision_m, crop) VALUES (?, ?, '2001-07-01', 'day', 'GB', "
                     "51.4, -1.85, 100, 'wheat')", (fid, name))
    conn.execute("INSERT INTO source_records (formation_id, source, source_ref, url, raw) VALUES "
                 "('CC-2001-GB-0001', 'connector', '2001/avebury', 'https://x.invalid/a', 'SECRET RAW')")
    geo = Path(tmp) / "geometry"
    geo.mkdir()
    (geo / "CC-2001-GB-0001.json").write_text(json.dumps(DESIGN))
    (geo / "CC-1999-GB-0099.json").write_text(json.dumps({**DESIGN, "formation_id": "CC-1999-GB-0099"}))
    return conn, db, geo


class Store(unittest.TestCase):
    def test_loads_design_and_svg_into_the_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn, _, geo = index(tmp)
            loaded, skipped = store.load(conn, geometry_dir=geo)
            self.assertEqual((loaded, skipped), (1, ["CC-1999-GB-0099.json"]))
            fid, reviewed, shapes, across, design, svg = conn.execute(
                "SELECT formation_id, reviewed, shapes, across_m, design, svg FROM geometry").fetchone()
            self.assertEqual((fid, reviewed, shapes, across), ("CC-2001-GB-0001", "yes", 2, 46.0))
            self.assertEqual(json.loads(design)["shapes"], DESIGN["shapes"])
            self.assertTrue(svg.startswith("<svg") and store.SVG_COLOURS["flat"] in svg)

    def test_follows_retired_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn, _, geo = index(tmp)
            moved = {"CC-1999-GB-0099": "CC-2001-GB-0002"}
            loaded, skipped = store.load(conn, resolve=lambda i: moved.get(i, i), geometry_dir=geo)
            self.assertEqual((loaded, skipped), (2, []))


class Publish(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn, db, geo = index(tmp)
            store.load(conn, geometry_dir=geo)
            conn.commit()
            conn.close()
            public = Path(tmp) / "public"
            stale = public / "geometry" / "CC-1990-GB-0001.svg"
            stale.parent.mkdir(parents=True)
            stale.write_text("old")

            r = build.build(db_path=db, public=public)
            self.assertEqual((r["formations"], r["traced"]), (2, 1))
            text = (public / "data" / "formations.json").read_text()
            self.assertNotIn("SECRET RAW", text)
            rows = {f["id"]: f for f in json.loads(text)["formations"]}
            self.assertEqual(rows["CC-2001-GB-0001"]["sources"],
                             [["connector", "2001/avebury", "https://x.invalid/a"]])
            self.assertEqual(rows["CC-2001-GB-0001"]["trace"], {"shapes": 2, "across_m": 46.0, "reviewed": True,
                                                                  "drawing": "traced"})
            self.assertNotIn("trace", rows["CC-2001-GB-0002"])

            self.assertFalse(stale.exists())
            self.assertTrue((public / "geometry" / "CC-2001-GB-0001.svg").read_text().startswith("<svg"))
            published = json.loads((public / "geometry" / "CC-2001-GB-0001.json").read_text())
            self.assertNotIn("photo", published["source"])
            self.assertEqual(published["shapes"], DESIGN["shapes"])

    def test_shows_new_drafts_marked_and_never_in_place_of_an_accepted_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn, db, geo = index(tmp)
            store.load(conn, geometry_dir=geo)
            conn.commit()
            drafts = Path(tmp) / "drafts"
            drafts.mkdir()

            def draft(fid, status):
                (drafts / f"{fid}.json").write_text(json.dumps(
                    {"formation_id": fid, "status": status, "note": "a petal is missing",
                     "design": {**DESIGN, "formation_id": fid}}))
            draft("CC-2001-GB-0001", "draft")       # has an accepted trace
            draft("CC-2001-GB-0002", "draft")
            draft("CC-1999-GB-0099", "draft")       # not in the catalogue
            public = Path(tmp) / "public"
            r = build.build(db_path=db, public=public, drafts_dir=drafts)
            self.assertEqual((r["traced"], r["drafts"]), (1, 1))
            rows = {f["id"]: f for f in json.loads((public / "data" / "formations.json").read_text())["formations"]}
            self.assertNotIn("draft", rows["CC-2001-GB-0001"]["trace"])
            self.assertEqual(rows["CC-2001-GB-0002"]["trace"],
                             {"shapes": 2, "across_m": 46.0, "reviewed": True, "drawing": "traced",
                              "draft": True, "faults": "a petal is missing"})
            published = json.loads((public / "geometry" / "CC-2001-GB-0002.json").read_text())
            self.assertEqual((published["status"], published["known_faults"]),
                             ("draft, not accepted", "a petal is missing"))
            self.assertNotIn("photo", published["source"])
            self.assertEqual(conn.execute("SELECT count(*) FROM geometry").fetchone()[0], 1)
            conn.close()

            draft("CC-2001-GB-0002", "rejected")
            self.assertEqual(build.build(db_path=db, public=public, drafts_dir=drafts)["drafts"], 0)
            self.assertFalse((public / "geometry" / "CC-2001-GB-0002.svg").exists())

    def test_leaves_out_records_that_are_not_crop_formations(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn, db, geo = index(tmp)
            store.load(conn, geometry_dir=geo)
            conn.execute("INSERT INTO claims (formation_id, claim) VALUES ('CC-2001-GB-0001', 'hoax')")
            conn.execute("INSERT INTO scope (formation_id, verdict, kind, reason) VALUES "
                         "('CC-2001-GB-0001', 'not_crop_formation', 'no_formation_pictured', 'a stone circle')")
            conn.commit()
            conn.close()
            public = Path(tmp) / "public"
            r = build.build(db_path=db, public=public)
            self.assertEqual((r["formations"], r["traced"], r["left_out"]), (1, 0, 1))
            self.assertNotIn("CC-2001-GB-0001", (public / "data" / "formations.json").read_text())
            self.assertEqual(list((public / "geometry").iterdir()), [])

    def test_refuses_rows_for_unknown_formations(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn, db, _ = index(tmp)
            conn.commit()
            conn.execute("PRAGMA foreign_keys = OFF")  # the schema would refuse it; check() is the second guard
            conn.execute("INSERT INTO claims (formation_id, claim) VALUES ('CC-1980-GB-0404', 'hoax')")
            conn.commit()
            conn.close()
            with self.assertRaises(SystemExit):
                build.build(db_path=db, public=Path(tmp) / "public")


class Coast(unittest.TestCase):
    def test_arcs_split_into_coast_and_borders(self):
        topo = {"type": "Topology", "transform": {"scale": [0.5, 0.5], "translate": [-10, 40]},
                "arcs": [[[0, 0], [2, 0], [0, 2]], [[0, 2], [-2, -2]], [[2, 0], [2, 2]]],
                "objects": {"countries": {"geometries": [
                    {"type": "Polygon", "arcs": [[0, 1]]}, {"type": "Polygon", "arcs": [[~1, 2]]}]}}}
        out = coast.build(topo)
        self.assertEqual(len(out["coast"]), 2)
        self.assertEqual(len(out["borders"]), 1)
        # first point absolute, then differences, in hundredths of a degree
        self.assertEqual(out["coast"][0], [-1000, 4000, 100, 0, 0, 100])


if __name__ == "__main__":
    unittest.main()
