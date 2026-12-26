"""T-M4a: which photos show the design, and do their embeddings follow the design or the photo?

    PY=~/research/crop-circles-env/bin/python                # numpy, torch, Pillow; OpenCV for check 1
    $PY src/analysis/embed_checks.py <explore bundle> kinds  # classifier, and counts by kind
    $PY src/analysis/embed_checks.py <explore bundle> embed --view corners   # design photos and drawings only
    $PY src/analysis/embed_checks.py <explore bundle> made-up --view whole   # check 1
    $PY src/analysis/embed_checks.py <explore bundle> real --view whole      # checks 2 and 3
    $PY src/analysis/embed_checks.py <explore bundle> circumstances          # field and light alone
    (records marked as not crop formations are left out: the bundle's scope.csv, or --scope)

The definitions, checks and pass marks were fixed in docs/analysis.md (T-M4a) before any
similarity between formations was computed. Exploration bundle only (embed.require_explore).
"""

import argparse
import csv
import json
import sqlite3
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import embed, series  # noqa: E402

LABELS = SRC.parent / "data" / "analysis" / "photo_kind_labels.csv"
KINDS = ("design", "drawing", "other")
PRECISION = 0.90
SAME_BITS, SAME_SIM = 6, 0.95
PASS = 0.80
SEED = 20261219
PAIRS = 200_000            # random pairs drawn where every pair would be too many


# ---------------------------------------------------------------- photo kinds

def fit_kinds(x, y, l2=1e-3):
    """Multinomial logistic regression (weights for x*10 and a constant)."""
    import torch
    x1 = torch.cat([torch.tensor(x) * 10, torch.ones(len(x), 1)], 1)
    y = torch.tensor(y)
    w = torch.zeros(x1.shape[1], len(KINDS), requires_grad=True)
    opt = torch.optim.LBFGS([w], max_iter=300, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(x1 @ w, y) + l2 * (w[:-1] ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    return w.detach().numpy()


def kind_probabilities(w, x):
    z = np.concatenate([np.asarray(x) * 10, np.ones((len(x), 1), np.float32)], 1) @ w
    z = np.exp(z - z.max(1, keepdims=True))
    return z / z.sum(1, keepdims=True)


def classifier(whole, log=print):
    """(weights, {kind: probability needed}) from the labelled photos; the 120 'check' ones set the latter."""
    with LABELS.open(newline="") as f:
        rows = [r for r in csv.DictReader(f)]
    missing = [r for r in rows if r["sha256"] not in whole]
    if missing:
        sys.exit(f"{len(missing)} labelled photos have no embedding: run embed_checks.py <bundle> label-photos")
    part = {p: [r for r in rows if r["part"] == p] for p in ("fit", "check")}
    x = {p: np.stack([whole[r["sha256"]] for r in rs]) for p, rs in part.items()}
    y = {p: np.array([KINDS.index(r["kind"]) for r in rs]) for p, rs in part.items()}
    w = fit_kinds(x["fit"], y["fit"])
    prob, need = kind_probabilities(w, x["check"]), {}
    for k, kind in enumerate(KINDS[:2]):
        for t in (0.5, 0.6, 0.7, 0.8, 0.9):
            said, true = prob[:, k] >= t, y["check"] == k
            precision = (said & true).sum() / max(1, said.sum())
            if precision >= PRECISION:
                break
        need[kind] = t
        log(f"{kind}: probability {t}, on {len(true)} check photos precision {precision:.3f}, "
            f"recall {(said & true).sum() / true.sum():.3f} ({true.sum()} true)")
    return w, need


def read_csv(path):
    with Path(path).open(newline="") as f:
        return list(csv.DictReader(f))


def average_hash(path):
    from PIL import Image
    im = Image.open(path)
    im.draft("L", (64, 64))
    a = np.asarray(im.convert("L").resize((8, 8), Image.BOX), dtype=float)
    return (a > a.mean()).ravel()


def average_hashes(photos):
    """[photos, 64] of 0 and 1, kept in the cache between runs."""
    f = embed.OUT / "hashes.json"
    have = json.loads(f.read_text()) if f.exists() else {}
    todo = [p for p in photos if p["sha256"] not in have]
    if todo:
        with ThreadPoolExecutor(4) as pool:
            for p, h in zip(todo, pool.map(lambda p: average_hash(p["path"]), todo)):
                have[p["sha256"]] = "".join("01"[int(b)] for b in h)
        f.write_text(json.dumps(have))
    return np.array([[int(b) for b in have[p["sha256"]]] for p in photos], np.float32)


def drop_filed_twice(photos, vectors):
    """Without the pictures filed under two formations (near-equal hash and embedding); (kept, dropped)."""
    h = average_hashes(photos)
    x = np.stack([vectors[p["sha256"]] for p in photos])
    fid = np.array([p["formation_id"] for p in photos])
    bad = np.zeros(len(photos), bool)
    for i in range(len(photos)):
        bits = 64 - h[i] @ h.T - (1 - h[i]) @ (1 - h).T
        bad[i] = bool(((bits <= SAME_BITS) & (fid != fid[i]) & (x @ x[i] >= SAME_SIM)).any())
    return [p for p, b in zip(photos, bad) if not b], [p for p, b in zip(photos, bad) if b]


def design_photos(bundle, left_out=frozenset(), log=print):
    """({'design': photos, 'drawing': photos}) of the formations T-M4a can use."""
    whole = embed.load("whole")
    w, need = classifier(whole, log)
    ids = embed.sample_ids(bundle) - set(left_out)
    photos = [p for p in embed.shortlist([p for p in embed.usable(embed.bundle_photos(bundle))
                                          if p["formation_id"] in ids]) if p["sha256"] in whole]
    prob = kind_probabilities(w, np.stack([whole[p["sha256"]] for p in photos]))
    out = {}
    for k, kind in enumerate(KINDS[:2]):
        chosen = [p for p, q in zip(photos, prob[:, k]) if q >= need[kind]]
        out[kind], dropped = drop_filed_twice(chosen, whole)
        log(f"{kind}: {len(out[kind])} photos of {len({p['formation_id'] for p in out[kind]})} formations "
            f"(of {len(photos)} shortlisted of {len({p['formation_id'] for p in photos})}); "
            f"{len(dropped)} dropped as filed under two formations")
    return out


def formation_vectors(photos, vectors):
    """{formation: unit vector}: mean per photographer, then over photographers."""
    by = defaultdict(lambda: defaultdict(list))
    for p in photos:
        if p["sha256"] in vectors:
            by[p["formation_id"]][p["credit"] or ""].append(vectors[p["sha256"]])
    out = {}
    for fid, credits in by.items():
        v = np.mean([np.mean(vs, 0) for vs in credits.values()], 0)
        out[fid] = v / np.linalg.norm(v)
    return out


# ---------------------------------------------------------------- how often is one kind of pair more alike

def more_often(a, b):
    """P(a random value of a > a random value of b), ties half (the area under the ROC curve)."""
    a, b = np.asarray(a, float), np.sort(np.asarray(b, float))
    return float((np.searchsorted(b, a, "left") + np.searchsorted(b, a, "right")).mean() / (2 * len(b)))


# ---------------------------------------------------------------- check 1: made-up photos

DESIGNS = ("ring_6_discs", "bit_ring", "concentric_rings", "spokes", "pinwheel", "star", "flower", "pictogram")
# standing and flattened crop (BGR), as the fields of the real photos range: green, ripe, rape in flower
CROPS = (((62, 128, 118), (118, 196, 205)), ((50, 105, 70), (110, 170, 140)), ((70, 125, 165), (130, 190, 225)),
         ((40, 190, 205), (60, 140, 130)))


def made_up_photos(fields=8):
    """{(design, field): RGB image}: every design photographed in every field."""
    from PIL import Image
    from benchmark import designs, render
    library = {c["name"]: c for c in designs.library()}
    keep = render.ground_extent, render.STANDING_BGR, render.FLAT_BGR, dict(render.CONDITIONS)
    out = {}
    try:
        render.ground_extent = lambda cond: (9.0, 90.0)          # coarse ground: the photos are shrunk anyway
        for f in range(fields):
            render.STANDING_BGR, render.FLAT_BGR = (np.array(c, float) for c in CROPS[f % len(CROPS)])
            render.CONDITIONS["field"] = dict(keep[3]["typical"], tilt=(5.0, 35.0)[f // 4 % 2], ppm=9.0,
                                              gradient=(0.05, 0.25)[f % 2], clouds=(0, 2)[f // 2 % 2])
            for d in DESIGNS:
                img = render.photo(render.scene(library[d], "field", seed=1000 + f))["image"]
                out[d, f] = Image.fromarray(img[:, :, ::-1])
    finally:
        render.ground_extent, render.STANDING_BGR, render.FLAT_BGR = keep[:3]
        render.CONDITIONS.clear()
        render.CONDITIONS.update(keep[3])
    return out


def check_made_up(view, folder, fields=8, log=print):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / f"{DESIGNS[-1]}_{fields - 1}.png").exists():
        for (d, f), im in made_up_photos(fields).items():
            im.save(folder / f"{d}_{f}.png")
    model, device = embed.load_model()
    vec = {}
    for d in DESIGNS:
        for f in range(fields):
            ims = embed.view_images(folder / f"{d}_{f}.png", view)
            v = embed.embed_images(model, device, ims).mean(0)
            vec[d, f] = v / np.linalg.norm(v)
    design, field = [], []
    for (d, f), v in vec.items():
        design += [v @ vec[d, g] for g in range(fields) if g != f]
        field += [v @ vec[e, f] for e in DESIGNS if e != d]
    other = [v @ vec[e, g] for (d, f), v in vec.items() for (e, g) in vec if e != d and g != f]
    res = {"check": 1, "view": view, "same design more alike than same field": more_often(design, field),
           "same design vs neither": more_often(design, other), "same field vs neither": more_often(field, other),
           "medians": [round(float(np.median(x)), 3) for x in (design, field, other)]}
    log(json.dumps(res))
    return res


# ---------------------------------------------------------------- check 2: two photographers, or two formations

def facts(bundle):
    """{formation: {day, year, doy, crop, country}} for formations dated to the day."""
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    out = {}
    for fid, found, fp, app, ap, crop, country in conn.execute(
            "SELECT id, date_found, date_found_precision, date_appeared, date_appeared_precision, crop, country "
            "FROM formations"):
        day = app if ap == "day" else found if fp == "day" else None
        if day:
            d = date.fromisoformat(day[:10])
            out[fid] = {"day": d, "year": d.year, "doy": d.timetuple().tm_yday, "crop": crop, "country": country}
    conn.close()
    return out


def check_photographers(photos, vectors, info, group_of, log=print, view=""):
    """Same formation by two photographers, against two formations (14 days) by one photographer.

    Each formation, and each pair of formations, counts once: the mean over its photo pairs.
    """
    named = [p for p in photos if p["credit"] and p["sha256"] in vectors and p["formation_id"] in info]
    x = np.stack([vectors[p["sha256"]] for p in named])
    by_f, by_c = defaultdict(list), defaultdict(lambda: defaultdict(list))
    for i, p in enumerate(named):
        by_f[p["formation_id"]].append(i)
        by_c[p["credit"]][p["formation_id"]].append(i)
    same = []
    for ids in by_f.values():
        s = [x[i] @ x[j] for a, i in enumerate(ids) for j in ids[a + 1:] if named[i]["credit"] != named[j]["credit"]]
        if s:
            same.append(np.mean(s))
    other = []
    for fs in by_c.values():
        fids = sorted(fs)
        for a, f in enumerate(fids):
            for g in fids[a + 1:]:
                if group_of[f] != group_of[g] and abs((info[f]["day"] - info[g]["day"]).days) <= 14:
                    other.append((x[fs[f]] @ x[fs[g]].T).mean())
    res = {"check": 2, "view": view, "same formation more alike": more_often(same, other), "formations": len(same),
           "photographer pairs": len(other), "photographers": len(by_c),
           "medians": [round(float(np.median(v)), 3) for v in (same, other)]}
    log(json.dumps(res))
    return res


# ---------------------------------------------------------------- check 3: drawings against circumstances

def ranks(v):
    from scipy.stats import rankdata
    r = rankdata(v)
    return (r - r.mean()) / r.std()


def explained(y, columns):
    """R squared of y on the columns and a constant."""
    a = np.column_stack([np.ones(len(y)), *columns])
    return 1 - ((y - a @ np.linalg.lstsq(a, y, rcond=None)[0]) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def check_drawings(photos, drawings, vectors, whole, corners, info, group_of, log=print, view=""):
    """What explains two formations' photo similarity: their drawings', or the circumstances?"""
    v, c, d = formation_vectors(photos, vectors), formation_vectors(photos, corners), formation_vectors(drawings, whole)
    credits = defaultdict(set)
    for p in photos:
        if p["credit"]:
            credits[p["formation_id"]].add(p["credit"])
    ids = sorted(f for f in v if f in d and f in c and f in info)
    seen, one = set(), []
    for f in ids:                                    # one formation per split group
        if group_of[f] not in seen:
            seen.add(group_of[f])
            one.append(f)
    ids = one
    i, j = np.triu_indices(len(ids), 1)
    V, C, D = (np.stack([m[f] for f in ids]) for m in (v, c, d))
    photo, corner, drawing = ((M[i] * M[j]).sum(1) for M in (V, C, D))
    q = [info[f] for f in ids]
    circumstances = [ranks(corner),
                     np.array([bool(credits[ids[a]] & credits[ids[b]]) for a, b in zip(i, j)], float),
                     ranks(np.array([abs(q[a]["doy"] - q[b]["doy"]) for a, b in zip(i, j)])),
                     np.array([bool(q[a]["crop"]) and q[a]["crop"] == q[b]["crop"] for a, b in zip(i, j)], float),
                     np.array([q[a]["year"] == q[b]["year"] for a, b in zip(i, j)], float)]
    names = [k for k, x in zip(("corners", "photographer", "season", "crop", "year"), circumstances) if x.std() > 0]
    circumstances = [x for x in circumstances if x.std() > 0]
    y, dr = ranks(photo), ranks(drawing)
    full = explained(y, circumstances + [dr])
    adds_drawing, adds_circ = full - explained(y, circumstances), full - explained(y, [dr])
    own = V @ D.T                                    # does a formation's photo pick out its own drawing?
    picks = float(np.mean([(own[k, k] > np.delete(own[k], k)).mean() for k in range(len(ids))]))
    # interval: resample formations
    rng, boot = np.random.default_rng(SEED), []
    for _ in range(200):
        w = np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids))
        keep = np.repeat(np.arange(len(i)), w[i] * w[j])
        if len(keep) > PAIRS:
            keep = rng.choice(keep, PAIRS, replace=False)
        cs = [x[keep] for x in circumstances]
        f2 = explained(y[keep], cs + [dr[keep]])
        boot.append((f2 - explained(y[keep], cs)) - (f2 - explained(y[keep], [dr[keep]])))
    res = {"check": 3, "view": view, "formations": len(ids), "pairs": len(y),
           "drawings add": adds_drawing, "circumstances add": adds_circ,
           "difference, 95%": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
           "correlation with drawings": float((y * dr).mean()), "with corners": float((y * circumstances[0]).mean()),
           "own drawing picked over another": picks}
    # added after the checks were read: what each circumstance adds, and the drawings' share without the corners
    res["each adds"] = {k: round(full - explained(y, [x for m, x in enumerate(circumstances) if m != n] + [dr]), 4)
                        for n, k in enumerate(names)}
    rest = [x for k, x in zip(names, circumstances) if k != "corners"]
    both = explained(y, rest + [dr])
    res["without corners"] = {"drawings add": both - explained(y, rest), "circumstances add": both - explained(y, [dr])}
    log(json.dumps(res))
    return res


# ---------------------------------------------------------------- what the circumstances alone would give

def check_circumstances(bundle, photos, corners, left_out, draws=series.DRAWS, log=print):
    """Added after the checks: T-M4a's sums on the corners alone, and who photographed the close pairs.

    The corners hold field, light and camera and hardly any design, so what this counts is not a series.
    """
    v = formation_vectors(photos, corners)
    rows, _ = series.sample(bundle, set(v), left_out)
    res = series.test(rows, {f: x.tolist() for f, x in v.items()}, draws=draws)
    credits = defaultdict(set)
    for p in photos:
        if p["credit"]:
            credits[p["formation_id"]].add(p["credit"])
    close = set(series.close_pairs(rows))
    shared = {True: [], False: []}
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = rows[i], rows[j]
            if (a["day"].year, a["country"]) == (b["day"].year, b["country"]) and credits[a["id"]] and credits[b["id"]]:
                shared[(i, j) in close].append(bool(credits[a["id"]] & credits[b["id"]]))
    res["close pairs sharing a photographer"] = float(np.mean(shared[True]))
    res["other pairs of the same year and country"] = float(np.mean(shared[False]))
    log(json.dumps(res))
    return res


# ---------------------------------------------------------------- command line

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bundle", type=Path)
    ap.add_argument("what", choices=["label-photos", "kinds", "embed", "made-up", "real", "circumstances"])
    ap.add_argument("--view", choices=sorted(embed.VIEWS), default="whole")
    ap.add_argument("--scope", type=Path, help="CSV of records that are not crop formations")
    a = ap.parse_args()
    embed.require_explore(a.bundle)
    left_out = series.ids_in(a.scope or a.bundle / "scope.csv") | series.ids_in(series.DISAGREEMENTS)
    if a.what == "label-photos":
        with LABELS.open(newline="") as f:
            wanted = {r["sha256"] for r in csv.DictReader(f)}
        embed.compute([p for p in embed.bundle_photos(a.bundle) if p["sha256"] in wanted], "whole")
        return
    if a.what == "made-up":
        check_made_up(a.view, embed.OUT / "made-up")
        return
    chosen = design_photos(a.bundle, left_out)
    if a.what == "embed":
        embed.compute(chosen["design"] + chosen["drawing"], a.view)
    elif a.what == "circumstances":
        check_circumstances(a.bundle, chosen["design"], embed.load("corners"), left_out)
    elif a.what == "real":
        info = facts(a.bundle)
        with (a.bundle / "groups.csv").open(newline="") as f:
            group_of = {r["formation_id"]: r["group_key"] for r in csv.DictReader(f)}
        vectors, corners = embed.load(a.view), embed.load("corners")
        check_photographers(chosen["design"], vectors, info, group_of, view=a.view)
        if a.view != "corners":
            check_drawings(chosen["design"], chosen["drawing"], vectors, embed.load("whole"), corners, info,
                           group_of, view=a.view)


if __name__ == "__main__":
    main()
