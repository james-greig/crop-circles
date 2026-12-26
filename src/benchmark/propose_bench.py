"""Score the proposers (src/geometry/propose.py) on the benchmark's synthetic photos: step 3 of docs/phase-3-plan.md.

    python src/benchmark/propose_bench.py all [--set suite,twins,departures,empty,thin] [--seeds 1-4] [--conditions hard]
                                              [--jobs 3] --out DIR
    python src/benchmark/propose_bench.py one <case> <condition> <seed> --out DIR
    python src/benchmark/propose_bench.py report DIR --csv DIR2/proposers-DATE    # writes -runs, -edges, -missed, -twins .csv

A proposal is only a place for the joint fit to start, so what is asked is whether each true edge has one close enough.
Everything is compared on the ground: proposals are carried there through the correction the pipeline worked out, as
run.py carries traces.

  a true edge   a side of a shape as built (a ring has two, a path two, an arc four), where it can be seen: flattened crop
                on one side of it and standing on the other, the design's other shapes and damage counted. Under
                EDGE_MIN_M of it to be seen, it is not counted. A shape's round ends are not counted
  close enough  the proposal lies within CLOSE_M of COVER of the edge that can be seen, facing the same way, and at least
                ALONG of its own length lies along that edge. Its kind must be right: a circle or arc for a round edge,
                a line for a straight one (either for a path built bowed). Free curves are counted apart ("or a free
                curve"): the map's outline passes near everything the map shows, so it would flatter the rest
  true shape    proposed when every edge of it that can be seen is
  by chance     with this many proposals some lie near anything, so each true edge is also moved MOVED_M sideways, to where
                there is none (if it lands on another true edge it is left out), and looked for there in the same way
  not built     a spoke left out of a flawed twin is looked for where its neat twin has it: it should not be there

A photo's inputs are what today's tracer would be given (capture). They are kept in the private cache, as they take most
of the time. Seeds 101-108 are refused: they are for the final score (2.7).
"""

import argparse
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
from scipy.spatial import cKDTree  # noqa: E402

from benchmark import designs, render, run, score, twins  # noqa: E402
from geometry import propose, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

INPUTS = run.BENCH_ROOT / "propose_inputs"
CONDS = ("clean", "typical", "hard")
SEEDS = range(1, 11)       # 2.7: settings are tuned on these; 101-108 are run once, at the end of phase 3

CLOSE_M = 0.30             # under half the narrowest path of the suite (0.6 m), so one side is not taken for the other
COVER = 0.80
ALONG = 0.50
FACING = 0.7
EDGE_MIN_M = 1.0
STEP_M = 0.25
SIDE_M = 0.15              # how far either side of an edge the ground is read to say whether it can be seen
CORNER_DEG = 20.0          # an outline turning this much at a point has a corner there
MOVED_M = 1.5
NEARBY_M = 0.5             # a proposal is on damage, or a wheel track, if half of it lies this close to one


# ---------------------------------------------------------------- the photos

def stage_of(name):
    return "A" if name == "empty_field" else "B"


def capture(sc):
    """What today's detectors are given for a scene, made by the pipeline itself up to the point where vectorise() would
    be called: {image, frame, weights, ring, tramlines, H, lens}. An empty field stops the pipeline (no ring where one is
    marked), so there it is the exact overhead picture, as in stage A."""
    if stage_of(sc["case"]["name"]) == "A":
        ov = render.overhead(sc)
        ring_m, centre = run.ring_of(sc["case"])
        f, tram = run.about(ov["frame"], centre, ov["tramlines"])
        return {"image": ov["image"], "frame": f, "weights": None, "ring": ring_m, "tramlines": tram, "H": None, "lens": None}
    got, shot = {}, {}

    def keep(draft, path, idealise=True):
        got.update(image=cv2.imread(str(path)), frame=trace.frame(draft), ring=vz.outer_ring(draft["design"]),
                   weights=(draft["work"].get("colour_map") or {}).get("weights_rgb"),
                   tramlines=draft["design"].get("tramlines", []))
        return {}

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)
    take = render.photo
    run.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    # the older line tracer also runs before vectorise(), which takes from it only the marked ring and the tramlines. Its
    # searches for areas, paths and curves take most of its time and are skipped, so a tramline is given as it was marked
    # and not as that tracer drew it again; its wheel tracks are looked for in the photo either way (find_tracks)
    with tempfile.TemporaryDirectory(dir=str(run.BENCH_ROOT)) as tmp, mock.patch.object(vz, "revectorise", keep), \
            mock.patch.object(render, "photo", photo), mock.patch.object(trace, "find_areas", lambda *a: ([], None, None)), \
            mock.patch.object(trace, "candidates_from", lambda *a, **k: []), mock.patch.object(trace, "find_curves", lambda *a: []):
        info = run.stage_b(sc, Path(tmp), run.SUPPORTED_FID.format(sc["seed"] % 10000))[1]
    cam = {k: np.asarray(v).tolist() for k, v in shot["camera"].items()}
    return dict(got, H=info["traced"]["H"], lens=info["traced"]["lens"], camera=cam)


def inputs(name, cond, seed):
    """capture() for a scene, and its true masks, from the private cache if they are there."""
    if seed not in SEEDS:
        raise SystemExit(f"seed {seed}: only {SEEDS[0]}-{SEEDS[-1]} are for tuning (docs/phase-3-plan.md, 2.7)")
    path = INPUTS / f"{name}.{cond}.{seed}.npz"
    if not path.exists():
        sc = render.scene(run.case_named(name), cond, seed)
        got = capture(sc)
        image = got.pop("image")
        INPUTS.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, image=image, meta=json.dumps(score.plain(got)), n=sc["design_mask"].shape[0],
                            design=np.packbits(sc["design_mask"].astype(bool)), damage=np.packbits(sc["damage_mask"].astype(bool)),
                            tracks=np.array([[*p, *u] for p, u in sc["tramlines"]], float))
        tmp.rename(path)
    z = np.load(path)
    n = int(z["n"])
    bits = lambda k: np.unpackbits(z[k])[:n * n].reshape(n, n).astype(bool)  # noqa: E731
    return dict(json.loads(str(z["meta"])), image=z["image"], design=bits("design"), damage=bits("damage"), tracks=z["tracks"])


def to_trace(got, name):
    """ground m -> metres in the frame the proposals are in."""
    if stage_of(name) == "A":
        x, y = run.ring_of(run.case_named(name))[1]
        return lambda X, Y: (np.asarray(X, float) - x, np.asarray(Y, float) - y)
    cam = {k: np.array(v) if k in ("H", "centre") else v for k, v in got["camera"].items()}
    return run._to_trace(run._corrected(cam, got["H"], got["lens"]), got["frame"], None)


# ---------------------------------------------------------------- the truth, edge by edge

def _spaced(P, closed=False):
    """(points, unit directions) every STEP_M or so along a polyline."""
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    d = np.hypot(*np.diff(Q, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = max(2, int(math.ceil(s[-1] / STEP_M)))
    t = (np.arange(n) + 0.5) / n * s[-1]
    k = np.clip(np.searchsorted(s, t, side="right") - 1, 0, len(d) - 1)
    u = np.diff(Q, axis=0)[k] / np.maximum(d[k], 1e-12)[:, None]
    return Q[k] + (t - s[k])[:, None] * u, u


def _band(v, cuts, unit="m"):
    for c in cuts:
        if v < c:
            return f"under {c:g} {unit}"
    return f"{cuts[-1]:g} {unit} or more"


def shape_edges(s):
    """[{kind, size, P, N}] of a shape as laid out: P points along each side, N the way into its flattened crop."""
    out, flat = [], s.get("fill", "flat") == "flat"

    def round_edge(kind, r, inwards, a0=0.0, sweep=360.0, what=""):
        P, _ = _spaced(render._round(s["cx"], s["cy"], r, a0, sweep), closed=sweep >= 360)
        u = (P - [s["cx"], s["cy"]]) / np.hypot(*(P - [s["cx"], s["cy"]]).T)[:, None]
        out.append({"kind": kind, "size": f"{what}radius {_band(r, (3, 10))}", "P": P, "N": -u if inwards else u})

    def straight(p, q, n, size, kind="line"):
        P, _ = _spaced([p, q])
        out.append({"kind": kind, "size": size, "P": P, "N": np.tile(n, (len(P), 1))})
    if s["type"] == "circle":
        round_edge("circle", s["r"], flat)
    elif s["type"] == "ring":
        what = f"ring {_band(s['r_out'] - s['r_in'], (0.8, 1.2))} wide, "
        round_edge("circle", s["r_out"], True, what=what)
        round_edge("circle", s["r_in"], False, what=what)
    elif s["type"] == "arc":
        sw = (s["a1"] - s["a0"]) % 360
        w = s["r_out"] - s["r_in"]
        what = f"band {_band(w, (0.5, 1.0))} wide, " if w < 1.5 else "band 4 m wide, "
        round_edge("arc", s["r_out"], True, s["a0"], sw, what)
        round_edge("arc", s["r_in"], False, s["a0"], sw, what)
        if w >= EDGE_MIN_M:
            for a, turn in ((s["a0"], 1), (s["a1"], -1)):
                t = np.array(designs.polar(1.0, a))
                c = np.array([s["cx"], s["cy"]])
                straight(c + s["r_in"] * t, c + s["r_out"] * t, turn * np.array([-t[1], t[0]]), "end of a band")
    elif s["type"] == "path":
        for p, q in zip(np.array(s["points"], float), np.array(s["points"][1:], float)):
            u = (q - p) / np.hypot(*(q - p))
            n = np.array([-u[1], u[0]])
            for k in (1, -1):
                straight(p + k * n * s["width"] / 2, q + k * n * s["width"] / 2, -k * n, f"path {s['width']:g} m wide")
    else:
        P = np.array(s["points"], float)
        area = 0.5 * float((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum())
        d = np.roll(P, -1, 0) - P
        a = np.arctan2(d[:, 1], d[:, 0])
        turn = np.abs((a - np.roll(a, 1) + math.pi) % (2 * math.pi) - math.pi)
        corners = np.nonzero(turn > math.radians(CORNER_DEG))[0]
        side = (1 if area > 0 else -1) * (1 if flat else -1)

        def run_of(Q, kind, size, closed=False):
            X, u = _spaced(Q, closed)
            out.append({"kind": kind, "size": size, "P": X, "N": side * np.stack([-u[:, 1], u[:, 0]], 1)})
        if not len(corners):
            run_of(P, "circle", f"built off true, radius {_band(math.sqrt(abs(area) / math.pi), (3, 10))}", True)
        lengths = []
        for i, j in zip(corners, np.r_[corners[1:], corners[:1] + len(P)]):
            Q = P[np.arange(i, j + 1) % len(P)]
            lengths.append((float(np.hypot(*np.diff(Q, axis=0).T).sum()), Q))
        width = min((length for length, _ in lengths), default=0.0)
        for length, Q in lengths:
            bent = len(Q) > 2
            if len(corners) == 4 and width < 2.0:              # a path drawn as an outline: its two ends are its width
                if length > 2 * width:
                    run_of(Q, "bowed line" if bent else "line", f"path {width:.1g} m wide")
            else:
                run_of(Q, "line", "side of an area")
    return out


def true_edges(case, design, damage, gppm, half):
    """Every side of every shape, as built, with which of its points can be seen."""
    B = np.eye(2) if case["build"] is None else np.array(case["build"], float)
    seen_flat = design | damage

    def at(P):
        i, j = np.floor((half - P[:, 1]) * gppm).astype(int), np.floor((P[:, 0] + half) * gppm).astype(int)
        return seen_flat[np.clip(i, 0, len(seen_flat) - 1), np.clip(j, 0, len(seen_flat) - 1)]
    out = []
    for k, s in enumerate(case["design"]["shapes"]):
        width = s["width"] if s["type"] == "path" else s["r_out"] - s["r_in"] if s["type"] in ("arc", "ring") else 9.0
        for e in shape_edges(s):
            P, N = e["P"] @ B.T, e["N"] @ np.linalg.inv(B)
            N = N / np.hypot(*N.T)[:, None]
            step = float(np.median(np.hypot(*np.diff(P, axis=0).T)))
            deep = min(SIDE_M, 0.4 * width)
            see = at(P + deep * N) & ~at(P - SIDE_M * N)
            if see.sum() * step >= EDGE_MIN_M:
                out.append({"shape": k, "type": s["type"], "kind": e["kind"], "size": e["size"], "P": P, "N": N, "see": see,
                            "length_m": round(len(P) * step, 2), "seen_m": round(float(see.sum()) * step, 2)})
    return out


# ---------------------------------------------------------------- comparing

RIGHT_KIND = {"circle": ("circle", "arc"), "arc": ("circle", "arc"), "line": ("line",), "bowed line": ("line", "arc")}


def carried(doc, go):
    """Each proposal's points and facing on the ground."""
    out = []
    for p in doc["proposals"]:
        X, N = propose.points_along(p, STEP_M)
        out.append((X, N))
    if not out:
        return []
    n = np.cumsum([0] + [len(X) for X, _ in out])
    X, N = np.concatenate([q[0] for q in out]), np.concatenate([q[1] for q in out])
    G = score.to_ground(go, X)
    M = score.to_ground(go, X + 0.05 * N) - G
    M /= np.maximum(np.hypot(*M.T), 1e-12)[:, None]
    return [(G[a:b], M[a:b]) for a, b in zip(n, n[1:])]


def compare(edges, lines, close=CLOSE_M):
    """{(edge, proposal): (share of the edge that can be seen that the proposal follows, share of the proposal along the
    edge, median distance)} for pairs that touch at all."""
    out = {}
    if not edges or not lines:
        return out
    n = np.cumsum([0] + [len(e["P"]) for e in edges])
    P, N = np.concatenate([e["P"] for e in edges]), np.concatenate([e["N"] for e in edges])
    trees = [cKDTree(e["P"]) for e in edges]
    for j, (X, M) in enumerate(lines):
        # a proposal is walked at STEP_M, so the nearest of its points can be half a step along: the distance is across it
        d, i = cKDTree(X).query(P, distance_upper_bound=math.hypot(close, STEP_M))
        ok = np.isfinite(d)
        i = np.where(ok, i, 0)
        across = np.abs(((P - X[i]) * M[i]).sum(1))
        ok &= (across <= close) & ((N * M[i]).sum(1) >= FACING)
        for k, e in enumerate(edges):
            on = ok[n[k]:n[k + 1]] & e["see"]
            if not on.any():
                continue
            dd, ii = trees[k].query(X, distance_upper_bound=math.hypot(close, STEP_M))
            got = np.isfinite(dd)
            ii = np.where(got, ii, 0)
            got &= (np.abs(((X - e["P"][ii]) * e["N"][ii]).sum(1)) <= close) & ((M * e["N"][ii]).sum(1) >= FACING)
            out[k, j] = (float(on.sum() / e["see"].sum()), float(got.mean()), float(np.median(across[n[k]:n[k + 1]][on])))
    return out


def near_mask(mask, gppm, reach):
    return cv2.distanceTransform((~mask).astype(np.uint8), cv2.DIST_L2, 5) <= reach * gppm


def where(lines, edges, damage, tracks, gppm, half):
    """What lies under each proposal: "design" (half of it within NEARBY_M of a true edge), else "damage", "wheel track" or
    "nothing"."""
    P = np.concatenate([e["P"] for e in edges]) if edges else np.zeros((0, 2))
    tree = cKDTree(P) if len(P) else None
    m = damage.astype(np.uint8)
    rim = (m - cv2.erode(m, np.ones((3, 3), np.uint8))).astype(bool)
    near = near_mask(rim, gppm, NEARBY_M) if rim.any() else None
    out = []
    for X, _ in lines:
        if tree is not None and np.isfinite(tree.query(X, distance_upper_bound=NEARBY_M)[0]).mean() >= 0.5:
            out.append("design")
            continue
        i = np.clip(np.floor((half - X[:, 1]) * gppm).astype(int), 0, len(damage) - 1)
        j = np.clip(np.floor((X[:, 0] + half) * gppm).astype(int), 0, len(damage) - 1)
        if near is not None and near[i, j].mean() >= 0.5:
            out.append("damage")
            continue
        on = np.zeros(len(X), bool)
        for px, py, ux, uy in tracks:
            d = (X[:, 0] - px) * -uy + (X[:, 1] - py) * ux
            on |= np.abs(np.abs(d) - render.GAUGE_M / 2) < render.TRACK_M / 2 + 0.3
        out.append("wheel track" if on.mean() >= 0.5 else "nothing")
    return out


# ---------------------------------------------------------------- why an edge has no proposal

def _sheen(case, k):
    """How a straight path catches the light (render.ground_image): 1 laid brightest, -1 laid away from it; or None."""
    s = case["design"]["shapes"][k]
    if s["type"] != "path":
        return None
    (x0, y0), (x1, y1) = s["points"][0], s["points"][-1]
    return math.cos(2 * (math.atan2(y1 - y0, x1 - x0) - 0.6))


def why_missed(e, k, pairs, lk, go, tracks, doc, damage, gppm, half, case, cond):
    """What is known about a true edge with no close proposal, and the first cause that applies."""
    G = e["P"][e["see"]]
    N = e["N"][e["see"]]
    to = lambda Q: np.stack(go(Q[:, 0], Q[:, 1]), 1)  # noqa: E731
    Q = lk.to_px(to(G))
    M = lk.to_px(to(G + 0.05 * N)) - Q
    M /= np.maximum(np.hypot(*M.T), 1e-9)[:, None]
    shows = np.zeros(len(G), bool)
    if lk.tree is not None:
        d, i = lk.tree.query(Q, k=8, distance_upper_bound=CLOSE_M * lk.ppm)
        for c in range(8):
            ok = np.isfinite(d[:, c])
            shows |= ok & ((lk.N[np.where(ok, i[:, c], 0)] * M).sum(1) >= FACING)
    track = np.zeros(len(G), bool)
    for px, py, ux, uy in tracks:
        a = (G[:, 0] - px) * -uy + (G[:, 1] - py) * ux
        track |= np.abs(np.abs(a) - render.GAUGE_M / 2) < render.TRACK_M / 2 + 0.1
    # the photo's own step across the edge, in the noise of its pixels
    at = lambda off: cv2.remap(cv2.GaussianBlur(lk.bright, (0, 0), 0.7), *[(Q + off * lk.ppm * M)[:, a].astype(np.float32).reshape(-1, 1)
                                                                          for a in (0, 1)], cv2.INTER_LINEAR).ravel()  # noqa: E731
    step = float(np.median(at(0.25) - at(-0.35)))
    kinds = RIGHT_KIND[e["kind"]]
    best = max(((c, a, j) for (q, j), (c, a, _) in pairs.items() if q == k and doc["proposals"][j]["kind"] in kinds and a >= ALONG),
               default=(0.0, 0.0, None))
    any_ = max((c for (q, j), (c, a, _) in pairs.items() if q == k and doc["proposals"][j]["kind"] in kinds), default=0.0)
    i = np.clip(np.floor((half - G[:, 1]) * gppm).astype(int), 0, len(damage) - 1)
    j = np.clip(np.floor((G[:, 0] + half) * gppm).astype(int), 0, len(damage) - 1)
    hurt = float(near_mask(damage, gppm, NEARBY_M)[i, j].mean()) if damage.any() else 0.0
    sheen = _sheen(case, e["shape"])
    share, tr = float(shows.mean()), float(track.mean())
    i, j = (np.clip(np.round(Q[:, a]).astype(int), 0, lk.inside.shape[1 - a] - 1) for a in (1, 0))
    if lk.inside[i, j].mean() < 0.5:
        why = "outside the area looked at"
    elif tr >= 0.3:
        why = "runs along a wheel track"
    elif hurt >= 0.3:
        why = "damage beside it"
    elif share < 0.5 and sheen is not None and sheen < -0.5:
        why = "thin, laid away from the light: the map loses it"
    elif share < 0.5:
        why = "the map does not show it"
    elif share < COVER:
        why = "the map shows it in part"
    elif any_ >= COVER:
        why = "only longer proposals follow it"
    else:
        why = "the map shows it, but every proposal follows too little of it"
    return {"why": why, "map_shows": round(share, 2), "on_track": round(tr, 2), "by_damage": round(hurt, 2),
            "photo_step": round(step, 1), "sheen": None if sheen is None else round(sheen, 2), "best_cover": round(best[0], 2)}


# ---------------------------------------------------------------- one photo

def run_one(name, cond, seed, out_dir=None):
    case = run.case_named(name)
    key = f"{name}.{cond}.{seed}"
    result = {"case": name, "tags": case["tags"], "condition": cond, "seed": seed, "stage": stage_of(name)}
    try:
        got = inputs(name, cond, seed)
        gppm, half = render.ground_extent(render.CONDITIONS[cond])
        go = to_trace(got, name)
        t0 = time.time()
        lk = propose.look(got["image"], got["frame"], got["weights"], got["ring"], got["tramlines"])
        t1 = time.time()
        doc = propose.propose(lk)
        t2 = time.time()
        result.update(score.plain(judge(case, cond, lk, doc, got, go, gppm, half)))
        result.update(ok=True, seconds_look=round(t1 - t0, 2), seconds=round(t2 - t0, 2), left_out=doc["left_out"])
        bad = propose.problems(json.loads(json.dumps(doc)))
        if bad:
            raise ValueError("; ".join(bad[:3]))
    except (Exception, SystemExit) as e:   # a run that fails is a result too
        result.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], traceback=traceback.format_exc()[-1500:])
    if out_dir:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        (Path(out_dir) / f"{key}.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def found(edges, lines, props, close=CLOSE_M):
    """How many of the edges have a close proposal of the right kind."""
    pairs = compare(edges, lines, close)
    return sum(any(q == k and c >= COVER and a >= ALONG and props[j]["kind"] in RIGHT_KIND[e["kind"]]
                   for (q, j), (c, a, _) in pairs.items()) for k, e in enumerate(edges))


def moved(edges):
    """Each edge MOVED_M to one side, less those that then lie along another true edge."""
    out = [dict(e, P=e["P"] + MOVED_M * e["N"][len(e["N"]) // 2]) for e in edges]
    on = {k for (k, _), (c, _, _) in compare(out, [(e["P"], e["N"]) for e in edges]).items() if c >= 0.5}
    return [e for k, e in enumerate(out) if k not in on]


def not_built(case):
    """The edges a flawed twin lacks, where its neat twin has them, all taken as to be seen."""
    out = []
    for p in twins.pairs():
        if p["flawed"]["name"] == case["name"] and not p["part_flawed"]:
            for k in p["part_neat"]:
                out += [dict(e, see=np.ones(len(e["P"]), bool)) for e in shape_edges(p["neat"]["design"]["shapes"][k])]
    return out


def judge(case, cond, lk, doc, got, go, gppm, half):
    props = doc["proposals"]
    edges = true_edges(case, got["design"], got["damage"], gppm, half)
    lines = carried(doc, go)
    pairs = compare(edges, lines)
    tight = compare(edges, lines, CLOSE_M / 2)
    out = []
    for k, e in enumerate(edges):
        kinds = RIGHT_KIND[e["kind"]]
        good = lambda ps, curves=False: [(j, off) for (q, j), (c, a, off) in ps.items() if q == k and c >= COVER  # noqa: E731
                                         and (a >= ALONG and props[j]["kind"] in kinds or curves and props[j]["kind"] == "curve")]
        hit = good(pairs)
        row = {k_: e[k_] for k_ in ("shape", "type", "kind", "size", "length_m", "seen_m")}
        row.update(proposed=bool(hit), close=len(hit), tight=bool(good(tight)), or_curve=bool(good(pairs, True)),
                   nearest_m=round(min(o for _, o in hit), 3) if hit else None,
                   colour_map=any(props[j]["evidence"]["map"] == "colour map" for j, _ in hit),
                   detectors=sorted({props[j]["detector"] for j, _ in hit}))
        if not hit:
            row.update(why_missed(e, k, pairs, lk, go, got["tracks"], doc, got["damage"], gppm, half, case, cond))
        out.append(row)
    on = where(lines, edges, got["damage"], got["tracks"], gppm, half)
    count = lambda ks: {k: sum(1 for q in ks if q == k) for k in sorted(set(ks))}  # noqa: E731
    aside, lacking = moved(edges), not_built(case)
    return {"moved": len(aside), "moved_found": found(aside, lines, props), "moved_tight": found(aside, lines, props, CLOSE_M / 2),
            "not_built": len(lacking), "not_built_found": found(lacking, lines, props), "edges": out, "proposals": len(props), "on": count(on), "by_detector": count([p["detector"] for p in props]),
            "by_kind": count([p["kind"] for p in props]),
            "off_design": count([f"{p['detector']}: {w}" for p, w in zip(props, on) if w != "design"])}


CASE_SETS = {**run.CASE_SETS}


def suite(sets, seeds, conds):
    return [(c["name"], cond, s) for s in seeds for q in sets for c in CASE_SETS[q]() for cond in conds]


def run_all(out_dir, sets, seeds, conds, jobs=3):
    todo = [r for r in suite(sets, seeds, conds) if not (Path(out_dir) / f"{r[0]}.{r[1]}.{r[2]}.json").exists()]
    procs, done = [], 0
    while todo or procs:
        while todo and len(procs) < jobs:
            batch, todo = todo[:8], todo[8:]                       # several to a process: starting one takes seconds
            procs.append((subprocess.Popen([sys.executable, __file__, "some", "--out", str(out_dir)] + [f"{a}:{b}:{c}" for a, b, c in batch],
                                           stdout=subprocess.DEVNULL), len(batch)))
        time.sleep(0.5)
        for p in [p for p in procs if p[0].poll() is not None]:
            procs.remove(p)
            done += p[1]
        print(f"\r{done} done, {len(todo)} to start", end="", flush=True)
    print()


# ---------------------------------------------------------------- the tables

def load(out_dir):
    return [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]


def shapes_of(r):
    """{shape: every edge of it that can be seen is proposed}"""
    out = {}
    for e in r["edges"]:
        out[e["shape"]] = out.get(e["shape"], True) and e["proposed"]
    return out


def _pct(a, n):
    return "–" if not n else f"{100 * a / n:.1f}% ({a} of {n})"


def twin_rows(results):
    """One row for each pair, condition and seed: is the part that differs proposed in each twin?"""
    by = {(r["case"], r["condition"], r["seed"]): r for r in results if r["ok"]}
    out = []
    for p in twins.pairs():
        for (name, cond, seed), r in sorted(by.items()):
            other = by.get((p["neat"]["name"], cond, seed))
            if name != p["flawed"]["name"] or other is None:
                continue
            row = {"pair": p["name"], "flaw": p["flaw"], "condition": cond, "seed": seed}
            for side, q in (("neat", other), ("flawed", r)):
                es = [e for e in q["edges"] if e["shape"] in p[f"part_{side}"]]
                off = [e["nearest_m"] for e in es if e["proposed"]]
                row.update({f"{side}_edges": len(es), f"{side}_proposed": sum(e["proposed"] for e in es),
                            f"{side}_nearest_m": round(float(np.median(off)), 3) if off else None})
            out.append(row)
    return out


def report(out_dir, stem=None):
    rs = load(out_dir)
    ok = [r for r in rs if r["ok"]]
    lines = []
    sets = {q: {c["name"] for c in CASE_SETS[q]()} for q in CASE_SETS}
    unit = lambda r: "pictogram" if r["case"] == "pictogram" else next(q for q in sets if r["case"] in sets[q])  # noqa: E731
    lines += ["| Set | Condition | Photos | True edges proposed | ... within half the distance | ... or a free curve | ... from the colour map alone | True shapes proposed "
              "| Proposals a true edge | Close ones a true edge | Seconds a photo, middle (longest) |", "|" + "---|" * 11]
    groups = [(q, c) for q in ("suite", "departures", "twins", "thin", "pictogram") for c in CONDS]
    for q, c in groups:
        g = [r for r in ok if unit(r) == q and r["condition"] == c]
        es = [e for r in g for e in r["edges"]]
        sh = [v for r in g for v in shapes_of(r).values()]
        if not es:
            continue
        sec = [r["seconds"] for r in g]
        lines.append(f"| {q} | {c} | {len(g)} | {_pct(sum(e['proposed'] for e in es), len(es))} | {_pct(sum(e['tight'] for e in es), len(es))} "
                     f"| {_pct(sum(e['or_curve'] for e in es), len(es))} | {_pct(sum(e.get('colour_map', False) for e in es), len(es))} | {_pct(sum(sh), len(sh))} "
                     f"| {sum(r['proposals'] for r in g) / len(es):.1f} | {sum(e['close'] for e in es) / len(es):.1f} "
                     f"| {np.median(sec):.1f} ({max(sec):.1f}) |")
    for q in ("suite", "thin", "departures"):
        lines += ["", f"By kind and size, {q}:", "", "| Kind | Size | clean | typical | hard |", "|---|---|---|---|---|"]
        es = [(r["condition"], e) for r in ok if unit(r) == q for e in r["edges"]]
        for key in sorted({(e["kind"], e["size"]) for _, e in es}):
            cells = []
            for c in CONDS:
                g = [e["proposed"] for d, e in es if d == c and (e["kind"], e["size"]) == key]
                cells.append(_pct(sum(g), len(g)))
            lines.append(f"| {key[0]} | {key[1]} | " + " | ".join(cells) + " |")
    lines += ["", "What proposals lie on (mean a photo):", "", "| Set | Condition | Photos | Design | Damage | Wheel tracks | Nothing |", "|" + "---|" * 7]
    for q, names in [("suite", sets["suite"] - {"pictogram"}), ("empty_field", {"empty_field"}), ("bare_ring", {"bare_ring"})]:
        for c in CONDS:
            g = [r for r in ok if r["case"] in names and r["condition"] == c]
            if g:
                m = lambda k: f"{np.mean([r['on'].get(k, 0) for r in g]):.1f}"  # noqa: E731
                lines.append(f"| {q} | {c} | {len(g)} | {m('design')} | {m('damage')} | {m('wheel track')} | {m('nothing')} |")
    lit = lambda v: "laid away from it" if v < -0.5 else "laid towards it" if v > 0.5 else "between"  # noqa: E731
    cases = {r["case"]: run.case_named(r["case"]) for r in ok}
    lines += ["", "Straight paths, by how they catch the light (suite, twins and thin):", "",
              "| Condition | Path | Edges proposed | ... from the colour map alone |", "|---|---|---|---|"]
    for c in CONDS:
        g = [(lit(v), e) for r in ok if r["condition"] == c and unit(r) in ("suite", "twins", "thin") for e in r["edges"]
             if (v := _sheen(cases[r["case"]], e["shape"])) is not None]
        for name in ("laid away from it", "between", "laid towards it"):
            es = [e for w, e in g if w == name]
            lines.append(f"| {c} | {name} | {_pct(sum(e['proposed'] for e in es), len(es))} | {_pct(sum(e['colour_map'] for e in es), len(es))} |")
    lines += ["", "By chance: edges moved to where there is none, that a proposal lies close to all the same:", "",
              "| Set | Condition | Within the distance | Within half of it |", "|---|---|---|---|"]
    for q, c in groups:
        g = [r for r in ok if unit(r) == q and r["condition"] == c]
        n = sum(r["moved"] for r in g)
        if n:
            lines.append(f"| {q} | {c} | {_pct(sum(r['moved_found'] for r in g), n)} | {_pct(sum(r['moved_tight'] for r in g), n)} |")
    lack = [r for r in ok if r["not_built"]]
    if lack:
        lines += ["", "Edges of a spoke that was not built, that a proposal lies close to all the same: " + "; ".join(
            f"{c} {sum(r['not_built_found'] for r in lack if r['condition'] == c)} of {sum(r['not_built'] for r in lack if r['condition'] == c)}"
            for c in CONDS)]
    tw = twin_rows(ok)
    if tw:
        lines += ["", "Twins, edges of the part that differs:", "", "| Condition | Flaw | Pairs | Neat | Flawed | Difference, points |", "|" + "---|" * 6]
        for c in CONDS + ("all",):
            for flaw in list(dict.fromkeys(r["flaw"] for r in tw)) + ["all"]:
                g = [r for r in tw if c in (r["condition"], "all") and flaw in (r["flaw"], "all")]
                if not g or c == "all" and flaw != "all":
                    continue
                a, n, b, m = (sum(r[k] for r in g) for k in ("neat_proposed", "neat_edges", "flawed_proposed", "flawed_edges"))
                diff = f"{100 * a / n - 100 * b / m:+.1f}" if n and m else "–"
                lines.append(f"| {c} | {flaw} | {len(g)} | {_pct(a, n)} | {_pct(b, m)} | {diff} |")
    missed = [dict({k: r[k] for k in ("case", "condition", "seed")}, **{k: v for k, v in e.items() if k not in ("detectors", "colour_map")})
              for r in ok for e in r["edges"] if not e["proposed"]]
    lines += ["", "Why edges have no proposal:", "", "| Set | Condition | Why | Edges |", "|---|---|---|---|"]
    for q, c in groups:
        g = [m["why"] for m in missed if unit(m) == q and m["condition"] == c]
        lines += [f"| {q} | {c} | {w} | {g.count(w)} |" for w in sorted(set(g), key=lambda w: -g.count(w))]
    lines += [""] + [f"FAILED {r['case']} {r['condition']} {r['seed']}: {r['error']}" for r in rs if not r["ok"]]
    if stem:
        def write(tail, rows):
            if rows:
                with open(f"{stem}{tail}.csv", "w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)), lineterminator="\n")
                    w.writeheader()
                    w.writerows(rows)
        write("-runs", [dict({k: r.get(k) for k in ("case", "condition", "stage", "seed", "ok", "proposals", "seconds", "error")},
                             **({"edges": len(r["edges"]), "edges_proposed": sum(e["proposed"] for e in r["edges"]),
                                 "shapes": len(shapes_of(r)), "shapes_proposed": sum(shapes_of(r).values()),
                                 "moved": r["moved"], "moved_found": r["moved_found"], "not_built": r["not_built"],
                                 "not_built_found": r["not_built_found"], "specks_left_out": r["left_out"].get("pieces"),
                                 **{f"on_{k.replace(' ', '_')}": r["on"].get(k, 0) for k in ("design", "damage", "wheel track", "nothing")}}
                                if r["ok"] else {})) for r in rs])
        write("-edges", [dict({k: r[k] for k in ("case", "condition", "seed")}, **{k: e.get(k) for k in (
            "shape", "type", "kind", "size", "length_m", "seen_m", "proposed", "close", "tight", "or_curve", "colour_map", "nearest_m")},
            detectors="; ".join(e["detectors"])) for r in ok for e in r["edges"]])
        write("-missed", missed)
        write("-twins", tw)
        Path(f"{stem}.md").write_text("\n".join(lines) + "\n")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("all")
    p.add_argument("--set", default="suite,twins,departures,empty")
    p.add_argument("--seeds", default="1-4")
    p.add_argument("--conditions", default=",".join(CONDS))
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--out", required=True)
    p = sub.add_parser("one")
    p.add_argument("case")
    p.add_argument("condition")
    p.add_argument("seed", type=int)
    p.add_argument("--out")
    p = sub.add_parser("some")
    p.add_argument("runs", nargs="+")
    p.add_argument("--out", required=True)
    p = sub.add_parser("capture", help="only make the inputs, for the cache")
    p.add_argument("runs", nargs="+")
    p = sub.add_parser("report")
    p.add_argument("dir")
    p.add_argument("--csv", help="where to write, without the ending: <this>-runs.csv, -edges, -missed, -twins and <this>.md")
    a = ap.parse_args()
    cv2.setNumThreads(1)
    if a.cmd == "all":
        run_all(a.out, a.set.split(","), run.seeds_arg(a.seeds), a.conditions.split(","), a.jobs)
    elif a.cmd == "one":
        print(json.dumps(run_one(a.case, a.condition, a.seed, a.out), indent=1))
    elif a.cmd == "capture":
        for q in a.runs:
            c, d, s = q.split(":")
            inputs(c, d, int(s))
    elif a.cmd == "some":
        for q in a.runs:
            c, d, s = q.split(":")
            run_one(c, d, int(s), a.out)
    else:
        print("\n".join(report(a.dir, a.csv)))


if __name__ == "__main__":
    main()
