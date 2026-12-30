"""Are thin curved paths drawn as curves? The tracer as it was against the tracer that reads curves among the straight
pieces (vectorise.curved_paths), on the same corrected photos.

    python src/benchmark/curve_bench.py one CASE CONDITION SEED --out DIR
    python src/benchmark/curve_bench.py keys --seeds 310-319          the runs of these seeds, one a line
    python src/benchmark/curve_bench.py keys                          the check's runs, seeds 320-339
    python src/benchmark/curve_bench.py marks DIR
    python src/benchmark/curve_bench.py report DIR [--csv FILE]
    python src/benchmark/curve_bench.py keys --tidied                 the tidied layer's own check, seeds 380-399
    python src/benchmark/curve_bench.py one CASE CONDITION SEED --tidied --out DIR
    python src/benchmark/curve_bench.py tidy-marks DIR

Designs like the two real ones that went wrong (CC-2020-GB-0030: petals of two arcs crossing between two rings; CC-2021-GB-0009:
spiral arms), and others like them but straight, which must stay so. One run photographs a design, corrects and traces it as a real
one goes (run.stage_b), and draws the measured layer both ways, and the tidied one where there is one.
What had to hold was settled before the check was run: docs/notes/keep-curves-2026-12.md.
"""

import argparse
import csv
import json
import math
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

from benchmark import render, run, score  # noqa: E402
from benchmark.designs import OUTER, case, circle, path, polar, polygon, ring  # noqa: E402
from benchmark.held_drawings_bench import asked_once  # noqa: E402
from geometry import shapes as shp, vectorise as vz  # noqa: E402

CONDITIONS = ("clean", "typical", "hard", "rough")
WAYS = ("old", "new")
STEP_M = 0.25           # lines are walked in steps of this
NEAR_M = 0.30           # a drawn middle line follows a true one this near to it ...
TURN_DEG = 15.0         # ... and this nearly in its direction
COVER = 0.80            # drawn as one curve: arcs follow this share of what can be seen of it, ...
BREAK_M = 0.6           # ... with no break longer than this, ...
KINK_DEG = 8.0          # ... and nowhere turning more sharply than this from one arc to the next
ONE_CURVE = {"clean": 0.8, "typical": 0.8, "hard": 0.6, "rough": 0.0}       # mark 1: this share of the curves at least, and more than before
FAR_M = 1.0             # a true edge with nothing drawn near it counts as this far off


# ---------------------------------------------------------------- the designs

def band(P, width, fill="flat"):
    """A path of this width along the points P, drawn as an outline."""
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.hypot(*d.T)[:, None]
    return polygon([tuple(q) for q in np.r_[P + n * width / 2, (P - n * width / 2)[::-1]]], fill)


def _arc3(a, b, bow, n=160):
    """Points of the circle's arc from a to b whose middle lies bow metres to the left of the straight line."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.hypot(*(b - a))
    if abs(bow) < 1e-9:
        return a + np.linspace(0, 1, n)[:, None] * (b - a)
    u = (b - a) / L
    v = np.array([-u[1], u[0]])
    r = (L * L / 4 + bow * bow) / (2 * abs(bow))
    s = math.copysign(1, bow)
    c = (a + b) / 2 + v * (bow - s * r)
    h = 2 * math.atan2(2 * abs(bow), L)
    t = np.linspace(-h, h, n)
    return c + r * (np.sin(t)[:, None] * u + s * np.cos(t)[:, None] * v)


def _spiral(r0, r1, sweep, turn, power, n=240):
    """An arm from r0 to r1 round sweep degrees: its curvature changes all along it."""
    t = np.linspace(0, 1, n)
    return np.array([polar(r0 + (r1 - r0) * k ** power, turn + sweep * k) for k in t])


def cases():
    """{name: case}; case["lines"]: [{"P": middle line, "width", "curved"}], in the order of the thin shapes."""
    out = {}
    every = lambda n, turn=0.0: [turn + 360 * k / n for k in range(n)]  # noqa: E731

    def add(name, lines, others=(), disc=None):
        shapes = [ring(*OUTER)] + list(others) + [band(P, w) for P, w, _ in lines] + ([circle(0, 0, disc)] if disc else [])
        out[name] = dict(case(name, "thin curves", shapes, tags=["curves"]),
                         lines=[{"P": np.asarray(P), "width": w, "curved": c} for P, w, c in lines])

    def petals(n, turn, r_in, half, bow, w):
        """n petals, each of two lines from a point on the outer ring to the inner ring, half degrees to either side."""
        return [(_arc3(polar(29.3, a), polar(r_in, a + s * half), s * bow), w, abs(bow) > 0) for a in every(n, turn) for s in (1, -1)]
    # like CC-2020-GB-0030: neighbouring petals cross
    add("petals_8", petals(8, 11, 15.2, 40, -3.0, 1.0), [ring(14.5, 15.9)], 9.0)
    add("petals_6", petals(6, 3, 12.2, 48, -3.6, 0.7), [ring(11.6, 12.8)])
    add("petals_10", petals(10, 20, 17.4, 24, -1.4, 0.8), [ring(16.9, 17.9)], 6.0)
    # like CC-2021-GB-0009: arms winding out from a disc
    add("spiral_6", [(_spiral(5.5, 29.2, 165, a, 1.5), 0.8, True) for a in every(6, 8)], disc=6.0)
    add("spiral_4", [(_spiral(4.0, 29.2, 215, a, 1.2), 1.2, True) for a in every(4, 31)], disc=4.6)
    add("spiral_9", [(_spiral(9.0, 29.2, 80, a, 0.8), 0.6, True) for a in every(9, 17)], disc=9.6)
    # curves that bend one way and then the other, wide ones, meeting nothing but the disc and the ring
    s_line = [np.array([polar(r, 5 * math.sin(2 * math.pi * (r - 7) / 22) + a) for r in np.linspace(6.6, 29.2, 200)]) for a in every(5, 40)]
    add("bends_5", [(P, 0.9, True) for P in s_line], disc=7.0)
    add("wide_curves", [(_arc3(polar(7.4, a), polar(29.2, a + 35), 2.4), 1.5, True) for a in every(5, 12)], disc=8.0)
    # the same kinds of design with straight lines
    add("straight_petals", petals(8, 11, 15.2, 40, 0.0, 1.0), [ring(14.5, 15.9)], 9.0)
    add("straight_petals_thin", petals(10, 20, 17.4, 24, 0.0, 0.7), [ring(16.9, 17.9)], 6.0)
    # arms of straight pieces, 5 to 8 m long, with corners of 16 to 30 degrees: chains that really are chains
    arms = []
    for a in every(5, 25):
        C = [polar(r, a + b) for r, b in ((6.6, 0), (11.5, 32), (17.0, 55), (23.0, 70), (29.2, 80))]
        arms.append(np.concatenate([_arc3(p, q, 0.0, 40)[:-1] for p, q in zip(C, C[1:])] + [[C[-1]]]))
    add("cornered_arms", [(P, 0.9, False) for P in arms], disc=7.0)
    add("spokes_and_web", [(np.array([polar(8.0, a), polar(29.3, a)]), 0.7, False) for a in every(9, 5)]
        + [(np.array([polar(19.0, a), polar(19.0, a + 40)]), 0.9, False) for a in every(9, 5)], disc=8.6)
    for c in out.values():              # a straight line given by its ends is walked like the rest
        for q in c["lines"]:
            if len(q["P"]) == 2:
                q["P"] = _arc3(*q["P"], 0.0, 100)
    return out


CURVED = ("petals_8", "petals_6", "petals_10", "spiral_6", "spiral_4", "spiral_9", "bends_5", "wide_curves")
STRAIGHT = ("straight_petals", "straight_petals_thin", "cornered_arms", "spokes_and_web")


def keys(seeds):
    """Every seed takes three of the curved designs and one of the straight ones, in turn, on each kind of photo."""
    out = []
    for s in seeds:
        out += [(CURVED[(3 * s + j) % len(CURVED)], c, s) for c in CONDITIONS for j in range(3)] + [(STRAIGHT[s % 4], c, s) for c in CONDITIONS]
    return out


OLDER = ("suite", "harder", "meeting")      # the benchmark's own sets, to show harm


def check_runs(first=320):
    """Every run of the check, seeds 320 to 339 (or twenty from another first one): each seed takes one of the twelve designs on each kind of photo, in turn; and every design
    of the older sets on one kind of photo, in turn."""
    new, old = CURVED + STRAIGHT, [c["name"] for s in OLDER for c in run.CASE_SETS[s]()]
    return ([(new[(i + 3 * j + i // 12) % 12], c, first + i) for i in range(20) for j, c in enumerate(CONDITIONS)]
            + [(n, CONDITIONS[i % 4], first + i % 20) for i, n in enumerate(old)])


FAINT = ("loose_curves", "linking_arcs")    # designs with thin faint curves, which only thin_curves finds


def tidy_runs(first=380):
    """The runs of the tidied layer's check, twenty seeds from first: the twelve designs twice on hard and on rough photos, where false
    curves came, and once on a clean or typical one; the designs with faint curves three times on each kind."""
    new = CURVED + STRAIGHT
    return ([(n, c, first + (i + 7 * j + 3 * k) % 20) for k in range(2) for j, c in enumerate(("hard", "rough")) for i, n in enumerate(new)]
            + [(n, CONDITIONS[i % 2], first + (i + 5) % 20) for i, n in enumerate(new)]
            + [(n, c, first + (5 * i + 3 * j + 6 * k) % 20) for k in range(3) for i, n in enumerate(FAINT) for j, c in enumerate(CONDITIONS)])


# ---------------------------------------------------------------- scoring

def _walk(P, step=STEP_M):
    """Points along P, step apart, and the direction there."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    Q = np.stack([np.interp(t, s, P[:, k]) for k in (0, 1)], 1)
    d = np.gradient(Q, axis=0)
    return Q, d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]


def middles(shapes, to_trace):
    """The middle lines of a trace's thin flattened shapes, on the ground: [(kind, points, directions, bent)]."""
    out = []
    for s in shapes:
        if s.get("fill", "flat") != "flat":
            continue
        if s["type"] == "path":
            P, kind = np.array(s["points"], float), "path"
        elif s["type"] == "arc" and s["r_out"] - s["r_in"] <= 2.2:
            a = np.radians(s["a0"] + shp.sweep(s) * np.linspace(0, 1, max(3, int(shp.sweep(s)))))
            r = (s["r_in"] + s["r_out"]) / 2
            P, kind = np.array([s["cx"], s["cy"]]) + r * np.stack([np.cos(a), np.sin(a)], 1), "arc"
        else:
            continue
        out.append((kind, *_walk(score.to_ground(to_trace, _walk(P)[0]))))
    return out


def judge(sc, shapes, to_trace):
    """The scores of one trace: each true line, and what is drawn that is not there."""
    lines, got = sc["case"].get("lines", []), middles(shapes, to_trace)
    turn = math.cos(math.radians(TURN_DEG))
    true = [_walk(q["P"]) for q in lines]
    drawn = score._edges(score.trace_mask(shapes, *render.ground_xy(sc["gppm"], sc["half"]), to_trace) > 0)
    off = cv2.distanceTransform((~drawn).astype(np.uint8), cv2.DIST_L2, 5) / sc["gppm"]
    flat, hurt = sc["design_mask"] > 0, sc["damage_mask"] > 0

    def at(m, P):
        n = len(m)
        return m[np.clip(np.floor((sc["half"] - P[:, 1]) * sc["gppm"]).astype(int), 0, n - 1),
                 np.clip(np.floor((P[:, 0] + sc["half"]) * sc["gppm"]).astype(int), 0, n - 1)]
    out = {"lines": []}
    for q, (P, D) in zip(lines, true):
        N = np.stack([-D[:, 1], D[:, 0]], 1)
        # seen: standing crop on both sides
        see = np.all([~at(flat, P + k * (q["width"] / 2 + 0.25) * N) & ~at(hurt, P + k * (q["width"] / 2 + 0.25) * N) for k in (1, -1)], 0)
        on = {"arc": np.zeros(len(P), bool), "path": np.zeros(len(P), bool)}
        along = []                      # (where along the line it starts and ends, its directions there)
        for kind, G, E in got:
            d, i = cKDTree(G).query(P)
            hit = (d <= math.hypot(NEAR_M, STEP_M / 2)) & (np.abs((D * E[i]).sum(1)) >= turn)
            if hit.sum() * STEP_M < 1.0:
                continue
            on[kind] |= hit
            if kind == "arc":
                k = np.nonzero(hit)[0]
                along.append((k[0], k[-1], E[i[k[0]]] * np.sign((D[k[0]] * E[i[k[0]]]).sum()), E[i[k[-1]]] * np.sign((D[k[-1]] * E[i[k[-1]]]).sum())))
        along.sort(key=lambda v: v[0])
        inner = np.arange(len(P))
        missing = ~on["arc"] & see & (inner > 6) & (inner < len(P) - 7)       # the last 1.5 m at an end runs into something
        gap = max((len(g) for g in "".join("x" if m else "." for m in missing).split(".")), default=0) * STEP_M
        kink = max((math.degrees(math.acos(np.clip(float(a[3] @ b[2]), -1, 1))) for a, b in zip(along, along[1:])), default=0.0)
        cover = float(on["arc"][see].mean()) if see.any() else None
        e = np.concatenate([at(off, (P + k * q["width"] / 2 * N)[see]) for k in (1, -1)])
        out["lines"].append({"curved": q["curved"], "seen_m": float(see.sum() * STEP_M), "arc": cover,
                             "path": float(on["path"][see].mean()) if see.any() else None, "pieces": len(along), "gap": gap, "kink": kink,
                             "one": bool(cover is not None and cover >= COVER and gap <= BREAK_M and kink <= KINK_DEG),
                             "off": float(np.minimum(e, FAR_M).mean()) if len(e) else None})
    # arcs drawn where no true curve is: on nothing, or on a straight line
    r_ring = [(s["r_in"] + s["r_out"]) / 2 for s in sc["case"]["design"]["shapes"] if s["type"] == "ring"]
    # a design's own thin arcs are true curves too (loose_curves, linking_arcs: up to 0.45 m wide, in no list of lines)
    curves = [t for t, q in zip(true, lines) if q["curved"]] + [(G, E) for kind, G, E in middles(sc["case"]["design"]["shapes"], lambda x, y: (x, y)) if kind == "arc"]
    straight = [t for t, q in zip(true, lines) if not q["curved"]]
    false = {"nothing": 0.0, "straight": 0.0, "damage": 0.0}

    def near(G, E, those):
        ok = np.zeros(len(G), bool)
        for P, D in those:
            d, i = cKDTree(P).query(G)
            ok |= (d <= 0.45) & (np.abs((E * D[i]).sum(1)) >= turn)
        return ok
    for kind, G, E in got:
        if kind != "arc":
            continue
        good = near(G, E, curves) | np.any([np.abs(np.hypot(*G.T) - r) < 0.6 for r in r_ring], 0)
        st = ~good & near(G, E, straight)
        dm = ~good & ~st & at(hurt, G)
        good |= ~st & ~dm & at(flat, G)             # an end that runs on into a disc draws nothing that is not there
        for k, m in (("straight", st), ("damage", dm), ("nothing", ~good & ~st & ~dm)):
            false[k] += float(m.sum() * STEP_M)
    out["false_m"] = false
    return out


def others_found(sc, shapes, to_trace):
    """{shape's place in the design: found} for the rings and discs."""
    t = score.trace_mask(shapes, *render.ground_xy(sc["gppm"], sc["half"]), to_trace) > 0
    el = score.elements(sc["case"], sc["gppm"], sc["half"], sc["case"]["build"])
    return {i: ok for (i, _, _), (ok, _) in zip(el, score.found(t, el, sc["gppm"])) if sc["case"]["design"]["shapes"][i]["type"] in ("ring", "circle")}


def as_it_was():
    """Patches that draw the trace as it was: no curve is read among the straight pieces."""
    return {"curved_paths": lambda *a, **k: []}


TIDY_WAYS = ("old", "before", "new")


def trace_tidied(args):
    """{"tidied": {way: trace}}: as it was, as it is but for the repeats deciding together (before), and as it is. A way
    that would do nothing differently is given the other's trace."""
    circles, denied = asked_once(vz.find_circles), []
    real, read, any_curve = vz._denied, vz.curved_paths, []

    def spy(*a):
        denied.append(real(*a))
        return denied[-1]

    def seen(*a):
        got = read(*a)
        any_curve.extend(got)
        return got
    out = {}
    for way, p in (("new", {"_denied": spy, "curved_paths": seen}), ("before", {"_denied": lambda *a: False}), ("old", as_it_was())):
        first = out.get("new")
        if way != "new" and not (any(denied) or (way == "old" and any_curve)):
            out[way] = first
            continue
        with mock.patch.multiple(vz, find_circles=circles, **p):
            r = vz.vectorise(*args, idealise=True)
        if not r["info"]["symmetry"]["applied"]:
            return {}
        out[way] = r
    return {"tidied": out}


def trace_ways(args, ways=WAYS, tidied=True):
    """{layer: {way: trace}}. Where the new way finds no curve to draw it does nothing else differently (vectorise gives thin_paths the
    very map it did), so its trace stands for the old one too."""
    circles, spy = asked_once(vz.find_circles), []

    def draw(way, **k):
        real, spy[:] = vz.curved_paths, []

        def seen(*a):
            got = real(*a)
            spy.extend(got)
            return got
        with mock.patch.multiple(vz, find_circles=circles, **(as_it_was() if way == "old" else {"curved_paths": seen})):
            return vz.vectorise(*args, **k)
    out = {"measured": {}, "tidied": {}}
    for layer, k in (("measured", {}), ("tidied", {"idealise": True})):
        if layer == "tidied" and not (tidied and any(t["info"]["symmetry"]["order"] > 1 for t in out["measured"].values())):
            continue
        for way in sorted(ways):                     # new first
            if way == "old" and "new" in out[layer] and not spy:
                out[layer][way] = out[layer]["new"]
            else:
                r = draw(way, **k)
                if layer == "measured" or r["info"]["symmetry"]["applied"]:
                    out[layer][way] = r
    return out


def prepare(name, cond, seed, keep=None):
    """(scene, vectorise's arguments, ground -> trace metres before any rounding). keep: a folder the corrected photo is kept in."""
    sc, got, real = render.scene(cases().get(name) or run.case_named(name), cond, seed), {}, vz.vectorise
    f = Path(keep) / f"{name}.{cond}.{seed}.npz" if keep else None
    if f and f.exists():
        z = np.load(f, allow_pickle=True)
        args, chain = z["args"].item()["args"], z["args"].item()["chain"]
        return sc, args, chain

    def spy(*a, **k):
        got["args"] = a
        raise KeyboardInterrupt                     # the photo is corrected: no need to trace it here
    run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    shot, take, solve, recs = {}, render.photo, run.rectify.solve_photo, []

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)

    def solved(*a, **k):
        recs.append(solve(*a, **k))
        return recs[-1]
    with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "vectorise", spy), \
            mock.patch.object(render, "photo", photo), mock.patch.object(run.rectify, "solve_photo", solved):
        try:
            run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(seed), idealise=False)
        except KeyboardInterrupt:
            pass
    vz.vectorise = real
    chain = {"camera": shot["camera"], "H": recs[-1]["result"]["H"], "lens": recs[-1]["result"].get("lens")}
    if f:
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, args=np.array({"args": got["args"], "chain": chain}, dtype=object))
    return sc, got["args"], chain


def run_one(name, cond, seed, out_dir, keep=None, ways=WAYS, tidied=True, only_tidied=False):
    cv2.setNumThreads(1)
    t0, out = time.time(), {"case": name, "condition": cond, "seed": seed}
    try:
        sc, args, chain = prepare(name, cond, seed, keep)
        corrected = run._corrected(chain["camera"], chain["H"], chain["lens"])
        for layer, by in (trace_tidied(args) if only_tidied else trace_ways(args, ways, tidied)).items():
            out[layer] = {}
            for way, r in by.items():
                to = run._to_trace(corrected, args[1], r["round_affine"])
                s = score.score(sc, r["shapes"], to)
                out[layer][way] = dict(judge(sc, r["shapes"], to), others=others_found(sc, r["shapes"], to), curved_info=r["info"].get("curved_paths"),
                                       **{k: s[k] for k in ("iou", "recall", "invented_m2", "edge_med_m", "edge_p90_m")}, shapes=r["shapes"])
        out["ok"] = True
    except (Exception, SystemExit) as e:            # a run that fails is a result too
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    out["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(score.plain(out), default=float) + "\n")
    return out


# ---------------------------------------------------------------- the report

def tally(rs, layer, way):
    """{what: figure} over runs that have this layer both ways."""
    ts = [r[layer][way] for r in rs]
    ls = [q for t in ts for q in t["lines"] if q["seen_m"] >= 3.0]
    cu, st = [q for q in ls if q["curved"]], [q for q in ls if not q["curved"]]
    share = lambda v: f"{sum(v)} of {len(v)}" if v else "–"  # noqa: E731
    mean = lambda v: round(float(np.mean(v)), 4) if v else None  # noqa: E731
    return {"photos": len(ts), "curves drawn as one curve": share([q["one"] for q in cu]),
            "curves' length on arcs": mean([q["arc"] for q in cu]), "curves' length on straight paths": mean([q["path"] for q in cu]),
            "drawn from true edge, curves, m": mean([q["off"] for q in cu]), "drawn from true edge, straight lines, m": mean([q["off"] for q in st]),
            "straight lines' length on arcs": mean([q["arc"] for q in st]), "straight lines' length on straight paths": mean([q["path"] for q in st]),
            "false curve on nothing, m": round(sum(t["false_m"]["nothing"] for t in ts), 1),
            "false curve on straight lines, m": round(sum(t["false_m"]["straight"] for t in ts), 1),
            "false curve on damage, m": round(sum(t["false_m"]["damage"] for t in ts), 1),
            "rings and discs found": share([v for t in ts for v in t["others"].values()]),
            "overlap": mean([t["iou"] for t in ts]), "invented, m2": round(sum(t["invented_m2"] for t in ts), 1)}


def load(folder):
    rs = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]
    return [r for r in rs if r["ok"]], [r for r in rs if not r["ok"]]


def report(folder):
    rs, bad = load(folder)
    out = [f"{len(rs)} photos; {len(bad)} failed."]
    for layer in ("measured", "tidied"):
        for cond in (*CONDITIONS, "all"):
            q = [r for r in rs if cond in (r["condition"], "all") and set(r.get(layer, {})) == set(WAYS)]
            if not q:
                continue
            a, b = tally(q, layer, "old"), tally(q, layer, "new")
            out += ["", f"**{layer}, {cond}**", "", "| | old | new |", "|---|---|---|"] + [f"| {k} | {a[k]} | {b[k]} |" for k in a]
        out += [f"\n{layer} layer on one side only: {sum(len(r.get(layer, {})) == 1 for r in rs)}"]
    return out + [f"FAILED {r['case']} {r['condition']} {r['seed']}: {r['error']}" for r in bad]


def marks(folder):
    """The marks of docs/notes/keep-curves-2026-12.md, each with what it came to."""
    rs, bad = load(folder)
    own = [r for r in rs if r["case"] in CURVED + STRAIGHT]
    older = [r for r in rs if r["case"] not in CURVED + STRAIGHT]
    out = [f"{len(own)} photos of the new designs, {len(older)} of the older ones; {len(bad)} failed", "", "| Mark | Layer | Kept? | Result |", "|---|---|---|---|"]

    def say(mark, layer, ok, text):
        out.append(f"| {mark} | {layer} | {'yes' if ok else '**no**'} | {text} |")
    lines = lambda q, layer, way, curved: [v for r in q for v in r[layer][way]["lines"] if v["seen_m"] >= 3.0 and v["curved"] == curved  # noqa: E731
                                           and r["case"] != "wide_curves"]
    total = lambda q, layer, way: sum(sum(r[layer][way]["false_m"].values()) for r in q)  # noqa: E731
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")  # noqa: E731
    for layer in ("measured", "tidied"):
        both = lambda q: [r for r in q if set(r.get(layer, {})) == set(WAYS)]  # noqa: B023,E731
        mine, others = both(own), both(older)
        for cond in CONDITIONS:
            q = [r for r in mine if r["condition"] == cond]
            a, b = (lines(q, layer, w, True) for w in WAYS)
            if not a:
                continue
            n0, n1 = sum(v["one"] for v in a), sum(v["one"] for v in b)
            if layer == "measured":
                say(f"1 one curve, {cond}", layer, n1 / len(b) >= ONE_CURVE[cond] and n1 > n0, f"{n0} to {n1} of {len(b)} ({100 * n1 / len(b):.0f}%; {100 * ONE_CURVE[cond]:.0f}% asked)")
            d0, d1 = mean([v["off"] for v in a]), mean([v["off"] for v in b])
            say(f"2 distance from the true edge, {cond}", layer, d1 <= d0, f"{d0:.4f} to {d1:.4f} m")
            f0, f1 = total(q, layer, "old"), total(q, layer, "new")
            say(f"3 false curve, {cond}", layer, f1 <= f0, f"{f0:.1f} to {f1:.1f} m")
            o0, o1 = (mean([r[layer][w]["iou"] for r in q]) for w in WAYS)
            say(f"6 overlap, {cond}", layer, o1 >= o0, f"{o0:.4f} to {o1:.4f}")
        a, b = (lines(mine, layer, w, False) for w in WAYS)
        bent = sum(v["arc"] >= 0.2 and u["arc"] < 0.2 for u, v in zip(a, b))
        say("4 straight lines newly bent", layer, bent == 0, f"{bent} of {len(b)}")
        say("4 straight lines' length on straight paths", layer, mean([v["path"] for v in b]) >= mean([v["path"] for v in a]) - 0.005,
            f"{mean([v['path'] for v in a]):.4f} to {mean([v['path'] for v in b]):.4f}")
        for name, q in (("new designs", mine), ("older designs", others)):
            lost = [(r["case"], r["condition"], r["seed"]) for r in q for k, ok in r[layer]["old"]["others"].items() if ok and not r[layer]["new"]["others"][k]]
            say(f"5 rings and discs lost, {name}", layer, not lost, str(len(lost)) + "".join(f"; {' '.join(map(str, k))}" for k in lost))
        worse = [(r["case"], r["condition"], r["seed"], round(r[layer]["new"]["iou"] - r[layer]["old"]["iou"], 4)) for r in mine + others if r[layer]["new"]["iou"] < r[layer]["old"]["iou"] - 0.005]
        say("6 photos whose overlap falls by over 0.005", layer, len(worse) <= 0.02 * len(mine + others), f"{len(worse)} of {len(mine + others)}" + "".join(f"; {' '.join(map(str, k))}" for k in worse))
        o0, o1 = (mean([r[layer][w]["iou"] for r in others]) for w in WAYS)
        say("7 older designs, overlap", layer, o1 >= o0 - 0.0005, f"{o0:.4f} to {o1:.4f}")
        s0, s1 = (mean([r[layer][w]["recall"] for r in others]) for w in WAYS)
        say("7 older designs, shapes found", layer, s1 >= s0, f"{s0:.4f} to {s1:.4f}")
        i0, i1 = (sum(r[layer][w]["invented_m2"] for r in others) for w in WAYS)
        say("7 older designs, invented", layer, i1 <= i0, f"{i0:.1f} to {i1:.1f} m2")
        say("(older designs with a curve drawn)", layer, True, str(sum(bool(r[layer]["new"]["curved_info"]) for r in others)))
    return out + [f"FAILED {r['case']} {r['condition']} {r['seed']}: {r['error']}" for r in bad]


def tidy_marks(folder):
    """The marks of the tidied layer's check ("False curves in the tidied layer", docs/notes/keep-curves-2026-12.md)."""
    rs, bad = load(folder)
    none = [r for r in rs if not r.get("tidied")]
    rs = [r for r in rs if r.get("tidied")]
    out = [f"{len(rs)} photos with a tidied layer, {len(none)} without; {len(bad)} failed", "", "| Mark | Kept? | Main's tracer | Before | Now |", "|---|---|---|---|---|"]
    at = lambda q, f: [f([r["tidied"][w] for r in q]) for w in TIDY_WAYS]  # noqa: E731
    lines = lambda ts, curved: [v for t in ts for v in t["lines"] if v["seen_m"] >= 3.0 and v["curved"] == curved]  # noqa: E731

    def say(mark, ok, v, form="{}"):
        out.append(f"| {mark} | {'yes' if ok else '**no**'} | " + " | ".join(form.format(x) for x in v) + " |")
    for cond in CONDITIONS:
        q = [r for r in rs if r["condition"] == cond]
        if not q:
            continue
        v = at(q, lambda ts: round(sum(sum(t["false_m"].values()) for t in ts), 2))
        say(f"A false curve, {cond}, m", v[2] <= v[0], v)
        v = at(q, lambda ts: sum(x["one"] for x in lines(ts, True)))
        say(f"C curves drawn as one, {cond}, of {len(lines([r['tidied']['new'] for r in q], True))}", v[2] >= 0.98 * v[1], v)
        v = at(q, lambda ts: float(np.mean([t["iou"] for t in ts])))
        say(f"F overlap, {cond}", v[2] >= max(v[0], v[1]) - 0.0005, v, "{:.4f}")
    bent = [sum(b["arc"] >= 0.2 and a["arc"] < 0.2 for r in rs for a, b in zip(r["tidied"]["old"]["lines"], r["tidied"][w]["lines"]) if not a["curved"]) for w in TIDY_WAYS]
    say("B straight lines newly bent", bent[2] == 0, bent)
    q = [r for r in rs if r["case"] in FAINT]
    v = at(q, lambda ts: float(np.mean([t["recall"] for t in ts])))
    say("D shapes found, designs with faint curves", v[2] >= v[0], v, "{:.4f}")
    fell = [sum(r["tidied"][w]["iou"] < r["tidied"]["old"]["iou"] - 0.005 for r in q) for w in TIDY_WAYS]
    say("D their photos whose overlap falls by over 0.005", fell[2] == 0, fell)
    lost = [sum(ok and not r["tidied"][w]["others"][k] for r in rs for k, ok in r["tidied"]["old"]["others"].items()) for w in TIDY_WAYS]
    say("E rings and discs lost", lost[2] == 0, lost)
    out += ["", "Photos the mend changed:", ""]
    for r in rs:
        a, b = r["tidied"]["before"], r["tidied"]["new"]
        if a["shapes"] != b["shapes"]:
            out.append(f"- {r['case']} {r['condition']} {r['seed']}: false curve {sum(a['false_m'].values()):.2f} to {sum(b['false_m'].values()):.2f} m "
                       f"(main {sum(r['tidied']['old']['false_m'].values()):.2f}), overlap {a['iou']:.4f} to {b['iou']:.4f}, shapes found {a['recall']:.3f} to {b['recall']:.3f}")
    return out + [f"FAILED {r['case']} {r['condition']} {r['seed']}: {r['error']}" for r in bad]


def write_csv(folder, to):
    rs, bad = load(folder)
    rows = []
    for r in rs:
        for layer in ("measured", "tidied"):
            for way in r.get(layer, {}):
                rows.append({"case": r["case"], "condition": r["condition"], "seed": r["seed"], "layer": layer, "way": way, **tally([r], layer, way)})
    rows += [{"case": r["case"], "condition": r["condition"], "seed": r["seed"], "layer": "failed", "way": r["error"]} for r in bad]
    with open(to, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("one")
    p.add_argument("case")
    p.add_argument("condition", choices=CONDITIONS)
    p.add_argument("seed", type=int)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--keep", type=Path, help="keep the corrected photo here, and use it if it is there")
    p.add_argument("--ways", type=lambda t: tuple(t.split(",")), default=WAYS)
    p.add_argument("--measured", action="store_true", help="the measured layer only")
    p.add_argument("--tidied", action="store_true", help="the tidied layer only, also as it was before the repeats decided together")
    p = sub.add_parser("keys")
    p.add_argument("--tidied", action="store_true", help="the runs of the tidied layer's own check (tidy_runs)")
    p.add_argument("--seeds", type=run.seeds_arg, help="none: the check's own runs (check_runs)")
    p.add_argument("--check-from", type=int, help="the first of the check's twenty seeds (320, or 380 for the tidied layer's)")
    p = sub.add_parser("marks")
    p.add_argument("dir", type=Path)
    p = sub.add_parser("tidy-marks")
    p.add_argument("dir", type=Path)
    p = sub.add_parser("report")
    p.add_argument("dir", type=Path)
    p.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "one":
        r = run_one(a.case, a.condition, a.seed, a.out, a.keep, a.ways, not a.measured, a.tidied)
        print(a.case, a.condition, a.seed, f"{r['seconds']:.0f}s", "" if r["ok"] else r["error"], flush=True)
    elif a.cmd == "keys":
        print("\n".join(" ".join(map(str, k)) for k in (tidy_runs(a.check_from or 380) if a.tidied else keys(a.seeds) if a.seeds else check_runs(a.check_from or 320))))
    elif a.cmd == "tidy-marks":
        print("\n".join(tidy_marks(a.dir)))
    elif a.cmd == "marks":
        print("\n".join(marks(a.dir)))
    else:
        print("\n".join(report(a.dir)))
        if a.csv:
            write_csv(a.dir, a.csv)


if __name__ == "__main__":
    main()
