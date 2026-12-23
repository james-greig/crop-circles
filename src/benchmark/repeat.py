"""Repeatability on real photos: trace a formation again with its marks nudged by click error, and see what moves.

    python src/benchmark/repeat.py all [--tries 4] [--jobs 3] [--out DIR]   # every exploration formation
    python src/benchmark/repeat.py one <formation id> <try> [--out DIR]       # try 0 uses the saved marks
    python src/benchmark/repeat.py pairs [--out DIR]                           # the second photo of each pair
    python src/benchmark/repeat.py report DIR [--csv FILE] [--md FILE]

There is no truth for a real formation, so this measures spread, not error: how far the whole pipeline
(perspective correction, automatic scale, tracing, vectoriser) moves its answer when the marks a person
clicks move by as much as clicks do. Each try's trace is carried onto the first trace through the photo
(trace metres -> corrected image -> photo -> the other correction -> its trace metres), so only what the
pipeline did differently is counted.

Two-photo agreement: for each formation photographed twice (data/geometry/rectify/pairs/), the second
photo is corrected and traced on its own from its own marks, and compared with the first photo's own trace
(try 0). The two are carried onto each other through the photo-to-photo map G the pair's registration
found; the outer diameter and the symmetry order are compared without it.

Only exploration formations with a saved single-photo correction (data/geometry/rectify/) are used: the
tracer refuses anything else (trace.check_side), so the sealed holdout is not touched. Working files go to
the private cache; nothing in data/ is written.
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
import time
import traceback
import zlib
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import numpy as np  # noqa: E402

from benchmark import render, score  # noqa: E402
from geometry import homography as hg, rectify, trace  # noqa: E402
import photo_fetch  # noqa: E402

REPO = SRC.parent
RECORDS = REPO / "data" / "geometry" / "rectify"
PAIRS = RECORDS / "pairs"
BENCH_ROOT = photo_fetch.CACHE_ROOT / "benchmark"
RING_PX = 1.5          # click error on an outer-ring point (sd, px per axis), as in render.photo
TRAM_PX = 3.0          # and on a tramline's end
PPM = 20.0             # comparison grid, px a metre
OUTER_MATCH = 0.3      # two traces' largest circles are taken for the same outer ring within this share


def formations():
    return sorted(p.stem for p in RECORDS.glob("*.json"))


def nudge(marks, width, height, k, fid):
    """The saved marks, or (k > 0) the same marks moved by click error, the same way every time."""
    if k == 0:
        return marks
    rng = np.random.default_rng([zlib.crc32(fid.encode()), k])
    clip = lambda x, y: [min(max(x, 0.0), width - 1.0), min(max(y, 0.0), height - 1.0)]  # noqa: E731
    out = dict(marks)
    out["circles"] = [[clip(*(np.array(p, float) + rng.normal(0, RING_PX, 2))) for p in c] for c in marks["circles"]]
    out["tramlines"] = [[[clip(*(np.array(p, float) + rng.normal(0, TRAM_PX, 2))) for p in ln] for ln in g]
                        for g in marks["tramlines"]]
    return out


def _trace(fid, url, sha256, path, w, h, marks):
    """Correct and trace one photo in a private working folder. Returns the run's numbers."""
    BENCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(BENCH_ROOT)) as tmp:
        work = Path(tmp)
        for sub in ("rectify", "rectified", "drafts", "final"):
            (work / sub).mkdir()
        rectify.OUT_DIR, rectify.IMAGES = work / "rectify", work / "rectified"
        photo_fetch.CACHE_ROOT = work
        trace.DRAFTS, trace.FINAL = work / "drafts", work / "final"
        rec = rectify.solve_photo(fid, url, sha256, path, w, h, marks)
        rec["status"] = "accepted"
        rectify.save(rec)
        d = trace.trace_formation(fid, method="mask")
    wk = d["work"]
    vec = wk.get("vectorise") or {}
    return {
        "ok": True, "photo_url": url, "H": rec["result"]["H"], "lens": rec["result"].get("lens"),
        "frame": {"cx": wk["centre_px"][0], "cy": wk["centre_px"][1], "s": wk["scale_from_corrected"],
                  "work": wk.get("px_per_m", trace.WORK)},
        "A": wk.get("round_affine"),
        "measured": d["design"]["measured"]["shapes"] if d["design"].get("idealised") else d["design"]["shapes"],
        "idealised": d["design"]["shapes"] if d["design"].get("idealised") else None,
        "symmetry": vec.get("symmetry"), "out_of_round_pct": vec.get("out_of_round_pct"),
        "correction": {k: rec["result"].get(k) for k in ("projective", "constraints", "distance_error_pct")},
        "scale_method": d["design"]["source"].get("method", "")[-200:],
    }


def _save(result, t0, out_dir, name):
    result["seconds"] = round(time.time() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / name).write_text(json.dumps(score.plain(result)) + "\n")
    return result


def run_one(fid, k, out_dir):
    t0 = time.time()
    result = {"formation": fid, "try": k}
    try:
        saved = json.loads((RECORDS / f"{fid}.json").read_text())
        trace.check_side(fid, False)                       # exploration only
        url, m = rectify.picked_photo(fid)
        if not m or m.get("outcome") != "ok":
            raise ValueError("no picked photo in the cache")
        w, h = saved["photo_size"]
        result.update(_trace(fid, url, saved["photo_sha256"], photo_fetch.DIR / m["path"], w, h,
                             nudge(saved["marks"], w, h, k, fid)))
    except (Exception, SystemExit) as e:
        result.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    return _save(result, t0, out_dir, f"{fid}.{k}.json")


def run_second(fid, out_dir):
    """The second photo of a pair, corrected and traced on its own from its own marks."""
    t0 = time.time()
    result = {"formation": fid, "try": "second"}
    try:
        pair = json.loads((PAIRS / f"{fid}.json").read_text())
        trace.check_side(fid, False)
        sec = pair["second"]
        m = photo_fetch.read_manifest().get(sec["photo_url"])
        if not m or m.get("outcome") != "ok":
            raise ValueError("second photo not in the cache")
        w, h = sec["photo_size"]
        result.update(_trace(fid, sec["photo_url"], sec["photo_sha256"], photo_fetch.DIR / m["path"], w, h,
                             sec["marks"]))
        result["G"] = pair["joint"]["G"]
        # the lenses G was made with; pairs solved before the lens have none, and G there maps photo px as they are
        result["G_lenses"] = [pair["joint"].get("lens1"), pair["joint"].get("lens2")]
        result["registration"] = {k: pair["joint"]["registration"].get(k) for k in ("ok", "residual", "turn_by")}
    except (Exception, SystemExit) as e:
        result.update({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "traceback": traceback.format_exc()[-1500:]})
    return _save(result, t0, out_dir, f"{fid}.second.json")


def run_all(out_dir, tries=4, jobs=3):
    todo = [(f, k) for f in formations() for k in range(tries + 1)
            if not (out_dir / f"{f}.{k}.json").exists()]
    procs, done = [], 0
    while todo or procs:
        while todo and len(procs) < jobs:
            f, k = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "one", f, str(k), "--out", str(out_dir)],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(1)
        for p in [p for p in procs if p.poll() is not None]:
            procs.remove(p)
            done += 1
        print(f"\r{done} done, {len(procs)} running, {len(todo)} to go", end="", flush=True)
    print()


# ---------------------------------------------------------------- comparing two traces of one photo

def _apply_h(H, u, v):
    z = H[2, 0] * u + H[2, 1] * v + H[2, 2]
    return (H[0, 0] * u + H[0, 1] * v + H[0, 2]) / z, (H[1, 0] * u + H[1, 1] * v + H[1, 2]) / z


def _undistort(lens, u, v):
    if not lens or not lens.get("k"):
        return u, v
    (cx, cy), R, k = lens["centre"], lens["R"], lens["k"]
    dx, dy = (u - cx) / R, (v - cy) / R
    f = 1 + k * (dx * dx + dy * dy)
    return cx + R * dx / f, cy + R * dy / f


def _distort(lens, u, v):
    if not lens or not lens.get("k"):
        return u, v
    pts = [hg.distort(lens, (a, b)) for a, b in zip(np.ravel(u), np.ravel(v))]
    pts = np.array([p if p is not None else (np.nan, np.nan) for p in pts], float)
    return pts[:, 0].reshape(np.shape(u)), pts[:, 1].reshape(np.shape(v))


def _affine(A, u, v):
    return A[0][0] * u + A[0][1] * v + A[0][2], A[1][0] * u + A[1][1] * v + A[1][2]


def to_photo(r):
    """trace metres of run r -> photo px."""
    A = r["A"]
    Ai = None if A is None else np.linalg.inv(np.vstack([np.array(A, float), [0, 0, 1]]))[:2]
    Hi = np.linalg.inv(np.array(r["H"], float))

    def go(X, Y):
        u, v = trace.to_px(r["frame"], (np.asarray(X, float), np.asarray(Y, float)))
        if Ai is not None:
            u, v = _affine(Ai, u, v)
        return _distort(r.get("lens"), *_apply_h(Hi, u, v))
    return go


def from_photo(r):
    """photo px -> trace metres of run r."""
    H = np.array(r["H"], float)

    def go(u, v):
        u, v = _apply_h(H, *_undistort(r.get("lens"), np.asarray(u, float), np.asarray(v, float)))
        if r["A"] is not None:
            u, v = _affine(r["A"], u, v)
        return render.frame_to_ground(r["frame"], u, v)
    return go


def carry(base, other):
    """base trace metres -> other trace metres, through the photo (or, for a second photo, through
    the pair's map G from photo 2 to photo 1, which is between their lens-free px where the pair was made
    with lenses)."""
    a, b = to_photo(base), from_photo(other)
    if other.get("G") is None:
        return lambda X, Y: b(*a(X, Y))
    Gi = np.linalg.inv(np.array(other["G"], float))
    lens1, lens2 = other.get("G_lenses") or (None, None)
    return lambda X, Y: b(*_distort(lens2, *_apply_h(Gi, *_undistort(lens1, *a(X, Y)))))


def _circles(shapes):
    """(cx, cy, r) of every circular edge."""
    out = []
    for s in shapes:
        if s["type"] == "circle":
            out.append((s["cx"], s["cy"], s["r"]))
        elif s["type"] == "ring":
            out += [(s["cx"], s["cy"], s["r_out"]), (s["cx"], s["cy"], s["r_in"])]
    return out


def _outer(shapes):
    rs = [s.get("r_out", s.get("r")) for s in shapes if s["type"] in ("ring", "circle")]
    return max(rs) if rs else None


def compare(base, other, layer="measured"):
    """How far other's trace moved from base's, counted on base's metres."""
    sb, so = base[layer], other[layer]
    if not sb or not so:
        return None
    half = (_outer(sb) or 40.0) + 4.0
    n = int(round(2 * half * PPM))
    xs = (np.arange(n) + 0.5) / PPM - half
    X, Y = np.meshgrid(xs, -xs)
    ident = lambda X_, Y_: (X_, Y_)  # noqa: E731
    to_other = carry(base, other)
    mb = score.trace_mask(sb, X, Y, ident).astype(bool)
    mo = score.trace_mask(so, X, Y, to_other).astype(bool)
    inside = np.hypot(X, Y) <= half
    mb &= inside
    mo &= inside
    union = (mb | mo).sum()
    iou = float((mb & mo).sum() / union) if union else 1.0
    tol = int(round(score.TOL_M * PPM))
    gone = score._erode(mb & ~mo, tol)
    new = score._erode(mo & ~mb, tol)
    g_n, g_m2 = score._pieces(gone, PPM)
    n_n, n_m2 = score._pieces(new, PPM)
    import cv2
    eb, eo = score._edges(mb), score._edges(mo)
    dist = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 3) / PPM
    d = dist[eo & inside]
    J = score.jacobian(to_other)
    sv = np.linalg.svd(J, compute_uv=False)
    radii = []
    for cx, cy, r in _circles(sb):
        if r < 1.0:
            continue
        a = score.measure_edge(mb.astype(np.uint8), X, Y, cx, cy, r, PPM, rays=180)
        b = score.measure_edge(mo.astype(np.uint8), X, Y, cx, cy, r, PPM, rays=180)
        if "r" in a and "r" in b:
            radii.append(abs(b["r"] - a["r"]) / r * 100)
    ob, oo = _outer(sb), _outer(so)
    return score.plain({
        "iou": round(iou, 4),
        "area_change_pct": round(100 * (mo.sum() - mb.sum()) / max(mb.sum(), 1), 2),
        "gone_pieces": g_n, "gone_m2": round(g_m2, 1), "new_pieces": n_n, "new_m2": round(n_m2, 1),
        "edge_med_m": round(float(np.median(d)), 3) if d.size else None,
        "edge_p90_m": round(float(np.percentile(d, 90)), 3) if d.size else None,
        "radius_change_med_pct": round(float(np.median(radii)), 2) if radii else None,
        "radius_change_max_pct": round(float(max(radii)), 2) if radii else None,
        "scale_change_pct": round(100 * (float(np.sqrt(sv[0] * sv[1])) - 1), 2),
        "anisotropy_change_pct": round(100 * (float(sv[0] / sv[1]) - 1), 2),
        "outer_change_pct": round(100 * (oo / ob - 1), 2) if ob and oo and abs(oo / ob - 1) <= OUTER_MATCH else None,
        "shapes": [len(sb), len(so)],
    })


def comparisons(out_dir):
    runs = {}
    for p in Path(out_dir).glob("*.json"):
        r = json.loads(p.read_text())
        runs.setdefault(r["formation"], {})[r["try"]] = r
    out = []
    for fid in sorted(runs):
        base = runs[fid].get(0)
        for k, r in sorted(runs[fid].items(), key=lambda kv: str(kv[0])):
            if k == 0:
                continue
            row = {"formation": fid, "try": k, "ok": bool(base and base["ok"] and r["ok"])}
            if not row["ok"]:
                row["error"] = (base or {}).get("error") or r.get("error") or "no try 0"
                out.append(row)
                continue
            if r.get("registration"):
                row["registration"] = r["registration"]
            row["symmetry_order"] = [(base.get("symmetry") or {}).get("order"), (r.get("symmetry") or {}).get("order")]
            row["out_of_round_pct"] = [base.get("out_of_round_pct"), r.get("out_of_round_pct")]
            row["measured"] = compare(base, r, "measured")
            if base.get("idealised") and r.get("idealised"):
                row["idealised"] = compare(base, r, "idealised")
            out.append(row)
    return out


CSV_COLUMNS = ["formation", "try", "layer", "ok", "iou", "area_change_pct", "gone_pieces", "gone_m2", "new_pieces",
               "new_m2", "edge_med_m", "edge_p90_m", "radius_change_med_pct", "radius_change_max_pct",
               "scale_change_pct", "anisotropy_change_pct", "outer_change_pct", "symmetry_order", "error"]


def _rng(vals, nd=2):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "–"
    return f"{min(vals):.{nd}f}" if min(vals) == max(vals) else f"{min(vals):.{nd}f} to {max(vals):.{nd}f}"


def accepted_outer(fid):
    """The outer radius (m) of the formation's accepted trace, measured layer; None without one."""
    from geometry import shapes as shp
    p = REPO / "data" / "geometry" / f"{fid}.json"
    if not p.exists():
        return None
    try:
        return _outer(shp.measured(json.loads(p.read_text()))["shapes"])
    except ValueError:
        return None


def try0(out_dir):
    """{formation: try-0 run} of a results folder."""
    out = {}
    for p in Path(out_dir).glob("*.0.json"):
        r = json.loads(p.read_text())
        out[r["formation"]] = r
    return out


def summary_md(rows, base=None):
    by = {}
    for r in rows:
        if r["try"] != "second":
            by.setdefault(r["formation"], []).append(r)
    base = base or {}
    lines = ["| Formation | Tries | IoU | Area change % | Pieces gone / new | Edge p90 m | Radius change max % "
             "| Scale change % | Anisotropy % | Symmetry order | Try 0 outer diameter vs accepted trace % |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for fid, rs in by.items():
        ok = [r for r in rs if r["ok"] and r.get("measured")]
        b = base.get(fid) or {}
        acc, own = accepted_outer(fid), _outer(b["measured"]) if b.get("ok") else None
        if not acc:
            vs = "no accepted trace"
        elif not own:
            vs = "–"
        elif abs(own / acc - 1) > OUTER_MATCH:
            vs = f"outer ring not traced as a circle (largest {own:.1f} m against {acc:.1f} m)"
        else:
            vs = f"{100 * (own / acc - 1):+.1f}"
        if not ok:
            lines.append(f"| {fid} | 0 of {len(rs)} | failed: {rs[0].get('error', '')[:90].replace('|', '/')} "
                         f"||||||| {vs} |")
            continue
        m = [r["measured"] for r in ok]
        orders = sorted({o for r in ok for o in r["symmetry_order"] if o is not None})
        lines.append(
            f"| {fid} | {len(ok)} | {_rng([x['iou'] for x in m], 3)} | {_rng([x['area_change_pct'] for x in m], 1)}"
            f" | {max(x['gone_pieces'] for x in m)} / {max(x['new_pieces'] for x in m)}"
            f" | {_rng([x['edge_p90_m'] for x in m])} | {_rng([x['radius_change_max_pct'] for x in m])}"
            f" | {_rng([x['scale_change_pct'] for x in m])} | {_rng([x['anisotropy_change_pct'] for x in m])}"
            f" | {', '.join(str(o) for o in orders)} | {vs} |")
    lines += ["", "Measured layer; each try against the trace from the saved marks, lowest to highest over the tries. "
              "Pieces: the most pieces of 1 m² or more (beyond 0.3 m of an edge) that one try lost or added.", ""]
    pairs = [r for r in rows if r["try"] == "second"]
    if pairs:
        lines += ["| Formation | Registration misfit median / p90 px | IoU | Area change % | Pieces gone / new "
                  "| Edge p90 m | Radius change max % | Scale change % | Anisotropy % | Outer diameter change % "
                  "| Symmetry order |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in pairs:
            if not r["ok"] or not r.get("measured"):
                lines.append(f"| {r['formation']} | failed: {r.get('error', '')[:90].replace('|', '/')} ||||||||||")
                continue
            m, reg = r["measured"], (r.get("registration") or {}).get("residual") or {}
            lines.append(f"| {r['formation']} | {reg.get('median_px')} / {reg.get('p90_px')} | {m['iou']:.3f}"
                         f" | {m['area_change_pct']:.1f} | {m['gone_pieces']} / {m['new_pieces']} | {m['edge_p90_m']}"
                         f" | {m['radius_change_max_pct']} | {m['scale_change_pct']} | {m['anisotropy_change_pct']}"
                         f" | {'outer ring not traced as a circle in one' if m['outer_change_pct'] is None else m['outer_change_pct']}"
                         f" | {r['symmetry_order'][0]}, {r['symmetry_order'][1]} |")
        lines += ["", "Measured layer: the second photo's own trace against the first photo's own trace, carried "
                  "through the pair's photo-to-photo map. The outer diameter and symmetry order are each trace's own.",
                  ""]
    return "\n".join(lines) + "\n"


def report(out_dir, csv_path=None, md_path=None):
    rows = comparisons(out_dir)
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                if not r["ok"]:
                    w.writerow({"formation": r["formation"], "try": r["try"], "ok": False, "error": r["error"]})
                    continue
                for layer in ("measured", "idealised"):
                    if r.get(layer):
                        w.writerow(dict(r[layer], formation=r["formation"], layer=layer, ok=True,
                                        symmetry_order=r["symmetry_order"], **{"try": r["try"]}))
    md = summary_md(rows, try0(out_dir))
    if md_path:
        Path(md_path).write_text(md)
    return rows, md


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("formation")
    one.add_argument("try_", metavar="try", type=int)
    one.add_argument("--out", default=str(BENCH_ROOT / "repeat"))
    al = sub.add_parser("all")
    al.add_argument("--tries", type=int, default=4)
    al.add_argument("--jobs", type=int, default=3)
    al.add_argument("--out", default=str(BENCH_ROOT / "repeat"))
    pr = sub.add_parser("pairs")
    pr.add_argument("--out", default=str(BENCH_ROOT / "repeat"))
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    rp.add_argument("--csv")
    rp.add_argument("--md")
    a = ap.parse_args()
    if a.command == "one":
        r = run_one(a.formation, a.try_, Path(a.out))
        print({k: v for k, v in r.items() if k in ("formation", "try", "ok", "error", "seconds", "symmetry")})
    elif a.command == "all":
        run_all(Path(a.out), a.tries, a.jobs)
    elif a.command == "pairs":
        for fid in sorted(p.stem for p in PAIRS.glob("*.json")):
            r = run_second(fid, Path(a.out))
            print({k: v for k, v in r.items() if k in ("formation", "ok", "error", "seconds", "symmetry")})
    else:
        print(report(a.dir, a.csv, a.md)[1])


if __name__ == "__main__":
    main()
