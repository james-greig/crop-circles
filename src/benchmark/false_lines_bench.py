#!/usr/bin/env python3
"""Two versions of today's tracer on the same synthetic photo: how much of each one's drawing lies on nothing (docs/notes/false-lines-2026-12.md).

    false_lines_bench.py one KEY --photos DIR --old FILE --out DIR     FILE: the older vectorise.py; the photo is made if it is not there
    false_lines_bench.py report DIR [--csv FILE]

Only line that shows in the finished drawing counts: an edge painted over by a later piece is not in the picture.
"""

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmark import choose_bench, rough, score  # noqa: E402
from benchmark import fit_bench as fb  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

UNDER = ("design", "damage", "wheel track", "nothing")


def older(path):
    """The tracer kept in another file, beside the one in use."""
    spec = importlib.util.spec_from_file_location("geometry.older_vectorise", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def trace_again(tr, path, tracer):
    """The kept photo traced by a tracer: its shapes, the map from its frame, and which shapes are the curves found last."""
    a = tr.about
    res = tracer.vectorise(cv2.imdecode(np.load(path)["corrected"], 1), dict(a["frame"], A=None, Ainv=None), a["weights"], a["ring"], a["traced_tramlines"])
    shapes, n = res["shapes"], res["info"].get("curves", 0)
    arcs = [i for i, s in enumerate(shapes) if s["type"] == "arc"]
    return shapes, res["round_affine"], set(arcs[len(arcs) - n:])


def metres(tr, shapes, A, curves):
    """Metres of edge that show, by what is under them: {"curves": {...}, "rest": {...}}."""
    out = {k: dict.fromkeys(UNDER, 0.0) for k in ("curves", "rest")}
    for (i, _), (_, G, M), seen in zip(fb.shape_lines(shapes), fb.today_edges(tr, shapes, A), fb.shown(shapes)):
        if len(G) > 1:
            on = choose_bench.under_points(tr, [(G, M)])[0]
            step = float(np.median(np.hypot(*np.diff(G, axis=0).T)))
            for u in UNDER:
                out["curves" if i in curves else "rest"][u] += float((seen & (on == u)).sum() * step)
    return out


def one(key, photos, old, folder):
    name, cond, seed = key.rsplit(".", 2)
    path = Path(photos) / f"{key}.npz"
    if not path.exists():
        fb.prepare_one(name, cond, int(seed), Path(photos))
    tr = fb.Truth(fb.load(path))
    row = {"key": key, "crop": rough.crop(int(seed))["id"] if cond == "rough" else None}
    kept = {}
    for which, tracer in (("old", older(old)), ("new", vz)):
        shapes, A, curves = trace_again(tr, path, tracer)
        kept[which] = [s for i, s in enumerate(shapes) if i not in curves]
        row[which] = dict(metres(tr, shapes, A, curves), count=len(curves))
    row["rest_same"] = json.dumps(score.plain(kept["old"]), sort_keys=True) == json.dumps(score.plain(kept["new"]), sort_keys=True)
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / f"{key}.json").write_text(json.dumps(score.plain(row)))


def total(rows):
    """{version: {"true", "false": metres of the last curves, "all_true", "all_false": of the whole drawing, "count"}}."""
    out = {}
    for v in ("old", "new"):
        part = lambda k, us: sum(r[v][k][u] for r in rows for u in us)  # noqa: E731
        t, f = part("curves", UNDER[:1]), part("curves", UNDER[1:])
        out[v] = {"true": t, "false": f, "all_true": t + part("rest", UNDER[:1]), "all_false": f + part("rest", UNDER[1:]),
                  "count": sum(r[v]["count"] for r in rows)}
    return out


def report(folder, out=None):
    rows = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]
    curved = [r for r in rows if r["key"].split(".")[0] in ("thin_curves", "loose_curves", "linking_arcs")]
    for name, rs in (("designs without thin curves", [r for r in rows if r not in curved]), ("designs with thin curves", curved)):
        if rs:
            print(f"{name}: {len(rs)} photos, every other shape the same on {sum(r['rest_same'] for r in rs)}")
            for v, t in total(rs).items():
                print(f"  {v}: {t['count']} curves, {t['true']:.0f} m true, {t['false']:.0f} m false; whole drawing {t['all_true']:.0f} m true, {t['all_false']:.0f} m false")
            for r in rs:
                lost = r["old"]["curves"]["design"] - r["new"]["curves"]["design"]
                if lost > 5:
                    print(f"    {r['key']} ({r['crop']}): {lost:.0f} m of true curve lost")
    if out:
        with open(out, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["key", "crop", "rest_same"] + [f"{v}_{k}_{u.replace(' ', '_')}_m" for v in ("old", "new") for k in ("curves", "rest") for u in UNDER])
            for r in rows:
                w.writerow([r["key"], r["crop"], r["rest_same"]] + [round(r[v][k][u], 1) for v in ("old", "new") for k in ("curves", "rest") for u in UNDER])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("one")
    p.add_argument("key")
    for o in ("--photos", "--old", "--out"):
        p.add_argument(o, required=True)
    p = sub.add_parser("report")
    p.add_argument("folder")
    p.add_argument("--csv")
    a = ap.parse_args()
    cv2.setNumThreads(1)
    one(a.key, a.photos, a.old, a.out) if a.do == "one" else report(a.folder, a.csv)
