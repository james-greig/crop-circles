"""T-C1 on synthetic weather: these never read the real index or the ERA5 cache."""

import random
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import weather  # noqa: E402
from geo import era5  # noqa: E402

AVEBURY = weather.grid_point(51.43, -1.85)


def _ibm(x):
    """Encode a float as an IBM single-precision number (as GRIB1 stores its reference value)."""
    if x == 0:
        return b"\0\0\0\0"
    sign = 0x80 if x < 0 else 0
    x = abs(x)
    e = 64
    while x >= 1:
        x /= 16
        e += 1
    while x < 1 / 16:
        x *= 16
        e -= 1
    return bytes([sign | e]) + int(x * (1 << 24)).to_bytes(3, "big")


def _s(v, n):
    """GRIB1 sign-and-magnitude integer of n bytes."""
    return ((1 << (8 * n - 1)) | -v if v < 0 else v).to_bytes(n, "big")


def grib1(param, base, step, lat0, lon0, nj, ni, values, nbits=16, dec=0):
    """One GRIB1 message: regular 0.25 degree grid scanned west-east, north-south, simple packing."""
    ref = min(values) * 10 ** dec
    span = max(values) * 10 ** dec - ref
    e = 0
    while span / 2 ** e > (1 << nbits) - 1:
        e += 1
    while e > -30 and span and span / 2 ** (e - 1) <= (1 << nbits) - 1:
        e -= 1
    ref_b = _ibm(ref)
    ref = era5._ibm(ref_b)
    xs = [max(0, min((1 << nbits) - 1, round((v * 10 ** dec - ref) / 2 ** e))) for v in values]
    bits = "".join(format(x, f"0{nbits}b") for x in xs)
    bits += "0" * (-len(bits) % 8)
    data = int(bits, 2).to_bytes(len(bits) // 8, "big") if bits else b""
    pds = bytearray(28)
    pds[0:3] = (28).to_bytes(3, "big")
    pds[3], pds[4], pds[7], pds[8] = 128, 98, 0x80, param
    pds[12], pds[13], pds[14], pds[15], pds[16] = base.year % 100 or 100, base.month, base.day, base.hour, 0
    pds[17], pds[18], pds[20] = 1, step, 0
    pds[24] = (base.year - 1) // 100 + 1
    pds[26:28] = _s(dec, 2)
    gds = bytearray(32)
    gds[0:3] = (32).to_bytes(3, "big")
    gds[5] = 0
    gds[6:8], gds[8:10] = ni.to_bytes(2, "big"), nj.to_bytes(2, "big")
    gds[10:13], gds[13:16] = _s(round(lat0 * 1000), 3), _s(round(lon0 * 1000), 3)
    gds[17:20] = _s(round((lat0 - (nj - 1) * 0.25) * 1000), 3)
    gds[20:23] = _s(round((lon0 + (ni - 1) * 0.25) * 1000), 3)
    gds[23:25], gds[25:27], gds[27] = (250).to_bytes(2, "big"), (250).to_bytes(2, "big"), 0
    bds = bytes([0, 0, 0, 0]) + _s(e, 2) + ref_b + bytes([nbits]) + data
    bds = (len(bds)).to_bytes(3, "big") + bds[3:]
    body = bytes(pds) + bytes(gds) + bds + b"7777"
    return b"GRIB" + (len(body) + 8).to_bytes(3, "big") + b"\x01" + body


def flat_table(points, mornings_by_point, cape, wind=lambda pt, m: 3.0):
    """A night table as weather.nights returns it, from functions of (point, morning)."""
    return {(pt, m): (cape(pt, m), cape(pt, m), wind(pt, m)) for pt in points for m in mornings_by_point[pt]}


class Grid(unittest.TestCase):
    def test_grid_point(self):
        self.assertEqual(weather.grid_point(51.43, -1.85), (51.5, -1.75))
        self.assertEqual(weather.grid_point(51.374, -1.874), (51.25, -1.75))
        self.assertEqual(weather.grid_point(-36.9, 179.95), (-37.0, -180.0))

    def test_grib_roundtrip(self):
        vals = [0.0, 12.5, 250.0, 1033.25, 7.0, 0.0]
        msg = grib1(59, datetime(1999, 6, 30, 18), 3, 51.5, -2.0, 2, 3, vals)
        msg += grib1(165, datetime(1940, 1, 1, 0), 0, 51.5, -2.0, 2, 3, [-3.2, 1.1, 0.0, 4.4, -0.7, 2.0], dec=1)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.grib"
            p.write_bytes(msg)
            fs = list(era5.read_grib(p))
        self.assertEqual([f.param for f in fs], ["cape", "u10"])
        self.assertEqual(fs[0].valid, datetime(1999, 6, 30, 21))
        self.assertEqual(fs[1].valid, datetime(1940, 1, 1, 0))
        for k, v in enumerate(vals):
            self.assertAlmostEqual(fs[0].at(k), v, delta=0.05)
        self.assertEqual(fs[0].index(51.25, -1.5), 5)
        self.assertEqual(fs[0].index(51.5, -2.0), 0)
        self.assertIsNone(fs[0].index(51.0, -2.0))
        self.assertIsNone(fs[0].index(51.4, -2.0))
        self.assertAlmostEqual(fs[1].at(3), 4.4, delta=0.01)
        self.assertAlmostEqual(fs[1].at(0), -3.2, delta=0.01)

    def test_odd_bit_widths(self):
        vals = [float(v) for v in (0, 1, 2, 3, 4, 1000, 5, 6, 7)]
        for nbits in (7, 12, 13, 24):
            msg = grib1(59, datetime(2001, 7, 1, 0), 0, 51.5, -2.0, 3, 3, vals, nbits=nbits)
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "x.grib").write_bytes(msg)
                f = next(era5.read_grib(Path(d) / "x.grib"))
            tol = 1000 / 2 ** nbits * 2
            self.assertEqual(f.nbits, nbits)
            for k, v in enumerate(vals):
                self.assertAlmostEqual(f.at(k), v, delta=tol)


class Nights(unittest.TestCase):
    def test_full_sun_cache_keeps_the_new_value(self):
        saved = weather.SUN_CACHE_MAX
        weather.SUN_CACHE_MAX = 1
        try:
            weather._SUN.clear()
            first = weather.window(AVEBURY, date(2000, 6, 22))
            second = weather.window(AVEBURY, date(2000, 6, 23))   # cache full: cleared, then stored
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertEqual(len(weather._SUN), 1)
        finally:
            weather.SUN_CACHE_MAX = saved
            weather._SUN.clear()

    def test_midsummer_night_in_wiltshire(self):
        hours = weather.night_hours(AVEBURY, date(2000, 6, 22), step=1)
        self.assertEqual(hours[0], datetime(2000, 6, 21, 21))      # sunset about 20:30 UTC
        self.assertEqual(hours[-1], datetime(2000, 6, 22, 3))      # sunrise about 03:50 UTC
        for t in hours:
            self.assertEqual(weather.night_of(AVEBURY, t), date(2000, 6, 22))
        self.assertIsNone(weather.night_of(AVEBURY, datetime(2000, 6, 22, 12)))

    def test_three_hourly_night(self):
        hours = weather.night_hours(AVEBURY, date(2000, 6, 22), step=3)
        self.assertEqual(hours, [datetime(2000, 6, 21, 21), datetime(2000, 6, 22, 0), datetime(2000, 6, 22, 3)])
        m = date(2000, 6, 22)
        f = [(p, t, {AVEBURY: v}) for t in weather.night_hours(AVEBURY, m, step=1)
             for p, v in (("cape", float(t.hour)), ("u10", 1.0), ("v10", 0.0))]
        table = weather.nights({AVEBURY: {(6, 22)}}, f, step=3)
        self.assertEqual(table[(AVEBURY, m)], (8.0, 21.0, 1.0))      # mean of 21, 0, 3

    def test_nights_in_america_and_new_zealand_fall_on_their_own_morning(self):
        for pt in [(40.0, -90.0), (-37.0, 175.0)]:
            for m in (date(2005, 1, 10), date(2005, 7, 10)):
                hours = weather.night_hours(pt, m, step=1)
                self.assertGreater(len(hours), 6)
                self.assertTrue(all(weather.night_of(pt, t) == m for t in hours))
                self.assertLess(len(hours), 17)

    def test_baseline_mornings(self):
        ms = weather.baseline_mornings(date(1995, 7, 20), years=None)
        self.assertEqual(len(ms), 15 * (2026 - 1940))     # 1940..2026 less 1995
        self.assertNotIn(date(1995, 7, 20), ms)
        self.assertIn(date(1940, 7, 13), ms)
        self.assertIn(date(2026, 7, 27), ms)
        self.assertNotIn(date(2026, 7, 28), ms)
        leap = weather.baseline_mornings(date(2000, 2, 29), first=date(2001, 1, 1), last=date(2001, 12, 31), years=None)
        self.assertEqual(min(leap), date(2001, 2, 21))
        self.assertEqual(max(leap), date(2001, 3, 7))
        near = weather.baseline_mornings(date(1995, 7, 20), years=10)
        self.assertEqual(len(near), 15 * 20)
        late = weather.baseline_mornings(date(2000, 11, 28), last=date(2026, 11, 30), years=None)
        self.assertEqual(len(weather.baseline_mornings(date(1995, 7, 20))), 15 * 20)      # the proposed default: 10 years either side
        self.assertNotIn(date(2026, 12, 1), late)

    def _fields(self, pt, morning, cape, u, v, drop=None, dup=False, order=("cape", "u10", "v10")):
        out = []
        for t in weather.night_hours(pt, morning, step=1):
            if t == drop:
                continue
            vals = {"cape": cape(t), "u10": u(t), "v10": v(t)}
            for p in order:
                out.append((p, t, {pt: vals[p]}))
                if dup:
                    out.append((p, t, {pt: vals[p] + 1000}))       # a second file with the same hour is ignored
        out.append(("cape", datetime(morning.year, morning.month, morning.day, 12), {pt: 9999.0}))   # daytime
        return out

    def test_night_means(self):
        m = date(2000, 6, 22)
        hours = weather.night_hours(AVEBURY, m, step=1)
        fields = self._fields(AVEBURY, m, cape=lambda t: t.hour * 10.0, u=lambda t: 3.0, v=lambda t: 4.0)
        table = weather.nights({AVEBURY: {(6, 22)}}, fields, step=1)
        cape_mean, cape_max, wind = table[(AVEBURY, m)]
        self.assertAlmostEqual(cape_mean, sum(t.hour * 10.0 for t in hours) / len(hours))
        self.assertEqual(cape_max, 230.0)
        self.assertAlmostEqual(wind, 5.0)

    def test_duplicates_order_and_gaps(self):
        m = date(2000, 6, 22)
        hours = weather.night_hours(AVEBURY, m, step=1)
        f = self._fields(AVEBURY, m, cape=lambda t: 50.0, u=lambda t: 0.0, v=lambda t: 2.0, dup=True,
                         order=("v10", "cape", "u10"))
        table = weather.nights({AVEBURY: {(6, 22)}}, f, step=1)
        self.assertEqual(table[(AVEBURY, m)], (50.0, 50.0, 2.0))
        gap = self._fields(AVEBURY, m, cape=lambda t: 50.0, u=lambda t: 0.0, v=lambda t: 2.0, drop=hours[2])
        self.assertEqual(weather.nights({AVEBURY: {(6, 22)}}, gap, step=1), {})
        self.assertEqual(weather.nights({AVEBURY: {(7, 1)}}, f), {})      # not a wanted morning


class RankTest(unittest.TestCase):
    def test_mid_ranks(self):
        self.assertEqual(weather.mid_rank(5, [1, 2, 3, 4]), 1.0)
        self.assertEqual(weather.mid_rank(0, [0, 0, 0, 0]), 0.5)
        self.assertEqual(weather.mid_rank(2, [1, 2, 3, 4]), 0.375)
        self.assertAlmostEqual(sum(weather.null_ranks([0, 0, 0, 1, 5, 5, 9])) / 7, 0.5)

    def _cases(self, n, seed, planted=0.0, zeros=0.6):
        """Skewed CAPE like a temperate night (most nights near zero); `planted` of nights moved to the top."""
        rng = random.Random(seed)
        out = []
        for _ in range(n):
            base = [0.0 if rng.random() < zeros else rng.expovariate(1 / 150) for _ in range(300)]
            if rng.random() < planted:
                x = sorted(base)[-rng.randrange(1, 30)]
            else:
                x = 0.0 if rng.random() < zeros else rng.expovariate(1 / 150)
            out.append((x, base))
        return out

    def test_no_effect(self):
        for seed in range(4):
            res = weather.rank_test(self._cases(300, seed), draws=500)
            self.assertAlmostEqual(res["mean_rank"], 0.5, delta=0.04)
            self.assertAlmostEqual(res["null_median"], 0.5, delta=0.01)
            self.assertGreater(res["p"], 0.005)

    def test_planted_effect(self):
        res = weather.rank_test(self._cases(300, 9, planted=0.5), draws=500)
        self.assertGreater(res["mean_rank"], 0.65)
        self.assertLess(res["p"], 0.01)

    def test_two_sided(self):
        cs = [(0.0, b) for _, b in self._cases(200, 3, zeros=0.0)]      # every night calmer than all baseline
        res = weather.rank_test(cs, draws=300, two_sided=True)
        self.assertEqual(res["mean_rank"], 0.0)
        self.assertLess(res["p"], 0.01)

    def test_literal_reading_passes_by_skew_alone(self):
        res = weather.literal_test(self._cases(300, 5), draws=200)
        self.assertGreater(res["pooled_mean"], res["pooled_q67"])       # the mean of skewed CAPE sits above its 2/3 point
        self.assertGreater(res["null_share_meeting"], 0.9)


class Sample(unittest.TestCase):
    def test_sample_rules(self):
        with tempfile.TemporaryDirectory() as d:
            b = Path(d)
            conn = sqlite3.connect(b / "index.sqlite")
            conn.execute("""CREATE TABLE formations (id TEXT, country TEXT, lat REAL, lon REAL,
                location_precision_m REAL, date_found TEXT, date_found_precision TEXT,
                date_appeared TEXT, date_appeared_precision TEXT)""")
            rows = [
                ("A1", "GB", 51.4, -1.8, 100, "1995-07-20", "day", None, None),        # kept, group G
                ("A2", "GB", 51.4, -1.8, 5000, "1995-07-21", "day", None, None),       # same group, worse place
                ("B", "GB", 51.0, -2.0, 6000, "1995-07-20", "day", None, None),        # located worse than 5 km
                ("C", "GB", 51.0, -2.0, 1000, "1995-07", "month", None, None),         # no day
                ("D", "US", 40.0, -90.0, 2000, "2001-08-03", "day", "2001-08-01", "day"),   # appeared first
                ("E", "GB", None, None, None, "2001-08-03", "day", None, None),
                ("F", "GB", 51.0, -2.0, 1000, "1938-07-01", "day", None, None),
                ("G", "GB", 52.0, -1.0, 1000, "2001-08-03", "day", None, None),        # location error
            ]
            conn.executemany("INSERT INTO formations VALUES (?,?,?,?,?,?,?,?,?)", rows)
            conn.commit()
            conn.close()
            # without groups.csv (the full index: the split is never read) every formation is its own
            # group, so its needs cover those of any grouped bundle cut from it
            alone, alone_left = weather.sample(b, errors={"G"})
            (b / "groups.csv").write_text("formation_id,group_key\nA1,A1\nA2,A1\n")
            got, left = weather.sample(b, errors={"G"})
        self.assertEqual([r["id"] for r in alone], ["A1", "A2", "D"])
        self.assertNotIn("same group", alone_left)
        full, grouped = weather.needs(alone, days=7, step=3, years=10), weather.needs(got, days=7, step=3, years=10)
        for month, pts in grouped.items():
            for pt, (days, hours, years) in pts.items():
                fd, fh, fy = full[month][pt]
                self.assertTrue(set(days) <= set(fd) and set(hours) <= set(fh) and set(years) <= set(fy))
        self.assertEqual([r["id"] for r in got], ["A1", "D"])
        self.assertEqual(got[1]["morning"], date(2001, 8, 1))
        self.assertEqual(got[1]["basis"], "appeared")
        self.assertEqual(left, {"same group": 1, "located worse than 5 km": 1, "no day-precise date": 1,
                                "no coordinates": 1, "before 1940 or after ERA5": 1, "location error": 1})


class EndToEnd(unittest.TestCase):
    def _rows(self, n, seed):
        rng = random.Random(seed)
        pts = [(51.5, -1.75), (51.25, -2.0), (50.75, -1.5)]
        return [{"group": f"G{i}", "id": f"F{i}", "point": rng.choice(pts),
                 "morning": date(rng.randrange(1990, 2010), rng.choice((6, 7, 8)), rng.randrange(1, 29))}
                for i in range(n)]

    def _table(self, rows, cape):
        need = {}
        for r in rows:
            need.setdefault(r["point"], set()).update([r["morning"], *weather.baseline_mornings(r["morning"])])
        return flat_table(need.keys(), need, cape)

    def test_random_weather_no_effect(self):
        rows = self._rows(120, 1)
        noise = lambda pt, m: (hash((pt, m.toordinal())) % 1000) / 10 if (m.toordinal() * 7919) % 5 < 2 else 0.0
        cs, missing = weather.cases(rows, self._table(rows, noise))
        self.assertEqual(missing, 0)
        res = weather.rank_test([(x, b) for _, x, b in cs], draws=300)
        self.assertGreater(res["p"], 0.01)
        self.assertLess(res["mean_rank"], weather.EFFECT)

    def test_stormy_formation_nights(self):
        rows = self._rows(120, 2)
        storm = {(r["point"], r["morning"]) for r in rows}
        cape = lambda pt, m: 2000.0 if (pt, m) in storm else (m.toordinal() % 97) * 1.0
        cs, _ = weather.cases(rows, self._table(rows, cape))
        res = weather.rank_test([(x, b) for _, x, b in cs], draws=300)
        self.assertGreater(res["mean_rank"], 0.99)
        self.assertLess(res["p"], 0.01)

    def test_missing_night_is_dropped(self):
        rows = self._rows(10, 3)
        table = self._table(rows, lambda pt, m: 1.0)
        del table[(rows[0]["point"], rows[0]["morning"])]
        cs, missing = weather.cases(rows, table)
        self.assertEqual((len(cs), missing), (9, 1))


class Plan(unittest.TestCase):
    def test_merges_neighbours_and_skips_done(self):
        allyears = set(range(1940, 2027))
        needs = {7: {(51.5, -1.75): ({1, 2, 3}, {21, 22, 23, 0}, allyears),
                     (51.25, -1.75): ({3, 4}, {22, 23, 0, 1}, {1990, 1991}),
                     (40.0, -90.0): ({10}, {2, 3}, allyears)}}
        reqs = era5.plan(needs, done=[])
        self.assertEqual(len(reqs), 2)
        uk = [r for r in reqs if r["area"][0] == 51.5][0]
        self.assertEqual(uk["area"], [51.5, -1.75, 51.25, -1.75])
        self.assertEqual(uk["day"], ["01", "02", "03", "04"])
        self.assertEqual(uk["time"], ["00:00", "01:00", "21:00", "22:00", "23:00"])
        self.assertEqual(uk["year"][0], "1940")
        self.assertEqual(uk["year"][-1], "2026")
        done = [{"inputs": uk}]
        again = era5.plan(needs, done=done)
        self.assertEqual([r["area"] for r in again], [[40.0, -90.0, 40.0, -90.0]])
        part = dict(uk, year=[str(y) for y in range(1940, 2000)])
        rest = era5.plan(needs, done=[{"inputs": part}])
        uk_rest = [r for r in rest if r["area"][0] == 51.5][0]
        self.assertEqual(uk_rest["year"], [str(y) for y in range(2000, 2027)])     # only the years still missing

    def test_splits_by_year_under_the_field_limit(self):
        needs = {12: {(51.5, -1.75): (set(range(1, 32)), set(range(24)), set(range(1940, 2027)))}}
        reqs = era5.plan(needs, done=[])
        years = [y for r in reqs for y in r["year"]]
        self.assertEqual(years, [str(y) for y in range(1940, 2026)])       # December 2026 is not complete
        for r in reqs:
            self.assertLessEqual(3 * len(r["day"]) * len(r["time"]) * len(r["year"]), era5.MAX_FIELDS)

    def test_needs_cover_every_year(self):
        rows = [{"point": AVEBURY, "morning": date(1996, 7, 1)}]
        for step, years in ((1, None), (3, 10)):
            nd = weather.needs(rows, step=step, years=years)
            for m in weather.baseline_mornings(date(1996, 7, 1), years=years) + [date(1996, 7, 1)]:
                for t in weather.night_hours(AVEBURY, m, step=step):
                    days, hours, ys = nd[t.month][AVEBURY]
                    self.assertIn(t.day, days, (m, t))
                    self.assertIn(t.hour, hours, (m, t))
                    self.assertIn(t.year, ys, (m, t))
            self.assertTrue(all(h % step == 0 for v in nd.values() for _, hs, _ in v.values() for h in hs))


if __name__ == "__main__":
    unittest.main()
