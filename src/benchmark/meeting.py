"""Paths that meet, nearly in line: does the chooser (geometry/choose.py) make one straight line of two paths that are not quite
in line? Marks and results: docs/notes/meeting-paths-2026-12.md.

    python src/benchmark/meeting.py prepare KEY ... --out DIR/photos     # KEY: meeting_bend_1.hard.2
    python src/benchmark/meeting.py score DIR KEY ...                    # DIR/scores/KEY.json, from DIR/photos
    python src/benchmark/meeting.py report DIR [--csv FILE]

Five designs, alike but for how the second path of each pair lies: in line with the first, turned by 1 or 3 degrees about the place
they meet, or set over by 10 or 20 cm. Each has the same six pairs, side by side, one for each way of meeting (JOINTS). Each path
has two sides, read apart: a side of the first path and the same side of the second.
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import numpy as np  # noqa: E402

from benchmark import designs  # noqa: E402

WIDTH, ARM_M, WAY = 0.8, 12.0, 23.0         # each path, and the direction they all run in: along no side of the picture
# (name, how far the pair lies from the middle, half of what parts the two paths along their line, the radius of a disc there, which way a flaw goes)
JOINTS = (("touch", -20.0, 0.0, None, 1), ("large disc", -12.0, 3.5, 3.5, -1), ("crossed", -4.0, 0.0, None, 1),
          ("gap of 0.6 m", 4.0, 0.3, None, -1), ("middle disc", 12.0, 2.2, 2.2, 1), ("small disc", 20.0, 1.0, 1.0, -1))
CROSS_W, CROSS_M, CROSS_DEG = 1.5, 6.0, 60.0        # the path that crosses a pair: its width, its length, its angle to them
FLAWS = {"meeting_neat": ("none", 0.0), "meeting_bend_1": ("bend", 1.0), "meeting_bend_3": ("bend", 3.0),
         "meeting_step_10cm": ("step", 0.10), "meeting_step_20cm": ("step", 0.20)}
INSIDE_M = 0.2          # a path starts this far inside the disc it leaves
REACH_M = 0.45          # an accepted shape follows a side this near it. The other side faces the other way
HALF = 0.5              # ... if it follows this share of what can be seen of it
SIGMAS, RECOVERED, EQUAL_POINTS = 2.0, 0.95, 2.0


def _frame():
    a = math.radians(WAY)
    u = np.array([math.cos(a), math.sin(a)])
    return u, np.array([-u[1], u[0]])


def cases():
    """The five designs. "joints": [{"name", "at", "a", "b" (places of the two paths in the design's shapes), "flaw", "size"}]"""
    out = []
    u, n = _frame()
    for name, (flaw, size) in FLAWS.items():
        shapes, joints = [designs.ring(*designs.OUTER)], []
        for joint, over, part, disc, sign in JOINTS:
            J = over * n
            t = math.radians(sign * size) if flaw == "bend" else 0.0
            v = np.array([u[0] * math.cos(t) - u[1] * math.sin(t), u[0] * math.sin(t) + u[1] * math.cos(t)])
            K = J + (sign * size * n if flaw == "step" else 0.0)
            near = part - INSIDE_M if disc else part
            if disc:
                shapes.append(designs.circle(*J, disc))
            if joint == "crossed":
                c = math.radians(WAY + CROSS_DEG)
                w = CROSS_M / 2 * np.array([math.cos(c), math.sin(c)])
                shapes.append(designs.path([J - w, J + w], CROSS_W))
            shapes += [designs.path([J - (part + ARM_M) * u, J - near * u], WIDTH), designs.path([K + near * v, K + (part + ARM_M) * v], WIDTH)]
            joints.append({"name": joint, "at": J.tolist(), "a": len(shapes) - 2, "b": len(shapes) - 1, "flaw": flaw, "size": sign * size})
        out.append(dict(designs.case(name, "meeting paths", shapes, tags=["meeting"]), joints=joints))
    return out


# ---------------------------------------------------------------- reading a photo's choices

def follows(e, X, M):
    """The share of what can be seen of true edge e that the points X, facing M, follow."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(X).query(e["P"])
    ok = (np.abs(((e["P"] - X[i]) * M[i]).sum(1)) <= REACH_M) & (d <= math.hypot(REACH_M, 0.25)) & ((M[i] * e["N"]).sum(1) >= 0.7)
    return float(ok[e["see"]].mean())


def lie(ends, at):
    """(degrees off WAY, metres to the left of the pair's line where the two paths meet, metres along from the middle to there) of a line on the ground."""
    u, n = _frame()
    p, q = np.array(ends, float)
    if (q - p) @ u < 0:
        p, q = q, p
    a = math.atan2((q - p) @ n, (q - p) @ u)
    m = (p + q) / 2 - at
    return math.degrees(a), float(m @ n - m @ u * math.tan(a)), float(-(m @ u))


def read_side(first, second, shapes, at, flaw, size, scale=1.0):
    """How one side of a pair came out. first, second: the true edges. shapes: [{"kind", "X", "M", "ends" (on the ground), "covariance", "bow"}]
    -> {"as": "one line" | "two lines" | "one arc" | "with an arc" | "not found", "value", "sd", "ok"}: value is how far the second is turned
    (degrees) or set over (metres) from the first, the way the flaw goes. One line says that it is not at all."""
    A, B = ([follows(e, s["X"], s["M"]) for s in shapes] for e in (first, second))
    row = {"first": round(max(A, default=0.0), 3), "second": round(max(B, default=0.0), 3), "value": None, "sd": None, "bow": None}
    both = [k for k in range(len(shapes)) if min(A[k], B[k]) >= HALF]
    way = math.copysign(1.0, size) if size else 1.0
    if both:
        s = shapes[max(both, key=lambda k: A[k] + B[k])]
        row.update({"as": "one line" if s["kind"] == "line" else "one arc"})
        if s["kind"] == "line":
            row.update(value=0.0, sd=0.0, bow=[s["bow"]["m"], s["bow"]["sd_m"]] if s.get("bow") else None)
        row["ok"] = s["kind"] == "line" and flaw == "none"
        return row
    if max(A, default=0) < HALF or max(B, default=0) < HALF:
        return dict(row, ok=None, **{"as": "not found"})
    a, b = shapes[int(np.argmax(A))], shapes[int(np.argmax(B))]
    if "line" != a["kind"] or "line" != b["kind"]:
        return dict(row, ok=False, **{"as": "with an arc"})
    (ta, oa, da), (tb, ob, db) = lie(a["ends"], at), lie(b["ends"], at)
    if a.get("covariance") is None:                             # today's tracer states no errors
        return dict(row, value=way * ((ob - oa) if flaw == "step" else (tb - ta)), ok=None, **{"as": "two lines"})
    Ca, Cb = np.array(a["covariance"]), np.array(b["covariance"])

    def told(what):
        if what == "bend":
            return tb - ta, math.degrees(math.sqrt(Ca[1, 1] + Cb[1, 1]))
        # a line's angle and place are known about its middle. Its covariance's sign follows its own direction: the larger of the two is taken
        v = sum(C[0, 0] + d * d * C[1, 1] + 2 * abs(d * C[0, 1]) for C, d in ((Ca, da / scale), (Cb, db / scale)))
        return ob - oa, math.sqrt(v) / scale
    got = {w: told(w) for w in ("bend", "step")}
    want = {"bend": size if flaw == "bend" else 0.0, "step": size if flaw == "step" else 0.0}
    asked = ("bend", "step") if flaw == "none" else (flaw,)
    row.update(value=way * got[asked[0]][0], sd=got[asked[0]][1], both={w: [round(float(x), 5) for x in v] for w, v in got.items()})
    return dict(row, ok=all(abs(got[w][0] - want[w]) <= SIGMAS * got[w][1] for w in asked), **{"as": "two lines"})


def told(first, second, shapes, at, flaw, size, scale=1.0):
    """read_side, and "told": read rightly, or said to be open between what was accepted and two lines that are read rightly ("or" of a shape: those lines)."""
    row = read_side(first, second, shapes, at, flaw, size, scale)
    row["told"] = row["ok"]
    if row["ok"] is False:
        for s in shapes:
            if len(s.get("or") or []) == 2 and min(follows(e, s["X"], s["M"]) for e in (first, second)) >= HALF:
                other = read_side(first, second, s["or"], at, flaw, size, scale)
                if other["as"] == "two lines":
                    row.update(told=bool(other["ok"]), or_value=other["value"], or_sd=other["sd"])
    return row


def read(tr, shapes):
    """[row] for each side of each pair of a photo."""
    out = []
    _, n = _frame()
    for j in tr.case["joints"]:
        for side in (1, -1):
            edge = {k: [e for e in tr.edges if e["shape"] == j[k] and "path" in e["size"] and side * (e["N"][0] @ n) < 0] for k in ("a", "b")}
            if not edge["a"] or not edge["b"]:
                continue
            out.append({"joint": j["name"], "side": side, "flaw": j["flaw"], "size": abs(j["size"]),
                        **told(edge["a"][0], edge["b"][0], shapes, np.array(j["at"]), j["flaw"], j["size"], tr.size)})
    return out


def score_one(folder, key):
    from benchmark import choose_bench, fit_bench as fb
    folder = Path(folder)
    choose_bench.FIELD = folder / "field"
    fb.cv2.setNumThreads(1)
    path = folder / "photos" / f"{key}.npz"
    t = time.time()
    tr = fb.Truth(fb.load(path))
    doc = choose_bench.choices(path, again=False)["doc"]
    mine = [s for s in doc["shapes"]["shapes"] if s["fitted"]]
    ends = lambda s: tr.to_ground(np.array([[s["x0"], s["y0"]], [s["x1"], s["y1"]]])) if s["kind"] == "line" else None  # noqa: E731
    as_read = lambda ss: [{"id": s["id"], "kind": s["kind"], "X": X, "M": M, "ends": ends(s), "covariance": s["covariance"], "bow": s.get("bow")}  # noqa: E731
                          for s, (X, M) in zip(ss, choose_bench.ground_lines(tr, ss))]
    ours, late = as_read(mine), {s["id"]: s for s in as_read([s for s in doc["undecided_shapes"] if s["fitted"]])}
    for s, a in zip(ours, (next(a for a in doc["accepted"] if a["id"] == s["id"]) for s in ours)):
        ids = (a.get("or_two_lines") or {}).get("ids") or a["alternatives"]       # said beside it: two lines instead
        s["or"] = [late[i] for i in ids if i in late and late[i]["kind"] == "line"] if len(ids) == 2 else []
    now = [{"kind": k, "X": X, "M": M, "ends": [X[0], X[-1]]} for k, X, M in fb.today_edges(tr)]
    pairs = choose_bench.read_edges(tr, [(s["X"], s["M"]) for s in ours], [s["kind"] for s in ours])
    out = {"key": key, "case": tr.about["case"], "condition": tr.about["condition"], "seed": tr.about["seed"], "map_version": tr.about["map_version"],
           "edges": len(tr.edges), "found": sum(q["by"] is not None for q in pairs), "price": doc["price"]["price"],
           "rows": read(tr, ours), "today": read(tr, now), "seconds": round(time.time() - t, 1), "doc": doc}
    (folder / "scores").mkdir(exist_ok=True)
    from benchmark import score
    (folder / "scores" / f"{key}.json").write_text(json.dumps(score.plain(out)))
    return out


# ---------------------------------------------------------------- over many photos

CONDS = ("clean", "typical", "hard")


def marks(rows):
    """The marks for the rows of one kind of photo: {name: (what was got, met)}."""
    bad, neat = [r for r in rows if r["flaw"] != "none"], [r for r in rows if r["flaw"] == "none"]
    seen = lambda rs: [r for r in rs if r["as"] != "not found"]  # noqa: E731
    share = lambda rs, f: sum(map(f, rs)) / len(rs) if rs else float("nan")  # noqa: E731
    a, b, c = share(seen(bad), lambda r: r["ok"]), share(seen(neat), lambda r: r["ok"]), [100 * share(q, lambda r: r["as"] != "not found") for q in (neat, bad)]
    return {"flaw read within two of its errors": (f"{sum(r['ok'] for r in seen(bad))} of {len(seen(bad))}", a >= RECOVERED),
            "... or said to be open between that and another": (f"{sum(bool(r.get('told')) for r in seen(bad))} of {len(seen(bad))}", share(seen(bad), lambda r: bool(r.get("told"))) >= RECOVERED),
            "nothing read where all is in line": (f"{sum(r['ok'] for r in seen(neat))} of {len(seen(neat))}", b >= RECOVERED),
            "neat and flawed found alike": (f"{c[0]:.1f}%, {c[1]:.1f}%", abs(c[0] - c[1]) <= EQUAL_POINTS)}


def report(results):
    out = ["| Mark | " + " | ".join(c.capitalize() for c in CONDS) + " |", "|---|---|---|---|"]
    by = {c: [r for q in results if q["condition"] == c for r in q["rows"]] for c in CONDS}
    now = {c: [r for q in results if q["condition"] == c for r in q["today"]] for c in CONDS}
    got = {c: marks(by[c]) for c in CONDS if by[c]}
    for name in next(iter(got.values())):
        out.append(f"| {name} | " + " | ".join(f"{got[c][name][0]} {'✓' if got[c][name][1] else '✗'}" if c in got else "–" for c in CONDS) + " |")
    out += ["", "How each side of a flawed pair came out:", "", "| | " + " | ".join(CONDS) + " | today's tracer, all |", "|---|---|---|---|---|"]
    flawed = lambda rs: [r for r in rs if r["flaw"] != "none"]  # noqa: E731
    for w in ("two lines", "one line", "one arc", "with an arc", "not found"):
        out.append(f"| {w} | " + " | ".join(str(sum(r["as"] == w for r in flawed(by[c]))) for c in CONDS) + f" | {sum(r['as'] == w for c in CONDS for r in flawed(now[c]))} |")
    kinds = [(f, s) for f, s in FLAWS.values()]
    out += ["", "Read rightly, of those found (one line through both in brackets), all photos:", "",
            "| Where they meet | " + " | ".join(f"{f} {s:g}" for f, s in kinds) + " |", "|---" * (len(kinds) + 1) + "|"]
    for joint, *_ in JOINTS:
        cells = []
        for f, s in kinds:
            rs = [r for c in CONDS for r in by[c] if r["joint"] == joint and r["flaw"] == f and r["size"] == s and r["as"] != "not found"]
            cells.append(f"{sum(r['ok'] for r in rs)} of {len(rs)} ({sum(r['as'] == 'one line' for r in rs)})")
        out.append(f"| {joint} | " + " | ".join(cells) + " |")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("key", nargs="+")
    p.add_argument("--out", required=True)
    s = sub.add_parser("score")
    s.add_argument("dir")
    s.add_argument("key", nargs="+")
    r = sub.add_parser("report")
    r.add_argument("dir")
    r.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "prepare":
        from benchmark import fit_bench
        for k in a.key:
            name, cond, seed = k.rsplit(".", 2)
            print(fit_bench.prepare_one(name, cond, int(seed), a.out), flush=True)
    elif a.cmd == "score":
        for k in a.key:
            q = score_one(a.dir, k)
            print(k, q["seconds"], "s, edges found", q["found"], "of", q["edges"], flush=True)
    else:
        results = [json.loads(f.read_text()) for f in sorted((Path(a.dir) / "scores").glob("*.json"))]
        print("\n".join(report(results)))
        if a.csv:
            import csv
            with open(a.csv, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["case", "condition", "seed", "tracer", "joint", "side", "flaw", "size", "as", "value", "sd", "ok", "told", "bow_m", "bow_sd_m"])
                for q in results:
                    for who in ("rows", "today"):
                        for r in q[who]:
                            w.writerow([q["case"], q["condition"], q["seed"], "chooser" if who == "rows" else "today", r["joint"], r["side"], r["flaw"], r["size"], r["as"],
                                        *(None if r[k] is None else round(r[k], 5) for k in ("value", "sd")), r["ok"], r.get("told"), *([round(v, 5) for v in r["bow"]] if r["bow"] else [None, None])])


if __name__ == "__main__":
    main()
