#!/usr/bin/env python3
"""Does choose.kind_of let in the photos the chooser reads rightly, and keep out the others? (docs/notes/which-photos-2026-12.md)

Photos hard in one way at a time, between the benchmark's own typical and hard ones, are made, chosen from and scored; then the marks are worked out over the
photos that were let in.

    range_bench.py one KEY --out DIR        KEY: design.condition.seed
    range_bench.py keys --seeds 39,40       the check's photos
    range_bench.py real FID --out DIR       a saved formation's own photo: only whether it would be let in. No shape is chosen
    range_bench.py report DIR [--csv FILE]
"""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmark import choose_bench, meeting, render, score  # noqa: E402
from benchmark import fit_bench as fb  # noqa: E402

TYPICAL, HARD = render.CONDITIONS["typical"], render.CONDITIONS["hard"]


def _with(*names):
    return dict(TYPICAL, **{k: HARD[k] for k in names})


CONDITIONS = {"clean": render.CONDITIONS["clean"], "typical": TYPICAL, "shaded": _with("gradient", "sheen", "clouds"), "grainy": _with("noise", "jpeg"), "tilted": _with("tilt", "lens"),
              "near": dict(tilt=22.0, ppm=9.0, lens=-0.06, gradient=0.135, sheen=0.15, clouds=1, damage=0, noise=9.0, jpeg=80),
              "coarse": _with("ppm"), "damaged": _with("damage"), "undamaged": dict(HARD, damage=0), "hard": HARD}
OUT_SET = ("coarse", "damaged", "undamaged", "hard")        # looked at with fewer designs: only to see what they are kept out for
FOUND = 0.95
PLAIN = ("concentric_rings", "departing_edges", "flower", "pinwheel", "ring_6_discs", "spokes", "star", "thin_outer_ring")       # of step 5's 13


def keys(seeds):
    out = []
    for c in CONDITIONS:
        for k, s in enumerate(seeds):
            out += [f"meeting_{n}.{c}.{s}" for n in (("bend_3", "step_10cm") if c in OUT_SET else ("neat", "bend_1", "bend_3", "step_10cm"))]
            if not k and c not in OUT_SET:
                out += [f"{n}.{c}.{s}" for n in PLAIN]
    return out


def one(key, folder):
    folder = Path(folder)
    name, cond, seed = key.rsplit(".", 2)
    render.CONDITIONS[cond] = CONDITIONS[cond]                 # in this process only: other benchmarks run over all that is in there
    path = folder / "photos" / f"{key}.npz"
    if not path.exists():
        fb.prepare_one(name, cond, int(seed), folder / "photos")
    choose_bench.FIELD = folder / "field"
    (folder / "scores").mkdir(exist_ok=True)
    if name.startswith("meeting"):
        r = meeting.score_one(folder, key)
        r["photo"] = r.pop("doc")["photo"]
    else:
        raw = choose_bench.choices(path, again=False)
        r = dict(choose_bench.read(path, raw), photo=raw["doc"]["photo"])
        r["shapes"] = [bool(a) for a, _ in choose_bench.shapes_found(r, "found")]
    (folder / "scores" / f"{key}.json").write_text(json.dumps(score.plain(r)))


def real(fid, folder):
    """kind_of for a saved formation's photo, on its saved correction. Its shapes are neither proposed nor chosen."""
    import cv2
    from geometry import boundaries, choose, cropmap, rectify
    from ingest import photo_fetch
    rec = rectify.load(fid)
    m, image = cropmap.for_formation(fid)
    with open(photo_fetch.MANIFEST) as f:
        found = [photo_fetch.DIR / q["path"] for q in map(json.loads, f) if q.get("sha256") == rec["photo_sha256"] and q.get("path")]
    found = [q for q in found if q.exists() and hashlib.sha256(q.read_bytes()).hexdigest() == rec["photo_sha256"]]
    if not found:
        raise SystemExit(f"{fid}: its photo is not in the cache")
    bgr = cv2.imread(str(found[0]), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if [bgr.shape[1], bgr.shape[0]] != list(rec["photo_size"]):
        raise SystemExit(f"{fid}: the photo is {bgr.shape[1]} x {bgr.shape[0]}, its correction was made at {rec['photo_size']}")
    res, given = rec["result"], dict(m["inputs"])
    cam = {"H": res["H"], "lens": res.get("lens"), "frame": given.pop("frame")}
    sm = cropmap.seen(cam["H"], cam["lens"], rec["photo_size"], res.get("out_size") or (image.shape[1], image.shape[0]))
    edges, _ = boundaries.measure(bgr, m, cam["H"], cam["lens"])
    field = choose.field_of(bgr, image, cam, given, sm)
    price, said, tracks = choose.price_from(field, cam)
    out = {"key": fid, "photo": choose.kind_of(choose._Seen(edges, cam, m, tracks=tracks), said, price), "photo_size": rec["photo_size"]}
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / f"{fid}.json").write_text(json.dumps(score.plain(out)))
    return out


def tally(rs):
    """{what: (right, of)} over these photos."""
    rows = [q for r in rs for q in r.get("rows", [])]
    bad, one_deg, neat = [q for q in rows if q["size"] > 1 or q["flaw"] == "step"], [q for q in rows if q["flaw"] == "bend" and q["size"] == 1], [q for q in rows if q["flaw"] == "none"]
    shapes = [s for r in rs for s in r.get("shapes", [])]
    return {"steps and 3 degree turns read": (sum(bool(q["ok"]) for q in bad), len(bad)), "1 degree turns read, or said to be open": (sum(bool(q["ok"] or q["told"]) for q in one_deg), len(one_deg)),
            "in line, and read so": (sum(bool(q["ok"]) for q in neat), len(neat)), "true shapes found": (sum(shapes), len(shapes))}


def report(rs):
    cell = lambda t: f"{t[0]} of {t[1]}" if t[1] else "–"  # noqa: E731
    let, first = [r for r in rs if r["photo"]["in_range"]], tally([])
    out = [f"{len(rs)} photos, {len(let)} let in.", "", "| On the photos let in, 95% needed | |", "|---|---|"]
    for k, t in tally(let).items():
        out.append(f"| {k} | {cell(t)}{' ✓' if t[1] and t[0] >= FOUND * t[1] else ' ✗'} |")
    ours, hard = [r for r in rs if r["condition"] in ("clean", "typical")], [r for r in rs if r["condition"] == "hard"]
    n, h = sum(r["photo"]["in_range"] for r in ours), sum(r["photo"]["in_range"] for r in hard)
    out += [f"| clean and typical photos let in (all) | {n} of {len(ours)}{' ✓' if n == len(ours) else ' ✗'} |", f"| hard photos let in (none) | {h} of {len(hard)}{' ✗' if h else ' ✓'} |", "",
            "| Photos | Let in | " + " | ".join(first) + " | Error, mm | Px a metre | Price |", "|---|---|" + "---|" * (len(first) + 3)]
    span = lambda v, d: f"{min(v):.{d}f}–{max(v):.{d}f}"  # noqa: E731
    for c in CONDITIONS:
        q = [r for r in rs if r["condition"] == c]
        if q:
            p = [r["photo"] for r in q]
            out.append(f"| {c} | {sum(x['in_range'] for x in p)} of {len(q)} | " + " | ".join(map(cell, tally(q).values()))
                       + f" | {span([1000 * x['edge_error_m'] for x in p], 1)} | {span([x['px_per_m'] for x in p], 1)} | {span([x['price'] for x in p], 2)} |")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("one")
    o.add_argument("key")
    o.add_argument("--out", required=True)
    q = sub.add_parser("real")
    q.add_argument("fid")
    q.add_argument("--out", required=True)
    k = sub.add_parser("keys")
    k.add_argument("--seeds", required=True)
    r = sub.add_parser("report")
    r.add_argument("dir")
    r.add_argument("--csv")
    a = ap.parse_args()
    if a.cmd == "one":
        return one(a.key, a.out)
    if a.cmd == "real":
        return print(real(a.fid, a.out))
    if a.cmd == "keys":
        return print("\n".join(keys([int(s) for s in a.seeds.split(",")])))
    rs = [json.loads(p.read_text()) for p in sorted((Path(a.dir) / "scores").glob("*.json"))]
    print("\n".join(report(rs)))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["photo", "condition", "in_range", "why_not", "field_m2", "price", "edge_error_m", "px_per_m"] + [f"{n}: {x}" for n in tally([]) for x in ("right", "of")])
            for r in rs:
                p = r["photo"]
                w.writerow([r["key"], r["condition"], p["in_range"], "; ".join(p["why_not"]), p["field_m2"], p["price"], p["edge_error_m"], p["px_per_m"]] + [v for t in tally([r]).values() for v in t])


if __name__ == "__main__":
    main()
