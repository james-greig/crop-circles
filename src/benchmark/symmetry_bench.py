"""Where should the mark for a symmetry (vectorise.SYM_ACCEPT) stand? Measures only; the tracer is not changed.

    python src/benchmark/symmetry_bench.py one <case> <condition> [--seed N] [--stage B] --out DIR
    python src/benchmark/symmetry_bench.py all [--jobs 4] [--seeds 1-4] [--conditions ...] [--cases a,b] [--stage B] --out DIR
    python src/benchmark/symmetry_bench.py chance [--count 200] --out FILE      # scores of designs strewn at random
    python src/benchmark/symmetry_bench.py report DIR [--chance FILE] [--csv FILE] [--md FILE]

One run photographs a design, corrects and traces it as a real one goes (run.stage_b), and keeps the symmetry scores of
the measured map. Then, for every mark in GRID, it works out which symmetry the tracer would take, and draws the tidied
layer once for each different answer. So one run tells what every mark would have given, on the same photo.

The mark is in two places in the tracer: the default argument of choose_symmetry, bound when the module loads, and
SYM_ACCEPT itself, read by band_symmetries. accept_at() sets both.

The designs are the suite, the harder set, the twins and extra() below, which has what the others lack: designs whose
true order is 2, 3 or 4, and designs with no symmetry at all. TRUTH says each one's order. How a mark is judged was
settled before any result: docs/notes/symmetry-threshold-2026-12.md. The runs of that note were made before the tracer held an
order to the best of all (2026-12-27); made again, they take the order that rule gives.
"""

import argparse
import contextlib
import csv
import json
import math
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import designs, render, run, score, twins  # noqa: E402
from benchmark.designs import OUTER, arc, case, circle, path, polar, polygon, ring  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

GRID = tuple(round(0.20 + 0.02 * i, 2) for i in range(31))          # 0.20 to 0.80
TODAY = 0.4
CONDITIONS = ("clean", "typical", "hard")
NEVER = range(101, 109)                                             # seeds kept for the last test of phase 3
WEIGHTS = {"false": 3, "low": 1, "refused": 1}


# ---------------------------------------------------------------- the mark

@contextlib.contextmanager
def accept_at(mark):
    """The tracer with another mark, in both places that hold it; put back afterwards."""
    was, defaults = vz.SYM_ACCEPT, vz.choose_symmetry.__defaults__
    if defaults != (was,):
        raise RuntimeError("choose_symmetry's defaults are no longer just SYM_ACCEPT: look at accept_at again")
    vz.SYM_ACCEPT, vz.choose_symmetry.__defaults__ = mark, (mark,)
    try:
        yield
    finally:
        vz.SYM_ACCEPT, vz.choose_symmetry.__defaults__ = was, defaults


# ---------------------------------------------------------------- the designs

def extra():
    """Designs whose true order is 2, 3 or 4, thin ones among them, and designs that match themselves at no turn. Made up,
    like the rest, and fixed before any was traced."""
    out = []

    def add(name, shapes):
        out.append(case(name, "symmetry", [ring(*OUTER)] + shapes, tags=["symmetry"]))

    def turned(n, points):
        return [[(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in points]
                for a in (2 * math.pi * k / n for k in range(n))]
    # -- a true order of 2
    add("two_arms", [circle(0, 0, 4.0)] + [arc(9.5, 12.0, a - 40, a + 130, *polar(8.0, a)) for a in (0, 180)])
    add("two_and_two", [circle(*polar(17.0, a), 5.0) for a in (20, 200)] + [circle(*polar(17.0, a), 3.0) for a in (100, 280)]
        + [circle(0, 0, 4.0)])
    add("two_thin", [path(p + p[:1], 0.5) for p in turned(2, [polar(6, 20), polar(25, -15), polar(22, 50)])])
    add("two_small_in_rings", [ring(23.0, 24.5), ring(8.0, 9.5)] + [circle(*polar(16.0, a), 2.0) for a in (35, 215)]
        + [circle(0, 0, 4.0)])
    add("bar_and_discs", [path([(-24, 0), (24, 0)], 2.0)] + [circle(x, 0, 5.0) for x in (-16, 16)] + [circle(0, 0, 6.0)])
    # -- 3 and 4
    add("three_arms", [circle(0, 0, 3.0)] + [arc(10.0, 11.4, a - 30, a + 120, *polar(8.0, a)) for a in (15, 135, 255)])
    add("three_thin", [path(p + p[:1], 0.5) for p in turned(3, [polar(7, 10), polar(25, -5), polar(20, 45)])])
    add("four_thin", [path(p, 0.5) for p in turned(4, [polar(5, 0), polar(26, 50), polar(14, 75)])])
    # -- none
    add("strewn_discs", [circle(*polar(r, a), s) for r, a, s in ((19, 10, 5.0), (12, 75, 2.5), (22, 120, 3.0), (9, 170, 4.0),
                                                                (20, 200, 2.0), (17, 255, 6.0), (4, 330, 1.8))])
    add("crescent", [circle(0, 0, 22.0), circle(5.0, 0, 16.0, "standing")])
    add("keyhole", [circle(-10, 2, 8.0), path([(-10, 2), (17, -5)], 1.5), circle(17, -5, 4.0)])
    add("spiral_discs", [circle(*polar(4.0 + 2.2 * k, 47 * k), 0.8 + 0.4 * k) for k in range(9)])
    add("strewn_paths", [path([polar(*p), polar(*q)], 0.6) for p, q in (((27, 5), (25, 70)), ((26, 100), (8, 190)), ((3, 20), (28, 230)),
                                                                        ((14, 300), (28, 340)), ((20, 140), (24, 200)),
                                                                        ((10, 60), (18, 350)))])
    add("half_fan", [circle(0, 0, 4.0)] + [path([polar(3.5, 27 * k + 8), polar(29.2, 27 * k + 8)], 1.0) for k in range(6)])
    sq = 4.4
    add("unlike_pair", [circle(17, 0, 5.0), polygon([(-17 - sq, -sq), (-17 + sq, -sq), (-17 + sq, sq), (-17 - sq, sq)]),
                        circle(0, 0, 5.0), circle(0, 13, 2.5)])
    add("nested_rings", [circle(2.5, 0, 24.0), circle(5.5, 0, 19.5, "standing"), circle(9.0, 0, 14.0), circle(12.0, 0, 9.0, "standing")])
    return out


ROUND = "round"
# {design: (layout order, exact order)}; 1 is none. ROUND: every order is true of it.
TRUTH = {
    "ring_5_discs": (5, 5), "ring_6_discs": (6, 6), "ring_8_discs": (8, 8), "extra_disc": (5, 1), "missing_disc": (6, 1),
    "small_disc": (6, 1), "moved_disc": (6, 1), "bit_ring": (8, 1), "hand_built_discs": (8, 1), "out_of_round": (6, 2),
    "concentric_rings": (ROUND, ROUND), "close_rings": (ROUND, ROUND), "thin_outer_ring": (6, 6), "spokes": (12, 12),
    "spokes_one_missing": (12, 1), "pinwheel": (6, 6), "star": (5, 5), "standing_islands": (7, 7), "flower": (6, 6),
    "pictogram": (1, 1),
    # the ragged edges (0.10 to 0.12 m) are taken as round
    "covered_disc": (5, 5), "gapped_rings": (7, 7), "two_in_six": (6, 2), "three_in_six": (6, 3), "two_in_eight": (8, 2),
    "loose_curves": (6, 1), "ring_aside": (6, 1), "strip_ring": (10, 10), "ragged_and_9_sides": (9, 9),
    "ragged_and_12_sides": (12, 12), "ragged_and_16_sides": (16, 16), "ragged_gap": (8, 8), "linking_arcs": (5, 5),
    "no_linking_arcs": (5, 5),
    "twin_band": (ROUND, ROUND), "twin_centre_10cm": (ROUND, 1), "twin_centre_20cm": (ROUND, 1), "twin_centre_30cm": (ROUND, 1),
    "twin_discs": (6, 6), "twin_radius_2pct": (6, 1), "twin_radius_3.5pct": (6, 1), "twin_radius_5pct": (6, 1),
    "twin_oval_10cm": (6, 1), "twin_oval_20cm": (6, 1), "twin_spokes": (12, 12), "twin_spoke_missing": (12, 1),
    "twin_spoke_1deg": (12, 1), "twin_spoke_3deg": (12, 1),
    "two_arms": (2, 2), "two_and_two": (2, 2), "two_thin": (2, 2), "two_small_in_rings": (2, 2), "bar_and_discs": (2, 2),
    "three_arms": (3, 3), "three_thin": (3, 3), "four_thin": (4, 4),
    "strewn_discs": (1, 1), "crescent": (1, 1), "keyhole": (1, 1), "spiral_discs": (1, 1), "strewn_paths": (1, 1),
    "half_fan": (1, 1), "unlike_pair": (1, 1), "nested_rings": (1, 1),
}


def cases():
    return {c["name"]: c for c in designs.library() + designs.harder() + twins.cases() + extra()}


def kind(name):
    """symmetric, mixed (an inner part repeats less often), flawed, none or round."""
    layout, exact = TRUTH[name]
    if layout == ROUND:
        return "round"
    if layout == 1:
        return "none"
    if name == "out_of_round":            # an oval build, which the correction is meant to undo
        return "symmetric"
    return "symmetric" if exact == layout else "flawed" if exact == 1 else "mixed"


def outcome(name, order):
    """What it means that the tracer takes this order: right, refused, low, false, or flaw averaged; for a round design
    round, or round refused; for a flawed one refused, flaw kept."""
    k = kind(name)
    layout, exact = TRUTH[name]
    if k == "round":
        return "round" if order > 1 else "round refused"
    if k == "none":
        return "false" if order > 1 else "right"
    if order <= 1:
        return "flaw kept" if k == "flawed" else "refused"
    if layout % order:
        return "false"
    if k == "flawed":
        return "flaw averaged" if order == layout else "low"
    return "right" if order == layout or (k == "mixed" and order == exact) else "low"


def turn_mismatch(c, n, ppm=8.0, half=32.0, edge=0.15):
    """The share of the design's flattened area, as laid out, that a turn by 360 / n moves by more than edge metres."""
    m = render.paint_design(c["design"]["shapes"], ppm, half).astype(np.float32)
    k = m.shape[0] / 2 - 0.5
    t = cv2.warpAffine(m, cv2.getRotationMatrix2D((k, k), 360 / n, 1.0), m.shape[::-1], flags=cv2.INTER_LINEAR)
    d = ((t >= 0.5) != (m >= 0.5)).astype(np.uint8)
    d = cv2.erode(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(edge * ppm)) + 1,) * 2))
    return float(d.sum() / max((m >= 0.5).sum(), 1))


# ---------------------------------------------------------------- one run

def _turns(flat, P, R, ppm):
    """The map's agreement with itself turned by 0, 1, 2 ... 359 degrees, as symmetry_scores has it but on its scale
    from chance (0) to perfect (1)."""
    F, disc = vz._disc_map(flat, P, R)
    sig = vz.SYM_BLUR_M * ppm * vz.SYM_PX / (2 * R)
    if sig > 0.3:
        F = cv2.GaussianBlur(F, (0, 0), sig)
    A = np.array([vz._agree(F, vz._turn(F, p), disc) for p in range(360)])
    base = float(np.median(A))
    return [round(float(v), 3) for v in (A - base) / max(1 - base, 1e-9)]


def answers(scores, flat, P, R, ppm, grid=GRID):
    """What the tracer takes at each mark of grid: [{"order", "rings": the order of each ring of the disc}], through the
    tracer's own functions."""
    found, out = {}, []
    for t in grid:
        with accept_at(t):
            sym = vz.choose_symmetry(scores)
            n = sym["order"]
            if n == 1:
                out.append({"order": 1, "rings": []})
                continue
            if n not in found:
                found[n] = vz.band_centres(flat, P, R, ppm, sym)
            out.append({"order": n, "rings": [s["order"] for s in vz.band_symmetries(flat, sym, found[n], ppm)]})
    return out


def trace_all(args, grid=GRID):
    """The measured trace, the map's scores, and the tidied trace for every different answer over grid:
    (measured, {"scores", "chance", "turns", "answers"}, [(answer, trace)]). args: vectorise's."""
    seen, kept = {}, {}
    real = {k: getattr(vz, k) for k in ("symmetry_centre", "symmetry_scores")}

    def once(name):
        def go(flat, *a):                      # the same map gives the same answer: worked out once
            key = (name, flat.tobytes(), *(tuple(map(float, np.atleast_1d(v))) for v in a))
            if key not in kept:
                kept[key] = real[name](flat, *a)
            if name == "symmetry_scores" and not seen:
                seen.update(flat=flat.copy(), P=a[0], R=a[1], ppm=a[2], scores=kept[key])
            return kept[key]
        return go
    with mock.patch.object(vz, "symmetry_centre", once("symmetry_centre")), \
            mock.patch.object(vz, "symmetry_scores", once("symmetry_scores")):
        measured = vz.vectorise(*args)
        ans = answers(seen["scores"], seen["flat"], seen["P"], seen["R"], seen["ppm"], grid)
        tidied = []
        for i, a in enumerate(ans):
            if a["order"] == 1 or any(a == b for b, _ in tidied):
                continue
            with accept_at(grid[i]):
                res = vz.vectorise(*args, idealise=True)
            if res["info"]["symmetry"]["order"] != a["order"]:
                raise RuntimeError("the trace did not take the symmetry worked out for its mark")
            tidied.append((a, res))
    s = seen["scores"]
    return measured, {"scores": {str(n): v for n, v in s["rotation"].items()}, "mirror": s["mirror"][1], "chance": s["chance"],
                      "turns": _turns(seen["flat"], seen["P"], seen["R"], seen["ppm"]), "answers": ans}, tidied


KEEP = ("iou", "recall", "precision", "invented_m2", "missed_m2", "probes_passed")


def judge(sc, shapes, to_trace, elems):
    s = score.score(sc, shapes, to_trace, elems)
    X, Y = render.ground_xy(sc["gppm"], sc["half"])
    got = score.found(score.trace_mask(shapes, X, Y, to_trace) > 0, elems, sc["gppm"])
    s = score.plain(dict({k: s[k] for k in KEEP}, probes=len(s["probes"]), **run.stray(sc, shapes, to_trace)))
    return dict(s, lost_shapes=sum(not ok for ok, _ in got), shapes_true=len(elems))


def run_one(name, cond, seed, out_dir, stage="B", grid=GRID):
    """One design photographed and traced; its scores, answers and drawings go to a file in out_dir."""
    if seed in NEVER:
        raise SystemExit("seeds 101 to 108 are kept for the last test")
    cv2.setNumThreads(1)
    c, t0 = cases()[name], time.time()
    out = {"case": name, "condition": cond, "seed": seed, "stage": stage, "kind": kind(name), "grid": list(grid)}

    got, real = {}, vz.vectorise

    def spy(*a, **k):
        with mock.patch.object(vz, "vectorise", real):
            got.update(zip(("measured", "sym", "tidied"), trace_all(a, grid)))
        return got["measured"]
    try:
        sc = render.scene(c, cond, seed)
        if stage == "A":
            with mock.patch.object(vz, "vectorise", spy):
                layers, _ = run.stage_a(sc, idealise=False)
        else:
            run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy):
                layers, _ = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        shapes, to = layers["measured"]
        elems = score.elements(c, sc["gppm"], sc["half"], c["build"])
        out.update(got["sym"], measured=judge(sc, shapes, to, elems))
        # every trace of the run is made on the same corrected image with the same rounding, so one way back to the ground
        A = got["measured"]["round_affine"]
        if any(r["round_affine"] != A for _, r in got["tidied"]):
            raise RuntimeError("the tidied trace was rounded otherwise than the measured one")
        out["tidied"] = [dict(a, **judge(sc, r["shapes"], to, elems)) for a, r in got["tidied"]]
        out["ok"] = True
    except (Exception, SystemExit) as e:   # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{stage}.{seed}.json").write_text(json.dumps(out) + "\n")
    return out


# ---------------------------------------------------------------- chance

def strewn(seed):
    """A ring with 4 to 12 things put down at random inside it: discs, or on every other seed thin straight paths."""
    rng = np.random.default_rng(1000 + seed)
    shapes = [ring(*OUTER)]
    for _ in range(int(rng.integers(4, 13))):
        a = polar(26.0 * math.sqrt(rng.uniform()), rng.uniform(0, 360))
        if seed % 2:
            b = polar(26.0 * math.sqrt(rng.uniform()), rng.uniform(0, 360))
            shapes.append(path([a, b], round(float(rng.uniform(0.4, 1.5)), 2)))
        else:
            shapes.append(circle(*a, float(min(rng.uniform(1.0, 6.0), 28.5 - math.hypot(*a)))))
    return case(f"strewn_{seed}", "symmetry", shapes, tags=["symmetry"])


def chance_one(seed, ppm=11.0, half=36.0):
    """The scores of a strewn design's own map, without a photo, its centre looked for as the tracer does."""
    cv2.setNumThreads(1)
    flat = render.paint_design(strewn(seed)["design"]["shapes"], ppm, half)
    C, R = (half * ppm - 0.5,) * 2, OUTER[1] * ppm
    s = vz.symmetry_scores(flat, vz.symmetry_centre(flat, C, R, ppm), R, ppm)
    return {"seed": seed, "chance": s["chance"], "scores": {str(n): v for n, v in s["rotation"].items()}}


def chance(count, out, jobs):
    import multiprocessing
    with multiprocessing.get_context("spawn").Pool(jobs) as pool:
        rs = pool.map(chance_one, range(1, count + 1), chunksize=2)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(rs) + "\n")


# ---------------------------------------------------------------- the report

def load(folder):
    return [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]


def answer(r, t, t2=None):
    """What the tracer takes in run r at mark t, or with a stricter mark t2 for two-fold alone."""
    a = r["answers"][r["grid"].index(t)]
    if t2 is not None and a["order"] == 2 and r["scores"]["2"] < t2:
        return {"order": 1, "rings": []}
    return a


def drawn(r, a):
    """The scores of the layer that would be drawn on answer a: the tidied one, or the measured one where there is none."""
    if a["order"] == 1:
        return r["measured"]
    return next(x for x in r["tidied"] if x["order"] == a["order"] and x["rings"] == a["rings"])


def at_mark(rs, t, t2=None, weights=WEIGHTS):
    """Everything about one mark over the runs rs."""
    got = [(r, answer(r, t, t2)) for r in rs]
    what = [outcome(r["case"], a["order"]) for r, a in got]
    ds = [drawn(r, a) for r, a in got]
    n = {k: what.count(k) for k in ("right", "refused", "low", "false", "flaw kept", "flaw averaged", "round", "round refused")}
    return dict(n, cost=sum(w * n[k] for k, w in weights.items()), tidied=sum(a["order"] > 1 for _, a in got),
                iou=round(sum(d["iou"] for d in ds) / len(ds), 4), stray_m2=round(sum(d["stray_m2"] for d in ds), 1),
                invented_m2=round(sum(d["invented_m2"] for d in ds), 1),
                lost_shapes=sum(d["lost_shapes"] for d in ds), probes_passed=sum(d["probes_passed"] for d in ds))


def passes(rs, new, now=(TODAY, None)):
    """The five rules of the note, but the last, for one pair of marks against another: {rule: (kept, figures)}."""
    a, b = at_mark(rs, *now), at_mark(rs, *new)
    seeds = sorted({r["seed"] for r in rs})
    by = [(at_mark([r for r in rs if r["seed"] == s], *now)["cost"], at_mark([r for r in rs if r["seed"] == s], *new)["cost"]) for s in seeds]
    price = lambda r, m: WEIGHTS.get(outcome(r["case"], answer(r, *m)["order"]), 0)  # noqa: E731
    better = sorted({r["case"] for r in rs if price(r, new) < price(r, now)})
    gain = a["cost"] - b["cost"]
    return {"cost": (gain >= 6 and gain >= 0.1 * a["cost"], f"{a['cost']} to {b['cost']}"),
            "each seed": (all(y <= x for x, y in by), ", ".join(f"{x} to {y}" for x, y in by)),
            "designs": (len(better) >= 3, ", ".join(better)),
            "drawing": (b["iou"] >= a["iou"] - 0.002 and b["stray_m2"] <= 1.05 * a["stray_m2"] and b["lost_shapes"] <= a["lost_shapes"],
                        f"iou {a['iou']} to {b['iou']}, stray {a['stray_m2']} to {b['stray_m2']} m2, lost {a['lost_shapes']} to {b['lost_shapes']}")}


def best_other(r):
    """The best score of an order that is not the design's (does not divide its layout order), and that order."""
    layout = TRUTH[r["case"]][0]
    if layout == ROUND:
        return None
    return max(((v, int(n)) for n, v in r["scores"].items() if layout % int(n)), default=None)


def _spread(v):
    v = sorted(v)
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]  # noqa: E731
    return f"{v[0]:.2f} | {q(0.5):.2f} | {q(0.95):.2f} | {v[-1]:.2f}" if v else "– | – | – | –"


def tables(rs, strewn_scores=()):
    """Markdown lines."""
    ok = [r for r in rs if r["ok"]]
    lines = [f"{len(ok)} runs of {len(rs)} gave a trace. Seeds {sorted({r['seed'] for r in rs})}.", "",
             "Cost: 3 for each false symmetry, 1 for each refused, 1 for each too low. Overlap, stray and lost shapes are of the layer that would "
             "be drawn.", "",
             "| Mark | Cost | Weight 1 | Weight 10 | False | Refused | Low | Right | Flaw averaged | Round tidied | Overlap | Stray m² | Lost shapes |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in ok[0]["grid"]:
        m = at_mark(ok, t)
        lines.append(f"| {t:.2f} | {m['cost']} | {m['false'] + m['low'] + m['refused']} | {10 * m['false'] + m['low'] + m['refused']} | {m['false']} "
                     f"| {m['refused']} | {m['low']} | {m['right']} | {m['flaw averaged']} | {m['round']} | {m['iou']:.4f} | {m['stray_m2']} | {m['lost_shapes']} |")
    lines += ["", "Scores of the design's own order, and the best score of any order it does not have.", "",
              "| Photos | Kind | Runs | True: lowest | middle | 95% | highest | Not true: lowest | middle | 95% | highest |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        for k in ("symmetric", "mixed", "flawed", "none"):
            q = [r for r in ok if r["condition"] == cond and r["kind"] == k]
            if q:
                true = [r["scores"][str(TRUTH[r["case"]][0])] for r in q] if k != "none" else []
                lines.append(f"| {cond} | {k} | {len(q)} | {_spread(true)} | {_spread([best_other(r)[0] for r in q])} |")
    lines += ["", "Chance: the overlap two unrelated turns of the design give (0 on the scale of the scores).", "",
              "| Kind | Lowest | middle | 95% | highest |", "|---|---|---|---|---|"]
    lines += [f"| {k} | {_spread([r['chance'] for r in ok if r['kind'] == k])} |" for k in ("symmetric", "mixed", "flawed", "none", "round")]
    if strewn_scores:
        lines += ["", f"Best score of {len(strewn_scores)} designs strewn at random, their own maps, no photo.", "",
                  "| Orders | Lowest | middle | 95% | highest | " + " | ".join(f"over {t}" for t in (0.2, 0.3, 0.4)) + " |", "|---|---|---|---|---|---|---|---|"]
        for name, ns in (("2", [2]), ("3", [3]), ("4", [4]), ("5 to 8", range(5, 9)), ("9 to 40", range(9, 41)), ("any", range(2, 41))):
            v = [max(s["scores"][str(n)] for n in ns) for s in strewn_scores]
            lines.append(f"| {name} | {_spread(v)} | " + " | ".join(str(sum(x >= t for x in v)) for t in (0.2, 0.3, 0.4)) + " |")
    return lines


SIDED = ("ragged_and_9_sides", "ragged_and_12_sides", "ragged_and_16_sides")      # close to round


def middle_best(cost):
    """The mark with the lowest cost, of {mark: cost}: the middle of the longest run of marks that tie."""
    low, runs = min(cost.values()), [[]]
    for t in sorted(cost):
        if cost[t] == low:
            runs[-1].append(t)
        elif runs[-1]:
            runs.append([])
    longest = max(runs, key=len)
    return longest[(len(longest) - 1) // 2]


def best_marks(rs):
    """(the best single mark, the best pair: a mark, and a stricter one for two-fold alone)"""
    grid = rs[0]["grid"]
    single = middle_best({t: at_mark(rs, t)["cost"] for t in grid})
    pairs = {(t, t2): at_mark(rs, t, t2)["cost"] for t in grid for t2 in grid if t2 > t}
    t = middle_best({t: min(c for (a, _), c in pairs.items() if a == t) for t in grid[:-1]})
    return single, (t, middle_best({b: c for (a, b), c in pairs.items() if a == t}))


def choice(rs, marks=()):
    """Markdown lines: the best marks, and the note's rules 1 to 4 for them and for any others given, as (mark, two-fold's own or None)."""
    single, pair = best_marks(rs)
    lines = ["", f"Lowest cost: one mark, {single:.2f}; with a stricter one for two-fold, {pair[0]:.2f} and {pair[1]:.2f}.", "",
             "| Against | Mark | Two-fold's own | Rule | Kept | Figures |", "|---|---|---|---|---|---|"]
    for now, new in [((TODAY, None), (single, None)), ((TODAY, None), pair), ((single, None), pair)] + [((TODAY, None), m) for m in marks]:
        say = lambda m: f"{m[0]:.2f}" + (f" and {m[1]:.2f}" if m[1] else "")  # noqa: E731
        for rule, (kept, figures) in passes(rs, new, now).items():
            lines.append(f"| {say(now)} | {new[0]:.2f} | {f'{new[1]:.2f}' if new[1] else '–'} | {rule} | {'yes' if kept else 'no'} | {figures} |")
    return lines


def wrong(rs, t, t2=None):
    """Markdown lines: every run that is false, refused or low at a mark."""
    lines = ["", f"Wrong at {t:.2f}" + (f" ({t2:.2f} for two-fold)" if t2 else "") + ".", "",
             "| Design | Photos | Seed | Layout | Taken | Outcome | Own score | Score of the order taken | Overlap measured | tidied |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rs:
        a = answer(r, t, t2)
        o, n = outcome(r["case"], a["order"]), TRUTH[r["case"]][0]
        if o in WEIGHTS:
            s = r["scores"]
            lines.append(f"| {r['case']} | {r['condition']} | {r['seed']} | {n} | {a['order']} | {o} | {s.get(str(n), '–')} | {s.get(str(a['order']), '–')} "
                         f"| {r['measured']['iou']:.3f} | {drawn(r, a)['iou']:.3f} |" if a["order"] > 1 else
                         f"| {r['case']} | {r['condition']} | {r['seed']} | {n} | none | {o} | {s.get(str(n), '–')} | – | {r['measured']['iou']:.3f} | – |")
    return lines


def near_best(scores, t=TODAY):
    """The order taken if one must score SYM_OVER_DIVISORS only of its own divisors, as in the tracer until 2026-12-27, and of the best
    order of all, as since (symmetry_rule_bench.py): (order taken then, order taken now)"""
    s, over = {int(n): v for n, v in scores.items()}, vz.SYM_OVER_DIVISORS
    ok = [n for n in s if s[n] >= t and s[n] >= over * max([s[d] for d in range(2, n) if n % d == 0 and d in s] + [0])]
    return max(ok, default=1), max((n for n in ok if s[n] >= over * max(s.values())), default=1)


def suggestion(rs):
    """Markdown lines: every design where near_best takes another order by the two rules."""
    n = {}
    for r in rs:
        was, now = near_best(r["scores"])
        if was != now:
            k = (r["case"], was, outcome(r["case"], was), now, outcome(r["case"], now))
            n[k] = n.get(k, 0) + 1
    return ["", "## If an order must score nearly as well as the best of all (in the tracer since 2026-12-27)", "",
            "| Design | Order by its own divisors | Outcome | By the best of all | Outcome | Runs |", "|---|---|---|---|---|---|"] + [
            "| " + " | ".join(map(str, k)) + f" | {v} |" for k, v in sorted(n.items())]


COLUMNS = ["case", "kind", "condition", "stage", "seed", "ok", "layout", "exact", "chance", "score_layout", "score_exact", "score_2", "score_3",
           "score_4", "best_other", "best_other_order", "order_at_0.4", "rings_at_0.4", "outcome_at_0.4", "orders", "measured_iou",
           "measured_stray_m2", "measured_lost", "tidied_iou", "tidied_stray_m2", "tidied_lost", "error"]


def row(r):
    """One run, for the results file. orders: the order taken from each mark up, as mark:order (rings' own orders)."""
    layout, exact = TRUTH[r["case"]]
    out = {k: r.get(k) for k in ("case", "kind", "condition", "stage", "seed", "ok", "error")}
    out.update(layout=layout, exact=exact)
    if not r["ok"]:
        return out
    a = answer(r, TODAY)
    say = lambda a: f"{a['order']}" + (f" ({'/'.join(map(str, a['rings']))})" if len(set(a["rings"])) > 1 else "")  # noqa: E731
    steps = [(t, say(b)) for t, b in zip(r["grid"], r["answers"])]
    other = best_other(r) or (None, None)
    out.update({"chance": r["chance"], "score_layout": r["scores"].get(str(layout)), "score_exact": r["scores"].get(str(exact)),
                "score_2": r["scores"]["2"], "score_3": r["scores"]["3"], "score_4": r["scores"]["4"], "best_other": other[0],
                "best_other_order": other[1], "order_at_0.4": a["order"], "rings_at_0.4": "/".join(map(str, a["rings"])),
                "outcome_at_0.4": outcome(r["case"], a["order"]),
                "orders": "; ".join(f"{t:.2f}: {s}" for i, (t, s) in enumerate(steps) if i == 0 or s != steps[i - 1][1])})
    for layer, s in (("measured", r["measured"]), ("tidied", drawn(r, a) if a["order"] > 1 else {})):
        out.update({f"{layer}_iou": s.get("iou"), f"{layer}_stray_m2": s.get("stray_m2"), f"{layer}_lost": s.get("lost_shapes")})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("case")
    one.add_argument("condition", choices=CONDITIONS)
    one.add_argument("--seed", type=int, default=1)
    al = sub.add_parser("all")
    al.add_argument("--jobs", type=int, default=4)
    al.add_argument("--seeds", type=run.seeds_arg, default=[1, 2, 3, 4])
    al.add_argument("--conditions", type=lambda t: t.split(","), default=list(CONDITIONS))
    al.add_argument("--cases", type=lambda t: t.split(","))
    for p in (one, al):
        p.add_argument("--stage", choices=("A", "B"), default="B", help="B: the whole pipeline; A: the tracer alone")
        p.add_argument("--out", required=True)
    ch = sub.add_parser("chance")
    ch.add_argument("--count", type=int, default=200)
    ch.add_argument("--jobs", type=int, default=4)
    ch.add_argument("--out", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--chance")
    rp.add_argument("--marks", type=lambda t: [(float(m.split("+")[0]), float(m.split("+")[1]) if "+" in m else None) for m in t.split(",")],
                    default=[], help="other marks to hold to the rules, as 0.5 or 0.4+0.6 (0.6 for two-fold alone)")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out), a.stage)
        print(json.dumps({k: r.get(k) for k in ("ok", "error", "seconds")}))
    elif a.command == "chance":
        chance(a.count, a.out, a.jobs)
    elif a.command == "all":
        if set(a.seeds) & set(NEVER):
            raise SystemExit("seeds 101 to 108 are kept for the last test")
        todo = [(c, k, s) for s in a.seeds for c in (a.cases or cases()) for k in a.conditions
                if not (Path(a.out) / f"{c}.{k}.{a.stage}.{s}.json").exists()]
        going = []
        while todo or going:
            while todo and len(going) < a.jobs:
                c, k, s = todo.pop(0)
                going.append(subprocess.Popen([sys.executable, __file__, "one", c, k, "--seed", str(s), "--stage", a.stage, "--out", a.out],
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            time.sleep(0.5)
            going = [p for p in going if p.poll() is None]
    else:
        rs = load(a.dir)
        ok = [r for r in rs if r["ok"]]
        md = tables(rs, json.loads(Path(a.chance).read_text()) if a.chance else ())
        md += ["", "## The choice"] + choice(ok, a.marks) + wrong(ok, TODAY)
        md += ["", "## Without the three many-sided rings"] + choice([r for r in ok if r["case"] not in SIDED], a.marks)
        md += ["", "## Without unlike_pair and the pictogram"] + choice([r for r in ok if r["case"] not in ("unlike_pair", "pictogram")], a.marks)
        md = "\n".join(md + suggestion(ok)) + "\n"
        if a.csv:
            with open(a.csv, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
                w.writeheader()
                w.writerows(row(r) for r in rs)
        if a.md:
            Path(a.md).write_text(md)
        print(md)


if __name__ == "__main__":
    main()
