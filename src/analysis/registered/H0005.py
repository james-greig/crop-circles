"""T-A3 (formations are nearer public roads than random arable land), as frozen in docs/hypotheses.md and its change log of 2026-12-20.

Sample: UK formations located to 500 m or better, each split group once at its
member with the finest location precision (ties: lowest ID); formations listed
in data/geo/disagreements.csv or located outside Great Britain (OS Open Roads
mask) are left out as location errors.
Statistic: median distance to the nearest public road (OS Open Roads, every function but Restricted Local Access Road), searched to 3 km.
Baseline: 10,000 draws of random points on CORINE 2018 class 211 (arable)
land in Great Britain, matched to the formations per 10 km grid square (else
its 100 km square) and decade; the baseline is the median of the draws.
p: share of draws at least as small as the real statistic (one-sided).
Counts only if the real median is at most 0.8 x the baseline, and only after Benjamini-Hochberg at q = 0.05
across all holdout results.

The code and the external data are pinned by hash: if any changed, this test
refuses to run rather than run something else.
"""

import gzip
import hashlib
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
PINNED = {
    "analysis/proximity.py": "dd24dd187868e9f821d7d9aa38e9acd9d357ed793da829db045a91286295243e",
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
    "osm/sites-2026-12-01.json.gz": "e719340fd3e7e73553e709de3c7fdc436306dbe6336ec82b3fdbb3c5ef59335b",
    "proximity/gb_road_cells_1km.json.gz": "23de1f53267a5a7886fa6c87a21c8e5da1d6b151c6560d7bd50ad9913c1e9d4b",
}      # cache files (sha256 of the file; for .gz, of its contents)
TEST = "T-A3"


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
    from analysis import proximity
    for rel, sha in PINNED_DATA.items():
        if _sha(proximity.CONTEXT / rel) != sha:
            raise RuntimeError(f"{rel} changed since registration")
    out = proximity.run(bundle, TEST, log=lambda m: None)    # print nothing from a holdout run
    out["max_ratio"] = proximity.EFFECT[TEST]     # the effect needs real <= max_ratio x baseline
    return out
