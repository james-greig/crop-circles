"""T-M3a (solstice or equinox), as frozen in docs/hypotheses.md at tag prereg-2026-12-20.

Sample: formations with a day-precise date (appeared, else found) in the
Northern Hemisphere; near-duplicates count once (one per split group).
Statistic: number within 1 day of a solstice or equinox.
Baseline: dates drawn from each country's own season (smoothed over 15
days) and weekday pattern; exact Poisson-binomial p-value, one-sided: more than the baseline.
Counts only if the ratio to the baseline is at least 1.5 (or, for a
two-sided test, at most 1/1.5), and only after Benjamini-Hochberg at
q = 0.05 across all holdout results.

The code doing the work is pinned by hash: if datetest.py or astro.py
change, this test refuses to run rather than run different code.
"""

import hashlib
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
PINNED = {
    "analysis/datetest.py": "8ad274463b3aa7c1b25573d555f0153d928b1eb64e1218e6204f7e2812cbd748",
    "analysis/astro.py": "dd679106cb95e1bbe76a647ef8bce7951a1844c7d0d596daf5de88ded8afa527",
}
KIND = "solstice_equinox"
MIN_RATIO = 1.5


def run(bundle):
    for rel, sha in PINNED.items():
        if hashlib.sha256((SRC / rel).read_bytes()).hexdigest() != sha:
            raise RuntimeError(f"{rel} changed since registration")
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from analysis import datetest
    out = datetest.run(bundle, KIND)
    out["min_ratio"] = MIN_RATIO
    return out
