"""Score the measured edges (geometry/boundaries.py) against synthetic truth, and compare their two positions on
real photos.

    python src/benchmark/edge_bench.py prepare [--set library,departures] [--conditions clean,typical,hard]
                                      [--seeds 1-4] [--jobs 3]       # photos, corrections and maps, kept in the cache
    python src/benchmark/edge_bench.py score --out DIR [--jobs 4]    # the edges of every photo prepared, scored
    python src/benchmark/edge_bench.py report DIR --csv x.csv --md x.md
    python src/benchmark/edge_bench.py real [ID ...] --csv x.csv --md x.md      # exploration formations' own photos
    python src/benchmark/edge_bench.py real --colour --csv x.csv --md x.md      # ... placed by the map's colours as well
    python src/benchmark/edge_bench.py colour --csv x.csv --md x.md  # that trial, on made pictures with known edges

A synthetic photo goes through the whole correction, as run.py's stage B, and the map is made on it as for a real
one. That is slow (about a minute) and does not depend on the edges, so it is done once and kept (BENCH_ROOT/edges);
finding and scoring the edges takes seconds. The vectoriser is left out of it: the map takes only its outermost ring
and tramline layer from a draft, and the line tracer's, made just before, serve (--full puts it back, to check).

The truth is the design's own outline, carried to the photo by the TRUE camera, so an error of the correction, which
moves only where the edge is looked for, is charged to nobody. An edge point is held against the nearest true edge:
  error   how far the point lies from the true edge, on the ground, + where flattened crop reads too large
  found   the share of the true edge the photo shows (in the picture, not under a wheel track) with an edge within TOL_M
  false   length of edge with no true edge within TOL_M, visitors' damage being a true edge of flattened crop
Both positions of the same points are scored, so the map's and the photo's figures compare.

Seeds 101-108 are kept for phase 3's final score (docs/phase-3-plan.md, 2.7) and refused here. Needs the tracing
environment (README.md).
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
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import designs, map_bench, render  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import boundaries, cropmap, evidence, rectify, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
import photo_fetch  # noqa: E402

KEPT = bench.BENCH_ROOT / "edges"
SETS = {"library": designs.library, "departures": designs.departures, "empty": designs.empty_fields}
SEALED = range(101, 109)


def open_seed(seed):
    if seed in SEALED:
        raise SystemExit(f"seed {seed} is kept for the final score (docs/phase-3-plan.md, 2.7)")


# ---------------------------------------------------------------- photos, corrections and maps, made once

def prepare_one(name, cond, seed, full=False, out=None):
    """One synthetic photo corrected and mapped as a real one is, and kept: the photo's file, the map, the correction,
    and what is needed of the truth."""
    open_seed(seed)
    out = Path(out or KEPT)
    out.mkdir(parents=True, exist_ok=True)
    key = f"{name}.{cond}.{seed}"
    fid = bench.SUPPORTED_FID.format(seed % 10000)
    sc = render.scene(designs.by_name()[name], cond, seed)
    ph = render.photo(sc)
    w, h = ph["size"]
    bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(bench.BENCH_ROOT)) as tmp:
        work = Path(tmp)
        for sub in ("rectify", "rectified", "drafts", "final", "photos"):
            (work / sub).mkdir()
        rectify.OUT_DIR, rectify.IMAGES = work / "rectify", work / "rectified"
        photo_fetch.CACHE_ROOT = work
        trace.DRAFTS, trace.FINAL = work / "drafts", work / "final"
        trace.check_side = lambda *a, **k: None            # synthetic: not in the split
        path = work / "photos" / f"{fid}.jpg"
        cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 100])
        rec = rectify.solve_photo(fid, f"synthetic:{key}", "", path, w, h, ph["marks"])
        rec["status"] = "accepted"
        rectify.save(rec)
        with mock.patch.object(vz, "revectorise", vz.revectorise if full else lambda *a, **k: None):
            trace.trace_formation(fid, method="mask")
        m, _ = cropmap.for_formation(fid)
        cam, res = ph["camera"], rec["result"]
        about = {"case": name, "condition": cond, "seed": seed, "H": res["H"], "lens": res.get("lens"),
                 "info": m["info"], "map_sha256": cropmap.digest(m), "gppm": sc["gppm"], "half": sc["half"],
                 "camera": {"H": cam["H"].tolist(), "k": cam["k"], "centre": cam["centre"].tolist(), "diag": cam["diag"],
                            "size": list(cam["size"])},
                 "tramlines": [[p.tolist(), u.tolist()] for p, u in sc["tramlines"]]}
        np.savez_compressed(out / f"{key}.npz", p_flat=m["p_flat"], unknown=m["unknown"], damage=sc["damage_mask"],
                            photo=np.frombuffer(path.read_bytes(), np.uint8), about=np.array(json.dumps(about)))
    return key


def in_parallel(commands, jobs):
    """Run this file's own commands, jobs at a time, each on one core. Returns those that failed."""
    todo, procs, failed, done = list(commands), [], [], 0
    env = dict(__import__("os").environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    while todo or procs:
        while todo and len(procs) < jobs:
            c = todo.pop(0)
            procs.append((c, subprocess.Popen([sys.executable, __file__, *c], env=env, stdout=subprocess.DEVNULL,
                                              stderr=subprocess.PIPE)))
        time.sleep(0.2)
        for c, p in [q for q in procs if q[1].poll() is not None]:
            procs.remove((c, p))
            done += 1
            if p.returncode:
                failed.append((c, p.stderr.read().decode()[-600:]))
            print(f"{done} done, {len(procs)} running, {len(todo)} to go", flush=True)
    return failed


# ---------------------------------------------------------------- the truth

TOL_M = 0.35            # an edge point and a true edge this close belong together
TRUE_STEP_M = 0.02      # a true edge's points are this far apart
BESIDE_M = 0.03         # a design's outline is an edge where the crop differs this far either side of it
HIDE_M = cropmap.TRACK_HALF_M       # true edge this near a wheel track's middle cannot be seen
RASTER_PPM = 40.0
CORNER_M = 0.5          # an edge this near a corner, or a place where two shapes meet, is scored on its own as well
THIN_M = 1.0            # a path under this wide counts as thin
GAP_DEG = 30.0          # a round edge hidden over more than this in one piece: a wave fitted to the rest runs wild in the
                        # gap, so its ovalness and radius are not judged
KINDS = ("disc", "ring", "standing", "thin path", "path", "other")


def _dense(P, step=TRUE_STEP_M):
    """The closed outline P as points step apart, and unit normals there (pointing right of the way along)."""
    Q = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))])
    t = np.arange(0, s[-1], step)
    k = np.clip(np.searchsorted(s, t, side="right") - 1, 0, len(P) - 1)
    d = (Q[k + 1] - Q[k]) / np.maximum(np.hypot(*(Q[k + 1] - Q[k]).T), 1e-12)[:, None]
    return np.stack([np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], 1), np.stack([d[:, 1], -d[:, 0]], 1)


def _kind(s, v):
    if s.get("fill") == "standing":
        return "standing"
    return {"circle": "disc", "ring": "ring", "path": "thin path" if s.get("width", 9) < THIN_M else "path"}.get(s["type"], "other")


def true_edges(case):
    """The design's own edges on the ground: {"P" points, "N" unit normals towards standing crop, "kind", "line" (which
    outline each came from)} and the outlines, [(shape, its outline's number in the shape)]. An outline inside other
    flattened crop is no edge."""
    B = np.eye(2) if case["build"] is None else np.array(case["build"], float)
    half = max((float(np.abs(P).max()) for P, _ in render.outlines(case["design"]["shapes"])), default=1.0) * 1.05 + 1
    paint = render.paint_design(case["design"]["shapes"], RASTER_PPM, half, case["build"])

    def flat(Q):
        j = np.clip(np.floor((Q[:, 0] + half) * RASTER_PPM).astype(int), 0, paint.shape[1] - 1)
        i = np.clip(np.floor((half - Q[:, 1]) * RASTER_PPM).astype(int), 0, paint.shape[0] - 1)
        return paint[i, j] > 0
    out, lines = {"P": [], "N": [], "kind": [], "line": []}, []
    for s in case["design"]["shapes"]:
        for k, (P, v) in enumerate(render.outlines([s])):
            Q, n = _dense(P @ B.T)
            right, left = flat(Q + BESIDE_M * n), flat(Q - BESIDE_M * n)
            edge = right != left
            n = np.where(right[:, None], -n, n)[edge]
            out["P"].append(Q[edge])
            out["N"].append(n)
            out["kind"].append(np.full(edge.sum(), KINDS.index(_kind(s, v))))
            out["line"].append(np.full(edge.sum(), len(lines)))
            lines.append((s, k, len(Q)))
    if not lines:
        return {"P": np.zeros((0, 2)), "N": np.zeros((0, 2)), "kind": np.zeros(0, int), "line": np.zeros(0, int),
                "corner": np.zeros(0, bool)}, []
    true = {k: np.concatenate(v) for k, v in out.items()}
    # corners: the ends of each visible run, and where an outline turns by over 20 degrees from one point to the next
    P, N, line = true["P"], true["N"], true["line"]
    whole = [n for n, (_, _, total) in enumerate(lines) if (line == n).sum() == total]      # its last point meets its first
    turn = np.r_[True, (np.hypot(*np.diff(P, axis=0).T) > 2 * TRUE_STEP_M) | ((N[1:] * N[:-1]).sum(1) < math.cos(math.radians(20)))]
    for n in whole:
        first = np.nonzero(line == n)[0]
        turn[first[0]] = (N[first[0]] @ N[first[-1]]) < math.cos(math.radians(20))
        if first[-1] + 1 < len(line):
            turn[first[-1] + 1] = False                         # the next outline's start is judged by its own ends
    starts = np.nonzero(turn)[0]
    ends = [i - 1 for i in starts if i > 0] + ([len(P) - 1] if len(P) and line[-1] not in whole else [])
    at = P[np.unique(np.r_[starts, np.array(ends, int)].astype(int))]
    from scipy.spatial import cKDTree
    true["corner"] = cKDTree(at).query(P)[0] < CORNER_M if len(at) else np.zeros(len(P), bool)
    return true, lines


def _camera(about):
    c = about["camera"]
    return {"H": np.array(c["H"]), "k": c["k"], "centre": np.array(c["centre"]), "diag": c["diag"], "size": c["size"]}


def _damage_edges(mask, g, half):
    from skimage.measure import find_contours
    if not mask.any():
        return np.zeros((0, 2))
    c = np.concatenate(find_contours(mask.astype(float), 0.5))
    return np.stack([(c[:, 1] + 0.5) / g - half, half - (c[:, 0] + 0.5) / g], 1)


# ---------------------------------------------------------------- one photo's score

def gaps(edges):
    """Where both positions exist: (how far the photo's lies from the map's, px, + towards standing crop; the two
    stated errors together, px; which edge)."""
    g, sd, which = [], [], []
    for k, e in enumerate(edges):
        P = np.array(e["map_px"], float)
        T = np.gradient(np.vstack([P[-1:], P, P[:1]]) if e["closed"] else P, axis=0)
        T = T[1:-1] if e["closed"] else T
        T = T / np.maximum(np.hypot(*T.T), 1e-9)[:, None]
        out = np.stack([-T[:, 1], T[:, 0]], 1) * (1 if e["flattened_on"] == "left" else -1)     # right of the way along
        for i, (q, s, ms) in enumerate(zip(e["photo_px"], e["photo_sd_px"], e["map_sd_px"])):
            if q is not None and ms is not None:
                d = np.array(q) - P[i]
                g.append(math.copysign(math.hypot(*d), d @ out[i]))
                sd.append(math.hypot(s, ms))
                which.append(k)
    return np.array(g), np.array(sd), np.array(which, int)


def disagree(edges, look):
    """How many points put the two positions over two stated errors apart, counted three ways: {name: [how many, of]}.
      fixed   placed points only: the test fixed before any real photo was read
      room    points with room on both sides (boundaries._room) for two stated errors, those where the photo shows no
              step counting as apart: chosen after the real photos were seen
      strict  every point placed or without a step, those without counting as apart: also chosen afterwards"""
    g, sd, _ = gaps(edges)
    apart, placed = iter(np.abs(g) > 2 * sd), iter(sd)
    n = {"fixed": [0, 0], "room": [0, 0], "strict": [0, 0]}
    for e, seen in zip(edges, look):
        none = {i for u in e["unseen"] if u["why"] == boundaries.WHY_NONE for i in range(u["from"], u["to"] + 1)}
        for i, (q, ms) in enumerate(zip(e["photo_px"], e["map_sd_px"])):
            if ms is None or (q is None and i not in none):
                continue
            over = next(apart) if q is not None else True
            both = next(placed) if q is not None else math.hypot(ms, seen["sd"][i])
            for k, counts in (("fixed", q is not None), ("room", seen["room"][i] >= 2 * both), ("strict", True)):
                if counts:
                    n[k][0] += int(over)
                    n[k][1] += 1
    return n


def _shares(n):
    return {k: 100 * a / b if b else 0.0 for k, (a, b) in n.items()}


def waves(err, deg):
    """The 2- to 6-fold waves in errors read at angles deg: {0: mean, fold: (cos, sin)}."""
    a = np.radians(deg)
    cols = [np.ones_like(a), np.cos(a), np.sin(a)] + [f(k * a) for k in range(2, 7) for f in (np.cos, np.sin)]
    c, *_ = np.linalg.lstsq(np.stack(cols, 1), err, rcond=None)
    return {0: float(c[0]), **{k: (float(c[2 * k - 1]), float(c[2 * k])) for k in range(2, 7)}}


def _circles(case, lines, pts):
    """Each circular edge at least half shown: how it departs, by each position, from the circle or planted wave it was
    built as."""
    out = []
    planted = {(round(p["x"], 3), round(p["y"], 3), p["r"]): p for p in case.get("planted", []) if p["kind"] == "wave"}
    for n, (s, k, total) in enumerate(lines):
        if s["type"] in ("circle", "ring"):
            c, r, p = (s["cx"], s["cy"]), s.get("r") or (s["r_out"] if k == 0 else s["r_in"]), None
        elif s["type"] == "polygon" and len(s["points"]) == 360:
            c = tuple(np.mean(s["points"], axis=0))
            size = float(np.median(np.hypot(*(np.array(s["points"]) - c).T)))
            p = min(planted.values(), key=lambda q: math.dist((q["x"], q["y"]), c) + abs(q["r"] - size))
            c, r = (p["x"], p["y"]), p["r"]
        else:
            continue
        row = {"kind": _kind(s, 0) if p is None else "planted", "r": r}
        for which in ("map", "photo"):
            q = pts[which]
            on = (q["line"] == n) & q["ok"]
            deg = np.degrees(np.arctan2(q["at"][on, 1] - c[1], q["at"][on, 0] - c[0]))
            if on.sum() < 16 or len(set((deg // 15).astype(int))) < 16:          # 15-degree sectors, 24 in all
                continue
            w = waves(q["err"][on], deg)
            turn = np.sort(deg)
            row[which] = {"gap_deg": round(float(max(np.diff(turn).max(), turn[0] + 360 - turn[-1])), 1),
                          "lean_mm": 1000 * w[0], **{f"fold{f}_mm": 1000 * math.hypot(*w[f]) for f in range(2, 7)}}
            if p is not None:
                v = np.array([p["amp"] * math.cos(math.radians(p["fold"] * p["deg"])),
                              p["amp"] * math.sin(math.radians(p["fold"] * p["deg"]))])
                row[which].update(read_mm=1000 * float(np.hypot(*(v + w[p["fold"]]))), off_mm=1000 * math.hypot(*w[p["fold"]]))
        if p is not None:
            row.update(name=p["name"], planted_mm=1000 * p["amp"])
        out.append(row)
    return out


def _bows(case, P):
    """Each planted bow as its two edges give it: the mean of the two sides' own bows."""
    out = []
    for p in (q for q in case.get("planted", []) if q["kind"] == "bow"):
        a, b = map(np.array, p["line"])
        L = math.dist(a, b)
        u = (b - a) / L
        n = np.array([-u[1], u[0]])
        row = {"kind": "planted", "name": p["name"], "planted_mm": 1000 * p["amp"], "r": None}
        for which, Q in P.items():
            t, d = (Q - a) @ u / L, (Q - a) @ n
            mid = 4 * p["amp"] * t * (1 - t)
            sides = []
            for sign in (-1, 1):
                on = (t > p["t0"]) & (t < p["t1"]) & (np.abs(d - mid - sign * 0.4) < TOL_M)     # 0.8 m wide
                if on.sum() >= 10:
                    M = np.stack([np.ones(on.sum()), t[on], 4 * t[on] * (1 - t[on])], 1)
                    sides.append(np.linalg.lstsq(M, d[on], rcond=None)[0][2])
            if len(sides) == 2:
                bow = 1000 * float(np.mean(sides))
                row[which] = {"read_mm": bow, "off_mm": abs(bow - 1000 * p["amp"])}
        out.append(row)
    return out


def load(path):
    z = np.load(path, allow_pickle=False)
    about = json.loads(str(z["about"]))
    return {"map": {"p_flat": z["p_flat"], "unknown": z["unknown"], "info": about["info"]},
            "photo": cv2.imdecode(z["photo"], cv2.IMREAD_COLOR),
            "damage": z["damage"], "about": about}


_TRUTH = {}


def score(kept, edges):
    """(numbers of one photo, its points: arrays to pool)."""
    from scipy.spatial import cKDTree
    a, case = kept["about"], designs.by_name()[kept["about"]["case"]]
    cam, g, half = _camera(a), a["gppm"], a["half"]
    if case["name"] not in _TRUTH:
        _TRUTH[case["name"]] = true_edges(case)
    true, lines = _TRUTH[case["name"]]
    dmg = _damage_edges(kept["damage"], g, half)
    off_track = lambda Q: np.min([np.abs(np.abs((Q[:, 0] - p[0]) * -u[1] + (Q[:, 1] - p[1]) * u[0]) - render.GAUGE_M / 2)  # noqa: E731
                                  for p, u in a["tramlines"]], axis=0) if a["tramlines"] else np.full(len(Q), 9.0)
    u, v = render.ground_to_photo(cam, *true["P"].T)
    w, h = cam["size"]
    shown = (u > 2) & (v > 2) & (u < w - 3) & (v < h - 3)
    # a true edge that visitors' damage runs into has no standing crop beside it
    q = true["P"] + 0.1 * true["N"]
    j, i = np.clip(((q[:, 0] + half) * g).astype(int), 0, len(kept["damage"]) - 1), \
        np.clip(((half - q[:, 1]) * g).astype(int), 0, len(kept["damage"]) - 1)
    shown &= kept["damage"][i, j] == 0
    clear = shown & (off_track(true["P"]) > HIDE_M)
    tree = cKDTree(true["P"]) if len(true["P"]) else None
    dtree = cKDTree(dmg) if len(dmg) else None
    e2 = np.array([[x + s * n for x, n in zip(p, m)] for s in (-0.05, 0.05) for p, m in zip(true["P"], true["N"])]) \
        if len(true["P"]) else np.zeros((0, 2))
    uv = np.stack(render.ground_to_photo(cam, *e2.T), 1) if len(e2) else e2
    scale = np.hypot(*(uv[len(uv) // 2:] - uv[:len(uv) // 2]).T) / 0.1                  # px a metre across each true edge
    pts, out = {}, {"case": a["case"], "condition": a["condition"], "seed": a["seed"]}
    ids = np.concatenate([np.full(len(e["map_px"]), n) for n, e in enumerate(edges)]) if edges else np.zeros(0, int)
    ground = {}
    for which in ("map", "photo"):
        raw = [p if p is not None else (np.nan, np.nan) for e in edges for p in e[f"{which}_px"]]
        sd = np.array([s if s is not None else np.nan for e in edges for s in e[f"{which}_sd_px"]], float)
        Q = np.array(raw, float).reshape(-1, 2)
        has = np.isfinite(Q[:, 0])
        G = np.full(Q.shape, np.nan)
        G[has] = np.stack(render.photo_to_ground(cam, *Q[has].T), 1)
        ground[which] = G
        d, n = np.full(len(Q), np.inf), np.zeros(len(Q), int)
        if tree is not None and has.any():
            d[has], n[has] = tree.query(G[has])
        ok = d <= TOL_M
        err = np.where(ok, ((G - true["P"][n]) * true["N"][n]).sum(1), np.nan) if len(true["P"]) else np.full(len(Q), np.nan)
        dd = np.full(len(Q), np.inf)
        if dtree is not None and has.any():
            dd[has] = dtree.query(G[has])[0]
        length = np.zeros(len(Q))                                   # the ground each point stands for
        k = 0
        for e in edges:
            m = len(e["map_px"])
            P = np.stack(render.photo_to_ground(cam, *np.array(e["map_px"], float).T), 1)
            seg = np.hypot(*np.diff(P, axis=0).T)
            length[k:k + m][:-1] += seg / 2
            length[k:k + m][1:] += seg / 2
            k += m
        false = has & ~ok & (dd > TOL_M)
        px = err * (scale[n] if len(scale) else 1.0)
        pts[which] = {"at": G, "err": err, "err_px": px, "sd": sd, "ok": ok, "line": np.where(ok, true["line"][n], -1) if len(lines) else np.full(len(Q), -1),
                      "corner": ok & true["corner"][n] if len(lines) else np.zeros(len(Q), bool),
                      "kind": np.where(ok, true["kind"][n], -1) if len(lines) else np.full(len(Q), -1)}
        near = cKDTree(G[has]).query(true["P"][clear])[0] if has.any() and clear.any() else np.full(int(clear.sum()), np.inf)
        found = near <= TOL_M
        out[f"{which}_found"] = [int(found.sum()), int(clear.sum())]
        out[f"{which}_found_by_kind"] = {KINDS[t]: [int(found[true["kind"][clear] == t].sum()), int((true["kind"][clear] == t).sum())]
                                         for t in sorted(set(true["kind"][clear]))}
        out[f"{which}_false_m"] = round(float(length[false].sum()), 2)
        out[f"{which}_damage_m"] = round(float(length[has & ~ok & ~false].sum()), 2)
    out["true_m"] = round(len(true["P"]) * TRUE_STEP_M, 1)
    out["true_hidden_m"] = round(float((shown & ~clear).sum()) * TRUE_STEP_M, 1)
    unseen = {}
    for e in edges:
        for s in e["unseen"]:
            unseen[s["why"]] = unseen.get(s["why"], 0) + s["to"] - s["from"] + 1
    out["unseen_points"] = unseen
    out["circles"] = _circles(case, lines, pts) + _bows(case, ground)
    gp, gsd, _ = gaps(edges)
    out["apart_pct"] = round(100 * float((np.abs(gp) > 2 * gsd).mean()), 1) if len(gp) else None
    both = pts["map"]["ok"] & pts["photo"]["ok"]
    pool = {"kind": pts["photo"]["kind"][both], "corner": pts["photo"]["corner"][both], "edge": ids[both], "point": np.nonzero(both)[0]}
    for which in ("map", "photo"):
        pool.update({f"{which}_err": pts[which]["err"][both], f"{which}_px": pts[which]["err_px"][both], f"{which}_sd": pts[which]["sd"][both]})
    return out, pool


def score_file(path):
    kept = load(path)
    t0 = time.time()
    edges, info = boundaries.measure(kept["photo"], kept["map"], kept["about"]["H"], kept["about"]["lens"])
    seconds = time.time() - t0
    out, pool = score(kept, edges)
    look = info.pop("look")
    out["disagree"] = disagree(edges, look)
    room, sds = (np.concatenate([v[k] for v in look]) if look else np.zeros(0) for k in ("room", "sd"))
    pool["room"] = room[pool["point"]] >= 2 * np.hypot(pool["map_sd"], pool["photo_sd"])
    return dict(out, info=info, seconds=round(seconds, 2)), pool, edges


def size_kb(fid, edges):
    """The size of the edges' file (KB), written as evidence.py writes it, to a folder thrown away: which also holds the
    edges to its format."""
    no = "0" * 64
    doc = evidence.edges_document({"formation_id": fid, "map": {"sha256": no}, "photo": {"read_as": [{"pixels_sha256": no}]}},
                                  boundaries.method(), edges)
    with tempfile.TemporaryDirectory() as tmp:
        ref = evidence.write_edges(doc, tmp)
        return round((Path(tmp) / ref["file"]).stat().st_size / 1000, 1)


def _score_one(job):
    path, out = job
    try:
        r, pool, edges = score_file(path)
        r["kb"] = size_kb("CC-0000-BM-0001", edges)
        np.savez_compressed(out / f"{path.stem}.npz", **pool)
    except Exception as e:                          # a photo that fails is a result too
        r = {"error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-1500:]}
    (out / f"{path.stem}.json").write_text(json.dumps(r, indent=1) + "\n")
    return path.stem, r.get("error")


def score_all(out, jobs, only=()):
    from concurrent.futures import ProcessPoolExecutor
    out.mkdir(parents=True, exist_ok=True)
    todo = [(p, out) for p in sorted(KEPT.glob("*.npz")) if not only or any(o in p.stem for o in only)]
    for p, _ in todo:
        open_seed(int(p.stem.split(".")[-1]))
    with ProcessPoolExecutor(jobs) as pool:
        for name, wrong in pool.map(_score_one, todo):
            if wrong:
                print("failed:", name, wrong)


# ---------------------------------------------------------------- the report

BOTH = ("map", "photo")
CONDITIONS = ("clean", "typical", "hard")
COLUMNS = ["case", "condition", "seed", "edges", "points", "true_m", "true_hidden_m", *(f"{w}_{k}" for w in BOTH for k in (
    "found_pct", "false_m", "damage_m", "lean_mm", "mid_mm", "p95_mm", "mid_px", "within_2sd_pct")),
    "apart_pct", "apart_room_pct", "apart_strict_pct", "blur_px", "left_out", "seconds", "kb", "error"]


def _q(a, p):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    return float(np.percentile(a, p)) if len(a) else None


def _pct(k, n):
    return round(100 * k / n, 1) if n else None


def runs(folder, seeds=None):
    """[(numbers, points)] of every photo scored there, or of those seeds."""
    out = []
    for p in sorted(Path(folder).glob("*.json")):
        case, cond, seed = p.stem.split(".")
        if seeds and int(seed) not in seeds:
            continue
        r = dict(json.loads(p.read_text()), case=case, condition=cond, seed=int(seed))
        out.append((r, dict(np.load(p.with_suffix(".npz"))) if "error" not in r else None))
    return out


def row(r, q):
    if "error" in r:
        return r
    out = dict(r, edges=r["info"]["edges"], points=r["info"]["points"], blur_px=r["info"]["blur_px"], left_out=r["info"]["left_out"],
               **{f"apart_{k}_pct": _shares(r["disagree"])[k] for k in ("room", "strict")})
    for w in BOTH:
        e, x, sd = 1000 * q[f"{w}_err"], q[f"{w}_px"], q[f"{w}_sd"]
        out.update({f"{w}_found_pct": _pct(*r[f"{w}_found"]), f"{w}_lean_mm": _q(e, 50), f"{w}_mid_mm": _q(abs(e), 50),
                    f"{w}_p95_mm": _q(abs(e), 95), f"{w}_mid_px": _q(abs(x), 50),
                    f"{w}_within_2sd_pct": _pct(int((abs(x) <= 2 * sd).sum()), int(np.isfinite(x / sd).sum()))})
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in out.items()}


def _f(v, nd=1):
    return "–" if v is None else f"{v:.{nd}f}"


def _table(head, body):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(str, b)) + " |" for b in body), ""]


def spread(e, sd):
    """How stated errors compare with real ones: [share within one, two and three sd, stated middle over real middle].
    The last is 1 when honest and above it when padded, from middles so that a few wild errors excuse nothing."""
    z = np.abs(e / sd)
    z, ok = z[np.isfinite(z)], np.isfinite(e / sd)
    if not len(z):
        return [None] * 4
    return [100 * float((z <= k).mean()) for k in (1, 2, 3)] + [0.6745 * float(np.median(sd[ok])) / float(np.median(abs(e[ok])))]


def summary(rs):
    good = [(r, q) for r, q in rs if "error" not in r]
    sets = {c: [(r, q) for r, q in good if r["condition"] == c] for c in CONDITIONS}
    sets = {c: g for c, g in sets.items() if g}
    pool = lambda g, k: np.concatenate([q[k] for _, q in g])  # noqa: E731
    L = [f"Photos: {len(good)}" + "".join(f", {len(g)} {c}" for c, g in sets.items()) + f"; failed: {len(rs) - len(good)}.", "",
         "Position error of the same points, by the map and by the photo (+: flattened crop reads too large).", ""]
    body = []
    for c, g in sets.items():
        for w in BOTH:
            e, x = 1000 * pool(g, f"{w}_err"), pool(g, f"{w}_px")
            body.append([c, w, len(e), _f(_q(e, 50)), _f(_q(abs(e), 50)), _f(_q(abs(e), 95)), _f(_q(abs(x), 50), 3), _f(_q(abs(x), 95), 2)])
    L += _table(["Condition", "Placed by", "Points", "Lean, mm", "Middle error, mm", "95% within, mm", "Middle error, px", "95% within, px"], body)
    L += [f"By kind of edge: middle error, with the lean in brackets, mm. The last two rows split the same points another way: within "
          f"{CORNER_M:g} m of a corner or of a place where two shapes meet, and elsewhere.", ""]
    body = []
    groups = [(k, lambda g, i=i: pool(g, "kind") == i) for i, k in enumerate(KINDS)]
    groups += [("near a corner", lambda g: pool(g, "corner")), ("away from corners", lambda g: ~pool(g, "corner"))]
    for kind, of in groups:
        cells = []
        for c, g in sets.items():
            for w in BOTH:
                e = 1000 * pool(g, f"{w}_err")[of(g)]
                cells.append(f"{_f(_q(abs(e), 50))} ({_f(_q(e, 50))})" if len(e) else "–")
        body.append([kind, *cells])
    L += _table(["Edge", *(f"{c}, {w}" for c in sets for w in BOTH)], body)

    L += [f"Truly round edges with no more than {GAP_DEG:g} degrees hidden in one piece: false ovalness (2-fold departure from round), middle (largest), and how far the "
          "radius reads too large, middle (largest), mm.", ""]
    body = []
    for kind, what in (("disc", "discs, crop laid in a swirl"), ("standing", "standing centres"), ("ring", "rings, both edges")):
        for c, g in sets.items():
            if any(True for r, _ in g for q in r["circles"] if q["kind"] == kind):
                cells = []
                for w in BOTH:
                    v = [q[w] for r, _ in g if r["case"] != "out_of_round" for q in r["circles"]
                         if q["kind"] == kind and w in q and q[w]["gap_deg"] <= GAP_DEG]
                    lean = [q["lean_mm"] for q in v]
                    cells += [len(v), f"{_f(_q([q['fold2_mm'] for q in v], 50))} ({_f(max((q['fold2_mm'] for q in v), default=None), 0)})",
                              f"{_f(_q(lean, 50))} ({_f(max(lean, key=abs, default=None), 0)})"]
                body.append([what, c, cells[0], cells[1], cells[4], cells[2], cells[5]])
    L += _table(["Edges", "Condition", "Number", "Ovalness, map", "Ovalness, photo", "Radius, map", "Radius, photo"], body)

    names = {}
    for c, g in sets.items():
        for r, _ in g:
            for q in r["circles"]:
                if q["kind"] == "planted":
                    names.setdefault(q["name"], {}).setdefault(c, []).append(q)
    if names:
        L += ["Planted departures: what the photo's positions read, middle, and how many come within the plan's mark (2 cm; 4 cm on "
              "hard photos), direction included. Brackets: the map's positions.", ""]
        body, total = [], {c: [0, 0, 0] for c in sets}
        for n, by in names.items():
            cells = []
            for c in sets:
                v, mark = by.get(c, []), 40 if c == "hard" else 20
                count = {w: sum(w in q and q[w]["off_mm"] <= mark for q in v) for w in BOTH}
                total[c] = [total[c][0] + count["photo"], total[c][1] + count["map"], total[c][2] + len(v)]
                read = [abs(q["photo"]["read_mm"]) for q in v if "photo" in q]
                cells.append(f"{_f(_q(read, 50), 0)} mm; {count['photo']} of {len(v)} ({count['map']})")
            body.append([n, *cells])
        body.append(["**all**", *(f"**{a} of {n}** ({m})" for a, m, n in total.values())])
        L += _table(["Planted", *sets], body)

    L += ["Stated errors against real ones. An honest spread has 68%, 95% and 99.7% within one, two and three; stated over real is 1 "
          "when honest and above it when padded.", ""]
    body = []
    for c, g in sets.items():
        for w in BOTH:
            a = spread(pool(g, f"{w}_px"), pool(g, f"{w}_sd"))
            body.append([c, w, *(f"{_f(v)}%" for v in a[:3]), _f(a[3], 2), _f(_q(pool(g, f"{w}_sd"), 50), 2)])
    L += _table(["Condition", "Placed by", "Within 1", "Within 2", "Within 3", "Stated over real", "Middle stated, px"], body)

    L += ["Points whose two positions are over two stated errors apart, counted the three ways the real photos are (middle photo, largest). "
          "Then, for the points with room to show it, how often each position is within two of its own stated errors of the truth.", ""]
    body = []
    for c, g in sets.items():
        cells = []
        for k in ("fixed", "room", "strict"):
            v = [_shares(r["disagree"])[k] for r, _ in g]
            cells.append(f"{_f(_q(v, 50))}% ({_f(max(v))}%)")
        room = pool(g, "room").astype(bool)
        near = [f"{_f(100 * float((abs(pool(g, f'{w}_px')) < 2 * pool(g, f'{w}_sd'))[room].mean()))}%" for w in BOTH]
        v = [_shares(r["disagree"])["room"] for r, _ in g]
        body.append([c, *cells, f"{sum(x > APART_PCT for x in v)} of {len(v)}", *near])
    L += _table(["Condition", "Placed only", "With room", "Strict", "Photos over 5%, with room", "Map within 2", "Photo within 2"], body)

    L += ["What is found and what is false, all photos together.", ""]
    body = []
    for c, g in sets.items():
        for w in BOTH:
            k, n = (sum(r[f"{w}_found"][i] for r, _ in g) for i in (0, 1))
            false = [r[f"{w}_false_m"] for r, _ in g]
            least = min(g, key=lambda t: t[0][f"{w}_found"][0] / max(1, t[0][f"{w}_found"][1]))[0]
            body.append([c, w, f"{_f(100 * k / n if n else None, 2)}%",
                         f"{_f(_pct(*least[f'{w}_found']))}% ({least['case']}/{least['seed']})", f"{_f(np.mean(false), 2)} ({_f(max(false))})",
                         _f(np.mean([r[f"{w}_damage_m"] for r, _ in g]))])
    L += _table(["Condition", "Placed by", "True edge found", "Least (photo)", "False edge, m a photo (largest)", "Edge of damage, m a photo"], body)
    body = []
    for c, g in sets.items():
        n = sum(r["info"]["points"] for r, _ in g)
        why = {}
        for r, _ in g:
            for k, v in r["unseen_points"].items():
                why[k] = why.get(k, 0) + v
        t, kb = [r["seconds"] for r, _ in g], [r["kb"] for r, _ in g]
        body.append([c, _f(np.median([r["info"]["points"] for r, _ in g]), 0), f"{_f(100 * sum(why.values()) / n, 2)}%",
                     "; ".join(f"{k} {100 * v / n:.2f}%" for k, v in sorted(why.items(), key=lambda t: -t[1])),
                     f"{_f(np.median(t), 2)} ({_f(max(t), 2)})", f"{_f(np.median(kb), 0)} ({_f(max(kb), 0)})",
                     f"{_f(np.median([r['apart_pct'] for r, _ in g if r['apart_pct'] is not None]))}% ({_f(max(r['apart_pct'] for r, _ in g if r['apart_pct'] is not None))}%)"])
    L += ["Points not placed in the photo, time, size of the file, and points where the two positions differ by over twice their "
          "stated errors, middle (largest).", ""]
    L += _table(["Condition", "Points", "Not placed", "Why", "Seconds", "KB", "Positions apart"], body)
    L += [f"- {r['case']}/{r['condition']}/{r['seed']} failed: {r['error']}" for r, _ in rs if "error" in r]
    return "\n".join(L) + "\n"


def write(rows, columns, md, csv_path, md_path):
    md = md.replace("–%", "–").replace("– (–)", "–")
    if csv_path:
        with open(csv_path, "w", newline="") as fh:
            out = csv.DictWriter(fh, columns, extrasaction="ignore", lineterminator="\n")
            out.writeheader()
            out.writerows(rows)
    if md_path:
        Path(md_path).write_text(md)
    print(md)


# ---------------------------------------------------------------- real photos

APART_PCT = 5.0         # a photo's two positions differ by more than their stated errors when more of its points than this
                        # are over twice the stated error apart: 5% is what chance alone gives
REAL_COLUMNS = ["formation", "px_per_m", "edges", "points", "placed_pct", "gap_mid_px", "gap_p95_px", "gap_mid_cm", "stated_mid_px",
                "photo_sd_px", "over_1sd_pct", "over_2sd_pct", "over_3sd_pct", "differs", "room_points", "room_pct", "strict_pct", "unseen",
                "blur_px", "left_out", "seconds", "kb", "error"]


def real_one(fid, colour=False):
    """One exploration formation's own photo: its saved correction drawn again, mapped with its saved draft, and its edges
    measured. Nothing is saved but the numbers."""
    trace.check_side(fid, False)                                    # exploration only: SystemExit otherwise
    rec, draft = rectify.load(fid), trace.load_draft(fid)
    _, man = rectify.picked_photo(fid)
    if not man or man.get("outcome") != "ok":
        raise ValueError("its photo is not in the cache (src/benchmark/fetch_photos.py)")
    path = photo_fetch.DIR / man["path"]
    if evidence.file_sha256(path) != rec["photo_sha256"]:
        raise ValueError("the photo in the cache is not the one it was corrected from")
    if draft["work"]["h_out"] != rec["result"]["H"]:
        raise ValueError("its draft was traced on another correction")
    res = rec["result"]
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(rectify, "IMAGES", Path(tmp)):
        rectify.render(path, res["H"], *res["out_size"], *rec["photo_size"], Path(tmp) / f"{fid}.jpg", res.get("lens"))
        m, _ = cropmap.for_formation(fid)
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if [bgr.shape[1], bgr.shape[0]] != list(rec["photo_size"]):
        raise ValueError("the photo's size is not the correction's")
    t0 = time.time()
    edges, info = boundaries.measure(bgr, m, res["H"], res.get("lens"))
    seconds = time.time() - t0
    g, sd, _ = gaps(edges)
    placed = [s for e in edges for s in e["photo_sd_px"] if s is not None]
    why = {}
    for e in edges:
        for s in e["unseen"]:
            why[s["why"]] = why.get(s["why"], 0) + s["to"] - s["from"] + 1
    n, ppm = info["points"], m["info"]["px_per_m"]
    over = [100 * float((abs(g) > k * sd).mean()) for k in (1, 2, 3)]
    counts = disagree(edges, info["look"])
    share = _shares(counts)
    out = {"formation": fid, "px_per_m": round(ppm, 2), "edges": info["edges"], "points": n, "placed_pct": _pct(len(placed), n),
           "gap_mid_px": _q(abs(g), 50), "gap_p95_px": _q(abs(g), 95), "gap_mid_cm": 100 * _q(abs(g), 50) / ppm,
           "stated_mid_px": _q(sd, 50), "photo_sd_px": _q(placed, 50), **{f"over_{k}sd_pct": v for k, v in zip((1, 2, 3), over)},
           "differs": over[1] > APART_PCT, "room_points": counts["room"][1], "room_pct": share["room"],
           "strict_pct": share["strict"],
           "unseen": "; ".join(f"{k} {100 * v / n:.1f}%" for k, v in sorted(why.items(), key=lambda t: -t[1])),
           "blur_px": info["blur_px"], "left_out": info["left_out"], "seconds": seconds, "kb": size_kb(fid, edges)}
    if colour and m["inputs"]["weights_rgb"]:
        out.update(by_colour(edges, *boundaries.measure(bgr, m, res["H"], res.get("lens"), m["inputs"]["weights_rgb"])))
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in out.items()}


def by_colour(edges, others, info):
    """The same points placed by the map's colour mix (others) held against brightness (edges): the shares placed, and
    how far the two lie apart where both place a point."""
    one, two = ([(p, s) for e in es for p, s in zip(e["photo_px"], e["photo_sd_px"])] for es in (edges, others))
    both = [(math.dist(p, q), math.hypot(s, t)) for (p, s), (q, t) in zip(one, two) if p and q]
    d, sd = np.array(both).reshape(-1, 2).T
    n = max(1, len(one))
    return {"colour_placed_pct": 100 * sum(q is not None for q, _ in two) / n,
            "colour_only_pct": 100 * sum(p is None and q is not None for (p, _), (q, _) in zip(one, two)) / n,
            "colour_gap_mid_px": _q(d, 50), "colour_gap_p95_px": _q(d, 95),
            "colour_over_2sd_pct": 100 * float((d > 2 * sd).mean()) if len(d) else None,
            "colour_sd_px": _q([t for _, t in two if t is not None], 50), "colour_blur_px": info["blur_px"]}


def real_md(rs):
    good = [r for r in rs if "error" not in r]
    bad = sum(r["differs"] for r in good)
    L = ["How far the photo's position of each edge point lies from the map's, on real exploration photos. If the two errors had "
         "nothing in common, chance alone would put 32% over one stated error apart and 5% over two; they share the photo's grain, so "
         f"fewer is usual. **Differs**: over {APART_PCT:g}% are over two.", ""]
    L += _table(["Formation", "Points", "Placed", "Apart, middle (95%), px", "Middle, cm", "Stated together, px", "Over 1", "Over 2", "Over 3",
                 "Differs", "Room", "Strict", "Not placed, why"],
                [[r["formation"], r["points"], f"{_f(r['placed_pct'])}%", f"{_f(r['gap_mid_px'], 2)} ({_f(r['gap_p95_px'], 2)})",
                  _f(r["gap_mid_cm"]), _f(r["stated_mid_px"], 2), *(f"{_f(r[f'over_{k}sd_pct'])}%" for k in (1, 2, 3)),
                  "**yes**" if r["differs"] else "no", f"{_f(r['room_pct'])}%", f"{_f(r['strict_pct'])}%", r["unseen"]] for r in good])
    tried = [r for r in good if r.get("colour_placed_pct") is not None]
    if tried:
        L += ["Trial: the same points placed by the map's colour mix. The last two columns are for points both ways place.", ""]
        L += _table(["Formation", "Placed by brightness", "By colour", "By colour only", "Stated error, colour, px",
                     "Colour from brightness, middle (95%), px", "Over 2 stated errors"],
                    [[r["formation"], *(f"{_f(r[k])}%" for k in ("placed_pct", "colour_placed_pct", "colour_only_pct")),
                      _f(r["colour_sd_px"], 2), f"{_f(r['colour_gap_mid_px'], 2)} ({_f(r['colour_gap_p95_px'], 2)})",
                      f"{_f(r['colour_over_2sd_pct'])}%"] for r in tried])
    L += _table(["How disagreement is counted", f"Photos over {APART_PCT:g}%"],
                [[what, f"{sum(r[k] > APART_PCT for r in good)} of {len(good)}"] for what, k in (
                    ("placed points only: the test fixed in advance (Over 2)", "over_2sd_pct"),
                    ("only points with room for two stated errors on both sides, no step counting as apart (Room)", "room_pct"),
                    ("every point, no step counting as apart (Strict)", "strict_pct"))])
    L += ["The second and third counts were chosen after real photos were seen. Points left out for want of contrast are in none.", ""]
    # settled only when the photos that could not be read would not change the answer
    said = ("**met by the test fixed in advance: stop before step 4.**" if bad > len(rs) / 2 else "not met by the test fixed in advance." if len(good) - bad >= len(rs) / 2 else
            "**not settled**: too few photos could be read.")
    L += [f"Differs on {bad} of the {len(good)} photos read, of {len(rs)} asked for. The plan's stop rule (most photos) is {said}", ""]
    L += [f"- {r['formation']}: not done, {r['error']}" for r in rs if "error" in r]
    return "\n".join(L) + "\n"


def real(ids, colour=False):
    out = []
    for fid in ids or sorted(p.stem for p in rectify.OUT_DIR.glob("*.json")):
        try:
            out.append(real_one(fid, colour))
        except (Exception, SystemExit) as e:
            out.append({"formation": fid, "error": f"{type(e).__name__}: {e}"})
        print(fid, out[-1].get("error") or f"{out[-1]['over_2sd_pct']}% over two", flush=True)
    return out


# ---------------------------------------------------------------- the trial of placing by colour

COLOUR_MIX = (0.83, 0.10, -0.55)        # a red-minus-blue mix (r, g, b), like those trace.py finds
LUMA_RGB = (0.299, 0.587, 0.114)


def colour_picture(share, mix, luma, grain, half, seed):
    """A JPEG as decoded: flattened crop (share 1) differs from standing by mix in COLOUR_MIX and by luma in brightness.
    grain: sd of the brightness noise; each colour has its own noise of 3 as well. half: colour kept at half detail."""
    rng = np.random.default_rng(seed)
    d = np.linalg.lstsq(np.array([LUMA_RGB, COLOUR_MIX]), np.array([luma, mix], float), rcond=None)[0][::-1]
    g = cv2.GaussianBlur(np.array([70.0, 120.0, 115.0]) + share[..., None] * d, (0, 0), 0.8)

    def noise(sd):
        n = cv2.GaussianBlur(rng.normal(0, 1, share.shape), (0, 0), 0.7)
        return sd * n / n.std()
    g = g + noise(grain)[..., None] + np.stack([noise(3) for _ in range(3)], -1)
    kept = cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420 if half else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444
    ok, buf = cv2.imencode(".jpg", np.clip(np.rint(g), 0, 255).astype(np.uint8),
                           [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, kept])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def colour_trial(seeds=range(1, 11), n=400):
    """A 120 px disc and a 4 px path whose crops differ in colour and little or not at all in brightness, placed by
    brightness and by COLOUR_MIX."""
    cx, cy, up = 200.3, 199.6, 8
    y, x = (np.mgrid[:n * up, :n * up] + 0.5) / up - 0.5
    shapes = {"disc": (np.hypot(x - cx, y - cy) < 60, lambda p: np.hypot(p[:, 0] - cx, p[:, 1] - cy) - 60),
              "path": (np.abs(y - cy) < 2, lambda p: np.abs(p[:, 1] - cy) - 2)}
    out = []
    for name, (on, off) in shapes.items():
        share = on.reshape(n, up, n, up).mean((1, 3))
        z = np.clip((cv2.GaussianBlur(share, (0, 0), 1.0 if name == "disc" else 0.6) - 0.5) * 16, -50, 50)
        m = {"p_flat": (1 / (1 + np.exp(-z))).astype(np.float32), "unknown": np.zeros((n, n), np.uint8)}
        for mix, luma, grain in ((40, 0, 12), (25, 0, 18), (25, 6, 18), (25, -6, 18), (40, 40, 12)):
            for half in (False, True):
                got = {"brightness": [], "colour": []}
                count = dict.fromkeys(got, 0)
                for seed in seeds:
                    bgr = colour_picture(share, mix, luma, grain, half, seed)
                    for by, w in (("brightness", None), ("colour", COLOUR_MIX)):
                        for e in boundaries.measure(bgr, m, np.eye(3), None, w)[0]:
                            count[by] += len(e["photo_px"])
                            got[by] += [(*p, s) for p, s in zip(e["photo_px"], e["photo_sd_px"]) if p]
                for by, v in got.items():
                    v = np.array(v, float).reshape(-1, 3)
                    d, sd = off(v), v[:, 2]
                    few = len(d) < 0.02 * count[by]             # a handful of points says nothing about error
                    out.append({"shape": name, "colour_step": mix, "brightness_step": luma, "grain": grain,
                                "colour_detail": "half" if half else "full", "placed_by": by,
                                "placed_pct": round(100 * len(d) / count[by], 1),
                                **{k: None if few else round(float(f()), 3) for k, f in (
                                    ("lean_px", lambda: np.median(d)), ("error_mid_px", lambda: np.median(abs(d))),
                                    ("error_p95_px", lambda: np.percentile(abs(d), 95)), ("stated_mid_px", lambda: np.median(sd)),
                                    ("within_2_pct", lambda: 100 * (abs(d) < 2 * sd).mean()))}})
    return out


def colour_md(rs):
    L = ["Trial: made pictures whose crops differ in colour, mostly not in brightness; a 120 px disc and a 4 px path. "
         "Lean +: flattened crop reads too large.", ""]
    L += _table(["Shape", "Colour, brightness step", "Grain", "Colour detail", "Placed by", "Placed", "Lean, px", "Middle error (95%), px",
                 "Stated, px", "Within 2"],
                [[r["shape"], f"{r['colour_step']}, {r['brightness_step']}", r["grain"], r["colour_detail"], r["placed_by"],
                  f"{_f(r['placed_pct'])}%", _f(r["lean_px"], 2), f"{_f(r['error_mid_px'], 2)} ({_f(r['error_p95_px'], 2)})",
                  _f(r["stated_mid_px"], 2), f"{_f(r['within_2_pct'])}%"] for r in rs])
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p1 = sub.add_parser("prepare-one")
    p1.add_argument("case")
    p1.add_argument("condition")
    p1.add_argument("seed", type=int)
    p1.add_argument("--full", action="store_true")
    p1.add_argument("--kept")
    pa = sub.add_parser("prepare")
    pa.add_argument("--set", default="library,departures")
    pa.add_argument("--conditions", default="clean,typical,hard")
    pa.add_argument("--seeds", type=bench.seeds_arg, default=[1])
    pa.add_argument("--jobs", type=int, default=3)
    ps = sub.add_parser("score")
    ps.add_argument("only", nargs="*", help="photos whose name has one of these in it")
    ps.add_argument("--out", required=True)
    ps.add_argument("--jobs", type=int, default=4)
    pr = sub.add_parser("report")
    pr.add_argument("dir")
    pr.add_argument("--seeds", type=bench.seeds_arg)
    pl = sub.add_parser("real")
    pl.add_argument("ids", nargs="*")
    pl.add_argument("--colour", action="store_true", help="try placing the points by the map's colour mix as well")
    pc = sub.add_parser("colour")
    for p in (pr, pl, pc):
        p.add_argument("--csv")
        p.add_argument("--md")
    a = ap.parse_args()
    if a.command == "prepare-one":
        cv2.setNumThreads(1)
        print(prepare_one(a.case, a.condition, a.seed, a.full, a.kept))
    elif a.command == "prepare":
        for s in a.seeds:
            open_seed(s)
        todo = [["prepare-one", c["name"], cond, str(s)] for s in a.seeds for g in a.set.split(",") for c in SETS[g]()
                for cond in a.conditions.split(",") if not (KEPT / f"{c['name']}.{cond}.{s}.npz").exists()]
        for c, why in in_parallel(todo, a.jobs):
            print("failed:", *c, "\n", why)
    elif a.command == "score":
        score_all(Path(a.out), a.jobs, a.only)
    elif a.command == "report":
        rs = runs(a.dir, a.seeds)
        write([row(r, q) for r, q in rs], COLUMNS, summary(rs), a.csv, a.md)
    elif a.command == "colour":
        rs = colour_trial()
        write(rs, list(rs[0]), colour_md(rs), a.csv, a.md)
    else:
        rs = real(a.ids, a.colour)
        write(rs, REAL_COLUMNS, real_md(rs), a.csv, a.md)


if __name__ == "__main__":
    main()
