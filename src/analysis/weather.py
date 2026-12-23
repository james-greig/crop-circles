"""T-C1: do formations follow the weather? Convective energy (CAPE) and wind on the night, from ERA5.

Frozen setting (docs/hypotheses.md): sample, formations with a day-precise
date and a location to 5 km; measure, CAPE and wind on the night, from ERA5;
baseline, nights from the same place and the same weeks of other years;
counts as a result, mean CAPE in the top third of the baseline nights.
Primary, one-sided (hypothesis C predicts convectively unstable nights).

What the frozen text leaves open is settled here as defined in
docs/analysis.md (T-C1: exploration) and adopted in the change log of
docs/hypotheses.md (2026-12-22 and 2026-12-24):
1. Sample. Date appeared if a source gives it to the day, else date found
   (as sky.py); location_precision_m <= 5,000; the night's morning from
   1940-01-02 to the last ERA5 month fetched. Each split group once, at its
   member with the finest location precision (ties: lowest ID). Formations
   in data/geo/disagreements.csv are left out as location errors.
2. Place. The ERA5 grid point (0.25 degrees) nearest the formation.
3. The night. The one ending on the morning of the date (as sky.py): every
   whole UTC hour from sunset on the evening before to sunrise, inclusive,
   at the grid point (sun's centre at -0.833 degrees). Night CAPE is the
   mean of its hourly values; night wind the mean of its hourly 10 m wind
   speeds, sqrt(u^2 + v^2). A night counts only if every hour has data.
4. Baseline nights. At the same grid point, the nights ending on the 15
   mornings from 7 days before to 7 days after the same calendar day
   (29 February as 28 February) in every other year with ERA5 data
   (1940 to 2026), not the formation's own year.
5. Statistic. Each group's night is ranked among its own baseline nights:
   r = (baseline nights with less CAPE + half those with equal CAPE) / their
   number, so r is 0.5 on average under the null even with many nights of
   zero CAPE. The statistic is the mean r over groups. "Mean CAPE in the top
   third of the baseline nights" counts as a result when the mean r is at
   least 2/3.
6. p. 10,000 draws seeded with confirm.py's seed: each draw replaces every
   group's night with one of its baseline nights at random, ranked among the
   others. p is (1 + draws with a mean r at least the real one) / (1 + draws).
7. Wind is reported the same way (mean rank of night wind speed, two-sided
   p) but does not enter the decision: the frozen criterion names CAPE only.

    python3 src/analysis/weather.py <bundle> [--variants]
"""

import argparse
import bisect
import csv
import math
import random
import sqlite3
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import sky  # noqa: E402

MAX_PRECISION_M = 5000
WINDOW_DAYS = 7
FIRST_MORNING = date(1940, 1, 2)       # ERA5 starts 1940-01-01 00 UTC
LAST_MORNING = date(2026, 11, 30)      # last whole month fetched (ERA5 runs about 5 days behind)
GRID = 0.25
DRAWS = 10_000
SEED = 20261219                        # confirm.py's seed
MIN_GROUPS = 30
EFFECT = 2 / 3                         # "in the top third"
HOUR_STEP = 3                          # every third hour of the night: 00, 03, ..., 21 UTC (1: every hour)
BASELINE_YEARS = 10                    # the 10 years either side (None: every other year from 1940)
DISAGREEMENTS = SRC.parent / "data" / "geo" / "disagreements.csv"


# --- the sample ---------------------------------------------------------------------

def location_errors(path=DISAGREEMENTS):
    if not Path(path).exists():
        return set()
    with Path(path).open(newline="") as f:
        return {r["formation_id"] for r in csv.DictReader(f)}


def grid_point(lat, lon):
    """The ERA5 0.25-degree grid point nearest (lat, lon), longitude in [-180, 180)."""
    la = round(lat / GRID) * GRID
    lo = round(lon / GRID) * GRID
    lo = (lo + 180) % 360 - 180
    return (round(la, 2), round(lo, 2))


def sample(bundle, errors=None, max_precision=MAX_PRECISION_M, last=LAST_MORNING):
    """([{group, id, lat, lon, point, morning, basis, country, precision}], {reason: count left out})."""
    bundle = Path(bundle)
    errors = location_errors() if errors is None else errors
    conn = sqlite3.connect(bundle / "index.sqlite")
    rows = conn.execute("""
        SELECT id, country, lat, lon, location_precision_m,
               date_found, date_found_precision, date_appeared, date_appeared_precision
        FROM formations ORDER BY id""").fetchall()
    conn.close()
    group_of = {}
    if (bundle / "groups.csv").exists():
        with (bundle / "groups.csv").open(newline="") as f:
            group_of = {r["formation_id"]: r["group_key"] for r in csv.DictReader(f)}
    out = defaultdict(int)
    best = {}
    for fid, cc, lat, lon, prec, found, found_p, appeared, appeared_p in rows:
        if appeared and appeared_p == "day":
            basis, day = "appeared", appeared
        elif found and found_p == "day":
            basis, day = "found", found
        else:
            out["no day-precise date"] += 1
            continue
        if lat is None or lon is None:
            out["no coordinates"] += 1
            continue
        if prec is None or prec > max_precision:
            out["located worse than 5 km"] += 1
            continue
        if fid in errors:
            out["location error"] += 1
            continue
        morning = date.fromisoformat(day)
        if not FIRST_MORNING <= morning <= last:
            out["before 1940 or after ERA5"] += 1
            continue
        g = group_of.get(fid, fid)
        row = {"group": g, "id": fid, "lat": lat, "lon": lon, "point": grid_point(lat, lon),
               "morning": morning, "basis": basis, "country": cc or "XX", "precision": prec}
        if g in best:
            out["same group"] += 1
            if (prec, fid) >= (best[g]["precision"], best[g]["id"]):
                continue
        best[g] = row
    return [best[g] for g in sorted(best)], dict(out)


# --- nights ---------------------------------------------------------------------------

_SUN = {}
SUN_CACHE_MAX = 2_000_000


def window(point, morning):
    """(sunset on the evening before, sunrise on the morning) in UTC at a grid point, or None."""
    key = (point, morning)
    if key not in _SUN:
        lat, lon = point
        ev, dw = sky.sun(morning - timedelta(days=1), lat, lon), sky.sun(morning, lat, lon)
        if len(_SUN) >= SUN_CACHE_MAX:
            _SUN.clear()  # before storing, so the value just worked out is kept
        _SUN[key] = (ev[1], dw[0]) if isinstance(ev, tuple) and isinstance(dw, tuple) else None
    return _SUN[key]


def night_hours(point, morning, step=None, pad=0):
    """Every whole UTC hour from sunset to sunrise (inclusive) of the night ending on `morning`.

    With step 3, only the hours 00, 03, ..., 21 UTC; pad widens the night by
    that many hours each side (for planning requests).
    """
    step = HOUR_STEP if step is None else step
    w = window(point, morning)
    if w is None:
        return []
    start, end = w[0] - timedelta(hours=pad), w[1] + timedelta(hours=pad)
    t = start.replace(minute=0, second=0, microsecond=0)
    if t < start:
        t += timedelta(hours=1)
    out = []
    while t <= end:
        if t.hour % step == 0:
            out.append(t)
        t += timedelta(hours=1)
    return out


def night_of(point, t):
    """The morning whose night holds UTC hour t at this point, or None (daytime)."""
    d = t.date()
    for m in (d, d + timedelta(days=1), d - timedelta(days=1)):
        w = window(point, m)
        if w and w[0] <= t <= w[1]:
            return m
    return None


def anchor(morning, year):
    """The same calendar day in another year (29 February as 28 February)."""
    if morning.month == 2 and morning.day == 29:
        try:
            return date(year, 2, 29)
        except ValueError:
            return date(year, 2, 28)
    return morning.replace(year=year)


def baseline_mornings(morning, first=FIRST_MORNING, last=LAST_MORNING, days=WINDOW_DAYS, years="default"):
    """Mornings of the baseline nights: the same weeks of every other year (or of the `years` either side)."""
    years = BASELINE_YEARS if years == "default" else years
    out = []
    for y in range(first.year, last.year + 1):
        if y == morning.year or (years is not None and abs(y - morning.year) > years):
            continue
        a = anchor(morning, y)
        for k in range(-days, days + 1):
            m = a + timedelta(days=k)
            if first <= m <= last:
                out.append(m)
    return out


def needs(rows, days=WINDOW_DAYS, step=None, years="default"):
    """{month: {point: (days of month, UTC hours, years)}} the ERA5 requests must cover.

    Worked out in a leap year (2000), with a day and an hour of padding, which
    covers the same weeks in every year (dates move by at most a day between
    years, sunset and sunrise by a few minutes). Years: every year from 1940,
    or with `years` the formation's own year and that many either side.
    """
    years = BASELINE_YEARS if years == "default" else years
    out = defaultdict(lambda: defaultdict(lambda: (set(), set(), set())))
    for r in rows:
        y0 = r["morning"].year
        ys = set(range(FIRST_MORNING.year, LAST_MORNING.year + 1))
        if years is not None:
            ys = {y for y in ys if abs(y - y0) <= years}
        a = anchor(r["morning"], 2000)
        for k in range(-days - 1, days + 2):
            for u in night_hours(r["point"], a + timedelta(days=k), step=step, pad=1):
                ds, hs, yy = out[u.month][r["point"]]
                ds.add(u.day)
                hs.add(u.hour)
                yy |= ys
    return {m: dict(v) for m, v in out.items()}


def nights(points_md, fields, step=None):
    """Night means from hourly fields.

    points_md: {point: set of (month, day) of the mornings wanted}.
    fields: iterable of (param, valid datetime, {point: value}) with param in
    cape, u10, v10; u10 and v10 of one hour may come in either order.
    Returns {(point, morning): (cape mean, cape max, wind mean)} for nights
    with every hour present.
    """
    acc = {}
    pending = {}
    for param, t, values in fields:
        for pt, v in values.items():
            md = points_md.get(pt)
            if md is None:
                continue
            m = night_of(pt, t)
            if m is None or (m.month, m.day) not in md:
                continue
            if param in ("u10", "v10"):
                k = (pt, t)
                other = pending.pop((k, "v10" if param == "u10" else "u10"), None)
                if other is None:
                    pending.setdefault((k, param), v)      # a repeat of the same hour from another file waits
                    continue
                param, v = "wind", math.hypot(v, other)
            a = acc.get((pt, m))
            if a is None:
                a = acc[(pt, m)] = [0.0, -math.inf, 0, 0.0, 0, 0, 0]   # cape sum, max, mask; wind sum, mask
            bit = 1 << t.hour
            if t.hour % (HOUR_STEP if step is None else step):
                continue
            if param == "cape":
                if not a[2] & bit:
                    a[0] += v
                    a[1] = max(a[1], v)
                    a[2] |= bit
            elif param == "wind":
                if not a[4] & bit:
                    a[3] += v
                    a[4] |= bit
    out = {}
    for (pt, m), a in acc.items():
        hours = night_hours(pt, m, step=step)
        full = 0
        for t in hours:
            full |= 1 << t.hour
        if hours and a[2] == full and a[4] == full:
            n = len(hours)
            out[(pt, m)] = (a[0] / n, a[1], a[3] / n)
    return out


def era5_fields(points, manifest=None, out_dir=None):
    """(param, valid, {point: value}) for every hour the cached ERA5 files hold at these points."""
    from geo import era5
    manifest = era5.manifest() if manifest is None else manifest
    out_dir = era5.OUT_DIR if out_dir is None else Path(out_dir)
    for e in manifest:
        n, w, s, east = e["inputs"]["area"]
        inside = [p for p in points if s - 1e-6 <= p[0] <= n + 1e-6 and w - 1e-6 <= p[1] <= east + 1e-6]
        if not inside:
            continue
        grid, index = None, None
        for f in era5.read_grib(out_dir / e["file"]):
            if (f.lat0, f.lon0, f.ni, f.nj) != grid:
                grid = (f.lat0, f.lon0, f.ni, f.nj)
                index = {p: f.index(*p) for p in inside}
                index = {p: k for p, k in index.items() if k is not None}
            yield f.param, f.valid, {p: f.at(k) for p, k in index.items()}


# --- the test ---------------------------------------------------------------------------

def mid_rank(x, ordered):
    """Share of `ordered` below x, counting ties as half."""
    lo, hi = bisect.bisect_left(ordered, x), bisect.bisect_right(ordered, x)
    return (lo + 0.5 * (hi - lo)) / len(ordered)


def null_ranks(ordered):
    """Each baseline night's mid-rank among the other baseline nights (mean exactly 0.5)."""
    n = len(ordered)
    out = []
    for x in ordered:
        lo, hi = bisect.bisect_left(ordered, x), bisect.bisect_right(ordered, x)
        out.append((lo + 0.5 * (hi - lo - 1)) / (n - 1))
    return out


def rank_test(cases, draws=DRAWS, seed=SEED, two_sided=False):
    """cases: [(night value, [baseline values])]. Mean mid-rank and its p from random baseline nights."""
    real = []
    null = []
    for x, base in cases:
        ordered = sorted(base)
        real.append(mid_rank(x, ordered))
        null.append(null_ranks(ordered))
    n = len(real)
    stat = sum(real) / n
    rng = random.Random(seed)
    stats = []
    for _ in range(draws):
        stats.append(sum(rng.choice(r) for r in null) / n)
    if two_sided:
        dev = abs(stat - 0.5)
        p = (1 + sum(1 for s in stats if abs(s - 0.5) >= dev - 1e-12)) / (1 + draws)
    else:
        p = (1 + sum(1 for s in stats if s >= stat - 1e-12)) / (1 + draws)
    stats.sort()
    return {"mean_rank": stat, "p": p, "n": n, "null_median": stats[draws // 2],
            "null_hi": stats[int(draws * 0.975)], "top_third": sum(1 for r in real if r > EFFECT) / n}


def quantile(ordered, q):
    """Linear-interpolation quantile of a sorted list."""
    x = q * (len(ordered) - 1)
    i = int(x)
    return ordered[i] if i + 1 >= len(ordered) else ordered[i] + (x - i) * (ordered[i + 1] - ordered[i])


def literal_test(cases, draws=1000, seed=SEED):
    """The plainest reading: the formations' mean night CAPE against the top third of all baseline nights pooled."""
    real = statistics.fmean(x for x, _ in cases)
    pooled = sorted(b for _, base in cases for b in base)
    q = quantile(pooled, EFFECT)
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choice(base) for _, base in cases) for _ in range(draws))
    return {"real_mean": real, "pooled_q67": q, "pooled_mean": statistics.fmean(pooled),
            "null_median_mean": means[draws // 2], "null_share_meeting": sum(m >= q for m in means) / draws,
            "p": (1 + sum(m >= real for m in means)) / (1 + draws)}


def cases(rows, table, value=0, days=WINDOW_DAYS, years="default", last=LAST_MORNING):
    """[(row, night value, [baseline values])] for rows whose night and baseline are in the table."""
    out = []
    missing = 0
    for r in rows:
        night = table.get((r["point"], r["morning"]))
        base = [table[(r["point"], m)][value] for m in baseline_mornings(r["morning"], last=last, days=days, years=years)
                if (r["point"], m) in table]
        if night is None or len(base) < 2:
            missing += 1
            continue
        out.append((r, night[value], base))
    return out, missing


def load_table(rows, manifest=None, out_dir=None, days=WINDOW_DAYS, step=None):
    """Night means for every night the rows and their baselines need, from the cached ERA5 files."""
    points_md = defaultdict(set)
    for r in rows:
        a = anchor(r["morning"], 2000)
        for k in range(-days - 1, days + 2):
            m = a + timedelta(days=k)
            points_md[r["point"]].add((m.month, m.day))
    return nights(points_md, era5_fields(set(points_md), manifest, out_dir), step=step)


def run(bundle, table=None, log=print, draws=DRAWS):
    rows, left_out = sample(bundle)
    log(f"T-C1 sample: {len(rows)} groups; left out {left_out}")
    if len(rows) < MIN_GROUPS:
        return {"p": 1.0, "n": len(rows), "not_run": 1}
    table = load_table(rows) if table is None else table
    cs, missing = cases(rows, table)
    if len(cs) < MIN_GROUPS:
        return {"p": 1.0, "n": len(cs), "not_run": 1, "no_weather": missing}
    res = rank_test([(x, b) for _, x, b in cs], draws=draws)
    wind = rank_test([(x, b) for _, x, b in cases(rows, table, value=2)[0]], draws=draws, two_sided=True)
    out = {"p": res["p"], "n": res["n"], "mean_rank": res["mean_rank"], "null_median": res["null_median"],
           "meets_effect": int(res["mean_rank"] >= EFFECT), "min_mean_rank": EFFECT,
           "top_third_share": res["top_third"], "no_weather": missing,
           "wind_mean_rank": wind["mean_rank"], "wind_p_two_sided": wind["p"],
           "median_baseline_nights": statistics.median(len(b) for _, _, b in cs)}
    log(f"T-C1: mean rank {out['mean_rank']:.4f} (null {out['null_median']:.4f}), p {out['p']:.4f}, "
        f"{out['n']} groups, {missing} without weather; wind mean rank {out['wind_mean_rank']:.4f} "
        f"(two-sided p {out['wind_p_two_sided']:.4f})")
    return out


def archives(bundle):
    """{formation id: set of archives (source) that list it}."""
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    out = defaultdict(set)
    for fid, src in conn.execute("SELECT formation_id, source FROM source_records"):
        out[fid].add(src)
    conn.close()
    return out


def variants(bundle, table, draws=1000, log=print):
    """Exploratory variants on one bundle (never on the holdout): [(name, result dict)]."""
    rows, _ = sample(bundle)
    out = []

    def rank(name, rs, value=0, two_sided=False, **kw):
        cs, missing = cases(rs, table, value=value, **kw)
        if len(cs) < 2:
            return
        res = rank_test([(x, b) for _, x, b in cs], draws=draws, two_sided=two_sided)
        res["no_weather"] = missing
        out.append((name, res))
        log(f"{name}: mean rank {res['mean_rank']:.4f}, p {res['p']:.4f}, top third {res['top_third']:.3f}, "
            f"n {res['n']} ({missing} without weather)")

    rank("primary: night mean CAPE", rows)
    rank("night max CAPE", rows, value=1)
    rank("same weeks = 3 days either side", rows, days=3)
    rank("baseline = 5 years either side", rows, years=5)
    rank("wind (two-sided)", rows, value=2, two_sided=True)
    rank("Great Britain only", [r for r in rows if r["country"] == "GB"])
    rank("outside Great Britain", [r for r in rows if r["country"] != "GB"])
    rank("date appeared given by a source", [r for r in rows if r["basis"] == "appeared"])
    rank("formation found by 1989 (before the media wave)", [r for r in rows if r["morning"].year <= 1989])
    before = [dict(r, morning=r["morning"] - timedelta(days=1)) for r in rows]
    rank("the night before (formation a day older)", before)
    by_archive = archives(bundle)
    names = sorted({a for r in rows for a in by_archive.get(r["id"], ())})
    for a in names:
        sub = [r for r in rows if a in by_archive.get(r["id"], ())]
        if len(sub) >= MIN_GROUPS:
            rank(f"archive {a}", sub)
    cs, _ = cases(rows, table)
    lit = literal_test([(x, b) for _, x, b in cs], draws=draws)
    out.append(("literal: mean night CAPE vs pooled top third", lit))
    log(f"literal reading: formations' mean night CAPE {lit['real_mean']:.1f} J/kg; pooled baseline 2/3 point "
        f"{lit['pooled_q67']:.1f}, pooled mean {lit['pooled_mean']:.1f}; random nights meet it in "
        f"{lit['null_share_meeting']:.0%} of draws; p {lit['p']:.4f}")
    return out


def main():
    import pickle
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle")
    ap.add_argument("--variants", action="store_true", help="also run the exploratory variants (1,000 draws each)")
    ap.add_argument("--table", help="pickle file to keep the night table in between runs (outside the repo)")
    args = ap.parse_args()
    rows, _ = sample(args.bundle)
    table = None
    if args.table and Path(args.table).exists():
        table = pickle.loads(Path(args.table).read_bytes())
    if table is None:
        table = load_table(rows)
        if args.table:
            Path(args.table).write_bytes(pickle.dumps(table))
    run(Path(args.bundle), table=table)
    if args.variants:
        variants(Path(args.bundle), table)


if __name__ == "__main__":
    main()
