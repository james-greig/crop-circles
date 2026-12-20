"""Fetch Historic England's scheduled monuments (National Heritage List for England) for T-M2a.

Read from Historic England's Open Data Hub feature service (layer 6,
"Scheduled Monuments"), in British National Grid, 1,000 list entries a
request, a few seconds apart. Licence: Open Government Licence v3
(historicengland.org.uk/terms/website-terms-conditions/open-data-hub/).
Attribution: © Historic England 2026. Contains Ordnance Survey data
© Crown copyright and database right 2026. The Historic England Data
contained in this material was obtained on the date in the manifest.

    python3 -I src/geo/monuments.py

Writes $CC_CACHE/context/monuments/scheduled_monuments_en.json.gz, one list
entry per line: {"list_entry", "name", "sched_date", "e", "n", "area_ha",
"rings"}, where e and n are the entry's own National Grid point as Historic
England gives it (fields Easting, Northing), and appends a line to
manifest.jsonl there with the count and the sha256 of the uncompressed lines.
The geometry stays in the cache; the repo keeps only the checksum.

England only: no formation located to 100 m is in Scotland or Wales, and
their lists (Historic Environment Scotland, Cadw) are not fetched.
"""

import gzip
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo.footpaths import CACHE  # noqa: E402

SERVICE = ("https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/arcgis/rest/services/"
           "National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer/6/query")
OUT_DIR = CACHE / "context" / "monuments"
OUT = OUT_DIR / "scheduled_monuments_en.json.gz"
PAGE = 1000
PAUSE_S = 3
UA = "crop-circles-research/1.0 (open study; python urllib)"
FIELDS = "OBJECTID,ListEntry,Name,SchedDate,area_ha,Easting,Northing"


def _get(params, tries=4):
    url = SERVICE + "?" + urllib.parse.urlencode(params)
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d
        except Exception as e:                     # noqa: BLE001 - retry any network or service error
            if k == tries - 1:
                raise
            print(f"  retry after {e}", file=sys.stderr)
            time.sleep(10 * (k + 1))


def _date(ms):
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def load(path=OUT):
    """[(list entry, easting, northing)] of every scheduled monument in the cached file."""
    with gzip.open(path, "rt") as f:
        return [(d["list_entry"], d["e"], d["n"]) for d in map(json.loads, f)]


def fetch():
    base = {"where": "1=1", "f": "json"}
    total = _get(dict(base, returnCountOnly="true"))["count"]
    print(f"{total} scheduled monuments")
    pages = OUT_DIR / "pages"                  # each fetched page, so a rerun fetches only what is missing
    pages.mkdir(parents=True, exist_ok=True)
    feats, offset = {}, 0
    while offset < total:
        page = pages / f"{offset:06d}.json"
        if page.exists():
            rows = json.loads(page.read_text())
        else:
            d = _get(dict(base, outFields=FIELDS, outSR="27700", returnGeometry="true", geometryPrecision="1",
                          orderByFields="OBJECTID", resultOffset=offset, resultRecordCount=PAGE))
            rows = d["features"]
            page.write_text(json.dumps(rows))
            time.sleep(PAUSE_S)
        for f in rows:
            a = f["attributes"]
            feats[a["OBJECTID"]] = {
                "list_entry": a["ListEntry"], "name": a["Name"], "sched_date": _date(a["SchedDate"]),
                "e": a["Easting"], "n": a["Northing"], "area_ha": a["area_ha"],
                "rings": [[[round(x, 1), round(y, 1)] for x, y in ring]
                          for ring in (f.get("geometry") or {}).get("rings", [])]}
        if not rows:
            break
        offset += len(rows)
        print(f"  {offset} / {total}")
    if len(feats) != total:
        raise RuntimeError(f"got {len(feats)} distinct features, expected {total}")
    body = "".join(json.dumps(feats[k], separators=(",", ":")) + "\n" for k in sorted(feats)).encode()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wb") as f:
        f.write(body)
    entry = {"file": OUT.name, "source": SERVICE, "query": "1=1, all fields " + FIELDS + ", EPSG:27700",
             "product": "National Heritage List for England: Scheduled Monuments (Historic England)",
             "licence": "Open Government Licence v3; (c) Historic England 2026, contains OS data (c) Crown copyright "
                        "and database right 2026",
             "features": len(feats), "list_entries": len({v["list_entry"] for v in feats.values()}),
             "sha256_uncompressed": hashlib.sha256(body).hexdigest(),
             "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    for page in pages.glob("*.json"):
        page.unlink()
    pages.rmdir()
    with (OUT_DIR / "manifest.jsonl").open("a") as f:
        f.write(json.dumps(entry) + "\n")
    print(json.dumps(entry, indent=1))


if __name__ == "__main__":
    fetch()
