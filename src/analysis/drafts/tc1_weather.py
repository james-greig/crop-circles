"""T-C1 (formations fall on convectively unstable nights), as frozen in docs/hypotheses.md and its change log of 2026-12-22 and 2026-12-24.

DRAFT for review: not registered. `confirm.py register` copies this file to
src/analysis/registered/H<n>.py and freezes it there.

Sample: formations with a day-precise date (the date appeared if a source
gives it to the day, else the date found) and a location to 5 km, the night's
morning from 1940-01-02 to 2026-11-30; each split group once, at its member
with the finest location precision (ties: lowest ID); formations listed in
data/geo/disagreements.csv are left out as location errors.
Measure: at the ERA5 grid point nearest the formation (0.25 deg), the mean of
ERA5's CAPE at the three-hourly UTC times (00, 03, ..., 21) from sunset on the
evening before to sunrise on the morning of the date; a night counts only if
every one of its times is in the data. Wind: the mean 10 m wind speed at the
same times, reported but not deciding.
Baseline: at the same grid point, the nights ending on the 15 mornings from 7
days before to 7 days after the same calendar day, in the 10 years either
side of the formation's year, not its own year (about 300 nights).
Statistic: each group's night is ranked among its own baseline nights,
r = (nights with less CAPE + half of those with equal CAPE) / their number;
the statistic is the mean r over groups.
p: 10,000 draws, each replacing every group's night with one of its own
baseline nights at random; share of draws with a mean r at least the real
one (one-sided). Fewer than 30 groups: not run.
Counts only if the mean r is at least 2/3 ("mean CAPE in the top third of the
baseline nights"), and only after Benjamini-Hochberg at q = 0.05 across all
holdout results.

The code, the location-error list and the ERA5 files are pinned by hash: if
any changed, this test refuses to run rather than run something else.
ERA5: Copernicus Climate Change Service, reanalysis-era5-single-levels
(Hersbach et al. 2023, doi:10.24381/cds.adbb2d47), fetched 2026-12-21 to
2026-12-23 as recorded in the cache's context/era5/manifest.jsonl.
"""

import hashlib
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
PINNED = {
    "analysis/weather.py": "4dd07cbcf6ef55bf54bb0de893201fc30a676ba336f000eca15ce88748b162e4",
    "analysis/sky.py": "8cbba2321620b7697b394f0a1256f56fa65556fc6522908503ef49444a7a62a6",
    "geo/era5.py": "4dd71418363ff2d7d7f0af94ef05fdd48bc940dd5c9efd3796d053df5845c020",
    "geo/footpaths.py": "38caede2a81f09ffc4d45d3a74f13d55ae50651082f85d7f11f43738d8bca281",
    "geo/osm_pbf.py": "468a2d28e6ea116f1f21f392178fabd68822a2815efc1c1a8b33afe8aef9acea",
    "../data/geo/disagreements.csv": "e23edff5a150dfe2cb99347b442bfa0e4b5684849ce77e3f18a547e62e9c8a07",
}
MANIFEST_SHA = "7efa10f91b4c0be6df29dcbffa0b887b447c6dd10bf4132d409bf5a0a4a808d2"   # context/era5/manifest.jsonl
KEEP = ("n", "mean_rank", "null_median", "meets_effect", "min_mean_rank", "top_third_share", "no_weather",
        "wind_mean_rank", "wind_p_two_sided", "median_baseline_nights")


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(bundle):
    for rel, sha in PINNED.items():
        if _sha(SRC / rel) != sha:
            raise RuntimeError(f"{rel} changed since registration")
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from analysis import weather
    from geo import era5
    if _sha(era5.MANIFEST) != MANIFEST_SHA:
        raise RuntimeError("the ERA5 manifest changed since registration")
    for line in era5.MANIFEST.read_text().splitlines():       # every raw file as it was fetched
        e = json.loads(line)
        if _sha(era5.OUT_DIR / e["file"]) != e["sha256"]:
            raise RuntimeError(f"ERA5 file {e['file']} changed since it was fetched")
    res = weather.run(bundle, log=lambda m: None)              # print nothing from a holdout run
    if res.get("not_run"):
        return {"p": 1.0, "n": res["n"], "not_run": 1}
    out = {k: res[k] for k in KEEP if k in res}               # confirm.py keeps at most 12 numbers
    out["p"] = res["p"]
    return out
