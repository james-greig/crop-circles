#!/usr/bin/env python3
"""second_look.py on synthetic rough photos: which stretches of today's trace it flags, and whether they are false (docs/notes/second-look-2026-12.md).

    second_look_bench.py one KEY --photos DIR --out DIR     read one photo (rough_bench.py's; made if it is not there)
    second_look_bench.py report DIR [--csv FILE]
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmark import choose_bench, rough  # noqa: E402
from benchmark import fit_bench as fb  # noqa: E402
from geometry import second_look  # noqa: E402

FALSE = ("damage", "wheel track", "nothing")            # what a trace of the design should not follow


def one(key, photos, folder):
    photos, folder = Path(photos), Path(folder)
    name, cond, seed = key.rsplit(".", 2)
    path = photos / "photos" / f"{key}.npz"
    if not path.exists():
        fb.prepare_one(name, cond, int(seed), photos / "photos")
    choose_bench.FIELD = photos / "field"
    doc = choose_bench.choices(path, again=False)["doc"]
    tr = fb.Truth(fb.load(path))
    seen = choose_bench.choose._Seen(tr.kept["edges"], tr.camera, choose_bench.map_and_field(path, tr.about)[0])
    fitted = lambda ss: choose_bench.ground_lines(tr, [s for s in ss if s["fitted"]])  # noqa: E731
    ours, late = fitted(doc["shapes"]["shapes"]), fitted(doc["undecided_shapes"])
    late += [(choose_bench.dense(tr.to_ground(np.array(o["points"]))), None) for o in doc["outlines"] if len(o["points"])]
    now = [(G, M) for _, G, M in fb.today_edges(tr) if len(G) > 1]
    cat = lambda v, w=0: np.concatenate(v) if v else np.zeros((0, w) if w else 0)  # noqa: E731
    P, N = cat([G for G, _ in now], 2), cat([M for _, M in now], 2)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / f"{key}.npz", P=P, N=N, line=cat([np.full(len(G), k) for k, (G, _) in enumerate(now)]),
                        step=np.array([np.nan_to_num(np.median(np.hypot(*np.diff(G, axis=0).T))) for G, _ in now]), truth=cat([u.astype(str) for u in choose_bench.under_points(tr, now)]).astype(str),
                        accepted=second_look.nearest(P, N, ours), undecided=second_look.nearest(P, N, late), readable=seen.readable(tr.to_frame(P)) if len(P) else np.zeros(0, bool),
                        crop=rough.crop(int(seed))["id"], ours_false=sum(float(u[k]) for u in choose_bench.under(tr, ours) for k in FALSE))
    (folder / f"{key}.json").write_text(json.dumps(doc))


def look(path, near_m=second_look.NEAR_M, least_m=second_look.LEAST_M, join_m=second_look.JOIN_M):
    """One photo: {"m": {(state, truth): metres of today's lines}, "places": [(kind, metres, share of it false)], "crop"}."""
    z = np.load(path)
    P, line, truth = z["P"], z["line"].astype(int), z["truth"]
    raw = second_look.states(z["accepted"], z["undecided"], z["readable"], near_m)
    state, metres = np.array(raw, dtype=object), np.zeros(len(P))
    for k, step in enumerate(z["step"]):
        on = line == k
        state[on], metres[on] = second_look.smooth(raw[on], step, least_m), step
    m = {}
    for s in ("supported",) + second_look.KINDS:
        for t in ("design",) + FALSE:
            m[s, t] = float(metres[(state == s) & (truth == t)].sum())
    got = [(k, float(metres[i].sum()), float(metres[i][truth[i] != "design"].sum() / metres[i].sum())) for k, i in second_look.places(P, state, join_m) if metres[i].sum() > 0] if len(P) else []
    return {"key": Path(path).stem, "crop": str(z["crop"]), "m": m, "places": got, "ours_false": float(z["ours_false"])}


def tally(rs):
    s = lambda states, truths: sum(r["m"][a, b] for r in rs for a in states for b in truths)  # noqa: E731
    every, D = ("supported",) + second_look.KINDS, ("design",)
    out = {"true line, m": s(every, D), "false line, m": s(every, FALSE)}
    for name, ks in (("any flag", second_look.KINDS),) + tuple((k, (k,)) for k in second_look.KINDS):
        f, t = s(ks, FALSE), s(ks, D)
        n = [p for r in rs for p in r["places"] if p[0] in ks]
        out[name] = {"false caught": f / max(out["false line, m"], 1e-9), "true flagged": t / max(out["true line, m"], 1e-9), "of it false": f / max(f + t, 1e-9),
                     "places a photo, middle": float(np.median([sum(p[0] in ks for p in r["places"]) for r in rs])), "places": len(n), "places mostly false": sum(p[2] >= 0.5 for p in n)}
    out["false in both, m"], out["of the supported line, false"] = s(("supported",), FALSE), s(("supported",), FALSE) / max(s(("supported",), D + FALSE), 1e-9)
    out["by what it is"] = {t: {a: s((a,), (t,)) for a in every} for t in D + FALSE}
    return out


def report(rs):
    t = tally(rs)
    out = [f"{len(rs)} photos. Today's tracer draws {t['true line, m']:.0f} m of true line and {t['false line, m']:.0f} m of false.", "",
           "| Flag | False line caught | True line flagged by mistake | Of what is flagged, false | Places a photo (middle) | Places mostly false |", "|---|---|---|---|---|---|"]
    for k in ("any flag",) + second_look.KINDS:
        q = t[k]
        out.append(f"| {k} | {q['false caught']:.1%} | {q['true flagged']:.1%} | {q['of it false']:.1%} | {q['places a photo, middle']:g} | {q['places mostly false']} of {q['places']} |")
    out += ["", f"False line that both draw: {t['false in both, m']:.0f} m, {t['of the supported line, false']:.1%} of the supported line.", "", "| Metres of today's line | " + " | ".join(("supported",) + second_look.KINDS) + " |", "|---|---|---|---|---|"]
    out += [f"| {k} | " + " | ".join(f"{v:.0f}" for v in q.values()) + " |" for k, q in t["by what it is"].items()]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("one")
    o.add_argument("key")
    o.add_argument("--photos", required=True)
    o.add_argument("--out", required=True)
    r = sub.add_parser("report")
    r.add_argument("dir")
    r.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "one":
        return one(a.key, a.photos, a.out)
    rs = [look(p) for p in sorted(Path(a.dir).glob("*.npz"))]
    print("\n".join(report(rs)))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["photo", "crop"] + [f"{s}: {t}, m" for s, t in rs[0]["m"]] + [f"places: {k}" for k in second_look.KINDS])
            for q in rs:
                w.writerow([q["key"], q["crop"]] + [round(v, 2) for v in q["m"].values()] + [sum(p[0] == k for p in q["places"]) for k in second_look.KINDS])


if __name__ == "__main__":
    main()
