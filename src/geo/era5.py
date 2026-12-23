"""Fetch ERA5 hourly convective energy (CAPE) and 10 m wind for T-C1, and read it back.

ERA5 hourly data on single levels from 1940 to present (Copernicus Climate
Change Service, dataset `reanalysis-era5-single-levels`), from the Climate
Data Store's retrieve API, called with urllib as documented at
https://cds.climate.copernicus.eu/how-to-api (OGC API Processes:
POST /processes/<dataset>/execution, poll /jobs/<id>, read the asset href
from /jobs/<id>/results). Variables, by their request names (unchanged by
the CDS notice of 2026-12-15, which renamed only "Evaporation"):
convective_available_potential_energy, 10m_u_component_of_wind,
10m_v_component_of_wind. GRIB, 0.25 degree grid.

Licence: Copernicus licence (C3S). "Generated using Copernicus Climate
Change Service information [2026]." Hersbach et al. (2023): ERA5 hourly data
on single levels from 1940 to present. Copernicus Climate Change Service
(C3S) Climate Data Store (CDS), DOI 10.24381/cds.adbb2d47.

The API key is read from ~/.cdsapirc (its `key:` line) and only ever sent in
the PRIVATE-TOKEN header; it is never printed, logged or written anywhere.

    python3 -I src/geo/era5.py plan  <bundle>   # requests needed for a bundle's T-C1 sample (prints, fetches nothing)
    python3 -I src/geo/era5.py fetch <bundle>   # fetch them, one at a time, into the cache
    python3 -I src/geo/era5.py check            # recompute every raw file's sha256 against the manifest

Raw files go to $CC_CACHE/context/era5/raw/<request sha256 prefix>.grib,
never into the repo. manifest.jsonl beside them has one line per file: the
request inputs, the job id, the file's size and sha256. The repo keeps only
the sha256 of the manifest (docs/analysis.md). A request already in the
manifest is never sent again.

Requests: each is one box of grid points, one calendar month, the days and
UTC hours that box's nights need, and every year from 1940. Boxes are built
per month by merging neighbouring grid points while the merged box wastes
few points, so few requests cover the sample without fetching whole
continents. Only the grid points a sample needs are planned; a bundle with
other points (the holdout) needs its own plan, which adds only what is
missing.
"""

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo.footpaths import CACHE  # noqa: E402

API = "https://cds.climate.copernicus.eu/api/retrieve/v1"
DATASET = "reanalysis-era5-single-levels"
VARIABLES = ["convective_available_potential_energy", "10m_u_component_of_wind", "10m_v_component_of_wind"]
PARAMS = {59: "cape", 165: "u10", 166: "v10"}      # ECMWF table 128 parameter numbers in the GRIB files
FIRST_YEAR = 1940
LAST_YEAR = 2026
GRID = 0.25
MAX_FIELDS = 120_000          # the CDS refuses requests costing more than 121,000 fields
SLACK_POINTS = 100            # a merge may add at most this many grid points nobody needs
OUT_DIR = CACHE / "context" / "era5"
RAW = OUT_DIR / "raw"
MANIFEST = OUT_DIR / "manifest.jsonl"
UA = "crop-circles-research/1.0 (open study; python urllib)"
POLL_S = 20
PAUSE_S = 5


# --- the API ---------------------------------------------------------------------

def _key(path=Path.home() / ".cdsapirc"):
    for line in Path(path).read_text().splitlines():
        if line.strip().startswith("key:"):
            return line.split(":", 1)[1].strip()
    raise SystemExit(f"no key: line in {path}")


def _call(method, url, body=None, tries=4):
    data = json.dumps(body).encode() if body is not None else None
    for k in range(tries):
        req = urllib.request.Request(url, data=data, method=method, headers={
            "PRIVATE-TOKEN": _key(), "Content-Type": "application/json", "User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:400]
            if e.code < 500 or k == tries - 1:
                raise RuntimeError(f"{method} {url.replace(API, '')}: HTTP {e.code} {msg}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if k == tries - 1:
                raise
            print(f"  retry after {e}", file=sys.stderr)
        time.sleep(15 * (k + 1))


def request_id(inputs):
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def manifest(path=MANIFEST):
    if not Path(path).exists():
        return []
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def retrieve(inputs):
    """Send one request, wait for it, download the file into the cache; returns its manifest entry."""
    rid = request_id(inputs)
    for e in manifest():
        if e["request_id"] == rid:
            return e
    RAW.mkdir(parents=True, exist_ok=True)
    job = _call("POST", f"{API}/processes/{DATASET}/execution", {"inputs": inputs})
    jid = job["jobID"]
    t0 = time.time()
    while True:
        st = _call("GET", f"{API}/jobs/{jid}")
        if st["status"] == "successful":
            break
        if st["status"] in ("failed", "rejected", "dismissed"):
            raise RuntimeError(f"job {jid} {st['status']}: {json.dumps(st)[:400]}")
        time.sleep(POLL_S)
    asset = _call("GET", f"{API}/jobs/{jid}/results")["asset"]["value"]
    out = RAW / f"{rid[:16]}.grib"
    tmp = out.with_suffix(".part")
    h = hashlib.sha256()
    req = urllib.request.Request(asset["href"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r, tmp.open("wb") as f:
        for chunk in iter(lambda: r.read(1 << 20), b""):
            h.update(chunk)
            f.write(chunk)
    size = tmp.stat().st_size
    if asset.get("file:size") and int(asset["file:size"]) != size:
        raise RuntimeError(f"job {jid}: got {size} bytes, expected {asset['file:size']}")
    tmp.rename(out)
    entry = {"request_id": rid, "file": f"raw/{out.name}", "dataset": DATASET, "inputs": inputs,
             "job_id": jid, "bytes": size, "sha256": h.hexdigest(), "wait_s": round(time.time() - t0),
             "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with MANIFEST.open("a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def check():
    bad = 0
    for e in manifest():
        p = OUT_DIR / e["file"]
        h = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "missing"
        if h != e["sha256"]:
            bad += 1
            print(f"{e['file']}: {h} != {e['sha256']}")
    n = len(manifest())
    print(f"{n - bad} of {n} raw files match the manifest; manifest sha256 "
          f"{hashlib.sha256(MANIFEST.read_bytes()).hexdigest() if MANIFEST.exists() else '-'}")
    return bad == 0


# --- GRIB edition 1, simple packing ----------------------------------------------

def _signed(b):
    """GRIB1 signed integer: a sign bit, then the magnitude."""
    v = int.from_bytes(b, "big")
    top = 1 << (8 * len(b) - 1)
    return -(v & (top - 1)) if v & top else v


def _ibm(b):
    """IBM single-precision float, as GRIB1 stores the reference value."""
    v = int.from_bytes(b, "big")
    sign = -1.0 if v >> 31 else 1.0
    return sign * (v & 0xFFFFFF) / float(1 << 24) * 16.0 ** (((v >> 24) & 0x7F) - 64)


class Field:
    """One GRIB1 message on a regular lat/lon grid, scanned west to east and north to south."""

    __slots__ = ("param", "valid", "lat0", "lon0", "dlat", "dlon", "ni", "nj", "ref", "bscale", "dscale",
                 "nbits", "data")

    def index(self, lat, lon):
        """Position in the message of the grid point at (lat, lon), or None if it is not on this grid."""
        fj = (self.lat0 - lat) / self.dlat
        fi = ((lon - self.lon0) % 360) / self.dlon
        j, i = round(fj), round(fi)
        if abs(fj - j) > 1e-3 or abs(fi - i) > 1e-3 or not (0 <= j < self.nj and 0 <= i < self.ni):
            return None
        return j * self.ni + i

    def at(self, k):
        """The value of the k-th grid point."""
        nb = self.nbits
        if nb == 0:
            return self.ref * self.dscale
        bit = k * nb
        b0, b1 = bit // 8, (bit + nb - 1) // 8
        x = (int.from_bytes(self.data[b0:b1 + 1], "big") >> ((b1 + 1) * 8 - bit - nb)) & ((1 << nb) - 1)
        return (self.ref + x * self.bscale) * self.dscale


def read_grib(path):
    """Yield every message of a GRIB1 file as a Field (regular lat/lon grid, simple packing, no bitmap)."""
    buf = Path(path).read_bytes()
    pos, n = 0, len(buf)
    while pos < n:
        start = buf.find(b"GRIB", pos)
        if start < 0:
            break
        total = int.from_bytes(buf[start + 4:start + 7], "big")
        if buf[start + 7] != 1:
            raise ValueError(f"{path}: GRIB edition {buf[start + 7]} at byte {start}; only edition 1 is read")
        p = start + 8
        pds_len = int.from_bytes(buf[p:p + 3], "big")
        pds = buf[p:p + pds_len]
        flags, param = pds[7], pds[8]
        unit, p1, p2, tri = pds[17], pds[18], pds[19], pds[20]
        base = datetime((pds[24] - 1) * 100 + pds[12], pds[13], pds[14], pds[15], pds[16])
        if tri in (0, 1):
            step = p1
        elif tri == 10:
            step = p1 * 256 + p2
        else:
            raise ValueError(f"{path}: time range indicator {tri} (not an instantaneous field)")
        if step and unit != 1:
            raise ValueError(f"{path}: time unit {unit} (only hours are handled)")
        if not flags & 0x80 or flags & 0x40:
            raise ValueError(f"{path}: need a grid description and no bitmap (flags {flags:#x})")
        f = Field()
        f.param = PARAMS.get(param, param)
        f.valid = base + timedelta(hours=step)
        f.dscale = 10.0 ** -_signed(pds[26:28])
        p += pds_len
        gds_len = int.from_bytes(buf[p:p + 3], "big")
        gds = buf[p:p + gds_len]
        if gds[5] != 0 or gds[27] != 0:
            raise ValueError(f"{path}: grid type {gds[5]}, scanning mode {gds[27]:#x} not handled")
        f.ni, f.nj = int.from_bytes(gds[6:8], "big"), int.from_bytes(gds[8:10], "big")
        f.lat0, f.lon0 = _signed(gds[10:13]) / 1000, _signed(gds[13:16]) / 1000
        lat2, lon2 = _signed(gds[17:20]) / 1000, _signed(gds[20:23]) / 1000
        f.dlat = (f.lat0 - lat2) / (f.nj - 1) if f.nj > 1 else GRID
        f.dlon = ((lon2 - f.lon0) % 360) / (f.ni - 1) if f.ni > 1 else GRID
        p += gds_len
        bds_len = int.from_bytes(buf[p:p + 3], "big")
        if buf[p + 3] & 0xC0:
            raise ValueError(f"{path}: only simple grid-point packing is handled")
        f.bscale = 2.0 ** _signed(buf[p + 4:p + 6])
        f.ref = _ibm(buf[p + 6:p + 10])
        f.nbits = buf[p + 10]
        f.data = buf[p + 11:p + bds_len]
        yield f
        pos = start + total


# --- the request plan -------------------------------------------------------------

def years_for(month):
    """Every year from 1940 whose month is complete in ERA5 (November 2026 is the last)."""
    return [str(y) for y in range(FIRST_YEAR, LAST_YEAR + (1 if month <= 11 else 0))]


def _npts(box):
    s, n, w, e = box
    return (round((n - s) / GRID) + 1) * (round((e - w) / GRID) + 1)


def _covered(entries, month, point, days, hours, years):
    """The years of `years` for which some request already holds every day and hour wanted at this point."""
    out = set()
    for entry in entries:
        i = entry["inputs"]
        n, w, s, e = i["area"]
        if (f"{month:02d}" in i["month"] and s - 1e-6 <= point[0] <= n + 1e-6 and w - 1e-6 <= point[1] <= e + 1e-6
                and {f"{d:02d}" for d in days} <= set(i["day"]) and {f"{h:02d}:00" for h in hours} <= set(i["time"])):
            out |= {y for y in years if str(y) in i["year"]}
    return out


def plan(needs, done=None, slack=SLACK_POINTS, max_fields=MAX_FIELDS):
    """Request inputs covering `needs` ({month: {point: (days, hours, years)}}), less what `done` already holds.

    Per month, grid points start as one-point boxes; the pair whose merged box
    adds the fewest unneeded points is merged, while that is at most `slack`
    points; a box whose fields would pass the CDS limit is split by years.
    """
    done = manifest() if done is None else done
    out = []
    for month in sorted(needs):
        boxes = []
        available = {int(y) for y in years_for(month)}
        for pt, (days, hours, years) in sorted(needs[month].items()):
            years = (set(years) & available) - _covered(done, month, pt, days, hours, years)
            if years:
                boxes.append([(pt[0], pt[0], pt[1], pt[1]), set(days), set(hours), years])
        while len(boxes) > 1:
            best = None
            for i in range(len(boxes)):
                a = boxes[i][0]
                for j in range(i + 1, len(boxes)):
                    b = boxes[j][0]
                    m = (min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]))
                    extra = _npts(m) - _npts(a) - _npts(b)
                    if extra <= slack and (best is None or extra < best[0]):
                        best = (extra, i, j, m)
            if best is None:
                break
            _, i, j, m = best
            boxes[i] = [m, boxes[i][1] | boxes[j][1], boxes[i][2] | boxes[j][2], boxes[i][3] | boxes[j][3]]
            del boxes[j]
        for (s, n, w, e), days, hours, years in boxes:
            years = [str(y) for y in sorted(years)]
            per_year = len(VARIABLES) * len(days) * len(hours)
            chunk = max(1, max_fields // per_year)
            for k in range(0, len(years), chunk):
                out.append({"product_type": ["reanalysis"], "variable": VARIABLES, "year": years[k:k + chunk],
                            "month": [f"{month:02d}"], "day": [f"{d:02d}" for d in sorted(days)],
                            "time": [f"{h:02d}:00" for h in sorted(hours)], "area": [n, w, s, e],
                            "data_format": "grib", "download_format": "unarchived"})
    return out


def _bundle_plan(bundle, step=None, years="default", slack=SLACK_POINTS):
    from analysis import weather
    rows, left_out = weather.sample(bundle)
    return rows, plan(weather.needs(rows, step=step, years=years), slack=slack)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["plan", "fetch", "check"])
    ap.add_argument("bundle", nargs="?")
    ap.add_argument("--step", type=int, help="hour step (default: weather.HOUR_STEP)")
    ap.add_argument("--years", type=int, help="only the years this far either side of each formation")
    ap.add_argument("--slack", type=int, default=SLACK_POINTS)
    args = ap.parse_args()
    if args.action == "check":
        sys.exit(0 if check() else 1)
    rows, reqs = _bundle_plan(Path(args.bundle), step=args.step,
                              years=args.years if args.years is not None else "default", slack=args.slack)
    fields = sum(len(VARIABLES) * len(r["day"]) * len(r["time"]) * len(r["year"]) for r in reqs)
    values = sum(len(VARIABLES) * len(r["day"]) * len(r["time"]) * len(r["year"])
                 * _npts((r["area"][2], r["area"][0], r["area"][1], r["area"][3])) for r in reqs)
    print(f"{len(rows)} groups at {len({r['point'] for r in rows})} grid points: {len(reqs)} requests still needed, "
          f"{fields:,} fields, about {values * 2 / 1e9:.2f} GB")
    if args.action == "plan":
        return
    failed = 0
    for k, inputs in enumerate(reqs, 1):
        t = time.time()
        what = f"{k}/{len(reqs)} month {inputs['month'][0]} area {inputs['area']} years {inputs['year'][0]}-{inputs['year'][-1]}"
        try:
            e = retrieve(inputs)
        except Exception as err:            # noqa: BLE001 - log it, go on; a rerun picks up what is missing
            failed += 1
            print(f"  {what}: FAILED after {time.time() - t:.0f} s: {err}", flush=True)
            continue
        finally:
            time.sleep(PAUSE_S)
        print(f"  {what}: {e['bytes'] / 1e6:.1f} MB in {time.time() - t:.0f} s", flush=True)
    print(f"{failed} requests failed; rerun to retry them" if failed else "all requests done")
    check()


if __name__ == "__main__":
    main()
