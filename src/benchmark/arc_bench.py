"""Arcs that are not there, and how steady the tidied layer is: the tracer run on one corrected photo several times, every
disc it finds made 1-2 cm larger or smaller, and each arc it draws checked against the ground.

    python src/benchmark/arc_bench.py all --out DIR [--seeds 1-4] [--conditions typical,hard] [--set suite|thin|departures|twins|empty]
                                          [--cases a,b] [--nudges=-2,-1,0,1,2] [--jobs 4] [--code vectorise.py]
    python src/benchmark/arc_bench.py one <case> <condition> <seed> --out DIR [--nudges=...] [--code vectorise.py]
    python src/benchmark/arc_bench.py report DIR [--base DIR] [--csv FILE] [--md FILE]

Stage B of run.py (a camera photo, corrected, then traced), but the correction is worked out once and kept in the
private cache, as nothing in vectorise.py can change it: only the vectoriser runs again. --code runs another version of
vectorise.py on the same corrected photos, so old and new code see the same pixels.

A nudge (cm) is added to the radius of every disc small_discs and large_discs return, in both layers. A tracer whose
answer rests on the photo should answer the same but for those centimetres: the swing is the largest invented area
(score.py) less the smallest over a run's nudges, and the same for stray trace (run.stray, thin pieces included) and
false arcs.

An arc is false when under half of its middle line lies on (or within score.TOL_M of) the design's flattened crop. Where
it lies instead is given too: visitors' damage, wheel tracks, or bare standing crop. Each arc is also given by the step
that drew it: "ring" (ring_arcs), "thin" (thin_arcs), "curve" (thin_curves, or curve_copies in the tidied layer).
Whether true arcs are lost is seen in recall, lost_m2 and, for --set thin, the share of each feature shown.
"""

import argparse
import csv
import hashlib
import importlib.util
import inspect
import json
import math
import pickle
import subprocess
import sys
import tempfile
import time
import traceback
import zlib
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import render, run, score  # noqa: E402
from geometry import rectify, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

NUDGES_CM = (-2.0, -1.0, 0.0, 1.0, 2.0)
UPSTREAM = ("benchmark/designs.py", "benchmark/twins.py", "benchmark/render.py", "geometry/rectify.py",
            "geometry/homography.py", "geometry/camera.py", "geometry/tramlines.py", "geometry/wheeltracks.py",
            "geometry/ringedge.py", "geometry/cropmap.py", "geometry/trace.py")     # what a corrected photo depends on


class _Captured(Exception):
    pass


def inputs(case, cond, seed):
    """(scene, what the pipeline hands the vectoriser), from the cache where this code has worked it out before."""
    sc = render.scene(case, cond, seed)
    cam = render.camera(render.CONDITIONS[cond], sc["rng"])              # as render.photo does first (run.rescore)
    sc["to_photo"] = lambda X, Y: render.ground_to_photo(cam, X, Y)
    h = hashlib.sha256(json.dumps(case, sort_keys=True).encode())
    for p in UPSTREAM:
        h.update((SRC / p).read_bytes())
    keep = run.BENCH_ROOT / "arc_inputs" / f"{case['name']}.{cond}.{seed}.{h.hexdigest()[:12]}.pkl"
    if keep.exists():
        return sc, pickle.loads(keep.read_bytes())
    got = {}

    def capture(draft, image_path, idealise=True):
        got.update(draft=draft, image=Path(image_path).read_bytes())
        raise _Captured
    run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "revectorise", capture):
        fid = run.SUPPORTED_FID.format(seed % 10000)
        try:
            run.stage_b(render.scene(case, cond, seed), Path(tmp), fid)
        except _Captured:
            pass
        rec = json.loads((rectify.OUT_DIR / f"{fid}.json").read_text())
    got.update(H=rec["result"]["H"], lens=rec["result"].get("lens"), camera=cam,
               correction={k: rec["result"].get(k) for k in ("projective", "distance_error_pct", "constraints")})
    keep.parent.mkdir(parents=True, exist_ok=True)
    tmp = keep.with_suffix(f".{time.time_ns()}")
    tmp.write_bytes(pickle.dumps(got))
    tmp.replace(keep)
    return sc, got


def load_code(path):
    """Another version of vectorise.py, as a module of its own."""
    if not path:
        return vz
    spec = importlib.util.spec_from_file_location("vectorise_other", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# steps that come before the discs, or do not see them: worked out once and given again for the same arguments
SLOW = ("find_circles", "rings_off_centre", "thin_crop", "symmetry_centre", "symmetry_scores", "band_centres",
        "band_symmetries", "find_tracks", "ridge_map", "line_strength")


def rests_on(fn, seen=None):
    """What a function's answer rests on, as text: its own code, and that of every function and constant of its module it
    names, and theirs. Two versions of vectorise.py share an answer only where all of it is the same."""
    seen = {} if seen is None else seen
    names, todo = set(), [fn.__code__]
    while todo:
        code = todo.pop()
        names |= set(code.co_names)
        todo += [k for k in code.co_consts if hasattr(k, "co_names")]
    seen[fn.__name__] = inspect.getsource(fn)
    for n in names & set(fn.__globals__):
        v = fn.__globals__[n]
        if n in seen or inspect.ismodule(v):
            continue
        if inspect.isfunction(v) and v.__globals__ is fn.__globals__:
            rests_on(v, seen)
        else:
            seen[n] = inspect.getsource(v) if inspect.isfunction(v) else repr(v)
    return seen


def remembered(fn, store):
    """fn, a function of its arguments alone, not worked out twice for the same ones (arrays compared by content), here or
    in another run: answers are kept in the folder store. find_circles also adds to the list given as rings: what it added
    is remembered with the answer."""
    base = hashlib.sha256(json.dumps([fn.__name__, rests_on(fn), np.__version__, cv2.__version__], sort_keys=True).encode())
    for p in ("geometry/trace.py", "geometry/construct.py", "geometry/shapes.py"):
        base.update((SRC / p).read_bytes())

    def go(*a, **k):
        rings = k.get("rings")
        key = base.copy()
        for q in (*a, *sorted((n, v) for n, v in k.items() if n != "rings"), rings is None):
            for v in q if isinstance(q, tuple) else (q,):
                key.update(f"{v.shape}{v.dtype}".encode() + np.ascontiguousarray(v).tobytes() if isinstance(v, np.ndarray)
                           else pickle.dumps(v))
        p = store / f"{fn.__name__}.{key.hexdigest()[:32]}"
        if p.exists():
            out, more = pickle.loads(zlib.decompress(p.read_bytes()))
        else:
            more = None if rings is None else []
            out = fn(*a, **(k if rings is None else dict(k, rings=more)))
            tmp = p.with_name(f"{p.name}.{time.time_ns()}")
            tmp.write_bytes(zlib.compress(pickle.dumps((out, more)), 1))
            tmp.replace(p)
        if rings is not None:
            rings += more
        return out
    return go


def nudged(find, cm):
    """A disc search whose discs all come out cm centimetres larger."""
    def go(flat, painted, ppm, *a, **k):
        return [(x, y, r + cm / 100 * ppm) for x, y, r in find(flat, painted, ppm, *a, **k)]
    return go


def arcs(sc, shapes, to_trace, info):
    """[{step, length, r, width, sweep, on, where}] for each arc: on, the share of its middle line on the design's
    flattened crop; where, what most of the rest lies on."""
    gppm, half = sc["gppm"], sc["half"]
    k = 2 * int(round(score.TOL_M * gppm)) + 1
    near = cv2.dilate(sc["design_mask"], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    damage = cv2.dilate(sc["damage_mask"], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    track = render.track_mask(sc["tramlines"], gppm, half)
    # vectorise() writes a design's arcs in this order (the later steps only move other shapes, or change arcs in place)
    steps = ["ring"] * info.get("ring_arcs", 0) + ["thin"] * info.get("thin_arcs", 0)
    out = []
    for i, s in enumerate(q for q in shapes if q["type"] == "arc"):
        r, sw = (s["r_in"] + s["r_out"]) / 2, (s["a1"] - s["a0"]) % 360 or 360.0
        a = np.radians(np.linspace(s["a0"], s["a0"] + sw, max(5, int(r * math.radians(sw) / 0.2))))
        G = score.to_ground(to_trace, np.stack([s["cx"] + r * np.cos(a), s["cy"] + r * np.sin(a)], 1))
        ii = np.clip(np.floor((half - G[:, 1]) * gppm).astype(int), 0, near.shape[0] - 1)
        jj = np.clip(np.floor((G[:, 0] + half) * gppm).astype(int), 0, near.shape[1] - 1)
        on, off = near[ii, jj], ~near[ii, jj]
        shares = {"damage": (damage[ii, jj] & off).mean(), "track": (track[ii, jj] & off & ~damage[ii, jj]).mean()}
        shares["bare"] = off.mean() - sum(shares.values())
        out.append({"step": steps[i] if i < len(steps) else "curve", "length": round(r * math.radians(sw), 2),
                    "r": round(r, 2), "width": round(s["r_out"] - s["r_in"], 3), "sweep": round(sw, 1),
                    "from_middle": round(float(np.median(np.hypot(*G.T))), 1),
                    "at": [round(float(v), 1) for v in G[len(G) // 2]],
                    "on": round(float(on.mean()), 2), "where": max(shares, key=shares.get)})
    return out


def false(q):
    return q["on"] < 0.5


def trace_once(sc, got, code, cm, full=False):
    """({layer: scores}, the run as run.py would write it or None) of the corrected photo traced with every disc cm
    centimetres larger."""
    d = got["draft"]
    bgr = cv2.imdecode(np.frombuffer(got["image"], np.uint8), cv2.IMREAD_COLOR)
    f = trace.frame(dict(d, work=dict(d["work"], round_affine=None)))
    args = (bgr, f, (d["work"].get("colour_map") or {}).get("weights_rgb"), code.outer_ring(d["design"]),
            d["design"].get("tramlines", []))
    with mock.patch.object(code, "small_discs", nudged(code.small_discs, cm)), \
            mock.patch.object(code, "large_discs", nudged(code.large_discs, cm)):
        res = {"measured": code.vectorise(*args)}
        if res["measured"]["info"]["symmetry"]["order"] > 1:
            res["idealised"] = code.vectorise(*args, idealise=True)
    wk = d["work"]
    frame = {"cx": wk["centre_px"][0], "cy": wk["centre_px"][1], "s": wk["scale_from_corrected"],
             "work": wk.get("px_per_m", trace.WORK)}
    ground = run._corrected(got["camera"], got["H"], got["lens"])
    # both layers are read in the frame of the last one traced, as revectorise keeps one frame for a trace
    last = list(res.values())[-1]
    A = last["round_affine"]
    layers = {k: (r["shapes"], run._to_trace(ground, frame, A)) for k, r in res.items()}
    whole = None
    if full:
        info = {"symmetry": last["info"]["symmetry"], "out_of_round_pct": last["info"].get("out_of_round_pct"),
                "correction": got["correction"],
                "traced": {"layers": {k: r["shapes"] for k, r in res.items()}, "frame": frame, "A": A, "H": got["H"],
                           "lens": got["lens"]}}
        whole = {"info": info, "layers": run.score_layers(sc, layers, info)}
    out = {}
    for layer, (shapes, to) in layers.items():
        s = whole["layers"][layer] if full else dict(score.score(sc, shapes, to, sc["elements"]), **run.stray(sc, shapes, to))
        info = res[layer]["info"]
        out[layer] = dict({k: s[k] for k in ("shapes", "recall", "iou", "invented_m2", "missed_m2", "damage_traced_m2",
                                             "stray_m2", "stray_on_tracks_m2", "damage_m2", "lost_m2")},
                          arcs=arcs(sc, shapes, to, info), symmetry=info["symmetry"]["order"],
                          curves={k: info.get(k) for k in ("ring_arcs", "thin_arcs", "curves", "curves_seen", "curves_copied")})
    return out, whole


def run_one(name, cond, seed, out_dir, nudges=NUDGES_CM, code=None):
    """One design, condition and seed: its nudged traces to out_dir, and the trace with no nudge, scored in full, to
    out_dir/run as run.py writes it (run.py report reads that folder)."""
    t0, case = time.time(), run.case_named(name)
    res = {"case": name, "condition": cond, "seed": seed, "nudges": {}}
    whole = {"case": name, "family": case["family"], "tags": case["tags"], "condition": cond, "stage": "B", "seed": seed}
    try:
        code, store = load_code(code), run.BENCH_ROOT / "arc_steps"
        store.mkdir(parents=True, exist_ok=True)
        with mock.patch.object(render, "track_mask", remembered(render.track_mask, store)):
            sc, got = inputs(case, cond, seed)
            sc["elements"] = None if "empty" in case["tags"] else score.elements(case, sc["gppm"], sc["half"], case["build"])
            with mock.patch.multiple(code, **{n: remembered(getattr(code, n), store) for n in SLOW}):
                for cm in nudges:
                    res["nudges"][f"{cm:g}"], w = trace_once(sc, got, code, cm, full=cm == 0)
                    whole.update(w or {})
        res["ok"] = whole["ok"] = True
    except (Exception, SystemExit) as e:
        for r in (res, whole):
            r.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    res["seconds"] = whole["seconds"] = round(time.time() - t0, 1)
    (out_dir / "run").mkdir(parents=True, exist_ok=True)
    (out_dir / "run" / f"{name}.{cond}.B.{seed}.json").write_text(json.dumps(score.plain(whole)) + "\n")
    (out_dir / f"{name}.{cond}.{seed}.json").write_text(json.dumps(score.plain(res)) + "\n")
    return res


def run_all(out_dir, todo, nudges, code, jobs):
    todo = [t for t in todo if not (out_dir / f"{t[0]}.{t[1]}.{t[2]}.json").exists()]
    procs, n, said = [], len(todo), None
    while todo or procs:
        while todo and len(procs) < jobs:
            name, cond, seed = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "one", name, cond, str(seed), "--out", str(out_dir),
                                           "--nudges=" + ",".join(f"{v:g}" for v in nudges)] + (["--code", code] if code else [])))
        time.sleep(0.5)
        procs = [p for p in procs if p.poll() is None]
        if (done := n - len(todo) - len(procs)) != said:
            print(f"{done} of {n} done", flush=True)
            said = done


# ---------------------------------------------------------------- report

ROW = ["case", "condition", "seed", "nudge_cm", "layer", "shapes", "recall", "iou", "invented_m2", "stray_m2", "lost_m2",
       "damage_traced_m2", "arcs", "false_arcs", "false_ring", "false_thin", "false_curve", "false_on_damage",
       "false_on_tracks", "false_on_bare", "false_length_m", "true_length_m", "symmetry"]


def rows(out_dir):
    out = []
    for p in sorted(Path(out_dir).glob("*.json")):
        r = json.loads(p.read_text())
        for cm, layers in r["nudges"].items() if r["ok"] else []:
            for layer, s in layers.items():
                bad = [q for q in s["arcs"] if false(q)]
                out.append(dict({k: s[k] for k in ROW if k in s}, case=r["case"], condition=r["condition"], seed=r["seed"],
                                nudge_cm=float(cm), layer=layer, arcs=len(s["arcs"]), false_arcs=len(bad),
                                **{f"false_{k}": sum(q["step"] == k for q in bad) for k in ("ring", "thin", "curve")},
                                **{f"false_on_{n}": sum(q["where"] == k for q in bad)
                                   for n, k in (("damage", "damage"), ("tracks", "track"), ("bare", "bare"))},
                                false_length_m=round(sum(q["length"] for q in bad), 1),
                                true_length_m=round(sum(q["length"] for q in s["arcs"] if not false(q)), 1)))
    return out


def swings(rs):
    """{(case, condition, seed, layer): {what: largest less smallest over the nudges}}"""
    by = {}
    for r in rs:
        by.setdefault((r["case"], r["condition"], r["seed"], r["layer"]), []).append(r)
    return {k: {w: max(r[w] for r in v) - min(r[w] for r in v) for w in ("invented_m2", "stray_m2", "false_arcs", "arcs")}
            for k, v in by.items() if len(v) > 1}


def table(sets):
    """Markdown: one line for each condition, layer and named set of rows."""
    lines = ["| Condition | Layer | Code | Runs | Runs with a false arc | False arcs (ring, thin, curve) | on damage, tracks, bare | "
             "False m | True arcs, m | Recall | Overlap | Invented m², mean | Stray m², mean | Lost m², mean | "
             "Swing of invented m²: mean (largest) | runs over 1 m² | Swing of stray m²: mean (largest) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for cond in render.CONDITIONS:
        for layer in ("measured", "idealised"):
            for name, rs in sets.items():
                at0 = [r for r in rs if r["condition"] == cond and r["layer"] == layer and r["nudge_cm"] == 0]
                if not at0:
                    continue
                tot = lambda k: sum(r[k] for r in at0)  # noqa: E731
                mean = lambda k: tot(k) / len(at0)  # noqa: E731
                sw = [v for k, v in swings(rs).items() if k[1] == cond and k[3] == layer]
                both = lambda k: f"{sum(v[k] for v in sw) / len(sw):.2f} ({max(v[k] for v in sw):.1f})" if sw else "–"  # noqa: E731
                lines.append(f"| {cond} | {layer} | {name} | {len(at0)} | {sum(r['false_arcs'] > 0 for r in at0)} | {tot('false_arcs')} "
                             f"({tot('false_ring')}, {tot('false_thin')}, {tot('false_curve')}) | {tot('false_on_damage')}, "
                             f"{tot('false_on_tracks')}, {tot('false_on_bare')} | {tot('false_length_m'):.0f} | {tot('true_length_m'):.0f} "
                             f"| {mean('recall'):.4f} | {mean('iou'):.4f} | {mean('invented_m2'):.2f} | {mean('stray_m2'):.2f} "
                             f"| {mean('lost_m2'):.2f} | {both('invented_m2')} | "
                             f"{sum(v['invented_m2'] > 1 for v in sw)} | {both('stray_m2')} |")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    nudge_list = lambda t: [float(v) for v in t.split(",")]  # noqa: E731
    one, al, rp = sub.add_parser("one"), sub.add_parser("all"), sub.add_parser("report")
    one.add_argument("case")
    one.add_argument("condition", choices=list(render.CONDITIONS))
    one.add_argument("seed", type=int)
    al.add_argument("--seeds", type=run.seeds_arg, default=[1, 2])
    al.add_argument("--conditions", type=lambda t: t.split(","), default=list(render.CONDITIONS))
    al.add_argument("--set", choices=list(run.CASE_SETS), default="suite")
    al.add_argument("--cases", type=lambda t: t.split(","))
    al.add_argument("--jobs", type=int, default=4)
    for p in (one, al):
        p.add_argument("--out", required=True)
        p.add_argument("--nudges", type=nudge_list, default=list(NUDGES_CM))
        p.add_argument("--code", help="another version of vectorise.py to run instead of this checkout's")
    rp.add_argument("dir")
    rp.add_argument("--base", help="the same runs with the old code, to set beside them")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.case, a.condition, a.seed, Path(a.out), a.nudges, a.code)
        if not r["ok"]:
            print(f"\n{a.case} {a.condition} {a.seed}: {r['error']}")
    elif a.command == "all":
        todo = [(c["name"], cond, s) for s in a.seeds for c in run.CASE_SETS[a.set]() for cond in a.conditions
                if not a.cases or c["name"] in a.cases]
        run_all(Path(a.out), todo, a.nudges, a.code, a.jobs)
    else:
        rs = rows(a.dir)
        if a.csv:
            with open(a.csv, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=ROW, extrasaction="ignore", lineterminator="\n")
                w.writeheader()
                w.writerows(rs)
        md = "\n".join(table(dict({"old": rows(a.base)} if a.base else {}, **{"new" if a.base else "–": rs}))) + "\n"
        if a.md:
            Path(a.md).write_text(md)
        print(md)


if __name__ == "__main__":
    main()
