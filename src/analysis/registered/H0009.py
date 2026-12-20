"""T-M2b (more same-season bearings and distance ratios on fixed targets than random arable points), as frozen in docs/hypotheses.md and its change log of 2026-12-21.

Sample: Great Britain formations located to 100 m or better, each split group
once at its member with the finest location precision (ties: lowest ID);
formations listed in data/geo/disagreements.csv or located outside Great
Britain (OS Open Roads mask) are left out as location errors.
Statistic: bearing hits plus ratio hits in the same calendar year. Bearings:
pairs at most 20 km apart whose axis from true north is within 1 degree of
N-S, E-W or a solstice sunrise or sunset axis. Ratios: triples with all
sides at most 20 km, each side ratio within 0.01 (log) of phi, pi, sqrt2,
sqrt3, sqrt5 or e. Only bearings and ratios whose own error from the
location precision is within the tolerance count, as ratios.py.
Baseline: 10,000 draws; in each, every formation is replaced by a random
point on CORINE 2018 class 211 (arable) land in its 10 km grid square, in the
same band of distance to the nearest public road (0-50, 50-100, 100-200,
200-400, 400-800, 800 m and over; from its 100 km square if its 10 km square
has fewer than 10 points in that band), keeping its season and location
precision. The baseline is the median of the draws' counts.
p: share of draws with a count at least as large as the real one (one-sided).
Counts only if the real count is at least 1.5 x the baseline, and only after
Benjamini-Hochberg at q = 0.05 across all holdout results. No copying baseline
is available (fewer than 30 known-team formations located to 100 m), so a
result scores at half weight at most.

The code and the external data are pinned by hash: if any changed, this test
refuses to run rather than run something else.
"""

import gzip
import hashlib
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
PINNED = {
    "analysis/alignments.py": "9fe67ec0e9678d34343e0642797db2b8e6ca4647e0475db92c6f2797fd4e1ebf",
    "analysis/proximity.py": "dd24dd187868e9f821d7d9aa38e9acd9d357ed793da829db045a91286295243e",
    "analysis/ratios.py": "73c7336d7a059a9be506c99f33579d808b4a42a360f146452bcfc7967bdbfa9c",
    "geo/monuments.py": "bf735ca9ca421da643184bd419af1dbc22cb5f35635797b4abf43cb084a0f80b",
    "geo/nearest.py": "359d69cbd2ae3f6e10f804c9339bce495b3fc75919be099315246033aca77bb7",
    "geo/osgrid.py": "45ade9de4755f81624673807db2b16da6e5d2105c429c0193fe321cb5011aa6f",
    "geo/shapefile.py": "3e86b3e631a7854cfa54f1aed27ef22e8a473494d61ec935f8867bc17d9166b5",
    "geo/footpaths.py": "38caede2a81f09ffc4d45d3a74f13d55ae50651082f85d7f11f43738d8bca281",
    "geo/osm_pbf.py": "468a2d28e6ea116f1f21f392178fabd68822a2815efc1c1a8b33afe8aef9acea",
    "../data/geo/disagreements.csv": "e23edff5a150dfe2cb99347b442bfa0e4b5684849ce77e3f18a547e62e9c8a07",
}
PINNED_DATA = {
    "corine/clc2018_211_gb.json.gz": "059575ca1ec186e1d457707267a142bb18c8a93aa1e096e6b467c62800908e6b",
    "os_open_roads/raw/oproad_essh_gb.zip": "31f212316b4a3c11e923deab68d2c4208863533f0bfe45c224dc001e0b74eadf",
    "osm/footpaths-2026-12-01.tsv.gz": "d703b56d8701a85b53550786078304873a92e381e87824b7e9fc7c81320b9457",
    "proximity/gb_road_cells_1km.json.gz": "23de1f53267a5a7886fa6c87a21c8e5da1d6b151c6560d7bd50ad9913c1e9d4b",
}      # cache files (sha256 of the file; for .gz, of its contents)
TEST = "T-M2b"
KEEP = ("n", "real", "baseline", "ratio", "meets_effect", "fallback", "unmatched", "bearing_hits", "ratio_hits")


def _sha(path):
    h = hashlib.sha256()
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(bundle):
    for rel, sha in PINNED.items():
        if hashlib.sha256((SRC / rel).read_bytes()).hexdigest() != sha:
            raise RuntimeError(f"{rel} changed since registration")
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from analysis import alignments, proximity
    for rel, sha in PINNED_DATA.items():
        if _sha(proximity.CONTEXT / rel) != sha:
            raise RuntimeError(f"{rel} changed since registration")
    res = alignments.run(bundle, TEST, log=lambda m: None)    # print nothing from a holdout run
    if res.get("not_run"):
        return {"p": 1.0, "n": res["n"], "not_run": 1}
    out = {k: res[k] for k in KEEP if k in res}       # confirm.py keeps at most 12 numbers
    out["p"] = res["p"]
    out["min_ratio"] = alignments.EFFECT[TEST]       # the effect needs real >= min_ratio x baseline
    return out
