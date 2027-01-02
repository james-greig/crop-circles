"""Run the tracing pipeline on the benchmark's synthetic photos and score it against the truth.

    python src/benchmark/run.py one <case> <condition> <stage> [--seed N] [--out DIR]
    python src/benchmark/run.py all [--jobs 6] [--seeds 1-4] [--conditions typical,hard] [--out DIR]
    python src/benchmark/run.py all --set thin [--seeds 1-4] ...  # the ladder of thin features instead
    python src/benchmark/run.py all --set departures|twins|empty ...  # edges built off true; the neutrality test's
                                                                 # pairs (twins.py); fields with no formation
    python src/benchmark/run.py all --set harder --seeds 1-4 ...  # the shapes that went wrong on real photos
    python src/benchmark/run.py all --set trial --seeds 340 ...   # the faults of ten real formations traced in December
                                                                 # 2026; clean, typical, hard and rough photos, stage B
    python src/benchmark/run.py rescore DIR --out DIR2           # saved stage B traces scored again, not traced again
    python src/benchmark/run.py report DIR                        # tables from a run's results

Two stages:
  A (vectoriser)  the exact overhead corrected image and its frame, the true outer ring and tramlines:
                  what the vectoriser alone does with a perfect correction;
  B (pipeline)    a camera photo and the marks a person would click on it: perspective correction
                  (rectify.py), automatic scale from the wheel gauge and tracing (trace.py), then the
                  vectoriser, exactly as a real formation goes.
Each run scores the trace as measured and, where the vectoriser idealised it, the idealised trace. --measured leaves
the idealised one out: the measured trace is the same, and a run takes about a fifth less time.
Synthetic photos and working files go to the private cache (BENCH_ROOT); one JSON of scores per run
goes to the output folder. Needs the tracing environment (numpy, OpenCV).
"""

import argparse
import copy
import csv
import functools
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

from benchmark import designs, meeting, outside, passmarks, render, score, trial, twins  # noqa: E402
from geometry import rectify, trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
import photo_fetch  # noqa: E402

REPO = SRC.parent
BENCH_ROOT = photo_fetch.CACHE_ROOT / "benchmark"
STAGES = {"A": ("clean", "typical"), "B": ("clean", "typical", "hard")}
TRIAL_STAGES = {"B": STAGES["B"] + ("rough",)}      # the trial set is run on rough photos too (rough.py)
SUPPORTED_FID = "CC-0000-BM-{:04d}"


def _frame_metres(f, u, v):
    return render.frame_to_ground(f, u, v)


def _to_trace(corrected_from_ground, f, A):
    """ground m -> trace m: through the corrected image, the vectoriser's rounding A (2x3) and frame f."""
    def go(X, Y):
        u, v = corrected_from_ground(np.asarray(X, float), np.asarray(Y, float))
        if A is not None:
            u, v = A[0][0] * u + A[0][1] * v + A[0][2], A[1][0] * u + A[1][1] * v + A[1][2]
        return _frame_metres(f, u, v)
    return go


def _layers(design):
    out = {"measured": design.get("measured", {}).get("shapes") if design.get("idealised") else design["shapes"]}
    if design.get("idealised"):
        out["idealised"] = design["shapes"]
    return out


SAID = ("undecided", "unknown", "ratios")          # what a trace may say besides its shapes (passmarks.py)


def _said(design):
    """{layer: what it says besides its shapes}; the measured layer's own where there is an idealised one too."""
    pick = lambda d: {k: d[k] for k in SAID if k in (d or {})}  # noqa: E731
    return {"measured": pick(design.get("measured") if design.get("idealised") else design), "idealised": pick(design)}


def ring_of(case):
    """The largest ring or circle: (r_in, r_out) as vectorise.outer_ring gives them, and its centre, which is
    not the design's in a pictogram (as in map_bench.py)."""
    if case.get("marked"):                       # no formation: the ring that is marked, 1 m wide
        x, y, r = case["marked"]
        return (r - 1.0, r), (x, y)
    s = max((s for s in case["design"]["shapes"] if s["type"] in ("ring", "circle")),
            key=lambda s: s.get("r_out", s.get("r", 0)))
    return (s.get("r_in", 0.8 * s.get("r", 0)), s.get("r_out", s.get("r"))), (s["cx"], s["cy"])


def about(f, centre, tramlines):
    """The frame f and tramlines with their metres counted from centre (metres in f), not from f's own centre."""
    x, y = centre
    return (dict(f, cx=f["cx"] + x * f["work"], cy=f["cy"] - y * f["work"]),
            [dict(t, points=[[p[0] - x, p[1] - y] for p in t["points"]]) for t in tramlines])


def stage_a(sc, idealise=True):
    ov = render.overhead(sc)
    ring_m, centre = ring_of(sc["case"])
    # The vectoriser takes the ring to be about its frame's centre, and a real trace's frame is centred on the
    # ring that was marked: here too, or a pictogram's crop is read about a point with no ring round it
    f, tramlines = about(ov["frame"], centre, ov["tramlines"])
    res = vz.vectorise(ov["image"], f, None, ring_m, tramlines)
    layers = {"measured": (res["shapes"], res["round_affine"])}
    sc["said"] = _said(res)
    info = {"symmetry": res["info"]["symmetry"], "out_of_round_pct": res["info"].get("out_of_round_pct")}
    if idealise and res["info"]["symmetry"]["order"] > 1:
        ideal = vz.vectorise(ov["image"], f, None, ring_m, tramlines, idealise=True)
        layers["idealised"] = (ideal["shapes"], ideal["round_affine"])
    corrected = lambda X, Y: trace.to_px(ov["frame"], (X, Y))  # noqa: E731
    sc["to_photo"] = corrected
    return {k: (sh, _to_trace(corrected, f, A)) for k, (sh, A) in layers.items()}, info


def _corrected(cam, H, lens):
    """ground m -> corrected image px: through the true camera, then the correction worked out (its lens, then H)."""
    H = np.array(H, float)

    def go(X, Y):
        u, v = render.ground_to_photo(cam, X, Y)
        if lens and lens.get("k"):
            dx, dy = (u - lens["centre"][0]) / lens["R"], (v - lens["centre"][1]) / lens["R"]
            f = 1 + lens["k"] * (dx * dx + dy * dy)
            u, v = lens["centre"][0] + lens["R"] * dx / f, lens["centre"][1] + lens["R"] * dy / f
        z = H[2, 0] * u + H[2, 1] * v + H[2, 2]
        return (H[0, 0] * u + H[0, 1] * v + H[0, 2]) / z, (H[1, 0] * u + H[1, 1] * v + H[1, 2]) / z
    return go


def stage_b(sc, work, fid, idealise=True):
    ph = render.photo(sc)
    sc["to_photo"] = lambda X, Y: render.ground_to_photo(ph["camera"], X, Y)
    for sub in ("rectify", "rectified", "drafts", "final", "photos"):
        (work / sub).mkdir(parents=True, exist_ok=True)
    rectify.OUT_DIR, rectify.IMAGES = work / "rectify", work / "rectified"
    photo_fetch.CACHE_ROOT = work
    trace.DRAFTS, trace.FINAL = work / "drafts", work / "final"
    trace.check_side = lambda *a, **k: None            # synthetic: not in the split
    path = work / "photos" / f"{fid}.jpg"
    if ph.get("file"):                                 # the photo's file as it is to be read (jpeg_bench.py)
        path.write_bytes(ph["file"])
    else:
        cv2.imwrite(str(path), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 100])
    w, h = ph["size"]
    rec = rectify.solve_photo(fid, f"synthetic:{sc['case']['name']}/{sc['cond']}/{sc['seed']}", "", path, w, h,
                              ph["marks"])
    rec["status"] = "accepted"
    rectify.save(rec)
    with mock.patch.object(vz, "revectorise", functools.partial(vz.revectorise, idealise=idealise)):
        d = trace.trace_formation(fid, method="mask")
    sc["said"] = _said(d["design"])
    lens = rec["result"].get("lens")
    corrected = _corrected(ph["camera"], rec["result"]["H"], lens)
    wk = d["work"]
    f = {"cx": wk["centre_px"][0], "cy": wk["centre_px"][1], "s": wk["scale_from_corrected"],
         "work": wk.get("px_per_m", trace.WORK)}
    A = wk.get("round_affine")
    info = {"symmetry": (wk.get("vectorise") or {}).get("symmetry"),
            "out_of_round_pct": (wk.get("vectorise") or {}).get("out_of_round_pct"),
            "scale_method": d["design"]["source"].get("method", "")[:200],
            "correction": {k: rec["result"].get(k) for k in ("projective", "distance_error_pct", "constraints")},
            # the trace itself, to draw it: shapes in trace metres, and the way back to the photo
            "traced": {"layers": _layers(d["design"]), "said": sc["said"], "frame": f, "A": A, "H": rec["result"]["H"], "lens": lens}}
    return {k: (sh, _to_trace(corrected, f, A)) for k, sh in _layers(d["design"]).items()}, info


THIN_REACH_M = 0.35       # a thin feature is shown at a station where flattened crop is traced across it with its
                          # middle this close to the true middle ...
THIN_SWELL_M = 0.8        # ... and not much wider: a trace this much too wide has painted the crop round it too
THIN_PIECE_M2 = 0.25      # stray trace is counted in pieces from this size (score.py: 1 m2, and only what lies
                          # 0.3 m inside a piece, so nothing narrower than 0.6 m can count as invented there)
THIN_FOUND = 0.8          # a feature is found when it is shown along this share of itself


def _flat_at(shapes, to_trace, ppm=40.0, half=45.0):
    """A function of ground points (m): 1 where the trace is flattened."""
    n = int(round(2 * half * ppm))
    m = vz.paint(shapes, {"cx": half * ppm - 0.5, "cy": half * ppm - 0.5, "s": 1.0, "work": ppm}, (n, n))

    def at(X, Y):
        x, y = to_trace(X, Y)
        j, i = np.round((x + half) * ppm - 0.5).astype(int), np.round((half - y) * ppm - 0.5).astype(int)
        ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
        return np.where(ok, m[np.clip(i, 0, n - 1), np.clip(j, 0, n - 1)], 0)
    return at


def _stations(s, line=None, step=0.25):
    """Points along a thin shape's middle line (m) and the unit normals there. line: a straight path's ends."""
    if line:
        (x0, y0), (x1, y1) = line
        L = math.hypot(x1 - x0, y1 - y0)
        t = np.arange(step, L - step / 2, step)
        u = ((x1 - x0) / L, (y1 - y0) / L)
        return np.stack([x0 + t * u[0], y0 + t * u[1]], 1), np.tile([-u[1], u[0]], (len(t), 1))
    r = (s["r_in"] + s["r_out"]) / 2
    a0 = s.get("a0", 0.0)
    sw = 360.0 if s["type"] == "ring" else (s["a1"] - a0) % 360
    a = np.radians(a0 + np.arange(step, r * math.radians(sw) - step / 2, step) / r * 180 / math.pi)
    n = np.stack([np.cos(a), np.sin(a)], 1)
    return np.array([s["cx"], s["cy"]]) + r * n, n


def thin_features(sc, shapes, to_trace):
    """How much of each thin feature of a ladder case (designs.thin_widths) the trace shows, and how wide:
    [{shape, type, width, true_m, photo_px, shown, width_m, width_known, off_m, gap_m}]. width: as laid out;
    true_m: as painted on the ground, measured the same way as the trace's (the ground's pixels make a narrow
    outline up to 0.07 m wider); photo_px: true_m in the photo's pixels, narrowest and widest; shown: the
    share of stations along it with a trace across them (THIN_REACH_M, THIN_SWELL_M); width_m: the trace's median width there; width_known: the share of those
    stations whose traced shape does not say its width is uncertain; off_m: how far its middle is off."""
    out = []
    at = _flat_at(shapes, to_trace)
    unsure = [s for s in shapes if s.get("width_uncertain")]
    unsure_at = _flat_at(unsure, to_trace) if unsure else None
    true = sc["case"]["design"]["shapes"]
    for f in sc["case"].get("thin", []):
        s, w = true[f["shape"]], f["width"]
        P, n = _stations(s, f.get("line"))
        covered = np.zeros(len(P), bool)                   # under a shape drawn over it, or the ring at its end
        others = [t for i, t in enumerate(true) if i != f["shape"] and t.get("fill", "flat") == "flat"
                  and (i == 0 or i > f["shape"] or t["type"] == "circle")]
        near = _flat_at([dict(t) for t in others], lambda X, Y: (X, Y), ppm=20.0)
        for k in (-0.6, 0.0, 0.6):
            covered |= near(P[:, 0] + k * n[:, 0], P[:, 1] + k * n[:, 1]) > 0
        P, n = P[~covered], n[~covered]
        off = np.arange(-(w / 2 + 1.0), w / 2 + 1.0 + 1e-9, 0.02)
        X, Y = P[:, :1] + off[None] * n[:, :1], P[:, 1:] + off[None] * n[:, 1:]
        gi = np.clip(np.floor((sc["half"] - Y) * sc["gppm"]).astype(int), 0, sc["design_mask"].shape[0] - 1)
        gj = np.clip(np.floor((X + sc["half"]) * sc["gppm"]).astype(int), 0, sc["design_mask"].shape[1] - 1)
        w_true = float((sc["design_mask"][gi, gj] > 0).sum(1).mean()) * 0.02
        ends = [sc["to_photo"](*(P + k * w_true / 2 * n).T) for k in (-1, 1)]
        px = np.hypot(ends[0][0] - ends[1][0], ends[0][1] - ends[1][1])
        on = at(X, Y) > 0
        shown, width, middle = np.zeros(len(P), bool), np.zeros(len(P)), np.zeros(len(P))
        for i, row in enumerate(on):
            d = np.diff(np.r_[0, row.astype(np.int8), 0])
            runs = [((off[a] + off[b - 1]) / 2, (b - a) * 0.02) for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]
            if runs:
                middle[i], width[i] = min(runs, key=lambda r: abs(r[0]))
                shown[i] = abs(middle[i]) <= THIN_REACH_M and width[i] <= w + THIN_SWELL_M
        known = np.ones(len(P), bool) if unsure_at is None else unsure_at(P[:, 0] + middle * n[:, 0],
                                                                          P[:, 1] + middle * n[:, 1]) == 0
        gap = max((len(g) for g in "".join("x" if v else "." for v in shown).split("x")), default=0) * 0.25
        out.append({"shape": f["shape"], "type": "path" if f.get("line") else s["type"], "width": w,
                    "true_m": round(w_true, 3), "photo_px": [round(float(px.min()), 1), round(float(px.max()), 1)],
                    "shown": round(float(shown.mean()), 3),
                    "width_m": round(float(np.median(width[shown])), 3) if shown.any() else None,
                    "width_known": round(float(known[shown].mean()), 2) if shown.any() else None,
                    "off_m": round(float(np.median(np.abs(middle[shown]))), 3) if shown.any() else None,
                    "gap_m": gap})
    return out


def stray(sc, shapes, to_trace):
    """Trace that lies on no flattened crop, thin pieces included, and design the trace has nothing near:
    whole pieces of THIN_PIECE_M2 or more further than score.TOL_M from the other. Of the stray trace,
    how much lies on wheel tracks; and trace on visitors' damage away from the design, which is
    flattened crop but not design."""
    gppm, half = sc["gppm"], sc["half"]
    X, Y = render.ground_xy(gppm, half)
    inside = np.hypot(X, Y) <= score.shapes_extent(sc["case"]) + 3.0
    t = score.trace_mask(shapes, X, Y, to_trace).astype(bool) & inside
    seen, design = sc["observed_mask"].astype(bool), sc["design_mask"].astype(bool)
    away = lambda m: cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) > score.TOL_M * gppm  # noqa: E731

    def pieces(m):
        n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        big = np.nonzero(st[:, cv2.CC_STAT_AREA] >= THIN_PIECE_M2 * gppm ** 2)[0]
        return np.isin(lab, big[big > 0])
    out = pieces(t & away(seen))
    track = render.track_mask(sc["tramlines"], gppm, half)
    area = lambda m: round(float(m.sum()) / gppm ** 2, 2)  # noqa: E731
    return {"stray_m2": area(out), "stray_on_tracks_m2": area(out & track),
            "damage_m2": area(t & sc["damage_mask"].astype(bool) & away(design)),
            "lost_m2": area(pieces(design & inside & (away(t) if t.any() else np.ones_like(t))))}


def case_named(name):
    return next(c for cases in CASE_SETS.values() for c in cases() if c["name"] == name)


def score_layers(sc, layers, info):
    """Every score of a run's trace: {layer: scores}. layers: {layer: (shapes, ground m -> trace m)}."""
    case, out = sc["case"], {}
    if "empty" in case["tags"]:
        return {k: passmarks.empty(sc, sh, to) for k, (sh, to) in layers.items()}
    elems = score.elements(case, sc["gppm"], sc["half"], case["build"])
    for k, (sh, to) in layers.items():
        out[k] = dict(score.score(sc, sh, to, elems), **score.plain(stray(sc, sh, to)))
        out[k]["marks"] = passmarks.marks(sc, sh, to, elems, (sc.get("said") or {}).get(k))
        out[k]["size_sd_pct"] = (info.get("correction") or {}).get("distance_error_pct")
        if "trial" in case["tags"]:
            out[k]["sides"] = outside.marks(sc, sh, to, elems)
        if "twins" in case["tags"]:
            out[k]["twins"] = twins.marks(sc, sh, to, elems)
        if case.get("thin"):
            out[k]["thin"] = score.plain(thin_features(sc, sh, to))
    return out


def rescore(path, out_dir):
    """Score one saved stage B run again, without tracing: its shapes are in the file, and its field and camera are drawn
    again from its seed. A run that failed, or of stage A, is copied as it is."""
    r = json.loads(Path(path).read_text())
    if r["ok"] and r["stage"] == "B":
        sc = render.scene(case_named(r["case"]), r["condition"], r["seed"])
        cam = render.camera(render.settings(r["condition"], r["seed"]), sc["rng"])                  # as render.photo does first
        t = r["info"]["traced"]
        sc["to_photo"], sc["said"] = lambda X, Y: render.ground_to_photo(cam, X, Y), t.get("said")
        go = _to_trace(_corrected(cam, t["H"], t["lens"]), t["frame"], t["A"])
        r["layers"] = score_layers(sc, {k: (sh, go) for k, sh in t["layers"].items()}, r["info"])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / Path(path).name).write_text(json.dumps(r, indent=1) + "\n")
    return r


def run_one(name, cond, stage, seed, out_dir, idealise=True, extent=False):
    case = case_named(name)
    key = f"{name}.{cond}.{stage}.{seed}"
    t0 = time.time()
    result = {"case": name, "family": case["family"], "tags": case["tags"], "condition": cond, "stage": stage,
              "seed": seed, **({"extent": True} if extent else {})}
    try:
        sc = dict(render.scene(case, cond, seed), extent=extent)
        if stage == "A":
            layers, info = stage_a(sc, idealise)
        else:
            BENCH_ROOT.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=str(BENCH_ROOT)) as tmp:
                layers, info = stage_b(sc, Path(tmp), SUPPORTED_FID.format(seed % 10000), idealise)
        result["info"] = score.plain(info)
        result["layers"] = score_layers(sc, layers, info)
        result["ok"] = True
    except (Exception, SystemExit) as e:   # a run that fails is a result too
        result["ok"] = False
        result["error"] = f"{type(e).__name__}: {e}"[:300]
        result["traceback"] = traceback.format_exc()[-1500:]
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{key}.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def seeds_arg(text):
    """'1-4' or '1,3,5' -> [1, 2, 3, 4] / [1, 3, 5]"""
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


CASE_SETS = {"suite": designs.library, "thin": designs.thin_widths, "departures": designs.departures,
             "twins": twins.cases, "empty": designs.empty_fields, "harder": designs.harder,
             "meeting": meeting.cases, "trial": trial.cases}


def suite(seeds=(1,), conditions=None, cases="suite", stages=None):
    return [(c["name"], cond, stage, seed) for seed in seeds for c in CASE_SETS[cases]()
            for stage, conds in (TRIAL_STAGES if cases == "trial" else STAGES).items() if not stages or stage in stages
            for cond in conds if not conditions or cond in conditions]


def run_all(out_dir, jobs=6, seeds=(1,), conditions=None, cases="suite", stages=None, idealise=True, extent=False):
    BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    todo = [r for r in suite(seeds, conditions, cases, stages) if not (out_dir / f"{r[0]}.{r[1]}.{r[2]}.{r[3]}.json").exists()]
    procs, done = [], 0
    while todo or procs:
        while todo and len(procs) < jobs:
            name, cond, stage, s = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "one", name, cond, stage, "--seed", str(s),
                                           "--out", str(out_dir)] + ([] if idealise else ["--measured"]) + (["--extent"] if extent else []), stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL))
        time.sleep(1)
        for p in [p for p in procs if p.poll() is not None]:
            procs.remove(p)
            done += 1
        print(f"\r{done} done, {len(procs)} running, {len(todo)} to go", end="", flush=True)
    print()


# ---------------------------------------------------------------- report

COLUMNS = ["case", "condition", "stage", "seed", "layer", "ok", "shapes", "recall", "precision", "missed_m2", "invented_m2",
           "damage_traced_m2", "area_err_pct", "iou", "edge_med_m", "edge_p90_m", "radius_err_med_pct",
           "radius_err_max_pct", "roundness_pct", "scale_err_pct", "anisotropy_pct", "probes_passed",
           "probes", "symmetry_order", "error", "stray_m2", "stray_on_tracks_m2", "damage_m2", "lost_m2", "size_sd_pct"]
EMPTY_COLUMNS = ["case", "condition", "stage", "seed", "layer", "ok", "shapes", "invented_m2", "share_pct", "pieces",
                 "largest_m2", "on_tracks_m2", "damage_m2", "error"]


def rows(out_dir):
    out = []
    for p in sorted(Path(out_dir).glob("*.json")):
        r = json.loads(p.read_text())
        sym = ((r.get("info") or {}).get("symmetry") or {}).get("order")
        base = {"case": r["case"], "condition": r["condition"], "stage": r["stage"], "seed": r["seed"], "ok": r["ok"],
                "symmetry_order": sym, "error": r.get("error", "")}
        if not r["ok"]:
            out.append(dict(base, layer=""))
            continue
        for layer, s in r["layers"].items():
            out.append(dict(base, layer=layer, **{k: s.get(k) for k in COLUMNS + EMPTY_COLUMNS if k in s and k != "probes"},
                            probes=len(s.get("probes", [])), **(passmarks.columns(s) if s.get("marks") else {}),
                            **(outside.columns(s["sides"]) if s.get("sides") else {}),
                            **({"probes_failed": "; ".join(f"{p['name']} ({p['measured']})" for p in s["probes"] if not p["pass"])}
                               if "harder" in r["tags"] else {})))
    return out


def report(out_dir, csv_path=None):
    """The run's rows, written to csv_path: one for each trace layer, or for the twins one for each pair."""
    rs = rows(out_dir)
    results = [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]
    more = [k for r in rs for k in r if k not in COLUMNS and k not in EMPTY_COLUMNS]
    fields = COLUMNS + list(dict.fromkeys(more))
    if results and all("empty" in r["tags"] for r in results):
        fields = EMPTY_COLUMNS
    if results and all("twins" in r["tags"] for r in results):
        rs = twins.rows(results)
        fields = list(rs[0]) if rs else ["pair"]
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(rs)
    return rs


def _med(vals):
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    k = len(vals) // 2
    return vals[k] if len(vals) % 2 else (vals[k - 1] + vals[k]) / 2


def _fmt(v, nd=2):
    return "–" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def _range(vals, nd=1):
    vals = [v for v in vals if v is not None]
    return "–" if not vals else (f"{min(vals):.{nd}f}" if len(vals) == 1 else f"{min(vals):.{nd}f} to {max(vals):.{nd}f}")


def orders(results):
    """[(stage, condition)] for the tables: those of STAGES, and rough photos where there are any."""
    return [(st, c) for st, cs in STAGES.items() for c in cs] + [("B", "rough")] * any(r["condition"] == "rough" for r in results)


def stray_md(results):
    """Table: what was traced where nothing is, and what was lost, by stage and condition (stray), m2 over all runs."""
    lines = ["Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line "
             "narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. "
             "Damage: visitors' damage traced as design.", "",
             "| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |",
             "|---|---|---|---|---|---|---|---|---|"]
    for st, cond in orders(results):
        for layer in ("measured", "idealised"):
            ls = [(r["layers"][layer], r) for r in results if r["stage"] == st and r["condition"] == cond and r["ok"]
                  and "stray_m2" in r["layers"].get(layer, {})]
            if not ls:
                continue
            total = lambda k: f"{sum(x[k] for x, _ in ls):.1f}"  # noqa: E731
            worst, w = max(ls, key=lambda q: q[0]["stray_m2"])
            lines.append(f"| {st} | {cond} | {layer} | {len(ls)} | {total('stray_m2')} | {total('stray_on_tracks_m2')} | "
                         + (f"{worst['stray_m2']:.1f} ({w['case']}, seed {w['seed']})" if worst["stray_m2"] else "0")
                         + f" | {total('damage_m2')} | {total('lost_m2')} |")
    return lines + [""] if len(lines) > 4 else []


def thin_md(results):
    """Tables for the ladder of thin features (designs.thin_widths), one per case: features found by width."""
    lines = []
    for name in dict.fromkeys(r["case"] for r in results):
        got = [(r, t) for r in results if r["case"] == name and r["ok"]
               for t in r["layers"]["measured"].get("thin", [])]
        if not got:
            continue
        lines += [f"**{name}**: found is shown along {100 * THIN_FOUND:.0f}% of itself or more; shown is the mean over the "
                  "features; width error is the median of those whose width the trace says it knows, and unknown "
                  "how many say they don't.", "",
                  "| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for st, cond in [(st, c) for st, cs in STAGES.items() for c in cs]:
            for w in designs.THIN_LADDER:
                ts = [t for r, t in got if r["stage"] == st and r["condition"] == cond and t["width"] == w]
                if not ts:
                    continue
                seen = [t for t in ts if t["width_m"] is not None]
                sure = [t["width_m"] - t["true_m"] for t in seen if t["width_known"] >= 0.5]
                lines.append(f"| {st} | {cond} | {w} | {min(t['photo_px'][0] for t in ts)} to {max(t['photo_px'][1] for t in ts)}"
                             f" | {sum(t['shown'] >= THIN_FOUND for t in ts)} of {len(ts)}"
                             f" | {100 * sum(t['shown'] for t in ts) / len(ts):.0f}% | {max(t['gap_m'] for t in ts):.1f}"
                             f" | {f'{_med(sure):+.2f}' if sure else '–'} | {len(seen) - len(sure)} of {len(seen)} |")
        lines.append("")
    return lines


def passmarks_md(results):
    """The table of docs/phase-3-plan.md, 2.7, for each stage, measured layer: the pictogram apart, as the plan has it."""
    lines = []
    for st in STAGES:
        for title, keep in (("", lambda r: "unsupported" not in r["tags"]), (", the pictogram alone", lambda r: "unsupported" in r["tags"])):
            by = {c: [r["layers"]["measured"] for r in results if r["ok"] and r["stage"] == st and r["condition"] == c
                      and "marks" in r["layers"].get("measured", {}) and keep(r)] for c in STAGES[st]}
            if any(by.values()):
                lines += [f"Pass marks, stage {st}, measured layer{title} (runs in brackets):", ""] + passmarks.table(by) + [""]
    return lines


def empty_md(results):
    """Table: what was traced in fields with nothing in them, by field, stage and condition."""
    lines = ["Fields with no formation in them: whatever is traced is invented. Stopped: the pipeline gave no trace.", "",
             "| Field | Stage | Condition | Runs | Stopped | Runs that invent | Invented m², mean (largest) | Share of the empty ground "
             "| Pieces, mean | Largest piece m² | of it on wheel tracks | Damage traced m², mean |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, st, cond in [(c["name"], st, c2) for c in designs.empty_fields() for st, cs in STAGES.items() for c2 in cs]:
        rs = [r for r in results if (r["case"], r["stage"], r["condition"]) == (name, st, cond)]
        ls = [r["layers"]["measured"] for r in rs if r["ok"]]
        if not rs:
            continue
        mean = lambda k: sum(x[k] for x in ls) / len(ls)  # noqa: E731
        lines.append(f"| {name} | {st} | {cond} | {len(rs)} | {len(rs) - len(ls)} | " + ("– | – | – | – | – | – | – |" if not ls else
                     f"{sum(x['invented_m2'] > 0 for x in ls)} | {mean('invented_m2'):.1f} ({max(x['invented_m2'] for x in ls):.1f}) "
                     f"| {mean('share_pct'):.1f}% | {mean('pieces'):.1f} | {max(x['largest_m2'] for x in ls):.1f} "
                     f"| {100 * sum(x['on_tracks_m2'] for x in ls) / max(sum(x['invented_m2'] for x in ls), 1e-9):.0f}% | {mean('damage_m2'):.1f} |"))
    return lines + [""]


def departures_md(results):
    """Table: each planted departure as the measured layer has it, by condition (medians over the runs that show it)."""
    lines = []
    for c in designs.departures():
        for st, cond in [(st, c2) for st, cs in STAGES.items() for c2 in cs]:
            rs = [r for r in results if (r["case"], r["stage"], r["condition"]) == (c["name"], st, cond) and r["ok"]]
            for i, p in enumerate(c["planted"] if rs else []):
                qs = [r["layers"]["measured"]["marks"]["departures"][i] for r in rs]
                got = [q for q in qs if q["err"] is not None]
                tol = passmarks.DEPARTURE_TOL_M[cond == "hard"]
                lines.append(f"| {c['name']} | {p['name']} | {st} | {cond} | {abs(p['amp']):.2f} | "
                             + (f"{abs(_med([q['read'] for q in got])):.3f} | {_med([q['err'] for q in got]):.3f}" if got else "– | –")
                             + f" | {sum(q['err'] <= tol for q in got)} of {len(qs)} |")
    return lines and ["Planted departures, measured layer. Read and out by are medians; out by counts the direction too. Recovered: "
                      "within 2 cm (hard: 4 cm).", "", "| Case | Departure | Stage | Condition | True m | Read m | Out by m | Recovered |",
                      "|---|---|---|---|---|---|---|---|"] + lines + [""]


def summary_md(out_dir):
    """Markdown tables: the pass marks; scores by stage, condition and layer; their spread over seeds; probes by case;
    failed runs. Empty fields and twins have their own."""
    results = [json.loads(p.read_text()) for p in sorted(Path(out_dir).glob("*.json"))]
    empties = [r for r in results if "empty" in r["tags"]]
    results = [r for r in results if "empty" not in r["tags"]]
    if not results:
        return "\n".join(empty_md(empties) + failed_md(empties)) + "\n"
    order = orders(results)
    head = (empty_md(empties) if empties else []) + outside.table(results, order) + twins.table(results) + passmarks_md(results) + departures_md(results)
    lines = head + ["| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % "
             "| Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for st, cond in order:
        rs = [r for r in results if r["stage"] == st and r["condition"] == cond]
        failed = sum(not r["ok"] for r in rs)
        for layer in ("measured", "idealised"):
            ls = [r["layers"][layer] for r in rs if r["ok"] and layer in r["layers"]]
            if not ls:
                continue
            pp = sum(x["probes_passed"] for x in ls)
            pt = sum(len(x["probes"]) for x in ls)
            lines.append(
                f"| {st} | {cond} | {layer} | {len(ls)}" + (f" (+{failed} failed)" if failed and layer == "measured"
                                                             else "")
                + f" | {_fmt(_med([x['recall'] for x in ls]))} | {_fmt(_med([x['precision'] for x in ls]))}"
                + f" | {_fmt(_med([x['missed_m2'] for x in ls]), 1)} | {_fmt(_med([x['invented_m2'] for x in ls]), 1)}"
                + f" | {_fmt(_med([x['area_err_pct'] for x in ls]), 1)} | {_fmt(_med([x['edge_med_m'] for x in ls]))}"
                + f" | {_fmt(_med([x['radius_err_med_pct'] for x in ls]))} | {_fmt(_med([x['roundness_pct'] for x in ls]))}"
                + f" | {_fmt(_med([x['scale_err_pct'] for x in ls]), 1)} | {pp} of {pt} |")
    lines += ["", "Medians over every run (designs and seeds). Probes passed are totals.", ""]
    lines += stray_md(results) + thin_md(results)
    seeds = sorted({r["seed"] for r in results})
    if len(seeds) > 1:
        lines += ["Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. "
                  "A seed draws a new camera position, tramlines, noise and damage.", "",
                  "| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m "
                  "| Radius err median % | Recall | Damage traced m² |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for st, cond in order:
            per = {}
            for r in results:
                if r["stage"] == st and r["condition"] == cond and r["ok"] and "unsupported" not in r["tags"]:
                    per.setdefault(r["seed"], []).append(r["layers"]["measured"])
            if not per:
                continue
            col = lambda k: [_med([x[k] for x in ls]) for ls in per.values()]  # noqa: E731
            lines.append(f"| {st} | {cond} | {len(per)} | {_range(col('scale_err_pct'))} | {_range(col('anisotropy_pct'))}"
                         f" | {_range(col('area_err_pct'))} | {_range(col('edge_med_m'), 2)}"
                         f" | {_range(col('radius_err_med_pct'), 2)} | {_range(col('recall'), 2)}"
                         f" | {_range(col('damage_traced_m2'))} |")
        lines += ["", "The pictogram (no outer ring, not supported) is left out of the spread.", ""]
    lines += ["| Case | Probe | " + " | ".join(f"{st} {c}" for st, c in order) + " |",
              "|---|---|" + "---|" * len(order)]
    by = {}
    for r in results:
        by.setdefault((r["case"], r["stage"], r["condition"]), []).append(r)
    ran = {r["case"] for r in results}
    for c in designs.library() + designs.harder():
        for i, p in enumerate(c["probes"] if c["name"] in ran else []):
            cells = []
            for st, cond in order:
                rs = by.get((c["name"], st, cond), [])
                if not rs:
                    cells.append("")
                    continue
                cell = []
                if any(not r["ok"] for r in rs):
                    cell.append(f"{sum(not r['ok'] for r in rs)} failed")
                for layer, tag in (("measured", "M"), ("idealised", "I")):
                    qs = [r["layers"][layer]["probes"][i] for r in rs if r["ok"] and layer in r["layers"]]
                    if not qs:
                        continue
                    ok = sum(q["pass"] for q in qs)
                    bad = next((q["measured"] for q in qs if not q["pass"]), None)
                    mark = "✓" if ok == len(qs) else "✗"
                    cell.append(f"{tag} {mark}" + ("" if len(qs) == 1 and ok else f" {ok}/{len(qs)}")
                                + (f" ({bad})" if bad else ""))
                cells.append("<br>".join(cell))
            lines.append(f"| {c['name']} | {p['name']} | " + " | ".join(cells) + " |")
    lines += ["", "M: measured trace; I: idealised trace (only where the vectoriser idealised). "
              "n/m: passed in n of m runs; in brackets, one failing run's measurement.", ""]
    return "\n".join(lines + failed_md(results + empties)) + "\n"


def failed_md(results):
    fails = [r for r in results if not r["ok"]]
    return fails and ["| Failed run | Error |", "|---|---|"] + [
        f"| {r['case']} {r['condition']} {r['stage']} seed {r['seed']} | {r['error'][:140].replace('|', '/')} |" for r in fails]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("case")
    one.add_argument("condition", choices=[*render.CONDITIONS, "rough"])
    one.add_argument("stage", choices=list(STAGES))
    one.add_argument("--seed", type=int, default=1)
    one.add_argument("--out", default=str(BENCH_ROOT / "results"))
    one.add_argument("--measured", action="store_true", help="the measured layer only")
    al = sub.add_parser("all")
    for q in (one, al):
        q.add_argument("--extent", action="store_true", help="mark an outline round the whole design too (render.extent); stage B only. "
                       "A tracer that does not know this mark leaves it out")
    al.add_argument("--jobs", type=int, default=6)
    al.add_argument("--seeds", type=seeds_arg, default=[1], help="e.g. 1-4 or 1,3")
    al.add_argument("--conditions", type=lambda t: t.split(","), help="e.g. typical,hard (default all)")
    al.add_argument("--set", choices=list(CASE_SETS), default="suite", help="thin: the ladder of thin features; departures, "
                    "twins, empty, harder, meeting, trial: see above")
    al.add_argument("--stages", type=lambda t: t.split(","), help="A, B (default both)")
    al.add_argument("--measured", action="store_true", help="the measured layer only")
    al.add_argument("--out", default=str(BENCH_ROOT / "results"))
    rs = sub.add_parser("rescore", help="score a run's saved traces again (stage B), after a change to a score")
    rs.add_argument("dir")
    rs.add_argument("--out", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md", help="write the summary tables to this file")
    a = ap.parse_args()
    if a.command == "one":
        cv2.setNumThreads(1)                             # each run on one core: --jobs says how many are used
        r = run_one(a.case, a.condition, a.stage, a.seed, Path(a.out), not a.measured, a.extent)
        print(json.dumps({k: v for k, v in r.items() if k not in ("traceback",)})[:2000])
    elif a.command == "all":
        run_all(Path(a.out), a.jobs, a.seeds, a.conditions, a.set, a.stages, not a.measured, a.extent)
    elif a.command == "rescore":
        for p in sorted(Path(a.dir).glob("*.json")):
            rescore(p, Path(a.out))
    else:
        rs = report(a.dir, a.csv)
        md = summary_md(a.dir)
        if a.md:
            Path(a.md).write_text(md)
        print(md if not a.csv else f"{len(rs)} rows -> {a.csv}")


if __name__ == "__main__":
    main()
