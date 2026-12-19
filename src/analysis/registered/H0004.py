"""T-M3a (eclipse), as frozen in docs/hypotheses.md at tag prereg-2026-12-20,
with the eclipse definition clarified in its change log on 2026-12-20.

Sample: formations with a day-precise date (appeared, else found) in the
Northern Hemisphere; near-duplicates count once (one per split group).
Statistic: number within 1 day of an eclipse: every solar and lunar
eclipse NASA lists 1901-2100, all types, by UTC day of greatest eclipse.
Baseline: dates drawn from each country's own season (smoothed over 15
days) and weekday pattern; exact Poisson-binomial p-value, one-sided.
Counts only if the ratio to the baseline is at least 1.5, and only after
Benjamini-Hochberg at q = 0.05 across all holdout results.

The code and the eclipse list are pinned by hash: if any changes, this
test refuses to run rather than run something different.
"""

import hashlib
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
REPO = SRC.parent
PINNED = {
    "src/analysis/eclipses.py": "15db25688109851c54206168deb6a5257964b61c35ce7d4cfb10c346179c982f",
    "src/analysis/datetest.py": "8ad274463b3aa7c1b25573d555f0153d928b1eb64e1218e6204f7e2812cbd748",
    "src/analysis/astro.py": "dd679106cb95e1bbe76a647ef8bce7951a1844c7d0d596daf5de88ded8afa527",
    "data/reference/eclipses.csv": "3ffc54ac51f68ec9eba5a5d139388f8068980fcc6d8fa40d7cb80f328b1834e9",
}
MIN_RATIO = 1.5


def run(bundle):
    for rel, sha in PINNED.items():
        if hashlib.sha256((REPO / rel).read_bytes()).hexdigest() != sha:
            raise RuntimeError(f"{rel} changed since registration")
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from analysis import eclipses
    out = eclipses.run(bundle, REPO / "data" / "reference" / "eclipses.csv")
    out["min_ratio"] = MIN_RATIO
    return out
