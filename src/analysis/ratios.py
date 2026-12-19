"""Do a design's radius (or area) ratios hit chosen constants more often than chance?

For each pair of distinct radii the ratio is compared, in log space, with a
set of targets. A ratio counts only if its own measurement error (from the
two radii's errors) is within the tolerance; otherwise it is unresolvable and
left out of both the count and the baseline.

The baseline is Monte Carlo: random designs with the same smallest and
largest radius and the same number of radii between them, drawn
log-uniformly, with the same errors, scored the same way. p is the share of random designs with at
least as many hits. Pairs within one design are not independent (a/b and
b/c fix a/c), which is why the baseline is simulated, not binomial.

Which set, measure and tolerance count as the test is fixed in
docs/hypotheses.md before results are seen; the rest are exploratory.
"""

import math
import random

PHI = (1 + 5 ** 0.5) / 2

# Octave-reduced sets: a ratio is divided by 2 until it is in [1, 2).
TARGET_SETS = {
    # Ratios of the just diatonic scale, as claimed by Gerald Hawkins; 1 stands for octaves.
    "diatonic": {"targets": {"1/1": 1, "9/8": 9 / 8, "5/4": 5 / 4, "4/3": 4 / 3, "3/2": 3 / 2,
                             "5/3": 5 / 3, "15/8": 15 / 8}, "octave": True},
    "small_integer": {"targets": {f"{p}/{q}": p / q for p in range(2, 7) for q in range(1, p)
                                  if math.gcd(p, q) == 1}, "octave": False},
    "constants": {"targets": {"phi": PHI, "pi": math.pi, "sqrt2": 2 ** 0.5, "sqrt3": 3 ** 0.5,
                              "sqrt5": 5 ** 0.5, "e": math.e}, "octave": False},
}
LN2 = math.log(2)


def _nearest(x, targets, octave):
    """(target name, log distance) for a log ratio x."""
    best = (None, math.inf)
    for name, t in targets.items():
        lt = math.log(t)
        if octave:
            d = abs((x - lt) % LN2)
            d = min(d, LN2 - d)
        else:
            d = abs(x - lt)
        if d < best[1]:
            best = (name, d)
    return best


def _pairs(radii, errs, power):
    """[(i, j, log ratio, log error)] for i < j, radii sorted ascending."""
    out = []
    for i in range(len(radii)):
        for j in range(i + 1, len(radii)):
            x = power * math.log(radii[j] / radii[i])
            e = power * math.hypot(errs[i] / radii[i], errs[j] / radii[j])
            out.append((i, j, x, e))
    return out


def _score(radii, errs, targets, octave, power, tol):
    hits, n = [], 0
    for i, j, x, e in _pairs(radii, errs, power):
        if e > tol or x <= 0:
            continue
        n += 1
        name, d = _nearest(x, targets, octave)
        if d <= tol:
            hits.append((i, j, name))
    return hits, n


def test(radii_errs, target_set="diatonic", measure="radius", tol=0.01, trials=2000, seed=0):
    """Score one design's distinct radii against a target set.

    radii_errs: [(r, err)] in metres, one per distinct radius.
    measure: "radius" compares r ratios, "area" compares r^2 ratios.
    tol: tolerance in log space (about the relative error allowed, 0.01 = 1%).
    Returns {n_ratios, n_resolvable, hits, expected, p, hit_list} or None
    with fewer than two radii.
    """
    pairs = sorted((r, e) for r, e in radii_errs if r > 0)
    if len(pairs) < 2:
        return None
    radii, errs = [r for r, _ in pairs], [e for _, e in pairs]
    spec = TARGET_SETS[target_set]
    power = 2 if measure == "area" else 1
    hits, n = _score(radii, errs, spec["targets"], spec["octave"], power, tol)

    rng = random.Random(seed)
    lo, hi = math.log(radii[0]), math.log(radii[-1])
    sims = []
    for _ in range(trials):
        rs = [radii[0]] + sorted(math.exp(rng.uniform(lo, hi)) for _ in radii[2:]) + [radii[-1]]
        h, _ = _score(rs, errs, spec["targets"], spec["octave"], power, tol)
        sims.append(len(h))
    k = len(hits)
    return {
        "n_ratios": len(radii) * (len(radii) - 1) // 2,
        "n_resolvable": n,
        "hits": k,
        "expected": sum(sims) / trials,
        "p": (1 + sum(s >= k for s in sims)) / (1 + trials),
        "hit_list": [(radii[i], radii[j], name) for i, j, name in hits],
    }
