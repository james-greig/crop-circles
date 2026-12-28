#!/usr/bin/env python3
"""Today's tracer (geometry/vectorise.py) on synthetic photos with crop as rough as in real ones (rough.py; docs/benchmark.md, "Rough photos").

    rough_bench.py keys --seeds 41-59         the photos: for each seed (one real photo's crop) three designs of paths that meet and three others
    rough_bench.py one KEY --out DIR          make the photo, trace it, score it: DIR/photos/KEY.npz and DIR/scores/KEY.json
    rough_bench.py report DIR [--csv FILE]
    rough_bench.py compare OLD NEW            two folders, the same photos traced by two versions of the tracer

KEY is NAME.rough.SEED. The whole pipeline is run (correction, then tracing) and the measured layer is scored. To compare two tracers, run the same
keys from two checkouts into two folders. A photo kept in DIR is scored again without tracing, but only if src/geometry is as it was.

What the scores mean is as on the local branch geometry/false-lines (fit_bench.py, choose_bench.py and false_lines_bench.py there), so the figures
can be set beside those in docs/notes/rough-photos-2026-12.md. Seeds 101 to 108 are refused.
"""

import argparse
import csv
import hashlib
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

from benchmark import propose_bench, render, rough, score  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import propose  # noqa: E402
from geometry import shapes as shp  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

SEALED = range(101, 109)
MEET = ("neat", "bend_3", "step_20cm")
PLAIN = ("concentric_rings", "departing_edges", "flower", "pinwheel", "ring_6_discs", "spokes", "star", "thin_outer_ring")
CLOSE_M, COVER, ALONG, STEP_M = propose_bench.CLOSE_M, propose_bench.COVER, propose_bench.ALONG, propose_bench.STEP_M
SHAPE_FOUND = 0.80                          # of the length of its edges that can be seen
READ_M = 0.35                               # the trace is read this near a true edge
SHOWN_M = 0.13                              # an edge shows if the drawing differs this far to either side of it
UNDER = ("design", "damage", "wheel track", "nothing")


def open_seed(seed):
    if seed in SEALED:
        raise SystemExit(f"seed {seed} is kept for the final score (docs/phase-3-plan.md, 2.7)")


def keys(seeds):
    out = []
    for k, s in enumerate(seeds):
        open_seed(s)
        out += [f"meeting_{n}.rough.{s}" for n in MEET] + [f"{PLAIN[(3 * k + j) % len(PLAIN)]}.rough.{s}" for j in range(3)]
    return out


# ---------------------------------------------------------------- one photo, taken through today's pipeline

def tracer_sha256():
    """Tells one version of the tracer from another: every Python file of src/geometry."""
    h = hashlib.sha256()
    for p in sorted((SRC / "geometry").glob("*.py")):
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def prepare_one(key, folder):
    """The photo KEY taken through the whole of today's pipeline and kept: the photo, its corrected image, the trace (measured layer) and what is
    needed of the truth."""
    name, cond, seed = key.rsplit(".", 2)
    seed = int(seed)
    open_seed(seed)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    fid = bench.SUPPORTED_FID.format(seed % 10000)
    made_by, t0, shot, take = tracer_sha256(), time.time(), {}, render.photo
    sc = render.scene(bench.case_named(name), cond, seed)

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)
    bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(bench.BENCH_ROOT)) as tmp, mock.patch.object(render, "photo", photo):
        traced = bench.stage_b(sc, Path(tmp), fid, idealise=False)[1]["traced"]
        kept = {k: np.frombuffer((Path(tmp) / d / f"{fid}.jpg").read_bytes(), np.uint8) for k, d in (("photo", "photos"), ("corrected", "rectified"))}
    cam = shot["camera"]
    about = {"case": name, "condition": cond, "seed": seed, "H": traced["H"], "lens": traced["lens"],
             "camera": {"H": np.asarray(cam["H"]).tolist(), "k": float(cam["k"]), "centre": np.asarray(cam["centre"]).tolist(),
                        "diag": float(cam["diag"]), "size": [int(v) for v in cam["size"]]},
             "gppm": sc["gppm"], "half": sc["half"], "tramlines": [[p.tolist(), u.tolist()] for p, u in sc["tramlines"]],
             "today": {"shapes": traced["layers"]["measured"], "A": traced["A"], "frame": traced["frame"]},
             "tracer_sha256": made_by, "seconds": round(time.time() - t0, 1)}
    path = folder / f"{key}.npz"
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, damage=np.packbits(sc["damage_mask"].astype(bool)), about=np.array(json.dumps(score.plain(about))), **kept)
    tmp.rename(path)
    return path


def load(path):
    """A kept photo's truth and trace. The files that geometry/false-lines keeps can be read too: they hold the same and more."""
    z = np.load(path, allow_pickle=False)
    about = json.loads(str(z["about"]))
    n = render.ground_frame(about["gppm"], about["half"])[1]
    sha = {k: hashlib.sha256(z[k].tobytes()).hexdigest() for k in ("photo", "corrected")}
    return Truth(about, np.unpackbits(z["damage"])[:n * n].reshape(n, n).astype(bool), Path(path).stem, sha)


class Truth:
    """A photo's true edges on the ground, and the trace made of it."""

    def __init__(self, about, damage, key=None, sha=None):
        self.about, self.damage, self.key, self.sha = about, damage, key, sha
        self.case = bench.case_named(about["case"])
        self.design = render.paint_design(self.case["design"]["shapes"], about["gppm"], about["half"], self.case["build"])
        self.edges = propose_bench.true_edges(self.case, self.design > 0, damage, about["gppm"], about["half"])
        c = about["camera"]
        self.cam = {"H": np.array(c["H"]), "k": c["k"], "centre": np.array(c["centre"]), "diag": c["diag"], "size": c["size"]}
        for e in self.edges:
            e["base"] = "line" if "line" in e["kind"] else e["kind"]
            e["true"] = _lsq(e["base"], e["P"][e["see"]] if "off true" in e["size"] else e["P"])
            e["off"] = "off true" in e["size"] or e["kind"] == "bowed line"


# ---------------------------------------------------------------- scoring it

def _lsq(kind, P):
    """The circle (x, y, r) or line (middle x, y, degrees) nearest to points."""
    if kind != "line":
        return np.array(score.fit_circle(P), float)
    m, u, _ = propose.fit_line(P)
    if u @ (P[-1] - P[0]) < 0:
        u = -u
    return np.array([*m, math.degrees(math.atan2(u[1], u[0]))])


def _errors(e, got):
    """How far a reading (_lsq's numbers) is from true edge e, in metres: "apart", the root mean square distance between the two along what can be seen
    of it, and for round edges "dr", the radius less the true one."""
    P = e["P"][e["see"]]
    if e["base"] != "line":
        return {"dr": float(got[2] - e["true"][2]), "apart": float(np.sqrt(((np.hypot(*(P - got[:2]).T) - got[2]) ** 2).mean()))}
    a = math.radians(got[2])
    return {"apart": float(np.sqrt((((P - got[:2]) @ [-math.sin(a), math.cos(a)]) ** 2).mean()))}


def shape_lines(shapes):
    """Every edge of a trace's shapes, in the trace's metres: [(which shape, edge)] (propose_bench.shape_edges)."""
    out = []
    for i, s in enumerate(shapes):
        if s["type"] == "polygon" and s.get("mids"):
            s = dict(s, points=shp.outline(s, 0.02))
        out += [(i, q) for q in propose_bench.shape_edges(s)]
    return out


def today_edges(tr):
    """Every edge of the trace on the ground: [(kind, points, unit normals into the flattened crop)]."""
    t = tr.about["today"]
    go = bench._to_trace(bench._corrected(tr.cam, tr.about["H"], tr.about["lens"]), t["frame"], t["A"])
    out = []
    for _, q in shape_lines(t["shapes"]):
        G = score.to_ground(go, q["P"])
        M = score.to_ground(go, q["P"] + 0.05 * q["N"]) - G
        out.append((q["kind"], G, M / np.maximum(np.hypot(*M.T), 1e-12)[:, None]))
    return out


def shown(shapes):
    """For each of shape_lines, which of its points show in the drawing: pieces are painted one over another (a gap in a ring is standing crop painted
    over a whole circle), and an edge under a later piece is not in the picture."""
    edges = [q for _, q in shape_lines(shapes)]
    half = max([1.0] + [float(np.abs(q["P"]).max()) for q in edges if len(q["P"])]) + 2
    n = int(32 * half)
    drawn = vz.paint(shapes, {"cx": n / 2, "cy": n / 2, "s": 1.0, "work": 16.0, "A": None, "Ainv": None}, (n, n)) > 0

    def at(P):
        return drawn[np.clip(np.round(n / 2 - P[:, 1] * 16).astype(int), 0, n - 1), np.clip(np.round(n / 2 + P[:, 0] * 16).astype(int), 0, n - 1)]
    return [at(q["P"] + SHOWN_M * q["N"]) != at(q["P"] - SHOWN_M * q["N"]) for q in edges]


def edges_found(tr, now):
    """For each true edge, whether one edge of the trace of the right kind follows it, on the right side, along COVER of what can be seen of it."""
    pairs = propose_bench.compare(tr.edges, [(G, M) for _, G, M in now])
    return [any(q == k and c >= COVER and a >= ALONG and (now[j][0] in propose_bench.RIGHT_KIND[e["kind"]] or now[j][0] == e["kind"])
                for (q, j), (c, a, _) in pairs.items()) for k, e in enumerate(tr.edges)]


def shapes_found(edges):
    """For each shape of the design with an edge that can be seen: whether at least SHAPE_FOUND of the length of its edges is found."""
    out = {}
    for e in edges:
        out.setdefault(e["shape"], []).append(e)
    return [sum(e["seen_m"] for e in es if e["found"]) >= SHAPE_FOUND * sum(e["seen_m"] for e in es) for es in out.values()]


def read_today(tr, now):
    """{true edge: _errors of the trace} for each edge of which at least half of what can be seen is drawn: read off the one edge of the trace that follows
    it best, or off all of them near it where no one follows 80%."""
    lines = [(G, M) for _, G, M in now]
    got = propose_bench.compare(tr.edges, lines, READ_M)
    out = {}
    for k, e in enumerate(tr.edges):
        near = sorted(((off, j) for (q, j), (cover, _, off) in got.items() if q == k and cover >= COVER))
        use = [near[0][1]] if near else [j for (q, j) in got if q == k]
        X = []
        for j in use:
            G, M = lines[j]
            d, i = cKDTree(e["P"][e["see"]]).query(G)
            i = np.minimum(i, e["see"].sum() - 1)
            X.append(G[(d <= math.hypot(READ_M, STEP_M)) & ((M * e["N"][e["see"]][i]).sum(1) >= propose_bench.FACING)])
        X = np.concatenate(X) if X else np.zeros((0, 2))
        if len(X) >= 6 and (cKDTree(X).query(e["P"][e["see"]])[0] <= math.hypot(READ_M, STEP_M)).mean() >= 0.5:
            out[k] = _errors(e, _lsq(e["base"], X))
    return out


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
    d_rim, hurt = rim(tr.design > 0), tr.damage
    hurt = rim(hurt) | hurt
    out = []
    for X in lines:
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


def metres(tr, now, seen):
    """Metres of the trace's edges that show, by what is under them."""
    out = dict.fromkeys(UNDER, 0.0)
    use = [(G, s) for (_, G, _), s in zip(now, seen) if len(G) > 1]
    for (G, s), on in zip(use, under_points(tr, [G for G, _ in use])):
        step = float(np.median(np.hypot(*np.diff(G, axis=0).T)))
        for u in UNDER:
            out[u] += float((s & (on == u)).sum() * step)
    return out


def score_trace(tr):
    """Every score of one kept photo."""
    now = today_edges(tr)
    read = read_today(tr, now)
    edges = [{**{x: e[x] for x in ("shape", "kind", "size", "length_m", "seen_m")}, "found": f, "off_true": e["off"], **read.get(k, {})}
             for k, (e, f) in enumerate(zip(tr.edges, edges_found(tr, now)))]
    a = tr.about
    return score.plain({"key": tr.key, "case": a["case"], "seed": a["seed"], "crop": rough.crop(a["seed"])["id"], "tracer_sha256": a.get("tracer_sha256"),
                        "photo_sha256": tr.sha and tr.sha["photo"], "corrected_sha256": tr.sha and tr.sha["corrected"], "edges": edges,
                        "shapes": shapes_found(edges), "shows_m": metres(tr, now, shown(a["today"]["shapes"]))})


def one(key, folder):
    """Make, trace and score one photo. A photo that fails is a result too, and leaves no old score behind."""
    name, cond, seed = key.rsplit(".", 2)
    if cond != "rough":
        raise SystemExit(f"{key}: a key is NAME.rough.SEED")
    open_seed(int(seed))
    bench.case_named(name)
    cv2.setNumThreads(1)
    folder = Path(folder)
    path, to = folder / "photos" / f"{key}.npz", folder / "scores" / f"{key}.json"
    if path.exists() and json.loads(str(np.load(path, allow_pickle=False)["about"])).get("tracer_sha256") != tracer_sha256():
        raise SystemExit(f"{path} was traced by another version of src/geometry: use a new folder")
    to.parent.mkdir(parents=True, exist_ok=True)
    to.unlink(missing_ok=True)
    try:
        r = score_trace(load(path if path.exists() else prepare_one(key, path.parent)))
    except (Exception, SystemExit) as e:
        r = {"key": key, "crop": rough.crop(int(seed))["id"], "tracer_sha256": tracer_sha256(), "error": f"{type(e).__name__}: {e}"[:300]}
    to.write_text(json.dumps(r) + "\n")
    return r


# ---------------------------------------------------------------- over many photos

def results(folder):
    """({key: scores}, {key: error})"""
    rs = [json.loads(p.read_text()) for p in sorted((Path(folder) / "scores").glob("*.json"))]
    if not rs:
        raise SystemExit(f"no scores in {folder}/scores")
    return {r["key"]: r for r in rs if "error" not in r}, {r["key"]: r["error"] for r in rs if "error" in r}


def tally(rs, only=None):
    """{what: (right, of) or one number}. only: {(key, edge)} to take the distances over, else every edge that could be read. Edges planted off true
    are left out of the distances."""
    es = [e for r in rs for e in r["edges"]]
    near = [e for r in rs for k, e in enumerate(r["edges"]) if "apart" in e and not e["off_true"] and (only is None or (r["key"], k) in only)]
    dr = [abs(e["dr"]) for e in near if e["kind"] == "circle"]
    mid = lambda v: 1000 * float(np.median(v)) if v else None  # noqa: E731
    out = {"true shapes found": (sum(sum(r["shapes"]) for r in rs), sum(len(r["shapes"]) for r in rs)),
           "edges found": (sum(e["found"] for e in es), len(es)),
           "drawn edge from true edge, middle, mm": mid([e["apart"] for e in near]), "... over how many edges": len(near),
           "circles' radius error, middle, mm": mid(dr), "... over how many circles": len(dr)}
    for u in UNDER:
        out["line that shows, on " + {"design": "the design", "wheel track": "wheel tracks"}.get(u, u) + ", m"] = sum(r["shows_m"][u] for r in rs)
    return out


def cell(v):
    if v is None:
        return "–"
    if isinstance(v, tuple):
        return f"{v[0]:,} of {v[1]:,}" + (f" ({100 * v[0] / v[1]:.1f}%)" if v[1] else "")
    return f"{v:,.1f}" if isinstance(v, float) else f"{v:,}"


def failures(bad):
    return [""] + [f"**Failed, and in no figure above: {k}** ({e})" for k, e in bad.items()] if bad else []


def report(got, bad):
    rs = list(got.values())
    out = [f"{len(rs)} photos, crops of {len({r['crop'] for r in rs})} real ones, {len({r['tracer_sha256'] for r in rs})} version(s) of the tracer; {len(bad)} more failed.",
           "", "| | Tracer |", "|---|---|"] + [f"| {k} | {cell(v)} |" for k, v in tally(rs).items()]
    show = ("true shapes found", "drawn edge from true edge, middle, mm", "line that shows, on nothing, m")
    out += ["", "| Crop of | Photos | " + " | ".join(show) + " |", "|---" * (len(show) + 2) + "|"]
    for c in sorted({r["crop"] for r in rs}):
        q = [r for r in rs if r["crop"] == c]
        t = tally(q)
        out.append(f"| {c} | {len(q)} | " + " | ".join(cell(t[k]) for k in show) + " |")
    return out + failures(bad)


def write_csv(got, bad, path):
    names = list(tally(list(got.values())))
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["photo", "crop"] + names + ["error"])
        for k in sorted([*got, *bad]):
            if k in bad:
                w.writerow([k, ""] + [""] * len(names) + [bad[k]])
                continue
            t = tally([got[k]])
            w.writerow([k, got[k]["crop"]] + ["" if v is None else f"{v[0]} of {v[1]}" if isinstance(v, tuple) else round(v, 1) for v in t.values()] + [""])


def compare(old, new):
    """Two folders side by side, on the photos both have. The distances are over the edges that both drew."""
    (a, bad_a), (b, bad_b) = results(old), results(new)
    both = sorted(set(a) & set(b))
    if not both:
        raise SystemExit("the two folders have no photo in common")
    other = [k for k in both if a[k]["photo_sha256"] != b[k]["photo_sha256"]]
    if other:
        raise SystemExit(f"not the same photo in both folders: {', '.join(other[:5])} ({len(other)} in all)")
    A, B = [a[k] for k in both], [b[k] for k in both]
    drawn = lambda rs: {(r["key"], k) for r in rs for k, e in enumerate(r["edges"]) if "apart" in e}  # noqa: E731
    ta, tb = (tally(rs, drawn(A) & drawn(B)) for rs in (A, B))
    out = [f"{len(both)} photos in both folders; {len(set(a) - set(b))} only in the old, {len(set(b) - set(a))} only in the new; "
           f"another corrected image on {sum(p['corrected_sha256'] != q['corrected_sha256'] for p, q in zip(A, B))}."]
    if {r["tracer_sha256"] for r in A} & {r["tracer_sha256"] for r in B}:
        out.append("**Some photos were traced by the same version of src/geometry in both.**")
    out += ["", "| | Old | New |", "|---|---|---|"] + [f"| {k} | {cell(ta[k])} | {cell(tb[k])} |" for k in ta]
    for name, f, unit in (("true shapes found", lambda r: sum(r["shapes"]), ""), ("line that shows on nothing", lambda r: r["shows_m"]["nothing"], " m")):
        d = [(f(q) - f(p), p["key"], p["crop"]) for p, q in zip(A, B)]
        d = sorted((x for x in d if abs(x[0]) >= 0.5), key=lambda x: -abs(x[0]))
        out += ["", f"{name}: more on {sum(x[0] > 0 for x in d)} photos, less on {sum(x[0] < 0 for x in d)}, the same on {len(A) - len(d)}."]
        out += [f"- {k} ({c}): {x:+.0f}{unit}" for x, k, c in d[:10]]
    return out + failures({f"{k} (old)": e for k, e in bad_a.items()} | {f"{k} (new)": e for k, e in bad_b.items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("keys")
    p.add_argument("--seeds", type=bench.seeds_arg, required=True)
    p = sub.add_parser("one")
    p.add_argument("key")
    p.add_argument("--out", required=True)
    p = sub.add_parser("report")
    p.add_argument("dir")
    p.add_argument("--csv")
    p = sub.add_parser("compare")
    p.add_argument("old")
    p.add_argument("new")
    a = ap.parse_args()
    if a.cmd == "keys":
        print("\n".join(keys(a.seeds)))
    elif a.cmd == "one":
        r = one(a.key, a.out)
        if "error" in r:
            raise SystemExit(f"{a.key}: {r['error']}")
    elif a.cmd == "report":
        got, bad = results(a.dir)
        print("\n".join(report(got, bad)))
        if a.csv:
            write_csv(got, bad, a.csv)
    else:
        print("\n".join(compare(a.old, a.new)))


if __name__ == "__main__":
    main()
