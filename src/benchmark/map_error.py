"""Sets the map's stated error (geometry/boundaries.py, MAP_...) from synthetic photos, by the recipe of commit 3fad54b:
the five causes' weights fitted together (Student likelihood, 6 degrees of freedom; equal say to six groups of points: the
three thin designs together, and all the others, on clean, typical and hard photos), then all raised by the least common factor, in steps of 0.05, that puts at least 94% of the map's positions
within two stated errors on clean, typical and hard photos and on the thin paths of each.
The fit is that of the script first used (fit2.py, never committed), read back from the record of the session that wrote it.

    python src/benchmark/map_error.py collect PREPARED_DIR OUT_DIR --jobs 6      # photos as edge_bench.py prepares them
    python src/benchmark/map_error.py fit OUT_DIR --seeds 1-4
    python src/benchmark/map_error.py check OUT_DIR --seeds 15,16 --weights a,b,c,d,e [--old a,b,c,d,e]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark import edge_bench as eb, run as bench  # noqa: E402
from geometry import boundaries  # noqa: E402

DF = 6.0
THIN = ("thin_outer_ring", "spokes", "spokes_one_missing")     # the thin designs
EACH = 8000             # points drawn from each group, by a fixed random draw
LEAST_PCT, STEP = 94.0, 0.05
MARK_PCT, MARK_PADDED = 93.0, 2.5
CAUSES = ("steep", "shade", "grain", "narrow", "borrowed")
THIN_KIND = eb.KINDS.index("thin path")


def collect_one(job):
    path, out = job
    eb.open_seed(int(path.stem.split(".")[-1]))
    kept = eb.load(path)
    edges, info = boundaries.measure(kept["photo"], kept["map"], kept["about"]["H"], kept["about"]["lens"])
    look = info.pop("look")
    _, pool = eb.score(kept, edges)
    causes = np.concatenate([v["causes"] for v in look]) if look else np.zeros((0, 5))
    np.savez_compressed(out / f"{path.stem}.npz", causes=causes[pool["point"]], px=pool["map_px"], sd=pool["map_sd"], kind=pool["kind"])
    return path.stem


def pooled(folder, seeds):
    """Every scored point of the photos of those seeds: causes, error in px, and what it belongs to."""
    got = {k: [] for k in ("causes", "px", "sd", "kind", "cond", "design")}
    n = 0
    for p in sorted(Path(folder).glob("*.npz")):
        case, cond, seed = p.stem.split(".")
        if int(seed) not in seeds:
            continue
        z, n = np.load(p), n + 1
        ok = np.isfinite(z["px"]) & np.isfinite(z["causes"]).all(1)
        for k in ("causes", "px", "sd", "kind"):
            got[k].append(z[k][ok])
        got["cond"].append(np.full(ok.sum(), eb.CONDITIONS.index(cond)))
        got["design"].append(np.full(ok.sum(), case))
    return {k: np.concatenate(v) for k, v in got.items()}, n


def stated(causes, w):
    return np.sqrt(((causes * w) ** 2).sum(1) + boundaries.FLOOR_PX ** 2)


def draw(d):
    """The points the fit reads: EACH from each of the six groups, drawn with replacement."""
    rng = np.random.default_rng(0)
    group = d["cond"] * 2 + np.isin(d["design"], THIN)
    return np.concatenate([rng.choice(np.nonzero(group == g)[0], EACH) for g in np.unique(group)])


def fit(d):
    """(the five weights, the likelihood's cost)"""
    from scipy.optimize import minimize
    at = draw(d)
    causes, off = d["causes"][at] ** 2, d["px"][at] ** 2

    def cost(q):
        v = boundaries.FLOOR_PX ** 2 + causes @ np.exp(2 * q)
        return np.mean(0.5 * np.log(v) + (DF + 1) / 2 * np.log1p(off / v / DF))
    got = minimize(cost, np.full(len(CAUSES), -1.0), method="L-BFGS-B", bounds=[(-7, 3)] * len(CAUSES))
    return np.exp(got.x), float(got.fun)


def shares(d, w):
    """{group: (share within two stated errors, stated over real, points)}"""
    out, s = {}, stated(d["causes"], w)
    for i, c in enumerate(eb.CONDITIONS):
        for name, on in ((c, d["cond"] == i), (f"{c}, thin paths", (d["cond"] == i) & (d["kind"] == THIN_KIND))):
            if on.any():
                a = eb.spread(d["px"][on], s[on])
                out[name] = (a[1], a[3], int(on.sum()))
    return out


def factor(d, w):
    k = 1.0
    while min(v[0] for v in shares(d, w * k).values()) < LEAST_PCT:
        k = round(k + STEP, 2)
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("collect", "fit", "check"))
    ap.add_argument("dir")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--seeds", type=bench.seeds_arg, default=[1, 2, 3, 4])
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--weights")
    ap.add_argument("--old")
    a = ap.parse_args()
    if a.command == "collect":
        from concurrent.futures import ProcessPoolExecutor
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(a.jobs) as pool:
            print(sum(1 for _ in pool.map(collect_one, [(p, out) for p in sorted(Path(a.dir).glob("*.npz"))])), "photos")
        return
    d, n = pooled(a.dir, a.seeds)
    print(f"{n} photos, {len(d['px'])} points")
    if a.command == "fit":
        w, cost = fit(d)
        k = factor(d, w)
        print("fitted", dict(zip(CAUSES, w.round(3))), "cost", round(cost, 6), "raised by", k)
        sets = {"new": w * k}
    else:
        sets = {name: np.array([float(v) for v in t.split(",")]) for name, t in (("new", a.weights), ("old", a.old)) if t}
    for name, w in sets.items():
        got = shares(d, w)
        print(name, dict(zip(CAUSES, w.round(3))))
        for g, (within, over, m) in got.items():
            print(f"  {g}: {within:.1f}% within two, stated over real {over:.2f}, {m} points")
        print("  marks", "met" if all(v[0] >= MARK_PCT and v[1] <= MARK_PADDED for v in got.values()) else "MISSED")


if __name__ == "__main__":
    main()
