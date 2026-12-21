import csv
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import split  # noqa: E402
from geo import apply, geocode  # noqa: E402
from geo.gazetteer import Feature, Gazetteer  # noqa: E402
from geo.places import norm, parts, subphrases  # noqa: E402


def feature(name, lat, lon, kind="village", labels=(), cc="GB", gaz=None, ref="x"):
    f = Feature(name, lat, lon, kind, frozenset(norm(x) for x in labels), "test", ref)
    gaz.add(cc, [name], f)
    gaz.labels[cc].update(f.labels)
    return f


def sample():
    g = Gazetteer()
    feature("Sutton", 51.36, -0.19, "town", ["Sutton", "Greater London"], gaz=g)
    feature("Sutton", 51.55, 0.70, "hamlet", ["Rochford", "Essex"], gaz=g)
    feature("Litchfield", 51.27, -1.33, "village", ["Basingstoke and Deane", "Hampshire"], gaz=g)
    feature("Litchfield", 52.68, -1.83, "city", ["Lichfield", "Staffordshire"], gaz=g)
    feature("Winchester", 51.06, -1.31, "city", ["Winchester", "Hampshire"], gaz=g)
    feature("Brantingham", 53.76, -0.58, "village", ["East Riding of Yorkshire"], gaz=g)
    feature("Newton", 52.0, -1.0, gaz=g)
    feature("Newton", 54.0, -2.0, gaz=g)
    feature("Ancona", 43.6, 13.5, "city", ["Marche", "Ancona"], cc="IT", gaz=g)
    feature("Varano", 43.57, 13.52, "village", ["Marche", "Ancona"], cc="IT", gaz=g)
    feature("Varano", 45.8, 8.8, "village", ["Lombardy", "Varese"], cc="IT", gaz=g)
    feature("Midale", 49.4, -103.4, "village", ["Saskatchewan", "SK"], cc="CA", gaz=g)
    feature("Wiltshire", 57.0, -3.0, "landform", ["Highland"], gaz=g)
    feature("Alton Barnes", 51.36, -1.85, "village", ["Wiltshire"], gaz=g)
    g.labels["GB"].add("wiltshire")
    feature("Star", 43.69, -116.49, "village", ["Ada County", "ID"], cc="US", gaz=g)
    g.labels["US"].add("lone star county")
    g.labels["CA"].update({"saskatchewan", "sk"})
    return g


class Places(unittest.TestCase):
    def test_parts(self):
        self.assertEqual(parts("Lurkley Hill", "nr West Overton, Wiltshire"),
                         [("lurkley hill", "place", False), ("west overton", "region", True),
                          ("wiltshire", "region", False)])
        self.assertEqual(parts("Hoeven (2)", "Noord-Brabant, the Netherlands"),
                         [("hoeven", "place", False), ("noord brabant", "region", False)])
        self.assertEqual([p[0] for p in parts("Cheesefoot Head - the gallops", "")],
                         ["cheesefoot head", "the gallops"])
        self.assertEqual([p[0] for p in parts("Secklendorf", "Niedersachsen (Lower Saxony)")],
                         ["secklendorf", "niedersachsen", "lower saxony"])
        self.assertEqual(parts("East Kennett 2", "")[0][0], "east kennett")
        self.assertEqual(parts("", "", "Morgan's Hill, Wiltshire")[0], ("morgans hill", "place", False))
        self.assertEqual(parts("Milk Hill 1 and 2", "")[0][0], "milk hill")
        self.assertEqual(parts("Hampshire, Telegraph Hill near Winchester", ""),
                         [("hampshire", "place", False), ("telegraph hill", "place", False),
                          ("winchester", "place", True)])

    def test_subphrases(self):
        self.assertEqual(subphrases("pewsey white horse"), ["pewsey white"])
        self.assertEqual(subphrases("stanton bridge"), [])
        self.assertNotIn("east field", subphrases("east field alton barnes"))
        self.assertIn("alton barnes", subphrases("east field alton barnes"))

    def test_norm(self):
        self.assertEqual(norm("Ipuaçu"), "ipuacu")
        self.assertEqual(norm("St. Mary's & Saint John"), "st marys and st john")


class Resolve(unittest.TestCase):
    def setUp(self):
        self.g = sample()

    def test_area_picks_the_right_place(self):
        r = geocode.resolve(self.g, "GB", "Sutton Hall (2)", "Nr Rochford, Essex")
        self.assertEqual(r["status"], "area_only")   # Rochford and Essex are both areas here
        r = geocode.resolve(self.g, "GB", "Sutton", "Essex")
        self.assertEqual((r["status"], r["lat"], r["checked"]), ("resolved", 51.55, True))

    def test_near_place_constrains(self):
        r = geocode.resolve(self.g, "GB", "Litchfield", "North of Winchester, Hampshire")
        self.assertEqual((r["status"], r["lat"]), ("resolved", 51.27))

    def test_unconstrained_duplicates_are_ambiguous(self):
        r = geocode.resolve(self.g, "GB", "Newton", "")
        self.assertEqual((r["status"], r["n_groups"]), ("ambiguous", 2))

    def test_village_preferred_over_area(self):
        r = geocode.resolve(self.g, "IT", "Ancona", "Varano")
        self.assertEqual((r["status"], r["matched"], r["lat"]), ("resolved", "varano", 43.57))

    def test_area_only_and_swapped_fields(self):
        self.assertEqual(geocode.resolve(self.g, "CA", "Saskatchewan", "")["status"], "area_only")
        r = geocode.resolve(self.g, "CA", "Saskatchewan", "Midale")
        self.assertEqual((r["status"], r["lat"]), ("resolved", 49.4))

    def test_historic_county(self):
        r = geocode.resolve(self.g, "GB", "Brantingham", "Humberside")
        self.assertEqual((r["status"], r["checked"]), ("resolved", True))

    def test_wrong_area_is_a_conflict(self):
        self.assertEqual(geocode.resolve(self.g, "GB", "Winchester", "Essex")["status"], "conflict")

    def test_area_name_is_not_a_far_away_hill(self):
        self.assertEqual(geocode.resolve(self.g, "GB", "Barbury Castle", "Wiltshire")["status"],
                         "area_only")

    def test_shorter_runs_of_words(self):
        r = geocode.resolve(self.g, "GB", "East Field Alton Barnes", "Wiltshire")
        self.assertEqual((r["status"], r["matched"], r["near"], r["part"]),
                         ("resolved", "alton barnes", False, True))

    def test_place_word_inside_an_area_name(self):
        r = geocode.resolve(self.g, "US", "Star", "Ada County, ID")
        self.assertEqual((r["status"], r["checked"]), ("resolved", True))

    def test_unknown_country(self):
        self.assertEqual(geocode.resolve(self.g, "XX", "Sutton", "")["status"], "unknown_country")


class Calibration(unittest.TestCase):
    def test_measured_where_enough_else_default(self):
        rows = [{"kind": "village", "near": False, "checked": True, "error_m": e}
                for e in range(100, 2600, 100)]
        rows += [{"kind": "town", "near": True, "checked": True, "error_m": 900}]
        rows += [{"kind": "site", "near": False, "checked": True, "error_m": 40000}]
        rows += [{"kind": "village", "near": False, "checked": False, "error_m": 500}]
        cal = geocode.calibrate(rows)
        n, median, p90, prec = cal["village"]
        self.assertEqual((n, p90, prec), (25, 2300, 2300))
        self.assertEqual(geocode.precision("village", "village", False, cal), 2300)
        self.assertEqual(geocode.precision("town+near", "town", True, cal),
                         geocode.DEFAULT_PRECISION_M["town"] + geocode.NEAR_EXTRA_M)
        self.assertEqual(geocode.precision("site", "site", False, cal), 40000)   # worse than default
        self.assertIsNone(geocode.precision("village unchecked", "village", False, cal))


class Apply(unittest.TestCase):
    def test_fills_only_missing_and_unchanged(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        conn.executemany("INSERT INTO formations (id, place, region, lat, lon) VALUES (?, ?, ?, ?, ?)", [
            ("CC-2001-GB-0001", "Sutton", "Essex", None, None),
            ("CC-2001-GB-0002", "Newton", "", 52.5, -1.5),
            ("CC-2001-GB-0003", "Girton", "Cambs", None, None)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "geocodes.csv"
            with (Path(tmp) / "grid_refs.csv").open("w", newline="") as f:
                w = csv.DictWriter(f, ["formation_id", "how", "lat", "lon", "precision_m"])
                w.writeheader()
                w.writerow({"formation_id": "CC-2001-GB-0003", "how": "square_inferred",
                            "lat": 52.2, "lon": 0.1, "precision_m": 100})
            with path.open("w", newline="") as f:
                w = csv.DictWriter(f, ["formation_id", "place", "region", "status", "lat", "lon", "precision_m"])
                w.writeheader()
                for fid, place, region in [("CC-2001-GB-0001", "Sutton", "Essex"),
                                           ("CC-2001-GB-0002", "Newton", ""),
                                           ("CC-2001-GB-0003", "Girton", "Cambridgeshire")]:
                    w.writerow({"formation_id": fid, "place": place, "region": region,
                                "status": "resolved", "lat": 51.0, "lon": 0.5, "precision_m": 3000})
            self.assertEqual(apply.load(conn, tmp), (1, 1))
        rows = dict((r[0], r[1:]) for r in conn.execute(
            "SELECT id, lat, location_method FROM formations"))
        self.assertEqual(rows["CC-2001-GB-0001"], (51.0, "gazetteer"))
        self.assertEqual(rows["CC-2001-GB-0002"][0], 52.5)
        self.assertEqual(rows["CC-2001-GB-0003"], (52.2, "os_grid_ref_inferred"))   # grid ref, not name

    def test_follows_a_merged_away_id(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        conn.execute("INSERT INTO formations (id, place) VALUES ('CC-1997-GB-0132', 'Fosbury')")
        with tempfile.TemporaryDirectory() as tmp:
            with (Path(tmp) / "grid_refs.csv").open("w", newline="") as f:
                w = csv.DictWriter(f, ["formation_id", "how", "lat", "lon", "precision_m"])
                w.writeheader()
                w.writerow({"formation_id": "CC-1997-GB-0196", "how": "formation_page",
                            "lat": 51.3, "lon": -1.5, "precision_m": 100})
            self.assertEqual(apply.load(conn, tmp), (0, 0))      # unknown ID: nothing to fill
            merged = {"CC-1997-GB-0196": "CC-1997-GB-0132"}
            self.assertEqual(apply.load(conn, tmp, resolve=lambda f: merged.get(f, f)), (1, 0))
        self.assertEqual(conn.execute("SELECT lat FROM formations").fetchone()[0], 51.3)

    def test_drops_placeholder_and_contradicted_coordinates(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        rows = [  # id, place, region, lat, lon, method
            ("CC-2010-GB-0001", "Hawton", "Nottinghamshire", 53.80065, -4.06494, "source_latlon"),
            ("CC-2010-GB-0002", "Danebury Hill", "Hampshire", 53.80065, -4.06494, "source_latlon"),
            ("CC-2010-GB-0003", "Trent Barrow", "Dorset", 53.800651, -4.064939, "source_latlon"),
            ("CC-2010-GB-0004", "Silbury Hill", "Wiltshire", 51.4157, -1.8574, "os_grid_ref"),
            ("CC-2010-GB-0005", "Silbury Hill", "Wilts", 51.4157, -1.8574, "os_grid_ref"),   # two regions: kept
            ("CC-1995-GB-0006", "Alton Priors", "Wiltshire", 51.3525, -3.2615, "os_grid_ref"),
            ("CC-1995-GB-0007", "Hackpen Hill", "Wiltshire", 51.47, -1.81, "os_grid_ref"),   # 46 km: kept
            ("CC-1995-GB-0008", "Ulley", "Yorkshire", 53.40, -1.30, "source_latlon"),       # since corrected: kept
        ]
        conn.executemany("INSERT INTO formations (id, place, region, lat, lon, location_method) "
                         "VALUES (?, ?, ?, ?, ?, ?)", rows)
        cols = ["formation_id", "place", "region", "status", "checked", "lat", "lon", "precision_m",
                "source_lat", "source_lon", "error_m"]
        with tempfile.TemporaryDirectory() as tmp:
            with (Path(tmp) / "geocodes.csv").open("w", newline="") as f:
                w = csv.DictWriter(f, cols)
                w.writeheader()
                w.writerow({"formation_id": "CC-1995-GB-0006", "place": "Alton Priors", "region": "Wiltshire",
                            "status": "resolved", "checked": "yes", "lat": 51.35, "lon": -1.84, "precision_m": 2900,
                            "source_lat": 51.3525, "source_lon": -3.2615, "error_m": 98529})
                w.writerow({"formation_id": "CC-1995-GB-0007", "place": "Hackpen Hill", "region": "Wiltshire",
                            "status": "resolved", "checked": "yes", "lat": 51.2, "lon": -1.4, "precision_m": 2900,
                            "source_lat": 51.47, "source_lon": -1.81, "error_m": 45600})
                w.writerow({"formation_id": "CC-1995-GB-0008", "place": "Ulley", "region": "Yorkshire",
                            "status": "resolved", "checked": "yes", "lat": 53.38, "lon": -1.30, "precision_m": 2900,
                            "source_lat": 51.13898, "source_lon": -1.85809, "error_m": 252400})
            self.assertEqual(apply.drop_errors(conn, tmp), (3, 1))
            apply.load(conn, tmp)
        got = dict((r[0], r[1:]) for r in conn.execute("SELECT id, lat, location_method FROM formations"))
        for fid in ("CC-2010-GB-0001", "CC-2010-GB-0002", "CC-2010-GB-0003"):
            self.assertEqual(got[fid], (None, "place_name"))
        self.assertEqual(got["CC-2010-GB-0004"][0], 51.4157)
        self.assertEqual(got["CC-1995-GB-0006"], (51.35, "gazetteer"))          # filled from its place match
        self.assertEqual(got["CC-1995-GB-0007"][0], 51.47)
        self.assertEqual(got["CC-1995-GB-0008"][0], 53.40)

    def test_split_ignores_gazetteer_coordinates(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript((ROOT / "src" / "db" / "schema.sql").read_text())
        conn.executemany(
            "INSERT INTO formations (id, date_found, country, place, lat, lon, location_method) "
            "VALUES (?, '2001-07-01', 'GB', ?, 51.0, -1.0, ?)",
            [("CC-2001-GB-0001", "Alton Barnes", "gazetteer"),
             ("CC-2001-GB-0002", "Alton Priors", "gazetteer"),
             ("CC-2001-GB-0003", "East Field", "os_grid_ref"),
             ("CC-2001-GB-0004", "West Field", "os_grid_ref")])
        g = split.groups(conn, "/nonexistent")
        self.assertNotEqual(g["CC-2001-GB-0001"], g["CC-2001-GB-0002"])
        self.assertEqual(g["CC-2001-GB-0003"], g["CC-2001-GB-0004"])


if __name__ == "__main__":
    unittest.main()
