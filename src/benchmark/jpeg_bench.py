#!/usr/bin/env python3
"""The same synthetic photo saved in several ways, each copy traced (docs/notes/jpeg-compression-2027-01.md).

    jpeg_bench.py one KEY SAVES --out DIR [--corrected png]     make the photo KEY, save it as SAVES, trace it, score it: DIR/SAVES/KEY.json
    jpeg_bench.py run KEY... --saves SAVES,SAVES --out DIR [--jobs 4] [--crop ID]
    jpeg_bench.py report DIR [--against SAVES]                  every way of saving beside one of them, photo by photo
    jpeg_bench.py compare OLD NEW                               two folders, the same photos and saves traced by two versions of the tracer
    jpeg_bench.py check --seeds 500-514 --out DIR [--jobs 4]    the photos of the one check, traced by this checkout (groups())
    jpeg_bench.py marks OLD NEW --seeds 500-514                 the check's marks, from two such folders
    jpeg_bench.py detail                                        how the real photos were saved (needs the private photo cache)
    jpeg_bench.py real FID... --saves SAVES,SAVES --out DIR [--records DIR]
                                                                real photos saved again, each trace laid over the original file's (the same)

KEY is NAME.CONDITION.SEED, as in run.py and rough_bench.py. SAVES says how the photo was saved, one save after another, joined by "+":
  raw                     without loss
  q85-420, q85-444        JPEG at quality 85, its colour kept at half the detail of its brightness, or at full detail
  q99-444+q85-420         a nearly lossless original, saved again as an ordinary JPEG: what wrecked two real traces
The photo is the same to the last pixel before the first save, whatever SAVES is. The whole pipeline is run (correction, then tracing) and the
measured layer scored, as in rough_bench.py, with the overlap of the two flattened maps (score.py) besides. What the tracer's own map of flattened
crop got right is kept too, step by step (STEPS), so that the step that first goes wrong can be told.
--corrected png keeps the corrected image without loss: the second save left out. --crop gives rough crop the texture of one real photo, whatever
the seed.
"""

import argparse
import contextlib
import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from benchmark import render, repeat, rough, rough_bench, score  # noqa: E402
from benchmark import run as bench  # noqa: E402
from geometry import rectify  # noqa: E402
from geometry import trace  # noqa: E402
from geometry import vectorise as vz  # noqa: E402
from geometry import wheeltracks  # noqa: E402

SAVE = re.compile(r"^q(\d{1,3})-(420|444)$")
STEPS = ("colour mix", "edges placed", "tracks removed", "cleaned")        # the map after each: how well it overlaps what was flattened


# ---------------------------------------------------------------- saving a photo

def jpeg(img, quality, detail):
    """The bytes of img as a JPEG; detail "444": colour at full detail, "420": at half."""
    how = {"444": cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444, "420": cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420}[detail]
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, how])[1].tobytes()


def saved(img, saves):
    """The file's bytes after every save in turn."""
    data = None
    for s in saves.split("+"):
        if data is not None:
            img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if s == "raw":
            data = cv2.imencode(".png", img)[1].tobytes()
            continue
        m = SAVE.match(s)
        if not m or not 1 <= int(m[1]) <= 100:
            raise SystemExit(f"{s}: a save is raw, or q85-420, or q85-444")
        data = jpeg(img, int(m[1]), m[2])
    return data


@contextlib.contextmanager
def photo_as(saves, corrected="jpg", crop=None):
    """Within it render.photo gives the photo with no save of its own, and its file saved as asked."""
    take, settings, write = render.photo, render.settings, rectify.write_image

    def plain(name, seed=0):
        cond = dict(settings(name, seed), jpeg=None)
        if crop and cond.get("crop"):
            cond["crop"] = dict(json.loads(rough.TABLE.read_text())[crop], id=crop)
        return cond

    def photo(*a, **k):
        ph = take(*a, **k)
        data = saved(ph["image"], saves)
        return dict(ph, file=data, image=cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR))

    def without_loss(path, width, height, rows, tool=None):
        write(Path(path).with_suffix(".png"), width, height, rows, tool)
        Path(path).with_suffix(".png").rename(path)                         # OpenCV goes by what a file holds, not by its name
    with mock.patch.object(render, "photo", photo), mock.patch.object(render, "settings", plain), \
            mock.patch.object(rectify, "write_image", without_loss if corrected == "png" else write):
        yield


# ---------------------------------------------------------------- the tracer's map, step by step

@contextlib.contextmanager
def watched():
    """Within it the vectoriser's maps of flattened crop are kept as it makes them: {step: map}, its own numbers, and its rounding."""
    got = {}
    place, off, tidy, whole = vz.place_edges, vz.remove_tracks, vz.thin_crop, vz.vectorise

    def place_edges(flat, *a, **k):
        out = place(flat, *a, **k)
        got["colour mix"], got["edges placed"] = flat.copy(), out[0].copy()
        return out

    def remove_tracks(*a, **k):
        out = off(*a, **k)
        got.setdefault("tracks removed", out.copy())
        return out

    def thin_crop(*a, **k):
        out = tidy(*a, **k)
        got.setdefault("cleaned", out[0].copy())
        return out

    def vectorise(bgr, f, weights_rgb, *a, **k):
        out = whole(bgr, f, weights_rgb, *a, **k)
        got.update(weights=weights_rgb, info=out["info"], A=out["round_affine"])
        return out
    with mock.patch.multiple(vz, place_edges=place_edges, remove_tracks=remove_tracks, thin_crop=thin_crop, vectorise=vectorise):
        yield got


def _overlap(a, b):
    return round(float((a & b).sum() / max((a | b).sum(), 1)), 4)


def one(key, saves, folder, corrected="jpg", crop=None):
    """Make, save, trace and score one photo. A photo that fails is a result too."""
    name, cond, seed = key.rsplit(".", 2)
    rough_bench.open_seed(int(seed))
    bench.case_named(name)
    cv2.setNumThreads(1)
    folder = Path(folder) / (saves + ("" if corrected == "jpg" else "~" + corrected))
    (folder / "photos").mkdir(parents=True, exist_ok=True)
    t0, kept = time.time(), folder / "photos" / f"{key}.npz"
    about = {"key": key, "saves": saves, "corrected": corrected, "crop": crop or (rough.crop(int(seed))["id"] if cond == "rough" else None),
             "tracer_sha256": rough_bench.tracer_sha256()}
    try:
        with photo_as(saves, corrected, crop), watched() as got:
            tr = rough_bench.load(rough_bench.prepare_one(key, folder / "photos"))
        r = dict(rough_bench.score_trace(tr), **about, **overlaps(tr, got))
        r["drawing"] = hashlib.sha256(json.dumps(tr.about["today"], sort_keys=True).encode()).hexdigest()
        r["work"] = {"weights_rgb": got.get("weights"), "symmetry": got["info"]["symmetry"]["order"],
                     **{k: got["info"].get(k) for k in ("edges", "level_from_field", "out_of_round_pct", "blur_px", "disagree_pct")}}
    except (Exception, SystemExit) as e:
        r = dict(about, error=f"{type(e).__name__}: {e}"[:300])
    r["seconds"] = round(time.time() - t0, 1)
    if kept.exists() and "error" not in r:
        r["photo_bytes"] = int(len(np.load(kept)["photo"]))
    (folder / f"{key}.json").write_text(json.dumps(score.plain(r)) + "\n")
    return r


def overlaps(tr, got):
    """How well the trace overlaps the design, and each step's map what was flattened (the design and the damage), both on the ground."""
    a = tr.about
    X, Y = render.ground_xy(a["gppm"], a["half"])
    near = np.hypot(X, Y) <= score.shapes_extent(tr.case) + 3.0
    there = bench._corrected(tr.cam, a["H"], a["lens"])
    go = bench._to_trace(there, a["today"]["frame"], a["today"]["A"])
    design = (tr.design > 0) & near
    drawn = (score.trace_mask(a["today"]["shapes"], X, Y, go) > 0) & near
    u, v = there(X, Y)
    if got.get("A") is not None:
        A = got["A"]
        u, v = A[0][0] * u + A[0][1] * v + A[0][2], A[1][0] * u + A[1][1] * v + A[1][2]
    _, r = bench.ring_of(tr.case)[0]
    inside, steps = near & (np.hypot(X, Y) <= r), {}
    flattened = (design | tr.damage) & inside
    for s in STEPS:
        if s in got:
            m = cv2.remap(got[s], u.astype(np.float32), v.astype(np.float32), cv2.INTER_NEAREST, borderValue=0) > 0
            steps[s] = _overlap(m & inside, flattened)
    return {"overlap": _overlap(drawn, design), "steps": steps}


# ---------------------------------------------------------------- real photos, on the Mac

def real_photo(fid, records=repeat.RECORDS):
    """(its saved correction, from the folder records, and its photo's path). Exploration formations only."""
    trace.check_side(fid, False)
    rec = json.loads((Path(records) / f"{fid}.json").read_text())
    url, m = rectify.picked_photo(fid)
    if not m or m.get("outcome") != "ok":
        raise ValueError(f"{fid}: no picked photo in the cache")
    if m["sha256"] != rec["photo_sha256"]:
        raise ValueError(f"{fid}: the photo picked is not the one its correction was made from")
    return rec, repeat.photo_fetch.DIR / m["path"]


LUMA_TABLE_SUM = 3688   # of the JPEG standard's own table of steps for brightness (quality 50)


def jpeg_quality(path):
    """About what quality (1-100) a JPEG was saved at, from the steps its brightness is rounded to, by the scale most software uses; None if
    the file is no JPEG. Only its last save can be told."""
    with open(path, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b or b in (b"\xd9", b"\xda"):
                return None
            if b[0] == 1 or 0xD0 <= b[0] <= 0xD8:
                continue
            body = f.read(int.from_bytes(f.read(2), "big") - 2)
            while b[0] == 0xDB and body:
                wide, which = body[0] >> 4, body[0] & 15
                n = 128 if wide else 64
                if which == 0:
                    table = body[1:1 + n]
                    total = sum(table) if not wide else sum(int.from_bytes(table[i:i + 2], "big") for i in range(0, n, 2))
                    k = 100 * total / LUMA_TABLE_SUM
                    return max(1, min(100, round((200 - k) / 2 if k <= 100 else 5000 / k)))
                body = body[1 + n:]


def photo_saved(path):
    """("half" where the file keeps colour at less detail than brightness, else "full"; about what quality it was last saved at)."""
    return "half" if wheeltracks.coarse_colour(path) else "full", jpeg_quality(path)


def detail():
    """{formation: how its photo was saved, or why it cannot be asked}"""
    out = {}
    for fid in repeat.formations():
        try:
            _, path = real_photo(fid)
            colour, quality = photo_saved(path)
            out[fid] = f"colour {colour}, quality {quality}"
        except (Exception, SystemExit) as e:
            out[fid] = f"{type(e).__name__}: {e}"[:200]
    return out


def real(fid, saves, folder, records=repeat.RECORDS):
    """A real photo corrected from its saved marks and traced, as it is and saved again in each way: {saves: how far its trace overlaps the
    original file's (repeat.compare)}. Nothing in data/ is written. There is no truth here: it says what saving changes, not which is right."""
    rec, path = real_photo(fid, records)
    img = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    got = {}
    for s in ["as it is", *saves]:
        file = path
        if s != "as it is":
            file = folder.resolve() / f"{fid}.{s}.jpg"
            file.write_bytes(saved(img, s))
        got[s] = repeat._trace(fid, rec["photo_url"], rec["photo_sha256"], file, *rec["photo_size"], rec["marks"])
    out = {"formation": fid, "tracer_sha256": rough_bench.tracer_sha256(), "traces": got,
           "against_original": {s: repeat.compare(got["as it is"], got[s]) for s in saves}}
    (folder / f"{fid}.json").write_text(json.dumps(score.plain(out)) + "\n")
    return out


# ---------------------------------------------------------------- over many photos

def run(keys, saves, folder, jobs=4, corrected="jpg", crop=None):
    todo = [(s, k) for k in keys for s in saves]
    extra = (["--crop", crop] if crop else []) + ["--corrected", corrected]
    todo = [(s, k) for s, k in todo if not (Path(folder) / (s + ("" if corrected == "jpg" else "~" + corrected)) / f"{k}.json").exists()]
    procs = []
    while todo or procs:
        while todo and len(procs) < jobs:
            s, k = todo.pop(0)
            procs.append(subprocess.Popen([sys.executable, __file__, "one", k, s, "--out", str(folder), *extra],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(0.5)
        procs = [p for p in procs if p.poll() is None]


def results(folder):
    """{saves: {key: result}}, the failed ones too."""
    out = {}
    for p in sorted(Path(folder).glob("*/*.json")):
        out.setdefault(p.parent.name, {})[p.stem] = json.loads(p.read_text())
    if not out:
        raise SystemExit(f"no results in {folder}")
    return out


def tally(rs):
    """One number for each thing asked of a tracer, over these results."""
    es = [e for r in rs for e in r["edges"]]
    mid = lambda v: float(np.median(v)) if len(v) else float("nan")  # noqa: E731
    v = [r["overlap"] for r in rs]
    return {"photos": len(rs), "overlap, middle": mid(v), "overlap, mean": float(np.mean(v)), "overlap, lowest tenth": float(np.percentile(v, 10)),
            "shapes found": sum(sum(r["shapes"]) for r in rs), "of shapes": sum(len(r["shapes"]) for r in rs),
            "edges found": sum(e["found"] for e in es), "of edges": len(es), "line on nothing, m": sum(r["shows_m"]["nothing"] for r in rs)}


def _row(cells):
    return "| " + " | ".join(f"{c:.3f}" if isinstance(c, float) and abs(c) < 10 else f"{c:,.0f}" if isinstance(c, float) else str(c) for c in cells) + " |"


def report(got, against):
    """Every way of saving over the photos they all have, then each photo whose overlap is 0.02 or more from that of `against`."""
    both = sorted(set.intersection(*(set(k for k, r in rs.items() if "error" not in r) for rs in got.values())))
    bad = [f"{s} {k}: {r['error']}" for s, rs in got.items() for k, r in rs.items() if "error" in r]
    t = {s: tally([rs[k] for k in both]) for s, rs in got.items()}
    names = list(next(iter(t.values())))
    out = [f"{len(both)} photos that every way of saving has; {len(bad)} results failed.", "", _row(["Saved as", *names, *STEPS]), "|---" * (len(names) + len(STEPS) + 1) + "|"]
    for s, v in t.items():
        out.append(_row([s, *v.values(), *(float(np.median([got[s][k]["steps"].get(x, np.nan) for k in both])) for x in STEPS)]))
    if against in got:
        out += ["", f"Overlap, photo by photo, where a way of saving is 0.02 or more from {against}:", ""]
        for k in both:
            d = {s: got[s][k]["overlap"] - got[against][k]["overlap"] for s in got if s != against}
            if any(abs(x) >= 0.02 for x in d.values()):
                out.append(f"- {k}: {got[against][k]['overlap']:.3f}; " + ", ".join(f"{s} {x:+.3f}" for s, x in d.items()))
    return out + [""] * bool(bad) + [f"**Failed:** {b}" for b in bad]


def compare(old, new):
    """Two versions of the tracer on the same photos, for each way of saving."""
    a, b = results(old), results(new)
    names, out, bad = None, [], []
    for s in sorted(set(a) & set(b)):
        both = [k for k in sorted(set(a[s]) & set(b[s])) if "error" not in a[s][k] and "error" not in b[s][k]]
        bad += [f"{w} {s} {k}: {r['error']}" for w, q in (("old", a), ("new", b)) for k, r in q[s].items() if "error" in r]
        other = [k for k in both if a[s][k]["photo_sha256"] != b[s][k]["photo_sha256"]]
        if other:
            raise SystemExit(f"not the same photo in both folders: {s} {other[0]}")
        if not both:
            continue
        ta, tb = tally([a[s][k] for k in both]), tally([b[s][k] for k in both])
        if names is None:
            names = list(ta)
            out += [_row(["Saved as", "", *names]), "|---" * (len(names) + 2) + "|"]
        out += [_row([s, "old", *ta.values()]), _row(["", "new", *tb.values()])]
        d = np.array([b[s][k]["overlap"] - a[s][k]["overlap"] for k in both])
        out.append(_row(["", f"by photo: better by over 0.01 on {(d > 0.01).sum()}, worse on {(d < -0.01).sum()}, worst {d.min():+.3f} ({both[int(d.argmin())]})"]
                        + [""] * len(names)))
    return out + [""] * bool(bad) + [f"**Failed:** {x}" for x in bad]


# ---------------------------------------------------------------- the one check

def groups(seeds):
    """{group: [(photo, way of saving)]}. compressed: rough crop, each seed's photos of rough_bench.keys but the neat one, as ordinary JPEGs.
    ordinary: the older benchmark's typical and hard photos saved so, one of each a seed. light: photos saved without loss, or nearly, one a seed."""
    out = {"compressed": [(k, "q85-420") for k in rough_bench.keys(seeds) if "neat" not in k], "ordinary": [], "light": []}
    for i, s in enumerate(seeds):
        names = [rough_bench.PLAIN[(i + j) % len(rough_bench.PLAIN)] for j in (0, 3, 5)]
        out["ordinary"] += [(f"{names[0]}.typical.{s}", "q85-420"), (f"{names[1]}.hard.{s}", "q85-420")]
        out["light"].append((f"{names[2]}.rough.{s}", ("raw", "q99-444", "q99-420")[i % 3]))
    return out


def check(seeds, folder, jobs):
    todo = [(k, w) for g in groups(seeds).values() for k, w in g]
    with ThreadPoolExecutor(jobs) as pool:
        for k, w in todo:
            if not (Path(folder) / w / f"{k}.json").exists():
                pool.submit(subprocess.run, [sys.executable, __file__, "one", k, w, "--out", str(folder)], capture_output=True)


def marks(old, new, seeds):
    """[(mark, kept, what was measured)] as set in docs/notes/jpeg-compression-2027-01.md before the check."""
    a, b = results(old), results(new)
    got = {}
    for g, photos in groups(seeds).items():
        pairs = [(a[w][k], b[w][k]) for k, w in photos]
        if any(p["photo_sha256"] != q["photo_sha256"] for p, q in pairs if "error" not in p and "error" not in q):
            raise SystemExit("not the same photos in both folders")
        got[g] = ([p for p, q in pairs if "error" not in p and "error" not in q], [q for p, q in pairs if "error" not in p and "error" not in q],
                  sum("error" in q and "error" not in p for p, q in pairs))
    (A, B, lost), (P, Q, lost2), (U, V, lost3) = (got[g] for g in ("compressed", "ordinary", "light"))
    t, u, p, q = tally(A), tally(B), tally(P), tally(Q)
    worse = sum(y["overlap"] - x["overlap"] < -0.05 for x, y in zip(A, B))
    both = lambda k, x=t, y=u: f"{x[k]:.4g} to {y[k]:.4g}"  # noqa: E731
    return [("1. compressed: mean overlap better by 0.005 or more", u["overlap, mean"] - t["overlap, mean"] >= 0.005, both("overlap, mean")),
            ("2. compressed: more shapes found", u["shapes found"] > t["shapes found"], f"{both('shapes found')} of {t['of shapes']}"),
            ("3. compressed: more edges found", u["edges found"] > t["edges found"], f"{both('edges found')} of {t['of edges']}"),
            ("4. compressed: less line on nothing", u["line on nothing, m"] < t["line on nothing, m"], both("line on nothing, m")),
            ("5. compressed: at most 1 photo in 20 loses over 0.05 of overlap", 20 * worse <= len(A), f"{worse} of {len(A)}"),
            ("6. ordinary: mean overlap no more than 0.002 down, shapes found no more than 1% fewer",
             q["overlap, mean"] - p["overlap, mean"] >= -0.002 and q["shapes found"] >= 0.99 * p["shapes found"],
             f"{both('overlap, mean', p, q)}; {both('shapes found', p, q)} of {p['of shapes']}"),
            ("7. light: every drawing the same to the last digit", all(x["drawing"] == y["drawing"] for x, y in zip(U, V)),
             f"{sum(x['drawing'] == y['drawing'] for x, y in zip(U, V))} of {len(U)}"),
            ("8. no photo fails that did not before", lost + lost2 + lost3 == 0, str(lost + lost2 + lost3))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("one")
    p.add_argument("key")
    p.add_argument("saves")
    q = sub.add_parser("run")
    q.add_argument("keys", nargs="+")
    q.add_argument("--saves", required=True)
    q.add_argument("--jobs", type=int, default=4)
    for s in (p, q):
        s.add_argument("--out", required=True)
        s.add_argument("--corrected", choices=("jpg", "png"), default="jpg")
        s.add_argument("--crop")
    p = sub.add_parser("report")
    p.add_argument("dir")
    p.add_argument("--against", default="raw")
    p = sub.add_parser("compare")
    p.add_argument("old")
    p.add_argument("new")
    p = sub.add_parser("check")
    p.add_argument("--seeds", type=bench.seeds_arg, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--jobs", type=int, default=4)
    p = sub.add_parser("marks")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--seeds", type=bench.seeds_arg, required=True)
    sub.add_parser("detail")
    p = sub.add_parser("real")
    p.add_argument("formations", nargs="+")
    p.add_argument("--saves", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--records", default=repeat.RECORDS, help="the folder of the formations' corrections (a draft's is in the private cache)")
    a = ap.parse_args()
    if a.cmd == "check":
        check(a.seeds, a.out, a.jobs)
    elif a.cmd == "marks":
        for name, kept, what in marks(a.old, a.new, a.seeds):
            print("met   " if kept else "MISSED", name, "-", what)
    elif a.cmd == "detail":
        for fid, d in detail().items():
            print(fid, d)
    elif a.cmd == "real":
        for fid in a.formations:
            for s, c in real(fid, a.saves.split(","), a.out, a.records)["against_original"].items():
                print(f"{fid}  {s}: overlap with the original file's trace {c['iou'] if c else None}", flush=True)
    elif a.cmd == "one":
        r = one(a.key, a.saves, a.out, a.corrected, a.crop)
        if "error" in r:
            raise SystemExit(f"{a.key}: {r['error']}")
    elif a.cmd == "run":
        run(a.keys, a.saves.split(","), a.out, a.jobs, a.corrected, a.crop)
    elif a.cmd == "report":
        print("\n".join(report(results(a.dir), a.against)))
    else:
        print("\n".join(compare(a.old, a.new)))


if __name__ == "__main__":
    main()
