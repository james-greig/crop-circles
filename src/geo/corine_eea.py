"""Fetch CORINE Land Cover 2018 class 211 polygons for Great Britain from the EEA's map service.

The EIDC zip of the UK layer cannot be downloaded whole (the server ends every
transfer after about 137 s and does not resume), so the same layer is read
from the European Environment Agency's public ArcGIS service instead, in
British National Grid, 1,000 polygons a request, a few seconds apart.

    python3 -I src/geo/corine_eea.py

Writes $CC_CACHE/context/corine/clc2018_211_gb.json.gz (one polygon per line:
{"id", "area_ha", "rings"}) and appends a line to manifest.jsonl there with
the count and the sha256 of the uncompressed lines. The geometry stays in the
cache; the repo keeps only the checksum (docs/hypotheses.md change log).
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

SERVICE = "https://image.discomap.eea.europa.eu/arcgis/rest/services/Corine/CLC2018_LAEA/MapServer/0/query"
OUT_DIR = CACHE / "context" / "corine"
OUT = OUT_DIR / "clc2018_211_gb.json.gz"
GB_BOX = "0,0,700000,1250000"          # the National Grid's extent, in EPSG:27700
PAGE = 1000
PAUSE_S = 3
UA = "crop-circles-research/1.0 (open study; python urllib)"


def _params(**extra):
    p = {"where": "Code_18='211'", "geometry": GB_BOX, "geometryType": "esriGeometryEnvelope",
         "inSR": "27700", "spatialRel": "esriSpatialRelIntersects", "f": "json"}
    p.update(extra)
    return p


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


def fetch():
    total = _get(_params(returnCountOnly="true"))["count"]
    print(f"{total} class 211 polygons in the GB box")
    pages = OUT_DIR / "pages"                  # each fetched page, so a rerun fetches only what is missing
    pages.mkdir(parents=True, exist_ok=True)
    feats, offset, size = {}, 0, PAGE
    while offset < total:
        page = pages / f"{offset:06d}.json"
        if page.exists():
            rows = json.loads(page.read_text())
        else:
            try:
                d = _get(_params(outFields="OBJECTID,ID,Code_18,Area_Ha", outSR="27700", returnGeometry="true",
                                 orderByFields="OBJECTID", resultOffset=offset, resultRecordCount=size), tries=2)
            except Exception as e:             # noqa: BLE001
                if size <= 25:
                    raise
                size //= 4
                print(f"  {e}; trying {size} a request", file=sys.stderr)
                continue
            rows = d["features"]
            page.write_text(json.dumps(rows))
            time.sleep(PAUSE_S)
        for f in rows:
            a = f["attributes"]
            assert a["Code_18"] == "211"
            feats[a["OBJECTID"]] = {"id": a["ID"], "area_ha": round(a["Area_Ha"], 3),
                                    "rings": [[[round(x, 1), round(y, 1)] for x, y in ring]
                                              for ring in f["geometry"]["rings"]]}
        if not rows:
            break
        offset += len(rows)
        print(f"  {offset} / {total}")
    if len(feats) != total:
        raise RuntimeError(f"got {len(feats)} distinct polygons, expected {total}")
    body = "".join(json.dumps(feats[k], separators=(",", ":")) + "\n" for k in sorted(feats)).encode()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wb") as f:
        f.write(body)
    entry = {"file": OUT.name, "source": SERVICE, "query": "Code_18='211' intersecting " + GB_BOX + " (EPSG:27700)",
             "product": "CORINE Land Cover 2018 vector (EEA), class 211", "licence": "Copernicus / EEA free and open data",
             "polygons": len(feats), "sha256_uncompressed": hashlib.sha256(body).hexdigest(),
             "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    for page in pages.glob("*.json"):
        page.unlink()
    pages.rmdir()
    with (OUT_DIR / "manifest.jsonl").open("a") as f:
        f.write(json.dumps(entry) + "\n")
    print(json.dumps(entry, indent=1))


if __name__ == "__main__":
    fetch()
