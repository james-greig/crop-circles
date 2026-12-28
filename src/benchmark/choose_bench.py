"""Score the choice of shapes (geometry/choose.py) on synthetic photos, beside today's tracer on the same photos.

    python src/benchmark/fit_bench.py prepare-one ring_6_discs.typical.1 ...    # photo, map, edges, proposals, today's trace
    python src/benchmark/choose_bench.py score --seeds 1-6 --jobs 4 --out DIR   # one JSON a photo (made again only if missing)
    python src/benchmark/choose_bench.py reread DIR                             # read the same choices again, after a change here
    python src/benchmark/choose_bench.py report DIR --md REPORT.md --csv REPORT.csv

On a new map: run fit_bench.py remake on the prepared photos, then the same three lines into a new DIR. The open field is made again by
itself when the map, the measured edges or the proposers have changed (FIELD).

The marks and what each word means: docs/notes/choosing-shapes-2026-12.md. Seeds 101 to 108 are refused.
"""

import argparse
import json
import math
import sys
import time
import traceback
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

from benchmark import fit_bench as fb  # noqa: E402
from benchmark import propose_bench, render, score, twins  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import boundaries, choose, cropmap, evidence, propose  # noqa: E402

FIELD = bench.BENCH_ROOT / "choose_field"
CLOSE_M, COVER, ALONG, STEP_M = propose_bench.CLOSE_M, propose_bench.COVER, propose_bench.ALONG, propose_bench.STEP_M
SHAPE_FOUND = 0.80                          # of the length of its edges that can be seen
MOVE_M = 0.05                               # the proposals are moved this much (sd) for "same answer"
SAME_M, SAME_END_M = 0.05, 0.5              # ... and a shape comes back if it lies this near everywhere, and its ends this near
FOUND = {"clean": 0.998, "typical": 0.998, "hard": 0.97}
SHORT_ARC = 180.0                           # degrees: arcs the design draws for less are judged by their drawn edge (phase-3-plan.md 2.7)
ARC_TOL = {"clean": 0.05, "typical": 0.05, "hard": 0.10}      # m, from the true edge
START = "chosen"                            # the name fit_bench.marks knows this run by


# ---------------------------------------------------------------- one photo's map and open field

def _made_with(about):
    """What a map and an open field were made with: when any of it changes they are made again."""
    return [about["map_sha256"], cropmap.VERSION, choose.FIELD_REACH, choose.FIELD_FROM] + [
        json.dumps(score.plain(evidence.settings_of(m)), sort_keys=True, default=str) for m in (boundaries, propose)]


def _slim(m):
    return {"p_flat": np.asarray(m["p_flat"], np.float32), "tracks": score.plain(list(m["tracks"])), "field_lines": score.plain(list(m["info"].get("field_lines") or []))}


def _full(p_flat, said):
    return {"p_flat": p_flat, "tracks": said["tracks"], "info": {"field_lines": said["field_lines"]}}


def map_and_field(path, about):
    """(the photo's map, its open field as choose.field_of gives it, the seconds the field took), kept in FIELD."""
    at = FIELD / Path(path).name
    want = _made_with(about)
    if at.exists():
        z = np.load(at, allow_pickle=False)
        said = json.loads(str(z["said"]))
        if said["with"] == want:
            field = said["field"] and dict(said["field"], map=_full(z["field"], said["field_map"]))
            return _full(z["map"], said["map"]), field, said["seconds"]
    z = np.load(path, allow_pickle=False)
    bgr, image = (cv2.imdecode(z[k], cv2.IMREAD_COLOR) for k in ("photo", "corrected"))
    sm = cropmap.seen(about["H"], about["lens"], about["camera"]["size"], (image.shape[1], image.shape[0]))
    m = cropmap.crop_map(image, seen_mask=sm, f=about["frame"], **about["map_inputs"])
    if cropmap.digest(m) != about["map_sha256"]:
        raise ValueError("the map does not come out as it was when the edges were measured: run fit_bench.py remake")
    t = time.time()
    field = choose.field_of(bgr, image, {"H": about["H"], "lens": about["lens"], "frame": about["frame"]}, about["map_inputs"], sm)
    spent = time.time() - t
    a, b = _slim(m), _slim(field["map"]) if field else None
    said = {"with": want, "seconds": spent, "map": {k: v for k, v in a.items() if k != "p_flat"}, "field": field and score.plain({k: v for k, v in field.items() if k != "map"}),
            "field_map": b and {k: v for k, v in b.items() if k != "p_flat"}}
    FIELD.mkdir(parents=True, exist_ok=True)
    tmp = at.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, map=a["p_flat"], field=b["p_flat"] if b else np.zeros(0), said=np.array(json.dumps(said)))
    tmp.rename(at)
    return map_and_field(path, about)


def moved(proposals, rng):
    """The same proposals in another order, every number of place and size moved by MOVE_M at random, and an arc's ends along it."""
    out = []
    for k in rng.permutation(len(proposals)):
        p = dict(proposals[k])
        for n in ("cx", "cy", "r", "x0", "y0", "x1", "y1"):
            if n in p:
                p[n] = p[n] + float(rng.normal(0, MOVE_M))
        for n in ("a0", "a1"):
            if n in p:
                p[n] = p[n] + math.degrees(float(rng.normal(0, MOVE_M)) / p["r"])
        out.append(p)
    return out


def choices(path, again=True):
    """What choose.py makes of a prepared photo, and once more with its proposals moved()."""
    kept = fb.load(path)
    a = kept["about"]
    fb.open_seed(a["seed"])
    m, field, spent = map_and_field(path, a)
    cam = {"H": a["H"], "lens": a["lens"], "frame": a["frame"]}
    t = time.time()
    props = kept["proposals"]["proposals"]
    doc = choose.choose(kept["edges"], cam, props, m, field)
    out = {"seconds": {"edges": a["seconds"]["edges"], "propose": a["seconds"]["propose"], "field": round(spent, 1), "choose": round(time.time() - t, 1)}}
    doc["rejected"] = len(doc["rejected"])
    out["doc"] = doc
    if again:
        rng = np.random.default_rng([a["seed"], 77])
        f2 = field and dict(field, proposals=moved(field["proposals"], rng))
        d2 = choose.choose(kept["edges"], cam, moved(props, rng), m, f2)
        out["again"] = {"price": d2["price"]["price"], "shapes": [_ends(s) for s in d2["shapes"]["shapes"] if s["fitted"]]}
    return score.plain(out)


def _ends(s):
    return {k: s[k] for k in ("id", "kind", "flattened_on", "cx", "cy", "r", "a0", "a1", "x0", "y0", "x1", "y1") if k in s}


# ---------------------------------------------------------------- reading them against the truth

def same_shape(a, b):
    """Whether two shapes are the same answer: of one kind, nowhere over SAME_M apart, their ends within SAME_END_M."""
    if a["kind"] != b["kind"] or a["flattened_on"] != b["flattened_on"] and a["kind"] != "line":
        return False
    A, B = fb._points(a, 60), fb._points(b, 60)
    if a["kind"] == "line" and (A[-1] - A[0]) @ (B[-1] - B[0]) < 0:
        if a["flattened_on"] == b["flattened_on"]:
            return False
        B = B[::-1]
    elif a["kind"] == "line" and a["flattened_on"] != b["flattened_on"]:
        return False
    if a["kind"] != "circle" and max(np.hypot(*(A[0] - B[0])), np.hypot(*(A[-1] - B[-1]))) > SAME_END_M:
        return False
    from geometry import fit
    off, _, along, _ = fit.shape(b).at(A)
    on = (along >= 0) & (along <= fit.shape(b).length()) if a["kind"] != "circle" else np.ones(len(A), bool)
    return bool(np.abs(off[on]).max(initial=0) <= SAME_M)


def came_back(a, b):
    """(how many of the shapes a and b, together, have their like in the other, how many there are)."""
    ok = np.array([[same_shape(p, q) for q in b] for p in a], bool).reshape(len(a), len(b))
    return int(ok.any(1).sum() + ok.any(0).sum()), len(a) + len(b)


def ground_lines(tr, shapes):
    """Each shape's points on the ground, and the way into its flattened crop."""
    out = []
    for s in shapes:
        X, N = propose.points_along(s, STEP_M)
        G = tr.to_ground(X)
        M = tr.to_ground(X + 0.05 * N) - G
        out.append((G, M / np.maximum(np.hypot(*M.T), 1e-12)[:, None]))
    return out


def read_edges(tr, lines, kinds):
    """For each true edge, how it is followed: {"by": the line that finds it (the nearest, where several do), "any": found, whatever the kind,
    "pieces": the share of what can be seen of it that all of them together follow, "twice": how many find it}."""
    pairs = propose_bench.compare(tr.edges, lines)
    out = []
    for k, e in enumerate(tr.edges):
        mine = [(off, j, c, a) for (q, j), (c, a, off) in pairs.items() if q == k]
        full = sorted((off, j) for off, j, c, a in mine if c >= COVER and a >= ALONG)
        right = [j for _, j in full if kinds[j] in propose_bench.RIGHT_KIND[e["kind"]] or kinds[j] == e["kind"]]
        near = [lines[j] for _, j, _, a in mine if a >= ALONG]
        out.append({"by": right[0] if right else None, "any": bool(full), "twice": len(right), "pieces": _followed(e, near)})
    return out


def _followed(e, lines):
    """The share of what can be seen of edge e that lies along any of lines, facing the same way."""
    see, ok = e["see"], np.zeros(len(e["P"]), bool)
    for X, M in lines:
        d, i = cKDTree(X).query(e["P"])
        ok |= (np.abs(((e["P"] - X[i]) * M[i]).sum(1)) <= CLOSE_M) & (d <= math.hypot(CLOSE_M, STEP_M)) & ((M[i] * e["N"]).sum(1) >= propose_bench.FACING)
    return float(ok[see].mean())


def under_points(tr, lines):
    """What lies under each point of each line: "design" (within CLOSE_M of a true edge, seen or hidden), "damage", "wheel track" or "nothing".
    Nothing: the crop does not change there. Where two fit, the first."""
    a = tr.about
    gppm, half = a["gppm"], a["half"]
    P = [e["P"] for s in tr.case["design"]["shapes"] for e in propose_bench.shape_edges(s)]
    B = np.eye(2) if tr.case["build"] is None else np.array(tr.case["build"], float)
    tree = cKDTree(np.concatenate(P) @ B.T) if P else None

    def rim(mask):
        m = mask.astype(np.uint8)
        r = (cv2.dilate(m, np.ones((3, 3), np.uint8)) - cv2.erode(m, np.ones((3, 3), np.uint8))).astype(bool)
        return propose_bench.near_mask(r, gppm, CLOSE_M) if r.any() else np.zeros(mask.shape, bool)
    d_rim, hurt = rim(tr.design > 0), tr.kept["damage"]
    hurt = rim(hurt) | hurt
    out = []
    for X, _ in lines:
        i = np.clip(np.floor((half - X[:, 1]) * gppm).astype(int), 0, len(hurt) - 1)
        j = np.clip(np.floor((X[:, 0] + half) * gppm).astype(int), 0, len(hurt) - 1)
        on = np.full(len(X), "nothing", dtype="U12")
        for p, u in a["tramlines"]:
            d = (X[:, 0] - p[0]) * -u[1] + (X[:, 1] - p[1]) * u[0]
            on[np.abs(np.abs(d) - render.GAUGE_M / 2) < render.TRACK_M / 2 + CLOSE_M] = "wheel track"
        on[hurt[i, j]] = "damage"
        near = tree.query(X)[0] <= math.hypot(CLOSE_M, STEP_M / 2) if tree else np.zeros(len(X), bool)
        on[near | d_rim[i, j]] = "design"
        out.append(on)
    return out


def under(tr, lines):
    """under_points in metres of each line: {"design", "damage", "wheel track", "nothing"}."""
    out = []
    for (X, _), on in zip(lines, under_points(tr, lines)):
        step = float(np.median(np.hypot(*np.diff(X, axis=0).T))) if len(X) > 1 else 0.0
        out.append({k: round(float((on == k).sum()) * step, 2) for k in ("design", "damage", "wheel track", "nothing")})
    return out


def _mostly(u):
    return max(u, key=lambda k: u[k])


def listed(tr, e, late, outlines, seen, accepted=()):
    """The share of what can be seen of true edge e that lies along something undecided, an outline, or crop marked unknown (or, given
    them, along accepted shapes)."""
    P = e["P"][e["see"]]
    ok = ~seen.readable(tr.to_frame(P))
    for X in [G for G, _ in late] + outlines + [G for G, _ in accepted]:
        ok |= cKDTree(X).query(P)[0] <= math.hypot(CLOSE_M, STEP_M)
    return float(ok.mean())


def dense(P):
    """The points of an outline, filled in every STEP_M."""
    P = np.asarray(P, float).reshape(-1, 2)
    if len(P) < 2:
        return P
    return propose_bench._spaced(P)[0]


def read(path, got):
    """One photo's marks, from what choices() gave."""
    tr = fb.Truth(fb.load(path))
    a, doc = tr.about, got["doc"]
    shapes = [s for s in doc["shapes"]["shapes"] if s["fitted"]]
    lines = ground_lines(tr, shapes)
    now = fb.today_edges(tr)
    today = fb._today(path, tr)
    ours, theirs = read_edges(tr, lines, [s["kind"] for s in shapes]), read_edges(tr, [(G, M) for _, G, M in now], [k for k, _, _ in now])
    which = {k: shapes[q["by"]]["id"] for k, q in enumerate(ours) if q["by"] is not None}
    rows = fb.read_fit(tr, doc["shapes"], which)
    m = map_and_field(path, a)[0]
    seen = choose._Seen(tr.kept["edges"], tr.camera, m)
    late = ground_lines(tr, [s for s in doc["undecided_shapes"] if s["fitted"]])
    outs = [dense(tr.to_ground(np.array(o["points"]))) for o in doc["outlines"] if len(o["points"])]
    edges = []
    for k, (e, q, t) in enumerate(zip(tr.edges, ours, theirs)):
        row = {x: e[x] for x in ("shape", "kind", "size", "length_m", "seen_m", "base")}
        row.update(found=q["by"] is not None, found_today=t["by"] is not None, any=q["any"], any_today=t["any"], twice=q["twice"], pieces=round(q["pieces"], 3),
                   as_=shapes[q["by"]]["kind"] if q["by"] is not None else None)
        if q["by"] is None:
            row.update(listed=round(listed(tr, e, late, outs, seen), 3), listed_or_accepted=round(listed(tr, e, late, outs, seen, lines), 3))
        edges.append(row)
    lie, lie_today = under(tr, lines), under(tr, [(G, M) for _, G, M in now])
    out = {"key": tr.kept["key"], "case": a["case"], "condition": a["condition"], "seed": a["seed"], "tags": tr.case["tags"], "map_version": a["map_version"], "today": today,
           "price": doc["price"], "seconds": got["seconds"], "edges": edges, "tried": doc["tried"], "under_today": lie_today,
           "accepted": [{"id": s["id"], "kind": s["kind"], "length_m": s["length_m"], "on": _mostly(u), "under": u} for s, u in zip(shapes, lie)],
           "near_ties": sum(s["near_tie"] for s in doc["accepted"]), "not_fitted": [s["id"] for s in doc["shapes"]["shapes"] if not s["fitted"]],
           "undecided": [{"kind": s["kind"], "why": s["why"], "length_m": s["length_m"]} for s in doc["undecided"]],
           "outlines_m": round(sum(o["length_m"] for o in doc["outlines"]), 1),
           "runs": [{"start": START, "seconds": got["seconds"]["choose"], "shapes": len(shapes), "rows": rows, "bows": fb.bows(tr, rows), "twins": fb.read_twins(tr, doc["shapes"], rows)}]}
    if "again" in got:
        out["again"] = [*came_back([_ends(s) for s in shapes], got["again"]["shapes"]), got["again"]["price"]]
    gone = [e for e in propose_bench.not_built(tr.case)]
    if a["case"] == "spokes_one_missing":
        gone = _spokes_gone(tr.case)
    if gone:
        out["nothing_there"] = [_followed(e, lines) for e in gone]
    return score.plain(out)


def _spokes_gone(case):
    """The spoke of designs.py's "spokes" that "spokes_one_missing" lacks."""
    has = [json.dumps(score.plain(s), sort_keys=True) for s in case["design"]["shapes"]]
    out = []
    for s in bench.case_named("spokes")["design"]["shapes"]:
        if s["type"] == "path" and json.dumps(score.plain(s), sort_keys=True) not in has:
            out += [dict(e, see=np.ones(len(e["P"]), bool)) for e in propose_bench.shape_edges(s)]
    return out


def _score_file(job):
    path, out, only_read = job
    key = Path(path).stem
    raw = Path(out) / "choices" / f"{key}.json"
    try:
        cv2.setNumThreads(1)
        if not raw.exists():
            if only_read:
                return key, None
            raw.write_text(json.dumps(choices(path)))
        r = read(path, json.loads(raw.read_text()))
    except Exception as e:                          # a photo that fails is a result too
        r = {"key": key, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-1500:]}
    (Path(out) / f"{key}.json").write_text(json.dumps(r) + "\n")
    return key, r.get("traceback")


def score_all(paths, out, jobs, only_read=False):
    from concurrent.futures import ProcessPoolExecutor
    (Path(out) / "choices").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(jobs) as ex:
        for key, tb in ex.map(_score_file, [(str(p), str(out), only_read) for p in paths]):
            if tb:
                print(key, *tb.strip().splitlines()[-4:], sep="\n   ", flush=True)


# ---------------------------------------------------------------- over many photos

def _sum(v):
    v = list(v)
    return (sum(map(bool, v)) / len(v), len(v)) if v else (None, 0)


def shapes_found(r, key):
    """For each shape of the design with an edge that can be seen: (at least SHAPE_FOUND of its length found, every edge found)."""
    out = {}
    for e in r["edges"]:
        out.setdefault(e["shape"], []).append(e)
    return [(sum(e["seen_m"] for e in es if e[key]) >= SHAPE_FOUND * sum(e["seen_m"] for e in es), all(e[key] for e in es)) for es in out.values()]


def sweep(r, row):
    """The angle the design draws a true circular edge for, degrees: 360 for a circle, None for a line."""
    if row["kind"] == "line":
        return None
    s = bench.case_named(r["case"])["design"]["shapes"][row["shape"]]
    return (s["a1"] - s["a0"]) % 360 or 360.0 if s["type"] == "arc" else 360.0


def round_marks(rs, cond):
    """The marks of docs/phase-3-plan.md 2.7 as changed on 2026-12-27. Short arcs, under SHORT_ARC degrees in the design: the middle distance
    from drawn edge to true edge and today's (m), over those both found; the share of those found within ARC_TOL; and, not marks, today's share
    and the middle radius error (%), today's beside it. Rounder edges: the middle radius error (%). Edges planted off round are left out."""
    apart, radius, longer, near, near_today = [], [], [], [], []
    for r in rs:
        for q in r["runs"][0]["rows"]:
            if q["kind"] == "line" or q["off_true"]:
                continue
            t, short = r["today"]["edges"].get(str(q["edge"])), sweep(r, q) < SHORT_ARC
            if short and "apart" in q:
                near.append(q["apart"] <= ARC_TOL[cond])
            if short and t:
                near_today.append(t["apart"] <= ARC_TOL[cond])
            if t and "dr" in q:
                true = fb._radius(r, q)
                (radius if short else longer).append((100 * q["dr"] / true, 100 * t["dr"] / true))
                if short:
                    apart.append((q["apart"], t["apart"]))
    two = lambda v: [fb._mid(x) for x in zip(*v)] if v else [None, None]  # noqa: E731
    return {"arc_apart": two(apart), "arcs_both": len(apart), "arc_near": _sum(near), "arc_near_today": _sum(near_today),
            "arc_radius": two(radius), "longer_radius": two(longer), "longer": len(longer)}


def marks(results, cond):
    """Every mark of the note for one condition."""
    rs = [r for r in results if r["condition"] == cond]
    m = fb.marks(rs, cond, START)
    f, g = [q for r in rs for q in shapes_found(r, "found")], [q for r in rs for q in shapes_found(r, "found_today")]
    m.update(shapes=_sum(a for a, _ in f), shapes_today=_sum(a for a, _ in g), whole=_sum(b for _, b in f), whole_today=_sum(b for _, b in g))
    es = [e for r in rs for e in r["edges"]]
    lost = [e for e in es if not e["found"]]
    m.update(edges=_sum(e["found"] for e in es), edges_today=_sum(e["found_today"] for e in es), any=_sum(e["any"] for e in es), any_today=_sum(e["any_today"] for e in es),
             listed=_sum(e["listed"] >= COVER for e in lost), listed2=_sum(e["listed_or_accepted"] >= COVER for e in lost),
             pieces=sum(e["pieces"] >= COVER for e in lost), twice=sum(e["twice"] > 1 for e in es))
    tot = lambda us, k: sum(u[k] for u in us)  # noqa: E731
    acc = [s for r in rs for s in r["accepted"]]
    for k, name in (("nothing", "invented"), ("damage", "on_damage"), ("wheel track", "on_tracks")):
        m[name], m[name + "_today"] = tot([s["under"] for s in acc], k), tot([u for r in rs for u in r["under_today"]], k)
        m[name + "_shapes"] = sum(s["on"] == k for s in acc)
    n = [r["again"] for r in rs if "again" in r]
    m["same"] = (sum(a for a, _, _ in n) / max(sum(b for _, b, _ in n), 1), sum(b for _, b, _ in n)) if n else (None, 0)
    m["minutes"] = max((sum(r["seconds"].values()) / 60 for r in rs), default=None)
    m["price"] = [f([r["price"]["price"] for r in rs]) for f in (min, np.median, max)] if rs else None
    m["least"] = sum(r["price"]["price"] <= choose.PRICE_LEAST for r in rs)
    m.update(round_marks(rs, cond))
    bare = [r for r in rs if r["case"] == "bare_ring"]
    m["bare"] = [sum(s["on"] not in ("design", "damage") for r in bare for s in r["accepted"]), sum(s["on"] == "damage" for r in bare for s in r["accepted"]), len(bare)]
    gone = [r for r in rs if "nothing_there" in r]
    m["missing_spoke"] = (sum(max(r["nothing_there"]) >= 0.5 for r in gone), len(gone))
    kinds = {"neat": [], "flawed": []}
    for r in rs:
        for p in twins.pairs():
            for side in kinds:
                if p[side]["name"] == r["case"] and p["flaw"] != "one spoke missing":
                    kinds[side] += [e["found"] and e["as_"] == e["base"] for e in r["edges"] if e["shape"] in p[f"part_{side}"]]
    m["kinds"] = [_sum(kinds["neat"]), _sum(kinds["flawed"])]
    m["near_ties"], m["undecided"], m["accepted"] = sum(r["near_ties"] for r in rs), sum(len(r["undecided"]) for r in rs), len(acc)
    m["not_fitted"] = sum(len(r["not_fitted"]) for r in rs)
    return m


def _even(a, b):
    """Whether two shares are within the neutrality mark of each other."""
    return "–" if a[0] is None or b[0] is None else f"{fb._cell(a)} / {fb._cell(b)}" + (" ✓" if 100 * abs(a[0] - b[0]) <= twins.EQUAL_POINTS + 1e-9 else " ✗")


def report(results):
    bad = [r for r in results if r.get("error")]
    results = [r for r in results if not r.get("error")]
    conds = [c for c in fb.CONDS if any(r["condition"] == c for r in results)]
    ms = {c: marks(results, c) for c in conds}
    L = [f"{len(results)} photos, seeds {sorted({r['seed'] for r in results})}, map version {sorted({r['map_version'] for r in results})}; {len(bad)} failed.", ""]
    L += [f"- {r['key']}: {r['error']}" for r in bad]
    L += ["Today's figures in brackets, from its trace of the same photos on the same machine, read the same way. ✓ and ✗: the marks of docs/notes/choosing-shapes-2026-12.md, "
          "with short arcs (under half a circle) judged by their drawn edge, as docs/phase-3-plan.md 2.7 has it since 2026-12-27.", "",
          "## The marks", "", "| | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    num = lambda v, n=3: "–" if v is None else f"{v:.{n}f}"  # noqa: E731
    tick = lambda ok: " ✓" if ok else " ✗"  # noqa: E731

    def add(name, f):
        L.append(f"| {name} | " + " | ".join(str(f(ms[c], c)) for c in conds) + " |")
    two = lambda k, mark=None: lambda m, c: f"{fb._cell(m[k], mark and mark(c))}; today {fb._cell(m[k + '_today'])}"  # noqa: E731
    add("Photos", lambda m, c: m["photos"])
    add("**True shapes found**", two("shapes", lambda c: lambda v: v >= FOUND[c]))
    add("... every edge of theirs found (not a mark)", two("whole"))
    add("... edges found (not a mark)", two("edges"))
    add("... edges found, whatever the kind of shape (not a mark)", two("any"))
    add("**Missed edges listed** as undecided, outline or unknown", lambda m, c: fb._cell(m["listed"], lambda v: v == 1))
    add("... or in part accepted (not a mark)", lambda m, c: fb._cell(m["listed2"]))
    add("**Invented**, m of accepted edge where the crop does not change (today)", lambda m, c: f"{m['invented']:.1f} ({m['invented_today']:.1f})"
        + tick(m["invented"] <= (m["invented_today"] if c == "hard" else 0.0)))
    pair = lambda v, k, n: "–" if v[0] is None else f"{k * v[0]:.{n}f} ({k * v[1]:.{n}f})"  # noqa: E731
    better = lambda v: "" if v[0] is None else tick(v[0] <= v[1])  # noqa: E731
    add("**Middle radius error**, circles and arcs of half a circle or more, % (today); how many", lambda m, c: pair(m["longer_radius"], 1, 3) + better(m["longer_radius"]) + f"; {m['longer']}")
    add("**Short arcs: middle distance of drawn edge from true edge**, mm (today); how many", lambda m, c: pair(m["arc_apart"], 1000, 2) + better(m["arc_apart"]) + f"; {m['arcs_both']}")
    add("**Short arcs found: drawn edge within 5 cm** (10 cm on hard photos)", two("arc_near", lambda c: lambda v: v >= 0.95))
    add("... short arcs' radius error, % (today) (not a mark)", lambda m, c: pair(m["arc_radius"], 1, 3))
    add("... radius error, circles and all arcs together, % (today) (the mark until 2026-12-27, not one now)", lambda m, c: pair([m["radius_pct"], m["radius_pct_today"]], 1, 3))
    add("... whole circles only (not a mark)", lambda m, c: f"{num(m['round_pct'])} ({num(m['round_pct_today'])})")
    add("... drawn edge, every edge found, mm (not a mark)", lambda m, c: " (".join(num(v and 1000 * v, 1) for v in m["apart"]) + ")")
    add("**Circles within tolerance**", two("tolerance", lambda c: lambda v: v >= 0.95))
    add("**Planted departures recovered**", two("departures", lambda c: lambda v: v >= 0.95))
    add("**Round edges called not round**", lambda m, c: fb._cell(m["called"], lambda v: v <= 0.05))
    add("**Neutral: found**, neat / flawed", lambda m, c: _even(m["found_neat"], m["found_flawed"]))
    add("**Neutral: the same kind of shape**, neat / flawed", lambda m, c: _even(*m["kinds"]))
    add("**Neutral: flaw within two of its errors**", lambda m, c: fb._cell(m["recovered"], lambda v: v >= 0.95))
    add("... within 2 cm (4 cm) (not a mark)", two("recovered_close"))
    add("**Nothing where the spoke is missing**: photos with a shape there", lambda m, c: "–" if not m["missing_spoke"][1] else f"{m['missing_spoke'][0]} of {m['missing_spoke'][1]}" + tick(not m["missing_spoke"][0]))
    add("**Bare ring**: shapes accepted beside the ring (on damage; photos)", lambda m, c: "–" if not m["bare"][2] else f"{m['bare'][0]} ({m['bare'][1]}; {m['bare'][2]})" + tick(not m["bare"][0]))
    add("**Same answer**, proposals moved", lambda m, c: fb._cell(m["same"], lambda v: v >= 0.95))
    add("**Longest photo**, minutes", lambda m, c: f"{m['minutes']:.1f}" + tick(m["minutes"] <= 10))
    L += ["", "## Reported, not judged", "", "| | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    add("Accepted shapes; near ties; undecided", lambda m, c: f"{m['accepted']}; {m['near_ties']}; {m['undecided']}")
    add("Accepted mostly on damage, shapes; m (today, m)", lambda m, c: f"{m['on_damage_shapes']}; {m['on_damage']:.0f} ({m['on_damage_today']:.0f})")
    add("Accepted mostly on wheel tracks, shapes; m (today, m)", lambda m, c: f"{m['on_tracks_shapes']}; {m['on_tracks']:.0f} ({m['on_tracks_today']:.0f})")
    add("Accepted mostly where nothing is, shapes", lambda m, c: m["invented_shapes"])
    add("True edges with two accepted shapes along them", lambda m, c: m["twice"])
    add("Edges found only in pieces", lambda m, c: m["pieces"])
    add("Accepted, then not fitted", lambda m, c: m["not_fitted"])
    add("Price of a number: least, middle, most (photos at the least price)", lambda m, c: " / ".join(f"{v:.2f}" for v in m["price"]) + f" ({m['least']})")
    L += ["", "## Edges by kind and size", "", "| Condition | Edge | Edges | Found (today) | Found as another kind | In pieces | Middle seen, m, of those missed |", "|---|---|---|---|---|---|---|"]
    for c in conds:
        by = {}
        for r in results:
            if r["condition"] == c:
                for e in r["edges"]:
                    by.setdefault((e["kind"], e["size"]), []).append(e)
        for (kind, size), es in sorted(by.items()):
            lost = [e for e in es if not e["found"]]
            L.append(f"| {c} | {kind}: {size} | {len(es)} | {len(es) - len(lost)} ({sum(e['found_today'] for e in es)}) | {sum(e['any'] for e in lost)} | {sum(e['pieces'] >= COVER for e in lost)} "
                     f"| {'–' if not lost else round(float(np.median([e['seen_m'] for e in lost])), 1)} |")
    L += ["", "## Photos where a shape was missed or something was accepted off the design", "", "| Photo | Price | Shapes missed | Edges missed | Accepted on damage, tracks, nothing | Same answer |", "|---|---|---|---|---|---|"]
    for r in sorted(results, key=lambda r: r["key"]):
        f = [a for a, _ in shapes_found(r, "found")]
        off = [sum(s["on"] == k for s in r["accepted"]) for k in ("damage", "wheel track", "nothing")]
        if not all(f) or any(off):
            L.append(f"| {r['key']} | {r['price']['price']:.2f} | {len(f) - sum(f)} of {len(f)} | {sum(not e['found'] for e in r['edges'])} of {len(r['edges'])} | {off[0]}, {off[1]}, {off[2]} "
                     f"| {'–' if 'again' not in r else '%d of %d' % tuple(r['again'][:2])} |")
    return L


COLUMNS = ("case", "condition", "seed", "price", "shape", "kind", "size", "sweep", "length_m", "seen_m", "found", "found_today", "any", "as_", "twice", "pieces", "listed", "listed_or_accepted",
           "dr", "dc", "off", "apart", "today_dr", "today_dc", "today_off", "today_apart")


def write_csv(results, path):
    """A row a true edge: whether and as what it was found, and its errors where it was, in metres, today's beside them."""
    import csv
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLUMNS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in results:
            if r.get("error"):
                continue
            by = {q["edge"]: q for q in r["runs"][0]["rows"]}
            for k, e in enumerate(r["edges"]):
                now = r["today"]["edges"].get(str(k)) or {}
                d = {**by.get(k, {}), **e, "sweep": sweep(r, e), **{x: r[x] for x in ("case", "condition", "seed")}, "price": r["price"]["price"], **{f"today_{x}": v for x, v in now.items()}}
                w.writerow({x: f"{d[x]:.5g}" if isinstance(d.get(x), float) else d.get(x) for x in COLUMNS})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("score")
    c.add_argument("--seeds", required=True, help="1-6, or 9,10")
    c.add_argument("--from", dest="kept", default=str(fb.KEPT))
    c.add_argument("--only", help="only photos whose name has one of these in it, comma between")
    c.add_argument("--jobs", type=int, default=2)
    c.add_argument("--out", required=True)
    r = sub.add_parser("reread")
    r.add_argument("dir")
    r.add_argument("--from", dest="kept", default=str(fb.KEPT))
    r.add_argument("--jobs", type=int, default=2)
    q = sub.add_parser("report")
    q.add_argument("dir")
    q.add_argument("--md")
    q.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "report":
        results = fb.read_results(a.dir)
        text = "\n".join(report(results)) + "\n"
        Path(a.md).write_text(text) if a.md else print(text)
        if a.csv:
            write_csv(results, a.csv)
        return
    if a.cmd == "reread":
        score_all([Path(a.kept) / f"{p.stem}.npz" for p in sorted((Path(a.dir) / "choices").glob("*.json"))], a.dir, a.jobs, True)
        return
    lo, _, hi = a.seeds.partition("-")
    seeds = set(range(int(lo), int(hi) + 1)) if hi else {int(v) for v in a.seeds.split(",")}
    for s in seeds:
        fb.open_seed(s)
    paths = [p for p in sorted(Path(a.kept).glob("*.npz")) if not p.stem.endswith(".tmp") and int(p.stem.rsplit(".", 1)[1]) in seeds
             and (not a.only or any(w in p.stem for w in a.only.split(",")))]
    score_all(paths, a.out, a.jobs)


if __name__ == "__main__":
    main()
