"""Two tracers on the same kept photos, scored against what is in the field (docs/notes/missed-shapes-2026-12.md).

    python src/benchmark/lone_paths_bench.py one KEY --photos DIR --old OLD_VECTORISE.py --out DIR
    python src/benchmark/lone_paths_bench.py report DIR [--csv FILE]

A shape and an edge are found as in choose_bench.py; the metres are of line that shows, by what is under it. choose_bench's
share of an edge followed leaves out a line of which less than half runs along that edge, so one path drawn right over two
true edges in line counts for neither. "any line" leaves none out."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import choose_bench as cb, false_lines_bench as fl, fit_bench as fb, score  # noqa: E402
from geometry import vectorise as vz  # noqa: E402

THIN = ("path 0.8 m wide", "path 0.6 m wide", "path 1.5 m wide")


def read(tr, shapes, A, curves):
    E = fb.today_edges(tr, shapes, A)
    got = cb.read_edges(tr, [(G, M) for _, G, M in E], [k for k, _, _ in E])
    es = [dict(e, found=q["by"] is not None) for e, q in zip(tr.edges, got)]
    m = fl.metres(tr, shapes, A, curves)
    lines = [(G, M) for _, G, M in E if len(G) > 1]
    return {"any": [cb._followed(e, lines) for e in tr.edges], "shapes": [bool(a) for a, _ in cb.shapes_found({"edges": es}, "found")],
            "edges": [[e["size"], e["found"], q["pieces"], e["seen_m"]] for e, q in zip(es, got)],
            "metres": {u: m["curves"][u] + m["rest"][u] for u in fl.UNDER}}


def false_paths(tr, shapes, A):
    """The length (m) of every straight path of which under 35% of its edges lies by the design's."""
    out = []
    for s in shapes:
        if s["type"] != "path":
            continue
        E = [(G, M) for _, G, M in fb.today_edges(tr, [s], A) if len(G) > 1]
        if E and (np.concatenate(cb.under_points(tr, E)) == "design").mean() < 0.35:
            out.append(sum(math.dist(a, b) for a, b in zip(s["points"], s["points"][1:])))
    return out


def one(key, photos, old, folder):
    name, cond, seed = key.rsplit(".", 2)
    path = Path(photos) / f"{key}.npz"
    if not path.exists():
        fb.prepare_one(name, cond, int(seed), Path(photos))
    tr, row, kept = fb.Truth(fb.load(path)), {"key": key}, {}
    for which, tracer in (("old", fl.older(old)), ("new", vz)):
        kept[which], A, curves = fl.trace_again(tr, path, tracer)
        row[which] = dict(read(tr, kept[which], A, curves), false_paths=false_paths(tr, kept[which], A))
    row["same"] = json.dumps(score.plain(kept["old"]), sort_keys=True) == json.dumps(score.plain(kept["new"]), sort_keys=True)
    row["traces"] = kept
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / f"{key}.json").write_text(json.dumps(score.plain(row)))


def report(folder, out=None):
    rows = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]
    for name, rs in [("all", rows)] + [(d, [r for r in rows if r["key"].split(".")[0] == d]) for d in sorted({r["key"].split(".")[0] for r in rows})]:
        n = sum(len(r["old"]["shapes"]) for r in rs)
        print(f"{name}: {len(rs)} photos, {n} shapes, found {sum(sum(r['old']['shapes']) for r in rs)} -> {sum(sum(r['new']['shapes']) for r in rs)}")
    for v in ("old", "new"):
        es = [e for r in rows for e in r[v]["edges"]]
        rest = [e for e in es if e[0] not in THIN]
        disc = [r[v]["any"][k] for r in rows for k, e in enumerate(r[v]["edges"]) if r["key"].startswith("meeting") and e[0] == "radius under 3 m" and e[3] < 6]
        print(f"{v}: any line {100 * sum(a * e[3] for r in rows for a, e in zip(r[v]['any'], r[v]['edges'])) / sum(e[3] for e in es):.1f}%, "
              f"small discs on a path with a line along half their edge: {sum(a >= 0.5 for a in disc)} of {len(disc)}")
        print(f"{v}: thin straight edges {sum(e[1] for e in es if e[0] in THIN)} of {len(es) - len(rest)}, other edges {sum(e[1] for e in rest)} of {len(rest)}, "
              f"followed {100 * sum(e[2] * e[3] for e in es) / sum(e[3] for e in es):.1f}%, metres " + ", ".join(f"{u} {sum(r[v]['metres'][u] for r in rows):.0f}" for u in fl.UNDER))
        if all("false_paths" in r[v] for r in rows):
            f = [x for r in rows for x in r[v]["false_paths"]]
            print(f"{v}: false straight paths {len(f)}, {sum(f):.0f} m in all")
    print("photos with fewer shapes found:", [r["key"] for r in rows if sum(r["new"]["shapes"]) < sum(r["old"]["shapes"])], "same trace:", sum(r["same"] for r in rows))
    if out:
        with open(out, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["key", "shapes", "same"] + [f"{v}_{k}" for v in ("old", "new") for k in ("found", *(u.replace(" ", "_") + "_m" for u in fl.UNDER))])
            for r in rows:
                w.writerow([r["key"], len(r["old"]["shapes"]), r["same"]] + [x for v in ("old", "new") for x in (sum(r[v]["shapes"]), *(round(r[v]["metres"][u], 1) for u in fl.UNDER))])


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
