"""T-M4a (series.py) on made-up formations: the counts, the baseline, and what it does and does not find."""

import math
import random
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import series  # noqa: E402


def unit(v):
    s = math.sqrt(sum(x * x for x in v))
    return [x / s for x in v]


def made_up(n, rng, dims=12, years=4):
    """n formations at random dates and places in one country, with random design vectors."""
    rows, vec = [], {}
    for i in range(n):
        fid = f"F{i:04d}"
        rows.append({"id": fid, "group": fid, "day": date(2000 + i % years, 6, 1) + timedelta(days=rng.randrange(80)),
                     "lat": 51 + rng.random() * 2, "lon": -2 + rng.random() * 2, "country": "GB", "precision": 100})
        vec[fid] = unit([rng.gauss(0, 1) for _ in range(dims)])
    return rows, vec


class Parts(unittest.TestCase):
    def test_distance(self):
        self.assertAlmostEqual(series.distance_km(51, -1, 52, -1), 111.2, delta=0.1)
        self.assertEqual(series.distance_km(51, -1, 51, -1), 0)

    def test_close_pairs_limits(self):
        base = {"lat": 51.0, "lon": -1.0}
        rows = [dict(base, day=date(2000, 12, 25)), dict(base, day=date(2001, 1, 8)),   # 14 days, over new year
                dict(base, day=date(2001, 1, 9)), {"lat": 52.0, "lon": -1.0, "day": date(2001, 1, 9)}]
        self.assertEqual(sorted(series.close_pairs(rows)), [(0, 1), (1, 2)])    # 0-2 is 15 days, 3 is 111 km off

    def test_alike_is_the_top_share_of_all_pairs(self):
        rng = random.Random(1)
        rows, vec = made_up(41, rng)                                            # 820 pairs
        m, cut = series.alike_matrix([vec[r["id"]] for r in rows])
        self.assertEqual(sum(m), 2 * 41)
        self.assertTrue(all(m[i * 41 + i] == 0 for i in range(41)))
        self.assertTrue(-1 <= cut <= 1)

    def test_shuffle_keeps_vectors_in_their_year_and_country(self):
        # two years, alike only across them: no shuffle within a year can make a close pair alike
        rows = [{"id": str(i), "day": date(2000 + i // 5, 7, 1), "lat": 51.0, "lon": -1.0, "country": "GB"}
                for i in range(10)]
        n = 10
        alike = bytearray(int((i < 5) != (j < 5)) for i in range(n) for j in range(n))
        r = series.shuffle_test(rows, series.close_pairs(rows), alike, draws=50)
        self.assertEqual((r["real"], r["null_low"], r["null_high"], r["p"]), (0, 0, 0, 1.0))


class Finds(unittest.TestCase):
    def test_nothing_in_random_designs(self):
        rows, vec = made_up(300, random.Random(2))
        r = series.test(rows, vec, draws=400)
        self.assertGreater(r["p"], 0.02)
        self.assertLess(r["ratio"], 1.3)

    def test_series_planted_in_time_and_place(self):
        rng = random.Random(3)
        rows, vec = made_up(300, rng)
        by_day = sorted(rows, key=lambda r: r["day"])
        for k in range(0, 300, 6):                                              # runs of 6 share a theme
            theme = [rng.gauss(0, 1) for _ in range(12)]
            for r in by_day[k:k + 6]:
                vec[r["id"]] = unit([t + 0.4 * rng.gauss(0, 1) for t in theme])
                r["lat"], r["lon"] = 51.5 + 0.1 * rng.random(), -1 + 0.1 * rng.random()
        r = series.test(rows, vec, draws=400)
        self.assertLess(r["p"], 0.01)
        self.assertTrue(r["meets_effect"])

    def test_season_alone_passes_for_a_series(self):
        # designs random, but every photo also shows how ripe the crop is: the test cannot tell this
        # from a series, which is why the vectors must be shown to follow the design first
        rng = random.Random(4)
        rows, vec = made_up(300, rng)
        for r in rows:
            ripe = 2 * math.pi * (r["day"] - date(r["day"].year, 6, 1)).days / 80
            vec[r["id"]] = unit([x + 2 * y for x, y in zip(vec[r["id"]], [math.cos(ripe), math.sin(ripe)] + [0] * 10)])
        r = series.test(rows, vec, draws=400)
        self.assertLess(r["p"], 0.01)
        self.assertTrue(r["meets_effect"])

    def test_not_run_below_30_groups(self):
        rows, vec = made_up(29, random.Random(5))
        self.assertEqual(series.test(rows, vec), {"p": 1.0, "n": 29, "not_run": 1})


class Sample(unittest.TestCase):
    def test_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = sqlite3.connect(Path(tmp) / "index.sqlite")
            conn.execute("CREATE TABLE formations (id, country, lat, lon, location_precision_m, date_found, "
                         "date_found_precision, date_appeared, date_appeared_precision)")
            ok = ("GB", 51.0, -1.0, 400, "2001-07-02", "day", "2001-07-01", "day")
            for row in [("A",) + ok, ("B",) + ok[:3] + (100,) + ok[4:],            # B: finer, same group as A
                        ("C", "GB", 51.0, -1.0, 7500) + ok[4:], ("D", "XX") + ok[1:],
                        ("E", "GB", 51.0, -1.0, 400, "2001-07", "month", None, None), ("F",) + ok, ("G",) + ok]:
                conn.execute("INSERT INTO formations VALUES (?,?,?,?,?,?,?,?,?)", row)
            conn.commit()
            conn.close()
            (Path(tmp) / "groups.csv").write_text(
                "formation_id,group_key\n" + "".join(f"{f},{'A' if f in 'AB' else f}\n" for f in "ABCDEFG"))
            rows, out = series.sample(tmp, set("ABCDEF"), left_out={"F"})
        self.assertEqual([(r["id"], r["day"]) for r in rows], [("B", date(2001, 7, 1))])
        self.assertEqual(out, {"another member of a group already in": 1, "location worse than 5 km": 1,
                               "no country": 1, "no day-precise date": 1, "out of scope or location error": 1,
                               "no design vector": 1})


if __name__ == "__main__":
    unittest.main()
