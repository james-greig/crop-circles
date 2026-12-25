"""T-M4a on drawings: do embeddings of the plain drawings follow the design, or the illustrator?

    PY=~/research/crop-circles-env/bin/python
    $PY src/analysis/drawing_checks.py <explore bundle> embed --view plain     # and turned
    $PY src/analysis/drawing_checks.py <explore bundle> checks --view plain    # checks 1 to 4
    $PY src/analysis/drawing_checks.py <explore bundle> test                   # T-M4a, only after the checks
    $PY src/analysis/drawing_checks.py <explore bundle> pairs --out <folder>   # sheets of the alike close pairs

Definitions, checks and pass marks were fixed in docs/analysis.md (T-M4a on drawings) before any
similarity between two drawings was computed. Exploration bundle only (embed.require_explore).
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))

from analysis import embed, embed_checks as ec, series  # noqa: E402

VIEWS = ("plain", "turned", "sharp")       # in this order: the first that passes is the one proposed
HANDS = (("zugelder", "cropcirclecenter"), ("cropcirclecenter", "cropcirclecenter"),
         ("maya48", "maya48"), ("solarstar48", "maya48"))


def hand(credit):
    """Who drew it: the credit in lower case, with one illustrator's or archive's several credits joined."""
    c = re.sub(r"[^a-z0-9.]+", " ", (credit or "").lower()).strip()
    return next((name for key, name in HANDS if key in c), c)


def drawings(bundle, left_out, log=print):
    """The drawings used: classified as drawings, with an even background and one ink colour. 'credit' is the hand."""
    chosen = ec.design_photos(bundle, left_out, log)
    f = embed.OUT / "plain_drawing.json"
    known = json.loads(f.read_text()) if f.exists() else {}
    todo = [p for p in chosen["drawing"] if p["sha256"] not in known]
    if todo:
        with ThreadPoolExecutor(4) as pool:
            known.update(zip([p["sha256"] for p in todo], pool.map(lambda p: embed.plain_drawing(p["path"]), todo)))
        f.write_text(json.dumps(known))
    out = [dict(p, credit=hand(p["credit"])) for p in chosen["drawing"] if known[p["sha256"]]]
    log(f"plain drawings: {len(out)} of {len(chosen['drawing'])}, {len({p['formation_id'] for p in out})} formations")
    return out, chosen["design"]


# ---------------------------------------------------------------- check 1: made-up drawings

def made_up_drawings(size=600):
    """{(design, style): image}: 8 designs, each drawn in 8 styles like those of the archives."""
    import cv2
    from PIL import Image
    from benchmark import designs, render
    library = {c["name"]: c for c in designs.library()}
    out = {}
    for d in ec.DESIGNS:
        m = render.paint_design(library[d]["design"]["shapes"], 8.0, 45.0).astype(np.uint8)
        for s in range(8):
            rng = np.random.default_rng(100 + s)
            n = m.shape[0]
            turn = cv2.getRotationMatrix2D((n / 2, n / 2), 40.0 * s, (1.0, 0.8, 0.95, 1.1, 1.0, 0.9, 0.7, 0.85)[s])
            v = cv2.warpAffine(m * 255, turn, (n, n), flags=cv2.INTER_LINEAR)
            v = cv2.resize(v, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
            if s == 5:                                          # outlines only
                e = cv2.morphologyEx((v[..., 0] > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
                v = e.astype(np.float32)[..., None]
            paper = np.full((size, size, 3), 255.0, np.float32)
            if s == 1:                                          # grey on a pale gradient
                paper *= np.linspace(1.0, 0.85, size)[:, None, None]
            if s == 4:
                paper[:] = 0
            if s == 7:                                          # pencil on paper
                paper = paper * 0.93 + rng.normal(0, 5, paper.shape)
            colour = np.array([(0, 0, 0), (80, 80, 85), (195, 195, 195), (0, 150, 20), (255, 255, 255), (0, 0, 0),
                               (0, 0, 0), (70, 70, 130)][s], np.float32)
            img = np.ascontiguousarray(np.clip(paper * (1 - v) + colour * v, 0, 255).astype(np.uint8))
            if s == 1:
                cv2.putText(img, "archive.com", (size - 130, size - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 40, 30), 1)
            if s == 2:
                cv2.rectangle(img, (2, 2), (size - 3, size - 3), (170, 170, 170), 1)
                cv2.putText(img, "PRELIMINARY DIAGRAM", (12, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (90, 90, 90), 1)
            if s == 6:
                cv2.line(img, (30, 60), (30, size - 60), (0, 0, 0), 1)
                cv2.putText(img, "60 m", (36, size // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
                cv2.putText(img, "Drawn from the air", (180, size - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
            out[d, s] = Image.fromarray(img)
    return out


def check_made_up(view, log=print):
    folder = embed.OUT / "made-up-drawings"
    folder.mkdir(parents=True, exist_ok=True)
    pictures = made_up_drawings()
    model, device = embed.load_model()
    vec = {}
    for (d, s), im in pictures.items():
        im.save(folder / f"{d}_{s}.png")
        v = embed.embed_images(model, device, embed.view_images(folder / f"{d}_{s}.png", view)).mean(0)
        vec[d, s] = v / np.linalg.norm(v)
    design = [v @ vec[d, t] for (d, s), v in vec.items() for t in range(8) if t != s]
    style = [v @ vec[e, s] for (d, s), v in vec.items() for e in ec.DESIGNS if e != d]
    res = {"check": 1, "view": view, "same design more alike than same style": ec.more_often(design, style),
           "medians": [round(float(np.median(x)), 3) for x in (design, style)]}
    log(json.dumps(res))
    return res


# ---------------------------------------------------------------- checks 2 to 4 and the test

def not_copies(draws, whole):
    """One drawing of each picture within a formation: near-equal copies under two hands count as one."""
    by = defaultdict(list)
    hashes = dict(zip([p["sha256"] for p in draws], ec.average_hashes(draws)))
    for p in draws:
        if not any(np.abs(hashes[p["sha256"]] - hashes[q["sha256"]]).sum() <= ec.SAME_BITS
                   and whole[p["sha256"]] @ whole[q["sha256"]] >= ec.SAME_SIM for q in by[p["formation_id"]]):
            by[p["formation_id"]].append(p)
    return [p for ps in by.values() for p in ps]


def t_m4a(bundle, vectors, left_out, hands=None, countries=None, apart_km=None, **settings):
    """series.test on {formation: vector}.

    hands: shuffle only among formations drawn by the same hand too. apart_km: leave out close pairs nearer
    than this, which could be one formation recorded twice.
    """
    rows, _ = series.sample(bundle, set(vectors), left_out)
    if countries:
        rows = [r for r in rows if r["country"] in countries]
    if hands:
        settings["strata"] = [(r["day"].year, r["country"], hands[r["id"]]) for r in rows]
    if apart_km:
        alike, _ = series.alike_matrix([vectors[r["id"]].tolist() for r in rows])
        pairs = [(i, j) for i, j in series.close_pairs(rows) if series.distance_km(
            rows[i]["lat"], rows[i]["lon"], rows[j]["lat"], rows[j]["lon"]) >= apart_km]
        return series.shuffle_test(rows, pairs, alike, settings.get("draws", series.DRAWS))
    return series.test(rows, {r["id"]: vectors[r["id"]].tolist() for r in rows}, **settings)


def main_hand(draws):
    """{formation: the hand with most of its drawings (ties: first by name)}."""
    by = defaultdict(lambda: defaultdict(int))
    for p in draws:
        by[p["formation_id"]][p["credit"]] += 1
    return {f: min(c, key=lambda h: (-c[h], h)) for f, c in by.items()}


def checks(bundle, view, left_out, log=print):
    draws, photos = drawings(bundle, left_out, log)
    whole, corners, vectors = embed.load("whole"), embed.load("corners"), embed.load(view)
    info = ec.facts(bundle)
    group_of = {r["formation_id"]: r["group_key"] for r in ec.read_csv(bundle / "groups.csv")}
    one = check_made_up(view, log)["same design more alike than same style"]
    two = ec.check_photographers(not_copies(draws, whole), vectors, info, group_of, log, view)["same formation more alike"]
    three = ec.check_drawings(draws, photos, vectors, embed.load("grey"), corners, info, group_of, log, view)
    control = t_m4a(bundle, ec.formation_vectors(draws, corners), left_out)
    log("style control (corners): " + json.dumps(control))
    passed = [one >= ec.PASS, two >= ec.PASS, three["drawings add"] > three["circumstances add"],
              control["ratio"] < series.EFFECT and control["p"] > 0.05]
    log(f"{view}: checks 1 to 4 passed {passed}")
    return all(passed)


def test(bundle, view, left_out, log=print):
    draws, _ = drawings(bundle, left_out, log)
    hands = main_hand(draws)
    vec = {v: ec.formation_vectors(draws, embed.load(v)) for v in VIEWS}
    own = vec[view]
    runs = [(f"primary: {view}", own, {})] + [(f"view {v}", vec[v], {}) for v in VIEWS if v != view]
    runs += [("shuffled within the same hand too", own, {"hands": hands}),
             ("without pairs under 5 km apart", own, {"apart_km": 5.0}), ("Great Britain only", own, {"countries": {"GB"}}),
             ("top 2.5%", own, {"share": 0.025}), ("top 10%", own, {"share": 0.10}), ("7 days", own, {"days": 7}),
             ("28 days", own, {"days": 28}), ("50 km", own, {"km": 50.0})]
    with ProcessPoolExecutor(4) as pool:
        jobs = [(name, pool.submit(t_m4a, bundle, v, left_out,
                                   draws=series.DRAWS if name.startswith("primary") else 2000, **kw)) for name, v, kw in runs]
        for name, job in jobs:
            log(f"{name}: " + json.dumps(job.result()))


def pair_sheets(bundle, view, left_out, out, log=print):
    """Every alike close pair side by side, to find one picture or one formation filed twice."""
    from PIL import Image, ImageDraw
    draws, _ = drawings(bundle, left_out, log)
    v = ec.formation_vectors(draws, embed.load(view))
    rows, _ = series.sample(bundle, set(v), left_out)
    alike, _ = series.alike_matrix([v[r["id"]].tolist() for r in rows])
    first = {}
    for p in draws:
        first.setdefault(p["formation_id"], p["path"])
    pairs = [(rows[i], rows[j]) for i, j in series.close_pairs(rows) if alike[i * len(rows) + j]]
    out.mkdir(parents=True, exist_ok=True)
    for s in range(0, len(pairs), 40):
        im = Image.new("RGB", (8 * 230, 5 * 135), "grey")
        g = ImageDraw.Draw(im)
        for k, (a, b) in enumerate(pairs[s:s + 40]):
            x, y = k % 8 * 230, k // 8 * 135
            for q, r in enumerate((a, b)):
                t = Image.open(first[r["id"]]).convert("RGB")
                t.thumbnail((110, 110))
                im.paste(t, (x + 112 * q, y + 14))
            km = series.distance_km(a["lat"], a["lon"], b["lat"], b["lon"])
            g.text((x + 2, y), f"{s + k} {a['id'][3:]} {b['id'][8:]} {abs((a['day'] - b['day']).days)}d {km:.0f}km", fill="yellow")
        im.save(out / f"pairs_{s // 40}.png")
    log(f"{len(pairs)} pairs -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bundle", type=Path)
    ap.add_argument("what", choices=["count", "embed", "checks", "test", "pairs"])
    ap.add_argument("--view", choices=VIEWS, default="plain")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    embed.require_explore(a.bundle)
    left_out = series.ids_in(a.bundle / "scope.csv") | series.ids_in(series.DISAGREEMENTS)
    if a.what == "count":
        draws, _ = drawings(a.bundle, left_out)
        rows, out = series.sample(a.bundle, {p["formation_id"] for p in draws}, left_out)
        print(len(rows), "groups;", out, len(series.close_pairs(rows)), "close pairs")
    elif a.what == "embed":
        embed.compute(drawings(a.bundle, left_out)[0], a.view)
    elif a.what == "checks":
        checks(a.bundle, a.view, left_out)
    elif a.what == "test":
        test(a.bundle, a.view, left_out)
    else:
        pair_sheets(a.bundle, a.view, left_out, a.out)


if __name__ == "__main__":
    main()
