"""Eclipse dates from NASA's catalogues, and the eclipse part of T-M3a.

    python3 -I src/analysis/eclipses.py     # cache -> data/reference/eclipses.csv

Reads the catalogues downloaded to the cache (eclipses/manifest.jsonl):
the Five Millennium Canon of Solar Eclipses (5MCSEcatalog.txt) and the
lunar eclipse catalogue pages for 1901-2000 and 2001-2100. Every eclipse
of every type is kept, as settled in docs/hypotheses.md (2026-12-20), and
dated by the UTC day of greatest eclipse (the catalogue's dynamical time
minus its Delta T).

The eclipse test lives here instead of in datetest.py because H0001-H0003
pin datetest.py by hash: changing it would stop their registered scripts
from reproducing. It reuses datetest's sample, baseline and
Poisson-binomial count, and differs only in where the event days come from.
"""

import csv
import os
import re
import sys
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import datetest  # noqa: E402

REPO = SRC.parent
CACHE = Path(os.environ.get("CC_CACHE", Path.home() / "research" / "crop-circles-cache")) / "eclipses" / "raw"
OUT = REPO / "data" / "reference" / "eclipses.csv"
FIELDS = ["date_utc", "time_utc", "body", "type", "source"]
YEARS = (1901, 2100)
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
TYPES = {"solar": {"T": "total", "A": "annular", "H": "hybrid", "P": "partial"},
         "lunar": {"T": "total", "P": "partial", "N": "penumbral"}}

# cat. no, canon plate, date, TD of greatest eclipse, Delta T, lunation, saros, type
SOLAR = re.compile(r"^\s*\d+\s+-?\d+\s+(-?\d{4}) (\w{3}) (\d\d)\s+(\d\d:\d\d:\d\d)\s+(-?\d+)\s+-?\d+\s+-?\d+\s+([TAHP])")
# cat. no, date, TD of greatest eclipse, Delta T, lunation, saros, type
LUNAR = re.compile(r"\b\d{5} (\d{4}) (\w{3}) (\d\d) (\d\d:\d\d:\d\d) (-?\d+) -?\d+ -?\d+ ([NPT])")


def _utc(year, mon, day, td, delta_t):
    t = datetime(int(year), MONTHS[mon], int(day), *map(int, td.split(":")))
    return t - timedelta(seconds=int(delta_t))


def parse_solar(text):
    out = []
    for line in text.splitlines():
        m = SOLAR.match(line)
        if m and YEARS[0] <= int(m.group(1)) <= YEARS[1]:
            out.append((_utc(*m.groups()[:5]), "solar", TYPES["solar"][m.group(6)]))
    return out


def parse_lunar(html):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    out = []
    for m in LUNAR.finditer(text):
        if YEARS[0] <= int(m.group(1)) <= YEARS[1]:
            out.append((_utc(*m.groups()[:5]), "lunar", TYPES["lunar"][m.group(6)]))
    return out


def main():
    rows = [(t, b, k, "5MCSEcatalog.txt") for t, b, k in
            parse_solar((CACHE / "5MCSEcatalog.txt").read_text(errors="ignore"))]
    for page in ("LE1901-2000.html", "LE2001-2100.html"):
        rows += [(t, b, k, page) for t, b, k in parse_lunar((CACHE / page).read_text(errors="ignore"))]
    rows.sort()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for t, body, kind, source in rows:
            w.writerow([t.date().isoformat(), t.strftime("%H:%M:%S"), body, kind, source])
    counts = {}
    for _, body, kind, _ in rows:
        counts[(body, kind)] = counts.get((body, kind), 0) + 1
    print(f"eclipses {YEARS[0]}-{YEARS[1]}: {len(rows)} -> {OUT.relative_to(REPO)}")
    for k in sorted(counts):
        print(f"  {k[0]} {k[1]}: {counts[k]}")


@lru_cache(maxsize=None)
def _days(path=OUT):
    with open(path, newline="") as f:
        return tuple(datetime.strptime(r["date_utc"], "%Y-%m-%d").date() for r in csv.DictReader(f))


def hit_days(year, window=datetest.WINDOW_DAYS, path=OUT):
    """Every day of `year` within `window` days of an eclipse."""
    days = set()
    for d in _days(path):
        if abs(d.year - year) <= 1:
            for k in range(-window, window + 1):
                days.add(d + timedelta(days=k))
    return {d for d in days if d.year == year}


def test(rows, path=OUT):
    """As datetest.test, one-sided, with eclipse days as the events."""
    pats, group = datetest.patterns(rows)
    cache, ps, hits = {}, [], 0
    for _, d, cc in rows:
        key = (d.year, group[cc])
        if key not in cache:
            hd = hit_days(d.year, path=path)
            cache[key] = (datetest.hit_probability(d.year, *pats[group[cc]], hd), hd)
        p, hd = cache[key]
        ps.append(p)
        hits += d in hd
    dist = datetest.poisson_binomial(ps)
    expected = sum(ps)
    return {"n": len(rows), "hits": hits, "expected": round(expected, 2),
            "ratio": round(hits / expected, 3) if expected else float("nan"),
            "p": min(1.0, sum(dist[hits:]))}


def run(bundle, path=OUT):
    """Entry point in the form confirm.py expects."""
    bundle = Path(bundle)
    rows = datetest.sample(bundle / "index.sqlite")
    if (bundle / "groups.csv").exists():
        rows = datetest.one_per_group(rows, datetest.read_groups(bundle / "groups.csv"))
    if len(rows) < datetest.MIN_GROUPS:
        return {"n": len(rows), "p": 1.0, "not_run": 1}
    return test(rows, path)


if __name__ == "__main__":
    main()
