"""Score the joint fit (geometry/fit.py) on synthetic photos, beside today's tracer on the same photos.

    python src/benchmark/fit_bench.py prepare-one ring_6_discs.typical.1 ...       # photo, map, edges, proposals, today's trace
    python src/benchmark/fit_bench.py remake FILE ...                              # map, edges and proposals again, new code
    python src/benchmark/fit_bench.py score --seeds 1-4 --jobs 2 --out DIR         # one JSON a photo
    python src/benchmark/fit_bench.py report DIR --md REPORT.md --csv REPORT.csv

A photo is prepared once and kept (KEPT), as that takes minutes and the fit well under a second. Each is then fitted from
the true shapes nudged at random, from the proposals close to them, with the map's places alone, with half the shapes
missing and so on (score_one), and read against the truth on the ground. Marks and what they mean:
docs/notes/joint-fit-2026-12.md. Seeds 101 to 108 are refused.
"""

import argparse
import json
import math
import os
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

from benchmark import designs, passmarks, propose_bench, render, score, twins  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import boundaries, cropmap, fit, propose, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
import photo_fetch  # noqa: E402

KEPT = bench.BENCH_ROOT / "fit"
SEALED = range(101, 109)


def open_seed(seed):
    if seed in SEALED:
        raise SystemExit(f"seed {seed} is kept for the final score (docs/phase-3-plan.md, 2.7)")


# ---------------------------------------------------------------- photos, maps and today's traces, made once

def prepare_one(name, cond, seed, out=None):
    """One synthetic photo taken through the whole of today's pipeline, and kept: the photo, its correction, its measured
    edges (boundaries.py), its proposals (propose.py), today's trace (measured layer) and what is needed of the truth."""
    open_seed(seed)
    cv2.setNumThreads(1)
    out = Path(out or KEPT)
    out.mkdir(parents=True, exist_ok=True)
    key = f"{name}.{cond}.{seed}"
    fid = bench.SUPPORTED_FID.format(seed % 10000)
    t0 = time.time()
    sc = render.scene(bench.case_named(name), cond, seed)
    shot, given, spent = {}, {}, {}
    take, real = render.photo, vz.revectorise

    def photo(*a, **k):
        shot.update(take(*a, **k))
        return dict(shot)

    def revectorise(draft, path, idealise=True):
        given.update(image=Path(path).read_bytes(), frame=trace.frame(draft), ring=vz.outer_ring(draft["design"]),
                     weights=(draft["work"].get("colour_map") or {}).get("weights_rgb"),
                     tramlines=draft["design"].get("tramlines", []))
        t = time.time()
        try:
            return real(draft, path, idealise=False)
        finally:
            spent["vectorise"] = time.time() - t
    bench.BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(bench.BENCH_ROOT)) as tmp, mock.patch.object(render, "photo", photo), \
            mock.patch.object(vz, "revectorise", revectorise):
        info = bench.stage_b(sc, Path(tmp), fid)[1]
        m, _ = cropmap.for_formation(fid)
        jpg = (Path(tmp) / "photos" / f"{fid}.jpg").read_bytes()
    kept = {"photo": np.frombuffer(jpg, np.uint8), "corrected": np.frombuffer(given.pop("image"), np.uint8),
            "damage": np.packbits(sc["damage_mask"].astype(bool))}
    cam = shot["camera"]
    about = {"case": name, "condition": cond, "seed": seed, "H": info["traced"]["H"], "lens": info["traced"]["lens"],
             "frame": {k: float(given["frame"][k]) for k in ("cx", "cy", "s", "work")},
             "camera": {"H": np.asarray(cam["H"]).tolist(), "k": float(cam["k"]), "centre": np.asarray(cam["centre"]).tolist(),
                        "diag": float(cam["diag"]), "size": [int(v) for v in cam["size"]]},
             "gppm": sc["gppm"], "half": sc["half"], "tramlines": [[p.tolist(), u.tolist()] for p, u in sc["tramlines"]],
             "today": {"shapes": info["traced"]["layers"]["measured"], "A": info["traced"]["A"], "frame": info["traced"]["frame"]},
             "ring": given["ring"], "weights": given["weights"], "traced_tramlines": given["tramlines"],
             "map_inputs": {k: v for k, v in m["inputs"].items() if k != "frame"},
             "seconds": {**{k: round(v, 1) for k, v in spent.items()}, "all": round(time.time() - t0, 1)}}
    about = score.plain(about)
    _keep(out / f"{key}.npz", kept, about, m)
    return key


def _keep(path, kept, about, m):
    """Measure the edges and make the proposals from map m, and write the photo's file."""
    bgr, image = (cv2.imdecode(kept[k], cv2.IMREAD_COLOR) for k in ("photo", "corrected"))
    t = [time.time()]
    edges, found = boundaries.measure(bgr, m, about["H"], about["lens"])
    found.pop("look", None)
    t.append(time.time())
    doc = propose.propose(propose.look(image, about["frame"], about["weights"], about["ring"], about["traced_tramlines"]))
    t.append(time.time())
    about = dict(about, map_sha256=cropmap.digest(m), map_version=cropmap.VERSION, edges_found=found,
                 seconds=dict(about["seconds"], edges=round(t[1] - t[0], 2), propose=round(t[2] - t[1], 1)))
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, edges=np.array(json.dumps(score.plain(edges))), proposals=np.array(json.dumps(score.plain(doc))),
                        about=np.array(json.dumps(score.plain(about))), **kept)
    tmp.rename(path)


def remake(path, out=None):
    """A prepared photo's map, edges and proposals made again with the code as it is now. The photo, its correction and
    today's trace are kept: use this when cropmap.py, boundaries.py or propose.py has changed and nothing else has."""
    path = Path(path)
    cv2.setNumThreads(1)
    z = np.load(path, allow_pickle=False)
    kept, about = {k: z[k] for k in ("photo", "corrected", "damage")}, json.loads(str(z["about"]))
    image = cv2.imdecode(kept["corrected"], cv2.IMREAD_COLOR)
    sm = cropmap.seen(about["H"], about["lens"], about["camera"]["size"], (image.shape[1], image.shape[0]))
    m = cropmap.crop_map(image, seen_mask=sm, f=about["frame"], **about["map_inputs"])
    _keep(Path(out or path.parent) / path.name, kept, about, m)


# ---------------------------------------------------------------- one photo's truth

NUDGE_M, NUDGE_ALONG_M = 0.05, 0.30         # a true shape is moved this much (sd) before it is given to the fit
READ_M = 0.35                               # today's trace is read this near a true edge
FALSE_WAVE = 3.03                           # times its error: chance alone takes one of five waves past it 5% of the time
SIGMAS = 2.0
_PAINT = {}


def load(path):
    z = np.load(path, allow_pickle=False)
    about = json.loads(str(z["about"]))
    n = render.ground_frame(about["gppm"], about["half"])[1]
    return {"about": about, "edges": json.loads(str(z["edges"])), "proposals": json.loads(str(z["proposals"])),
            "damage": np.unpackbits(z["damage"])[:n * n].reshape(n, n).astype(bool), "key": Path(path).stem}


def _lsq(kind, P):
    """The circle (x, y, r) or line (middle x, y, degrees) nearest to points."""
    if kind != "line":
        return np.array(score.fit_circle(P), float)
    m, u, _ = propose.fit_line(P)
    if u @ (P[-1] - P[0]) < 0:
        u = -u
    return np.array([*m, math.degrees(math.atan2(u[1], u[0]))])


def _turn(a, b, whole=360.0):
    return (a - b + whole / 2) % whole - whole / 2


class Truth:
    """A photo's true edges, on the ground and as the photo's own correction shows them."""

    def __init__(self, kept):
        a = kept["about"]
        self.case, self.about, self.kept = bench.case_named(a["case"]), a, kept
        at = (a["case"], a["gppm"], a["half"])
        if at not in _PAINT:
            _PAINT.clear()
            _PAINT[at] = render.paint_design(self.case["design"]["shapes"], a["gppm"], a["half"], self.case["build"])
        self.design = _PAINT[at]
        self.edges = propose_bench.true_edges(self.case, self.design > 0, kept["damage"], a["gppm"], a["half"])
        c = a["camera"]
        self.cam = {"H": np.array(c["H"]), "k": c["k"], "centre": np.array(c["centre"]), "diag": c["diag"], "size": c["size"]}
        self.camera = {"H": a["H"], "lens": a["lens"], "frame": a["frame"]}
        self.fixed = fit.Camera(self.camera)
        planted = [p for p in self.case.get("planted", []) if p["kind"] == "wave"]
        for k, e in enumerate(self.edges):
            e["base"] = "line" if "line" in e["kind"] else e["kind"]
            e["id"] = f"t{k:03d}"
            e["true"] = _lsq(e["base"], e["P"][e["see"]] if "off true" in e["size"] else e["P"])
            e["planted"] = next((p for p in planted if math.dist((p["x"], p["y"]), e["true"][:2]) < 0.5
                                 and abs(p["r"] - e["true"][2]) < 0.5), None) if e["base"] == "circle" else None
            e["off"] = "off true" in e["size"] or e["kind"] == "bowed line"
            e["ends"] = e["P"][np.nonzero(e["see"])[0][[0, -1]]]
        # the turn, size and shift that take the whole design to the correction's metres: what is left is its stretch
        P = np.concatenate([e["P"][e["see"]] for e in self.edges])
        Q = self.to_frame(P)
        p, q = P - P.mean(0), Q - Q.mean(0)
        z = complex((p * q).sum(), (p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum()) / (p ** 2).sum()
        self.size, self.turn = abs(z), math.degrees(math.atan2(z.imag, z.real))
        R = np.array([[z.real, -z.imag], [z.imag, z.real]])
        self.carry = lambda X: (np.asarray(X, float) - P.mean(0)) @ R.T + Q.mean(0)

    def to_frame(self, P):
        P = np.asarray(P, float)
        return self.fixed.to_metres(np.stack(render.ground_to_photo(self.cam, P[..., 0], P[..., 1]), -1))

    def to_ground(self, Q):
        p = self.fixed.to_photo(Q)
        return np.stack(render.photo_to_ground(self.cam, p[..., 0], p[..., 1]), -1)

    def starts(self, rng=None, size=1.0):
        """The true edges as shapes to start from, in propose.py's format, each number moved at random (NUDGE_M)."""
        out, first = [], {}
        n = (lambda sd: float(rng.normal(0, sd * size))) if rng is not None else (lambda sd: 0.0)
        for e in self.edges:
            i = np.nonzero(e["see"])[0]
            P = self.to_frame(e["P"])
            N = P - self.to_frame(e["P"] - 0.05 * e["N"])
            s = {"id": e["id"], "kind": e["base"], "part_of": None, "with": None, "joins": [], "detector": "truth"}
            if e["base"] == "line":
                p, q = P[i[0]], P[i[-1]]
                u = (q - p) / math.dist(p, q)
                m = np.array([-u[1], u[0]])
                p, q = p + u * n(NUDGE_ALONG_M) + m * n(NUDGE_M), q + u * n(NUDGE_ALONG_M) + m * n(NUDGE_M)
                s.update(x0=p[0], y0=p[1], x1=q[0], y1=q[1], flattened_on="left" if N[i[0]] @ m > 0 else "right")
            else:
                c = _lsq("circle", P)
                s.update(cx=c[0] + n(NUDGE_M), cy=c[1] + n(NUDGE_M), r=c[2] + n(NUDGE_M),
                         flattened_on="inside" if N[i[0]] @ (P[i[0]] - c[:2]) < 0 else "outside")
                if e["base"] == "arc":
                    t = np.unwrap(np.arctan2(*(P[i[0]:i[-1] + 1] - c[:2]).T[::-1]))
                    a0, a1 = sorted((t[0], t[-1]))
                    a0, a1 = a0 + n(NUDGE_ALONG_M) / c[2], a1 + n(NUDGE_ALONG_M) / c[2]
                    s.update(a0=math.degrees(a0) % 360, a1=math.degrees(a0) % 360 + math.degrees(a1 - a0))
            # the two sides of a ring, a band or a path were suggested together
            k = (e["shape"], e["base"])
            if (e["type"] in ("ring", "arc") and e["base"] != "line") or e["type"] == "path" or e["size"].startswith("path"):
                if k in first and first[k]["with"] is None:
                    s["with"], first[k]["with"] = first[k]["id"], s["id"]
                    s["part_of"] = first[k]["part_of"] = "path" if e["base"] == "line" else "ring"
                elif k not in first:
                    first[k] = s
            out.append(s)
        return [{q: float(v) if isinstance(v, np.floating) else v for q, v in s.items()} for s in out]

    def close_proposals(self):
        """{true edge: [proposals propose_bench counts as close to it, nearest first]}: those of the edge's own kind where there
        are any, as an arc offered for a whole circle has no waves, and one offered for a bowed line no bow."""
        props = self.kept["proposals"]["proposals"]
        lines = []
        for p in props:
            X, N = propose.points_along(p, propose_bench.STEP_M)
            G = self.to_ground(X)
            M = self.to_ground(X + 0.05 * N) - G
            lines.append((G, M / np.maximum(np.hypot(*M.T), 1e-12)[:, None]))
        out = {}
        for (k, j), (cover, along, off) in propose_bench.compare(self.edges, lines).items():
            if cover >= propose_bench.COVER and along >= propose_bench.ALONG \
                    and props[j]["kind"] in propose_bench.RIGHT_KIND[self.edges[k]["kind"]]:
                out.setdefault(k, []).append((off, j))
        out = {k: [props[j] for _, j in sorted(v)] for k, v in out.items()}
        return {k: [p for p in v if p["kind"] == self.edges[k]["base"]] or v for k, v in out.items()}


# ---------------------------------------------------------------- reading a trace against it

def _errors(e, got):
    """How far a reading (_lsq's numbers, on the ground) is from true edge e: apart, the root mean square distance between
    the two along what can be seen of it (m), with {dr, dc, out (how far it lies outside the true edge there, on average)} (m), or {off, off0, off1 (towards the standing crop, at its
    middle and its ends), dangle}."""
    P = e["P"][e["see"]]
    if e["base"] != "line":
        return {"dr": float(got[2] - e["true"][2]), "dc": float(np.hypot(*(got[:2] - e["true"][:2]))),
                "out": float((got[2] - np.hypot(*(P - got[:2]).T)).mean()),
                "apart": float(np.sqrt(((np.hypot(*(P - got[:2]).T) - got[2]) ** 2).mean()))}
    d = _turn(got[2], e["true"][2], 180.0)
    n = -np.median(e["N"], axis=0)
    a = math.radians(got[2])
    u = np.array([math.cos(a), math.sin(a)])
    ends = []
    for p in e["ends"]:                                         # across the true edge, at the ends of what can be seen of it
        t = np.linalg.solve(np.stack([u, -n], 1), p - got[:2])[1]
        base = np.linalg.solve(np.stack([_way(e["true"][2]), -n], 1), p - e["true"][:2])[1]
        ends.append(float(t - base))
    return {"apart": float(np.sqrt((((P - got[:2]) @ [-u[1], u[0]]) ** 2).mean())), "off": sum(ends) / 2, "off0": ends[0], "off1": ends[1], "dangle": float(d)}


def _way(deg):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


def _points(s, n=240):
    """Points along a fitted shape, in its own metres."""
    sh = fit.shape(s)
    return sh.walk((np.arange(n) + 0.5) / n * sh.length())


def shape_lines(shapes):
    """Every edge of a trace's shapes, in the trace's metres: [(which shape, edge)] (propose_bench.shape_edges)."""
    from geometry import shapes as shp
    out = []
    for i, s in enumerate(shapes):
        if s["type"] == "polygon" and s.get("mids"):
            s = dict(s, points=shp.outline(s, 0.02))
        out += [(i, q) for q in propose_bench.shape_edges(s)]
    return out


def today_edges(tr, shapes=None, A=None):
    """Every edge of today's trace on the ground: [(kind, points, unit normals into the flattened crop)]. shapes, A: of
    another trace of the same photo."""
    t = tr.about["today"]
    shapes, A = (t["shapes"], t["A"]) if shapes is None else (shapes, A)
    go = bench._to_trace(bench._corrected(tr.cam, tr.about["H"], tr.about["lens"]), t["frame"], A)
    out = []
    for _, q in shape_lines(shapes):
        G = score.to_ground(go, q["P"])
        M = score.to_ground(go, q["P"] + 0.05 * q["N"]) - G
        out.append((q["kind"], G, M / np.maximum(np.hypot(*M.T), 1e-12)[:, None]))
    return out


SHOWN_M = 0.13                              # an edge shows if the drawing differs this far to either side of it


def shown(shapes):
    """For each of shape_lines, which of its points show in the drawing: pieces are painted one over another (a gap in a ring
    is standing crop painted over a whole circle), and an edge under a later piece is not in the picture."""
    edges = [q for _, q in shape_lines(shapes)]
    half = max([1.0] + [float(np.abs(q["P"]).max()) for q in edges if len(q["P"])]) + 2
    n = int(32 * half)
    drawn = vz.paint(shapes, {"cx": n / 2, "cy": n / 2, "s": 1.0, "work": 16.0, "A": None, "Ainv": None}, (n, n)) > 0

    def at(P):
        return drawn[np.clip(np.round(n / 2 - P[:, 1] * 16).astype(int), 0, n - 1), np.clip(np.round(n / 2 + P[:, 0] * 16).astype(int), 0, n - 1)]
    return [at(q["P"] + SHOWN_M * q["N"]) != at(q["P"] - SHOWN_M * q["N"]) for q in edges]


def read_today(tr):
    """{true edge: _errors of today's trace} for each edge that at least half of what can be seen of it is drawn: read off
    the one edge of its shapes that follows it best, or off all of them near it where no one follows 80%."""
    lines = [(G, M) for _, G, M in today_edges(tr)]
    got = propose_bench.compare(tr.edges, lines, READ_M)
    out = {}
    from scipy.spatial import cKDTree
    for k, e in enumerate(tr.edges):
        near = sorted(((off, j) for (q, j), (cover, _, off) in got.items() if q == k and cover >= propose_bench.COVER))
        use = [near[0][1]] if near else [j for (q, j) in got if q == k]
        X = []
        for j in use:
            G, M = lines[j]
            d, i = cKDTree(e["P"][e["see"]]).query(G)
            i = np.minimum(i, e["see"].sum() - 1)
            X.append(G[(d <= math.hypot(READ_M, propose_bench.STEP_M)) & ((M * e["N"][e["see"]][i]).sum(1) >= propose_bench.FACING)])
        X = np.concatenate(X) if X else np.zeros((0, 2))
        if len(X) >= 6 and (cKDTree(X).query(e["P"][e["see"]])[0] <= math.hypot(READ_M, propose_bench.STEP_M)).mean() >= 0.5:
            out[k] = _errors(e, _lsq(e["base"], X))
    return out


def read_today_marks(tr):
    """What passmarks.py and twins.py read from the picture of today's trace: planted departures, twins, and the largest false wave of
    each round edge."""
    a, t = tr.about, tr.about["today"]
    go = bench._to_trace(bench._corrected(tr.cam, a["H"], a["lens"]), t["frame"], t["A"])
    X, Y = render.ground_xy(a["gppm"], a["half"])
    tm = score.trace_mask(t["shapes"], X, Y, go)
    out = {"departures": passmarks.departures(tr.case, tm, tr.design, X, Y), "twins": []}
    for p in twins.pairs():
        for side in ("neat", "flawed"):
            if p[side]["name"] == tr.case["name"]:
                r = twins.read(p, tm, X, Y)
                out["twins"].append({"pair": p["name"], "side": side, **(r or {"value": None, "off": None})})
    return score.plain(out)


def read_fit(tr, doc, which):
    """[row] for each true edge k whose shape in doc is which[k]: its errors on the ground, and against its own stated
    errors (z), three ways: "m" as it stands, "ratio" with the photo's one size taken out, "own" against the same true edge
    seen through the same correction, so that only the edges and the fit are to blame."""
    by, rows = {s["id"]: s for s in doc["shapes"]}, []
    for k, name in which.items():
        e, s = tr.edges[k], by[name]
        row = {"edge": k, "id": name, "shape": e["shape"], "kind": e["base"], "size": e["size"], "off_true": e["off"], "r_true": float(e["true"][2]), "fitted": s["fitted"],
               "seen": s["seen"], "photo": s["points"]["photo"], "map": s["points"]["map"], "left_out": s["points"]["left_out"]}
        rows.append(row)
        if not s["fitted"]:
            row["why_not"] = s["why_not"]
            continue
        row.update(_errors(e, _lsq(e["base"], tr.to_ground(_points(s)))), scatter_px=s["scatter_px"], moved_m=s["moved_m"])
        own = _lsq(e["base"], tr.to_frame(e["P"][e["see"]]))
        z = row["z"] = {}
        if (e["base"] == "line") != (s["kind"] == "line"):              # a bowed line fitted as an arc: its numbers are not a line's
            if s["kind"] == "arc":
                row["bow"] = _arc_bow(s, tr.turn)
            continue
        if e["base"] == "line":
            mid, a = (np.array([s["x0"], s["y0"]]) + [s["x1"], s["y1"]]) / 2, s["angle_deg"]
            n = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a))])
            for name_, line in (("ratio", [*tr.carry(e["true"][:2]), e["true"][2] + tr.turn]), ("own", own)):
                u = _way(line[2])
                off = np.linalg.solve(np.stack([u, -n], 1), mid - line[:2])[1]
                z[f"offset_{name_}"] = (float(off), s["sd"]["offset_m"])
                z[f"angle_{name_}"] = (_turn(a, line[2], 180.0), s["sd"]["angle_deg"])
        else:
            c = tr.carry(e["true"][:2])
            z["radius_m"] = (s["r"] - float(e["true"][2]), s["sd"]["r"])
            z["radius_ratio"] = (s["r"] - tr.size * float(e["true"][2]), s["sd"]["r"])
            z["radius_own"] = (s["r"] - float(own[2]), s["sd"]["r"])
            for i, ax in enumerate(("cx", "cy")):
                z[f"{ax}_ratio"], z[f"{ax}_own"] = (s[ax] - float(c[i]), s["sd"][ax]), (s[ax] - float(own[i]), s["sd"][ax])
        if s.get("waves"):
            row["waves"] = {w["fold"]: [w["cos_m"], w["sin_m"], w["sd_m"]] for w in s["waves"]}
            p = e["planted"]
            if p:
                a = math.radians(p["fold"] * (p["deg"] + tr.turn))
                x, y, sd = row["waves"][p["fold"]]
                row["planted"] = {"name": p["name"], "size": p["amp"], "read": math.hypot(x, y), "sd": sd,
                                  "err": math.hypot(x - p["amp"] * math.cos(a), y - p["amp"] * math.sin(a))}
        if s.get("bow"):
            row["bow"] = [s["bow"]["m"], s["bow"]["sd_m"], s["length_m"], s["angle_deg"] - tr.turn]
    return rows


def _arc_bow(s, turn):
    """An arc read as a bowed line, as row["bow"]: how far its middle lies to the left of the straight line between its ends."""
    half = math.radians(s["a1"] - s["a0"]) / 2
    L = 2 * s["r"] * math.sin(half)                             # it runs anticlockwise, so it bows to the right
    return [-s["r"] * (1 - math.cos(half)), L ** 2 / (8 * s["r"] ** 2) * s["sd"]["r"], L, (s["a0"] + s["a1"]) / 2 + 90 - turn]


def bows(tr, rows):
    """Each planted bow, as the mean of the path's two sides give it, carried to the whole path's length."""
    out = []
    for p in (q for q in tr.case.get("planted", []) if q["kind"] == "bow"):
        a, b = map(np.array, p["line"])
        got = []
        for r in rows:
            e = tr.edges[r["edge"]]
            if r["kind"] == "line" and r.get("bow") and np.abs((e["P"] - a) @ [(a - b)[1], (b - a)[0]] / math.dist(a, b)).max() < 1.0 \
                    and ((e["P"].mean(0) - a) @ (b - a)) > 0:
                m, sd, L, way = r["bow"]                        # to the left of the way the fitted line itself runs
                k = (math.dist(a, b) / L) ** 2 * (1 if _way(way) @ (b - a) > 0 else -1)
                got.append((m * k, sd * abs(k)))
        if len(got) == 2:
            m, sd = (got[0][0] + got[1][0]) / 2, math.hypot(got[0][1], got[1][1]) / 2
            out.append({"name": p["name"], "size": abs(p["amp"]), "read": abs(m), "err": abs(m - p["amp"]), "sd": sd})
        else:
            out.append({"name": p["name"], "size": abs(p["amp"]), "read": None, "err": None, "sd": None})
    return out


def widths(tr, doc, which):
    """[(error, stated error)] of the widths of rings, bands and paths, the photo's one size taken out."""
    back, out = {name: k for k, name in which.items()}, []
    for q in doc["pairs"]:
        ks = [back.get(i) for i in q["ids"]]
        if None in ks or tr.edges[ks[0]]["shape"] != tr.edges[ks[1]]["shape"]:
            continue
        s = tr.case["design"]["shapes"][tr.edges[ks[0]]["shape"]]
        true = s["width"] if s["type"] == "path" else s["r_out"] - s["r_in"] if "r_out" in s else None
        if true is not None:
            ws, sds = (q["width_m"], q["width_sd_m"]) if isinstance(q["width_m"], list) else ([q["width_m"]], [q["width_sd_m"]])
            ws, sds = ws + q.get("width_ends_m", []), sds + q.get("width_ends_sd_m", [])
            out += [(w - tr.size * true, sd) for w, sd in zip(ws, sds)]
    return out


def read_twins(tr, doc, rows):
    """The flaw as the fitted numbers give it, read as twins.read does: [{pair, side, fitted, value, off, sd}]."""
    out = []
    by = {r["edge"]: (r, s) for r in rows for s in [next(q for q in doc["shapes"] if q["id"] == r["id"])]}
    at = lambda shape: [by[k] for k, e in enumerate(tr.edges) if e["shape"] == shape and k in by]  # noqa: E731
    for p in twins.pairs():
        for side in ("neat", "flawed"):
            if p[side]["name"] != tr.case["name"]:
                continue
            flaw, size, part = p["flaw"], p["size"], p[f"part_{side}"]
            row = {"pair": p["name"], "side": side, "flaw": flaw, "size": abs(size), "value": None, "off": None, "sd": None}
            mine = [q for i in part for q in at(i)]
            there = sum(e["shape"] in part for e in tr.edges)               # an edge with no proposal near it was never given
            row["fitted"] = bool(mine) and len(mine) == there and all(r["fitted"] for r, _ in mine)
            out.append(row)
            if not row["fitted"]:
                continue
            if flaw == "centres apart":
                a, b = mine[0][1], mine[1][1]
                v = np.array([b["cx"] - a["cx"], b["cy"] - a["cy"]]) / tr.size
                u = _way(p["at"]["way"] + tr.turn)
                C = (np.array(a["covariance"]) + np.array(b["covariance"]))[:2, :2]
                row.update(value=float(v @ u), off=float(np.hypot(*(v - size * u))), sd=math.sqrt(u @ C @ u))
            elif flaw == "one radius off":
                rest = [s for k in range(6) if k not in (p["at"]["disc"], 2) for r, s in at(k + 1) if r["fitted"]]
                s = mine[0][1]
                if rest:
                    v = s["r"] / tr.size - float(np.mean([q["r"] for q in rest])) / tr.size
                    row.update(value=v * math.copysign(1, size), off=abs(v - size),
                               sd=math.hypot(s["sd"]["r"], math.sqrt(sum(q["sd"]["r"] ** 2 for q in rest)) / len(rest)))
            elif flaw == "edge made oval" and mine[0][1].get("waves"):
                w = mine[0][1]["waves"][0]
                u = _way(2 * (p["at"]["deg"] + tr.turn))
                v = np.array([w["cos_m"], w["sin_m"]])
                row.update(value=float(v @ u), off=float(np.hypot(*(v - size * u))), sd=w["sd_m"])
            elif flaw == "one spoke turned":
                a, b = twins._spoke(p["at"]["spoke"])["points"]
                true = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + tr.turn
                v = float(np.mean([_turn(s["angle_deg"], true, 180.0) for _, s in mine]))
                row.update(value=v * math.copysign(1, size), off=abs(v - size),
                           sd=math.sqrt(sum(s["sd"]["angle_deg"] ** 2 for _, s in mine)) / len(mine))
    return out


# ---------------------------------------------------------------- one photo's score

NUDGES = 3                                  # different random nudges of the true shapes


def _today(path, tr):
    """read_today and read_today_marks, kept beside the photo: they do not depend on the fit. The file's name changes with what is
    read (2: "out" added)."""
    at = Path(path).with_suffix(".today2.json")
    if not at.exists():
        got = {"edges": read_today(tr)}
        if set(tr.case["tags"]) & {"departures", "twins"}:
            got["marks"] = read_today_marks(tr)
        at.write_text(json.dumps(score.plain(got)))
    return json.loads(at.read_text())


def _run(tr, starts, which, name, photo=True, contested=True):
    t = time.time()
    doc = fit.fit(tr.kept["edges"], tr.camera, starts, photo=photo, contested=contested)
    spent = time.time() - t
    rows = read_fit(tr, doc, which)
    extra = [{k: s[k] for k in ("id", "kind", "fitted", "seen")} for s in doc["shapes"] if s["id"] not in which.values()] \
        if name == "neat start" else []
    return {"start": name, "extra": extra, "seconds": round(spent, 3), "shapes": len(starts), "points": doc["points"], "rows": rows, "bows": bows(tr, rows),
            "widths": widths(tr, doc, which), "twins": read_twins(tr, doc, rows),
            "unexplained_m": round(sum(u["length_m"] for u in doc["unexplained"]), 2)}


def _curves(tr, rng):
    """Every true edge given as a free curve, its points 1 m apart and each moved by NUDGE_M: [{edge, size, off_true, fitted, apart}],
    apart as in _errors, from the fitted curve to the true edge where both can be seen."""
    starts = []
    for e, s in zip(tr.edges, tr.starts()):
        i = np.nonzero(e["see"])[0]
        P = tr.to_frame(e["P"][i[0]:i[-1] + 1])
        whole = e["base"] == "circle"
        P = P[:-2] if whole else P
        n = max(3, int(np.hypot(*np.diff(P, axis=0).T).sum()))
        P = P[np.linspace(0, len(P) - 1, min(n, len(P))).round().astype(int)]
        d = P[1] - P[0]
        N = e["N"][i[0]] @ (tr.to_ground(P[0] + 0.05 * np.array([-d[1], d[0]])) - tr.to_ground(P[0]))       # flattened on the left?
        starts.append({"id": s["id"], "kind": "curve", "points": (P + rng.normal(0, NUDGE_M, P.shape)).tolist(), "closed": whole,
                       "flattened_on": "left" if N > 0 else "right"})
    t = time.time()
    doc = fit.fit(tr.kept["edges"], tr.camera, starts)
    spent, rows = time.time() - t, []
    for e, s, st in zip(tr.edges, doc["shapes"], starts):
        row = {"size": e["size"], "kind": e["base"], "off_true": e["off"], "fitted": s["fitted"], "seen": s["seen"]}
        if s["fitted"]:
            sh = fit.shape(dict(st, points=s["curve"]))
            off, _, along, _ = sh.at(tr.to_frame(e["P"][e["see"]]))
            hidden = np.any([(along > u["from"]) & (along < u["to"]) for u in s["unseen"]] or [np.zeros(len(along), bool)], axis=0)
            row["apart"] = float(np.sqrt((off[~hidden] ** 2).mean())) if (~hidden).any() else None
        rows.append(row)
    return {"seconds": round(spent, 3), "rows": rows}


def _neat(tr):
    """On a flawed twin's photo, the neat twin's shapes to start from: (starts, which), or None. A turned spoke is left out where it
    is further off than the fit looks."""
    p = next((p for p in twins.pairs() if p["flawed"]["name"] == tr.case["name"]), None)
    if p is None or p["flaw"] == "one spoke turned" and abs(p["size"]) > 1:
        return None
    a = dict(tr.about, case=p["neat"]["name"])
    neat = Truth(dict(tr.kept, about=a))
    neat.to_frame = tr.to_frame
    starts = [dict(s, id="n" + s["id"][1:]) for s in neat.starts()]
    # the same edge in both: the same shape's, the same way up, the same number in turn. A missing shape has no edges here
    gone = p["part_neat"][0] if not p["part_flawed"] else None
    if gone is not None:
        for e in neat.edges:
            e["shape"] = None if e["shape"] == gone else e["shape"] - (e["shape"] > gone)
    key = lambda t: {(e["shape"], e["base"], sum(q["shape"] == e["shape"] for q in t.edges[:k])): k for k, e in enumerate(t.edges)}  # noqa: E731
    a, b = key(tr), key(neat)
    return starts, {a[q]: starts[b[q]]["id"] for q in a if q in b}


def score_one(path, runs=None):
    """Every run of the fit on one prepared photo, and today's trace of it."""
    cv2.setNumThreads(1)
    tr = Truth(load(path))
    a = tr.about
    open_seed(a["seed"])
    ids = {k: e["id"] for k, e in enumerate(tr.edges)}
    rng = lambda n: np.random.default_rng([a["seed"], n])  # noqa: E731
    out = {"key": tr.kept["key"], "case": a["case"], "condition": a["condition"], "seed": a["seed"], "tags": tr.case["tags"],
           "size": tr.size, "edges": len(tr.edges), "map_version": a["map_version"], "today": _today(path, tr), "runs": []}
    want = lambda name: runs is None or name in runs  # noqa: E731
    go = lambda *q, **k: out["runs"].append(_run(tr, *q, **k))  # noqa: E731
    first = tr.starts(rng(0))
    for n in range(NUDGES):
        if want(f"nudged {n}"):
            go(tr.starts(rng(n)), ids, f"nudged {n}")
    if want("nudged x3"):
        go(tr.starts(rng(0), 3.0), ids, "nudged x3")
    if want("map only"):
        go(first, ids, "map only", photo=False)
    if want("no contest"):
        go(first, ids, "no contest", contested=False)
    if want("half missing"):
        some = sorted(rng(9).permutation(len(first))[:max(1, len(first) // 2)].tolist())
        go([dict(first[k], **{"with": None}) for k in some], {k: ids[k] for k in some}, "half missing")
    if any(map(want, ("nearest", "furthest", "whole list"))):
        close = tr.close_proposals()
        out["proposed"] = len(close)
        for name, at in (("nearest", 0), ("furthest", -1)):
            if want(name):
                got = {k: dict(v[at], id=f"q{k}") for k, v in close.items()}
                near = {v[at]["id"]: f"q{k}" for k, v in close.items()}
                for q in got.values():
                    q["with"] = near.get(q["with"])
                go(list(got.values()), {k: q["id"] for k, q in got.items()}, name)
        if want("whole list"):
            go(tr.kept["proposals"]["proposals"], {k: v[0]["id"] for k, v in close.items()}, "whole list")
    if want("curves"):
        out["curves"] = _curves(tr, rng(5))
    if want("neat start"):
        got = _neat(tr)
        if got:
            go(*got, "neat start")
    return score.plain(out)


def _score_file(job):
    path, out, runs = job
    try:
        r = score_one(path, runs)
    except Exception as e:                          # a photo that fails is a result too
        r = {"key": Path(path).stem, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-1500:]}
    (Path(out) / f"{Path(path).stem}.json").write_text(json.dumps(r) + "\n")
    return r["key"], r.get("error"), r.get("traceback")


def score_all(paths, out, jobs, runs=None):
    from concurrent.futures import ProcessPoolExecutor
    Path(out).mkdir(parents=True, exist_ok=True)
    todo = [(str(p), str(out), runs) for p in paths]
    with ProcessPoolExecutor(jobs) as ex:
        for key, error, tb in (map(_score_file, todo) if jobs == 1 else ex.map(_score_file, todo)):
            if error:
                print(key, error, tb.strip().splitlines()[-4:-1], flush=True)


# ---------------------------------------------------------------- over many photos

CONDS = ("clean", "typical", "hard")
STARTS = ("nudged 0", "nearest", "furthest")
TOL = {"clean": (0.05, 0.5), "typical": (0.05, 0.5), "hard": (0.10, 1.0)}
Z = {"radius_own": "radii, own", "cx_own": "centres, own", "cy_own": "centres, own", "offset_own": "lines' place, own",
     "angle_own": "lines' angle, own", "radius_ratio": "radii", "cx_ratio": "centres", "cy_ratio": "centres",
     "offset_ratio": "lines' place", "angle_ratio": "lines' angle", "radius_m": "radii in metres"}
KIND_OF = ("radii", "centres", "lines' place", "lines' angle", "widths", "ratios to the largest", "radii in metres",
           "radii, own", "centres, own", "lines' place, own", "lines' angle, own", "radii of edges built off round, own",
           "centres of edges built off round, own")


def _share(v):
    v = list(v)
    return (sum(map(bool, v)) / len(v), len(v)) if v else (None, 0)


def _mid(v):
    v = [abs(x) for x in v if x is not None]
    return float(np.median(v)) if v else None


def _runs(results, cond, start):
    return [(r, q) for r in results if r["condition"] == cond for q in r["runs"] if q["start"] == start]


def _in_tol(row, r, cond):
    return row is not None and "dr" in row and abs(row["dr"]) <= max(TOL[cond][0], TOL[cond][1] / 100 * r)


def marks(results, cond, start):
    """Every mark of the note, for one condition and one start: {name: value}, shares with how many they are of."""
    runs = _runs(results, cond, start)
    out = {"photos": len(runs)}
    radii, todays, whole, whole_today, round_ = [], [], [], [], []
    depart, depart_today, called, called36, no_waves, told = [], [], [], [], 0, []
    tol = passmarks.DEPARTURE_TOL_M[cond == "hard"]
    for r, q in runs:
        now = {int(k): v for k, v in r["today"]["edges"].items()}
        for row in q["rows"]:
            if row["kind"] == "line" or row["off_true"]:
                continue
            true = _radius(r, row)
            if "dr" in row and row["edge"] in now:
                radii.append((row["dr"], true))
                todays.append((now[row["edge"]]["dr"], true))
            if row["kind"] == "circle":
                whole.append(_in_tol(row, true, cond))
                whole_today.append(_in_tol(now.get(row["edge"]), true, cond))
                if "dr" in row and row["edge"] in now:
                    round_.append((100 * row["dr"] / true, 100 * now[row["edge"]]["dr"] / true))
                if row.get("waves"):
                    z = {int(f): math.hypot(x, y) / sd for f, (x, y, sd) in row["waves"].items()}
                    called.append(max(z.values()) > FALSE_WAVE)
                    called36.append(max(v for f, v in z.items() if f > 2) > FALSE_WAVE)
                else:
                    no_waves += 1
        got = [row["planted"] for row in q["rows"] if row.get("planted")] + q["bows"]
        told += [d["read"] > FALSE_WAVE * d["sd"] for d in (row["planted"] for row in q["rows"] if row.get("planted"))]
        planted = len(bench.case_named(r["case"]).get("planted", []))
        depart += [d["err"] is not None and d["err"] <= tol for d in got] + [False] * (planted - len(got))
        if planted:
            depart_today += [d["err"] is not None and d["err"] <= tol for d in r["today"]["marks"]["departures"]]
    every = [row for _, q in runs for row in q["rows"]]
    out.update(fitted=_share(row["fitted"] for row in every), apart=[_mid(row.get("apart") for row in every),
               _mid((r["today"]["edges"].get(str(row["edge"])) or {}).get("apart") for r, q in runs for row in q["rows"] if "apart" in row)])
    out.update(radius_pct=_mid(100 * e / t for e, t in radii), radius_pct_today=_mid(100 * e / t for e, t in todays),
               radius_mm=_mid(1000 * e for e, _ in radii), radius_mm_today=_mid(1000 * e for e, _ in todays), radii=len(radii),
               round_pct=_mid(a for a, _ in round_), round_pct_today=_mid(b for _, b in round_),
               tolerance=_share(whole), tolerance_today=_share(whole_today), departures=_share(depart), departures_today=_share(depart_today),
               called=_share(called), called_3_to_6=_share(called36), told=_share(told), no_waves=no_waves, seconds=max((q["seconds"] for _, q in runs), default=None))
    tw = [dict(t, seed=r["seed"]) for r, q in runs for t in q["twins"]]
    flawed = [t for t in tw if t["side"] == "flawed" and t["flaw"] != "one spoke missing"]
    out["found_neat"] = _share(t["fitted"] for t in tw if t["side"] == "neat")
    out["found_flawed"] = _share(t["fitted"] for t in flawed)
    out["recovered"] = _share(t["value"] is not None and abs(t["value"] - t["size"]) <= SIGMAS * t["sd"] for t in flawed)
    pair = {p["name"]: p for p in twins.pairs()}
    out["recovered_close"] = _share(t["off"] is not None and t["off"] <= twins.tolerance(pair[t["pair"]], cond) for t in flawed)
    ours = [t for r, q in runs for t in (r["today"].get("marks") or {}).get("twins", []) if t["side"] == "flawed" and t["pair"] != "spoke_missing"]
    out["recovered_close_today"] = _share(t["off"] is not None and t["off"] <= twins.tolerance(pair[t["pair"]], cond) for t in ours)
    return out


def _radius(r, row):
    """A true edge's radius, from the design."""
    s = bench.case_named(r["case"])["design"]["shapes"][row["shape"]]
    return s["r"] if "r" in s else s["r_out"] if abs(row["r_true"] - s["r_out"]) < abs(row["r_true"] - s["r_in"]) else s["r_in"]


def same_answer(results, cond):
    """Of every number fitted from all three nudges, the share that agree within a tenth of their own stated error."""
    ok = []
    for r in (r for r in results if r["condition"] == cond):
        runs = [q["rows"] for q in r["runs"] if q["start"].startswith("nudged ") and "x" not in q["start"]]
        for rows in zip(*runs):
            if not all(q["fitted"] for q in rows):
                ok.append(not any(q["fitted"] for q in rows))
                continue
            for k in rows[0]["z"]:
                if k.endswith("_own"):
                    v = [q["z"][k][0] for q in rows]
                    ok.append(max(v) - min(v) <= 0.1 * rows[0]["z"][k][1])
    return _share(ok)


def coverage(results, cond, start):
    """{kind of number: (share within two stated errors, how many times too wide the errors are, how many)}."""
    got = {k: [] for k in KIND_OF}
    for r, q in _runs(results, cond, start):
        rows = [row for row in q["rows"] if row["fitted"] and not row["off_true"]]
        for row in rows:
            for k, (e, sd) in row["z"].items():
                got[Z[k]].append(e / sd)
        for row in (row for row in q["rows"] if row["fitted"] and row["off_true"] and row["kind"] == "circle"):
            for k, name in (("radius_own", "radii"), ("cx_own", "centres"), ("cy_own", "centres")):
                if k in row["z"]:
                    got[f"{name} of edges built off round, own"].append(row["z"][k][0] / row["z"][k][1])
        got["widths"] += [e / sd for e, sd in q["widths"]]
        rs = [(row["r_true"], *row["z"]["radius_m"]) for row in rows if row["kind"] != "line"]
        if len(rs) > 1:
            R, e, sd = max(rs)
            for t, e2, sd2 in rs:
                if t < R:
                    a, b = (t + e2), (R + e)
                    got["ratios to the largest"].append((a / b - t / R) / (a / b * math.hypot(sd2 / a, sd / b)))
    return {k: (float(np.mean(np.abs(z) <= SIGMAS)), 1 / max(1.4826 * float(np.median(np.abs(z))), 1e-9), len(z)) for k, z in got.items() if z}


def by_size(results, cond, start):
    """[{size, n, fitted, <error>, <error>_today ...}] of the middle errors by kind and size of edge, on the edges both have."""
    rows = {}
    for r, q in _runs(results, cond, start):
        now = {int(k): v for k, v in r["today"]["edges"].items()}
        for row in q["rows"]:
            rows.setdefault((row["kind"], row["size"]), []).append((row, now.get(row["edge"])))
    out = []
    for (kind, size), got in sorted(rows.items()):
        line = {"kind": kind, "size": size, "edges": len(got), "fitted": sum(a["fitted"] for a, _ in got), "drawn_today": sum(b is not None for _, b in got)}
        both = [(a, b) for a, b in got if a["fitted"] and b is not None]
        for k in ("dr", "dc", "apart") if kind != "line" else ("off", "dangle", "apart"):
            line[k], line[f"{k}_today"] = _mid(a[k] for a, _ in both), _mid(b[k] for _, b in both)
        out.append(line)
    return out


def width_errors(results, cond, start):
    """{size: [(error, today's error) of each width, m]}: the errors of a ring's, a band's or a path's two edges put together,
    on the ground, for those both have."""
    out = {}
    for r, q in _runs(results, cond, start):
        now = {int(k): v for k, v in r["today"]["edges"].items()}
        two = {}
        for row in q["rows"]:
            if row["fitted"] and row["edge"] in now and (row["kind"] != "line" or row["size"].startswith("path")):
                two.setdefault((row["shape"], row["kind"]), []).append(row)
        for (_, kind), pair in two.items():
            if len(pair) != 2:
                continue
            a, b = sorted(pair, key=lambda w: w["r_true"])
            e = [(y["off"] + x["off"]) if kind == "line" else (y["out"] - x["out"])          # across the band: a short arc's radius is no width
                 for x, y in ((a, b), (now[a["edge"]], now[b["edge"]]))]
            out.setdefault(f"{kind}: {b['size'].split(', radius')[0]}", []).append(e)
    return out


def _cell(v, mark=None):
    if v is None or isinstance(v, (tuple, list)) and v[0] is None:
        return "–"
    if isinstance(v, (tuple, list)):
        share, n = v
        return f"{100 * share:.1f}% ({round(share * n)} of {n})" + ("" if mark is None else " ✓" if mark(share) else " ✗")
    return v


def report(results):
    """Markdown lines: the marks, the coverage, the errors by kind and size, and the tests of robustness."""
    bad = [r for r in results if r.get("error")]
    results = [r for r in results if not r.get("error")]
    conds = [c for c in CONDS if any(r["condition"] == c for r in results)]
    L = [f"{len(results)} photos, seeds {sorted({r['seed'] for r in results})}, map version {sorted({r['map_version'] for r in results})}; "
         f"{len(bad)} failed.", ""] + [f"- {r['key']}: {r['error']}" for r in bad]
    for start in STARTS:
        if not any(q["start"] == start for r in results for q in r["runs"]):
            continue
        ms = {c: marks(results, c, start) for c in conds}
        L += [f"## The marks, started from {start}", "", "| | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]

        def add(name, f):
            L.append(f"| {name} | " + " | ".join(str(f(ms[c], c)) for c in conds) + " |")
        add("Photos", lambda m, c: m["photos"])
        num = lambda v: "–" if v is None else f"{v:.3f}"  # noqa: E731
        add("Middle radius error (today), % of radius", lambda m, c: f"{num(m['radius_pct'])} ({num(m['radius_pct_today'])})"
            + ("" if m["radius_pct"] is None else " ✓" if m["radius_pct"] <= m["radius_pct_today"] else " ✗"))
        add("... in mm (today); circles and arcs", lambda m, c: f"{num(m['radius_mm'])} ({num(m['radius_mm_today'])}); {m['radii']}")
        add("... whole circles only, % (added after the marks, not one)", lambda m, c: f"{num(m['round_pct'])} ({num(m['round_pct_today'])})")
        add("Drawn edge from true edge, middle, mm (today; not a mark)", lambda m, c: " (".join(num(v and 1000 * v) for v in m["apart"]) + ")")
        add("Edges fitted; the rest are listed as not fitted", lambda m, c: _cell(m["fitted"]))
        add("Circles within tolerance", lambda m, c: _cell(m["tolerance"], lambda v: v >= 0.95))
        add("... today", lambda m, c: _cell(m["tolerance_today"]))
        add("Planted departures recovered", lambda m, c: _cell(m["departures"], lambda v: v >= 0.95))
        add("... today", lambda m, c: _cell(m["departures_today"]))
        add("Round edges called not round", lambda m, c: _cell(m["called"], lambda v: v <= 0.05))
        add("... by 3- to 6-fold waves alone", lambda m, c: _cell(m["called_3_to_6"]))
        add("... edges built 5 to 20 cm off round, called so", lambda m, c: _cell(m["told"]))
        add("... too little seen to say", lambda m, c: m["no_waves"])
        add("Twins found: neat", lambda m, c: _cell(m["found_neat"]))
        add("Twins found: flawed", lambda m, c: _cell(m["found_flawed"]))
        add("Flaw within two of its errors", lambda m, c: _cell(m["recovered"], lambda v: v >= 0.95))
        add("Flaw within 2 cm (4 cm)", lambda m, c: _cell(m["recovered_close"]))
        add("... today", lambda m, c: _cell(m["recovered_close_today"]))
        if start == STARTS[0]:
            same = {c: same_answer(results, c) for c in conds}
            add("Same answer from three nudges", lambda m, c: _cell(same[c], lambda v: v >= 0.95))
        add("Longest fit, seconds", lambda m, c: m["seconds"])
        L.append("")
    L += ["## Truth within two stated errors (how many times too wide; how many numbers)", "", "Own: against the same edge seen through "
          "the same correction, so the camera's error is left out. The rest have it in, and the stated errors do not.", ""]
    L += ["| | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    cs = {c: coverage(results, c, STARTS[0]) for c in conds}
    L += [f"| {k} | " + " | ".join(f"{100 * cs[c][k][0]:.0f}% ({cs[c][k][1]:.1f}; {cs[c][k][2]})" if k in cs[c] else "–" for c in conds) + " |" for k in KIND_OF]
    L += ["", "## Errors by kind and size, started from nudged 0", "", "Middle errors on the edges both have, today's in brackets.", ""]
    for c in conds:
        L += [f"### {c}", "", "| Edge | Edges | Fitted | Drawn today | Radius or place, mm | Centre, mm, or angle, degrees | Drawn edge from true edge, mm |",
              "|---|---|---|---|---|---|---|"]
        for q in by_size(results, c, STARTS[0]):
            a, b, k = ("dr", "dc", 1000) if q["kind"] != "line" else ("off", "dangle", 1)
            f = lambda v, k, n: "–" if v is None else f"{k * v:.{n}f}"  # noqa: E731
            L.append(f"| {q['kind']}: {q['size']} | {q['edges']} | {q['fitted']} | {q['drawn_today']} | {f(q[a], 1000, 1)} ({f(q[a + '_today'], 1000, 1)}) "
                     f"| {f(q[b], k, 1 if k > 1 else 3)} ({f(q[b + '_today'], k, 1 if k > 1 else 3)}) "
                     f"| {f(q['apart'], 1000, 1)} ({f(q['apart_today'], 1000, 1)}) |")
        L.append("")
    L += ["## Robustness", "", "| Start | Condition | Shapes given, most | Edges fitted | Middle radius error, mm | Middle place of lines, mm | 95% of radii within, mm "
          "| Off by over 5 cm | Longest, s |", "|---|---|---|---|---|---|---|---|---|"]
    for start in ("nudged 0", "nudged x3", "no contest", "half missing", "whole list", "map only", "neat start"):
        for c in conds:
            runs = _runs(results, c, start)
            rows = [row for _, q in runs for row in q["rows"] if not row["off_true"]]
            if not rows:
                continue
            dr, off = [abs(x["dr"]) for x in rows if "dr" in x], [abs(x["off"]) for x in rows if "off" in x]
            mm = lambda v: "–" if v is None else f"{1000 * v:.1f}"  # noqa: E731
            L.append(f"| {start} | {c} | {max(q['shapes'] for _, q in runs)} | {sum(x['fitted'] for x in rows)} of {len(rows)} | {mm(_mid(dr))} | {mm(_mid(off))} "
                     f"| {mm(float(np.percentile(dr, 95)) if dr else None)} | {sum(v > 0.05 for v in dr + off)} | {max(q['seconds'] for _, q in runs):.1f} |")
    L += ["", "## Widths, started from nudged 0", "", "Middle and 95% errors on the ground, mm, today's in brackets, where both have the two edges.", "",
          "| Condition | Width | How many | Middle | 95% within |", "|---|---|---|---|---|"]
    for c in conds:
        for size, v in sorted(width_errors(results, c, "nudged 0").items()):
            a = 1000 * np.abs(np.array(v))
            L.append(f"| {c} | {size} | {len(a)} | " + " | ".join(f"{np.percentile(a[:, 0], p):.1f} ({np.percentile(a[:, 1], p):.1f})" for p in (50, 95)) + " |")
    L += ["", "## Free curves", "", "Each true edge given as a free curve, its points 1 m apart and moved 5 cm at random: how far the fitted curve lies "
          "from the true edge (root mean square; the middle edge, and 95% within).", "",
          "| Condition | Edges | Fitted | Round and straight, mm | Built off true, mm | Longest, s |", "|---|---|---|---|---|---|"]
    for c in conds:
        cs = [r["curves"] for r in results if r["condition"] == c and r.get("curves")]
        rows = [x for q in cs for x in q["rows"]]
        two = [[1000 * x["apart"] for x in rows if x.get("apart") is not None and x["off_true"] == o] for o in (False, True)]
        if rows:
            L.append(f"| {c} | {len(rows)} | {sum(x['fitted'] for x in rows)} | " + " | ".join(
                f"{np.median(v):.1f}, {np.percentile(v, 95):.1f} ({len(v)})" if v else "–" for v in two) + f" | {max(q['seconds'] for q in cs):.1f} |")
    gone = [(r["key"], x) for r in results for q in r["runs"] if r["case"] == "twin_spoke_missing" for x in q["extra"]]
    if gone:
        L += ["", "## A spoke that is not there, given to the fit", ""] + [f"- {k}, {x['id']}: " + (
            f"**fitted**, {100 * x['seen']:.0f}% of its length seen" if x["fitted"] else "not fitted: given back as it came") for k, x in gone]
    tw = [(r, q, t) for r in results for q in r["runs"] if q["start"] in ("nudged 0", "neat start") for t in q["twins"]]
    if tw:
        L += ["", "## Twins, flaw by flaw", "", "| Start | Condition | Flaw | Size | Read | Off by | Its stated error | Within two |", "|---|---|---|---|---|---|---|---|"]
        for r, q, t in sorted(tw, key=lambda x: (x[1]["start"], CONDS.index(x[0]["condition"]), x[2]["pair"], x[2]["side"], x[0]["seed"])):
            if t["side"] == "neat" and q["start"] == "neat start" or t["flaw"] == "one spoke missing":
                continue
            want = t["size"] if t["side"] == "flawed" else 0.0
            f = lambda v: "–" if v is None else f"{v:.4f}"  # noqa: E731
            L.append(f"| {q['start']} | {r['condition']} {r['seed']} | {t['pair']}, {t['side']} | {want:g} | {f(t['value'])} | {f(t['off'] if t['side'] == 'flawed' else t['value'])} "
                     f"| {f(t['sd'])} | {'–' if t['value'] is None else 'yes' if abs(t['value'] - want) <= SIGMAS * t['sd'] else 'NO'} |")
    return L


COLUMNS = ("case", "condition", "seed", "start", "edge", "shape", "kind", "size", "off_true", "fitted", "seen", "photo", "map", "left_out", "dr", "dc", "out", "off",
           "off0", "off1", "dangle", "apart", "scatter_px", "moved_m", "sd", "today_dr", "today_dc", "today_off", "today_dangle",
           "today_apart")


def write_csv(results, path, starts=STARTS):
    """A row an edge and start: errors in metres and degrees, today's beside them; sd: the radius's or the line's place."""
    import csv
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLUMNS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in results:
            for q in (q for q in r.get("runs", []) if q["start"] in starts):
                for row in q["rows"]:
                    now = r["today"]["edges"].get(str(row["edge"])) or {}
                    z = row.get("z", {})
                    d = {**{k: r[k] for k in ("case", "condition", "seed")}, **row, "start": q["start"], **{f"today_{k}": v for k, v in now.items()},
                         "sd": (z.get("radius_own") or z.get("offset_own") or [None, None])[1]}
                    w.writerow({k: round(v, 5) if isinstance(v, float) else v for k, v in d.items()})


def read_results(folder):
    return [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare-one")
    p.add_argument("key", nargs="+")
    r = sub.add_parser("remake")
    r.add_argument("file", nargs="+")
    r.add_argument("--out")
    c = sub.add_parser("score")
    c.add_argument("--seeds", required=True, help="1-4, or 7,8")
    c.add_argument("--from", dest="kept", default=str(KEPT))
    c.add_argument("--runs", help="only these, comma between")
    c.add_argument("--jobs", type=int, default=2)
    c.add_argument("--out", required=True)
    q = sub.add_parser("report")
    q.add_argument("dir")
    q.add_argument("--md")
    q.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "report":
        results = read_results(a.dir)
        text = "\n".join(report(results)) + "\n"
        Path(a.md).write_text(text) if a.md else print(text)
        if a.csv:
            write_csv(results, a.csv, STARTS[:2])                # the furthest proposals gave what the nearest did
        return
    if a.cmd == "score":
        lo, _, hi = a.seeds.partition("-")
        seeds = set(range(int(lo), int(hi) + 1)) if hi else {int(v) for v in a.seeds.split(",")}
        paths = [p for p in sorted(Path(a.kept).glob("*.npz")) if not p.stem.endswith(".tmp") and int(p.stem.rsplit(".", 1)[1]) in seeds]
        score_all(paths, a.out, a.jobs, a.runs.split(",") if a.runs else None)
        return
    if a.cmd == "remake":
        for f in a.file:
            remake(f, a.out)
        return
    for k in a.key:
        name, cond, seed = k.rsplit(".", 2)
        t = time.time()
        print(prepare_one(name, cond, int(seed)), round(time.time() - t, 1), flush=True)


if __name__ == "__main__":
    main()
