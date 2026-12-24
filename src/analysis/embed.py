"""Image embeddings of the cached photos (docs/analysis.md, T-M4a). Exploration bundle only.

    PY=~/research/crop-circles-env/bin/python        # needs torch, transformers, numpy, Pillow
    $PY src/analysis/embed.py data/analysis/explore --view whole [--limit 500]

Model: DINOv2-base (Meta, Apache 2.0), huggingface.co/facebook/dinov2-base at a pinned
revision, weights checked by sha256, read from the local Hugging Face cache (never fetched
here). An embedding is the model's image token (768 numbers) scaled to length 1, so the
similarity of two photos is the dot product of theirs. Run at half precision (float16).

Views of a photo, each embedded separately:
  whole    the whole photo, padded to a square with its mean colour (nothing cropped or stretched)
  grey     the same without colour
  corners  the four corners only, a quarter of the width and height each (at 112 pixels), their
           embeddings averaged: mostly field, hedge and light, hardly any design. A control, not a measure
  sharp    whole, at 448 pixels instead of 224
Two more are for drawings only (ink_only):
  plain    only the ink, black on white: background, colour and captions removed, cropped to the
           design, at 448 pixels
  turned   plain at 224 pixels, turned by 0, 45, ... 315 degrees, the eight embeddings averaged

Results go to the private cache (<cache>/embeddings/<revision>/<view>.npz: sha256 of each photo
file and its vector), and only missing photos are computed. The bundle must be the exploration
split: embedding a holdout photo needs James's approval first (docs/analysis.md, Sealed holdout).
"""

import argparse
import hashlib
import json
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "ingest"))
sys.path.insert(0, str(SRC / "geometry"))

import photo_fetch  # noqa: E402
import pick  # noqa: E402

MODEL = "facebook/dinov2-base"
REVISION = "f9e44c814b77203eaa57a6bdbbd535f21ede1415"
WEIGHTS_SHA256 = "d73036b56966966d07975d696bde331762f37297e2f095de8cea0040c3aa0841"
OUT = photo_fetch.CACHE_ROOT / "embeddings" / REVISION[:8]
VIEWS = {"whole": 224, "grey": 224, "corners": 112, "sharp": 448, "plain": 448, "turned": 224}
MAX_PRECISION_M = 5000     # as T-C1
PER_FORMATION = 12         # photos embedded per formation
MIN_SIDE = 200             # pixels on the shorter side
MAX_BORDER, MAX_INK = 25, 60      # of 255: a drawing's border and ink may stray this far from one colour
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def require_explore(bundle):
    side = json.loads((Path(bundle) / "MANIFEST.json").read_text()).get("split")
    if side != "explore":
        sys.exit(f"refusing: {bundle} is the {side} split; only exploration photos may be embedded")


def bundle_photos(bundle, manifest=None):
    """One dict per (formation, distinct photo file) of an exploration bundle, with its cached file."""
    require_explore(bundle)
    manifest = photo_fetch.read_manifest() if manifest is None else manifest
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    rows = conn.execute("SELECT formation_id, source, photo_url, how, credit FROM photos "
                        "ORDER BY formation_id, photo_url").fetchall()
    conn.close()
    out, listed = {}, {}
    for fid, source, url, how, credit in rows:
        rec = manifest.get(url)
        if not rec or rec.get("outcome") != "ok":
            continue
        sha = rec["sha256"]
        listed.setdefault(sha, set()).add(fid)
        p = out.setdefault((fid, sha), {"formation_id": fid, "sha256": sha, "source": source, "url": url,
                                        "how": how, "credit": None, "width": rec.get("width") or 0,
                                        "height": rec.get("height") or 0,
                                        "path": str(photo_fetch.DIR / rec["path"])})
        p["credit"] = p["credit"] or credit
    for p in out.values():
        p["formations"] = len(listed[p["sha256"]])     # the same file listed for several formations
    return list(out.values())


def usable(photos, min_side=MIN_SIDE):
    """Photos large enough to show a design and listed for one formation only (not a stock picture)."""
    return [p for p in photos if p["formations"] == 1 and min(p["width"], p["height"]) >= min_side]


def sample_ids(bundle):
    """Formations T-M4a can use: a date to the day and a location to MAX_PRECISION_M."""
    conn = sqlite3.connect(Path(bundle) / "index.sqlite")
    ids = {r[0] for r in conn.execute(
        "SELECT id FROM formations WHERE (date_found_precision = 'day' OR date_appeared_precision = 'day') "
        "AND lat IS NOT NULL AND location_precision_m <= ?", (MAX_PRECISION_M,))}
    conn.close()
    return ids


def shortlist(photos, per_formation=PER_FORMATION):
    """At most per_formation photos of each formation: photographers in turn, each one's best first.

    Best is pick.py's score from the filename, credit and size alone (overhead words up, ground
    words and thumbnails down); nothing in the picture is looked at.
    """
    by = {}
    for p in photos:
        cues = pick.name_cues(p["url"], p["credit"] or "")
        rank = -pick.score(cues, None, p["width"], p["height"], 1)[1]
        by.setdefault(p["formation_id"], {}).setdefault(p["credit"] or "", []).append((rank, p["sha256"], p))
    out = []
    for fid in sorted(by):
        turns = []
        for credit, items in by[fid].items():
            items.sort(key=lambda t: t[:2])
            turns += [(i, rank, sha, p) for i, (rank, sha, p) in enumerate(items)]
        turns.sort(key=lambda t: t[:3])
        out += [p for *_, p in turns[:per_formation]]
    return out


def ink(im):
    """(ink 0..1, border unevenness, ink unevenness) of a drawing.

    Ink is the distance from the median border colour, scaled so that a pale grey drawing and a black one
    come out alike. The unevennesses are how far the border's and the ink's own colours stray from their
    medians (upper quartile, 0 to 255): high for a photographed sketch, and for many-coloured artwork.
    """
    import numpy as np
    from PIL import Image
    im = im.convert("RGB")
    im.thumbnail((900, 900), Image.BICUBIC)
    a = np.asarray(im, np.float32)
    b = max(2, min(a.shape[:2]) // 50)
    edge = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    paper = np.median(edge, 0)
    d = np.abs(a - paper).max(2)
    top = np.percentile(d[d > 20], 75) if (d > 20).mean() > 0.002 else 255.0
    out = np.clip((d / top - 0.25) / 0.4, 0, 1)
    on = a[out > 0.9]
    uneven = np.percentile(np.abs(on - np.median(on, 0)).max(1), 75) if len(on) else 255.0
    return out, float(np.percentile(np.abs(edge - paper).max(1), 75)), float(uneven)


def plain_drawing(path):
    """Whether a drawing has an even background and one ink colour, so that ink() finds its design."""
    from PIL import Image
    _, border, uneven = ink(Image.open(path))
    return border <= MAX_BORDER and uneven <= MAX_INK


def ink_only(im, size):
    """A drawing as black ink on white: background, colour, captions, logos and frames removed, cropped.

    Removed: marks under 6% of the height wholly in the top or bottom 14% (captions); marks under 14%
    wholly in a corner (outer 22% both ways: logos); flat lines across 70% of the width; and rectangles
    round the whole drawing (thin, over 85% of both sides, with ink at their corners).
    """
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    v, _, _ = ink(im)
    marks, _ = ndimage.label(v > 0.3, structure=np.ones((3, 3)))
    h, w = v.shape
    for k, (ys, xs) in enumerate(ndimage.find_objects(marks), 1):
        mine = marks[ys, xs] == k
        mh, mw = mine.shape
        end = ys.stop < 0.14 * h or ys.start > 0.86 * h
        corner = (ys.stop < 0.22 * h or ys.start > 0.78 * h) and (xs.stop < 0.22 * w or xs.start > 0.78 * w)
        c = max(2, min(mh, mw) // 50)
        frame = (mh > 0.85 * h and mw > 0.85 * w and mine.mean() < 0.06
                 and all(q.any() for q in (mine[:c, :c], mine[:c, -c:], mine[-c:, :c], mine[-c:, -c:])))
        if (mh < 0.06 * h and end) or (max(mh, mw) < 0.14 * h and corner) or (mw > 0.7 * w and mh < 0.03 * h) or frame:
            v[ys, xs][mine] = 0
    ys, xs = np.where(v > 0.3)
    if len(ys):
        v = v[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    out = Image.fromarray(np.uint8(255 * (1 - v)))
    k = int(size * 0.9) / max(out.size)
    out = out.resize((max(1, round(out.width * k)), max(1, round(out.height * k))), Image.BICUBIC)
    square = Image.new("L", (size, size), 255)
    square.paste(out, ((size - out.width) // 2, (size - out.height) // 2))
    return square.convert("RGB")


def view_images(path, view):
    """The square RGB images (as Pillow images) a view of one photo is made of."""
    from PIL import Image, ImageStat
    size = VIEWS[view]
    im = Image.open(path)
    if view == "plain":
        return [ink_only(im, size)]
    if view == "turned":
        big = ink_only(im, size * 2)
        return [big.rotate(t, Image.BICUBIC, fillcolor=(255, 255, 255)).resize((size, size), Image.BICUBIC)
                for t in range(0, 360, 45)]
    im.draft("RGB", (size * (4 if view == "corners" else 1),) * 2)     # decode JPEGs near the size needed
    im = im.convert("RGB")
    if view == "grey":
        im = im.convert("L").convert("RGB")
    if view == "corners":
        w, h = im.size
        cw, ch = max(1, w // 4), max(1, h // 4)
        return [im.crop((x, y, x + cw, y + ch)).resize((size, size), Image.BICUBIC)
                for x in (0, w - cw) for y in (0, h - ch)]
    mean = tuple(int(v) for v in ImageStat.Stat(im).mean)
    im.thumbnail((size, size), Image.BICUBIC)
    square = Image.new("RGB", (size, size), mean)
    square.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    return [square]


def load_model():
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModel
    folder = Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True,
                                    allow_patterns=["config.json", "model.safetensors", "preprocessor_config.json"]))
    digest = hashlib.sha256((folder / "model.safetensors").read_bytes()).hexdigest()
    if digest != WEIGHTS_SHA256:
        sys.exit(f"refusing: {MODEL} weights have sha256 {digest}, not the pinned {WEIGHTS_SHA256}")
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    return AutoModel.from_pretrained(folder, dtype=torch.float16).eval().to(device), device


def embed_images(model, device, images):
    """[len(images), 768] float32, each row of length 1."""
    import numpy as np
    import torch
    x = np.stack([np.asarray(im, dtype=np.float32) for im in images]) / 255
    x = (x - np.array(MEAN, np.float32)) / np.array(STD, np.float32)
    with torch.inference_mode():
        y = model(pixel_values=torch.from_numpy(x).permute(0, 3, 1, 2).to(device, torch.float16)).last_hidden_state[:, 0]
        return torch.nn.functional.normalize(y.float(), dim=1).cpu().numpy()


def load(view, folder=OUT):
    """{sha256: vector} computed so far for a view."""
    import numpy as np
    p = Path(folder) / f"{view}.npz"
    if not p.exists():
        return {}
    z = np.load(p)
    return dict(zip(z["sha256"].tolist(), z["vectors"]))


def save(vectors, view, folder=OUT):
    import numpy as np
    Path(folder).mkdir(parents=True, exist_ok=True)
    keys = sorted(vectors)
    np.savez(Path(folder) / f"{view}.npz", sha256=np.array(keys), vectors=np.stack([vectors[k] for k in keys]))


def compute(photos, view, folder=OUT, batch=32, log=print):
    """Embed the photos ({sha256, path} dicts) a view lacks; returns every vector of the view."""
    import numpy as np
    have = load(view, folder)
    todo = sorted({p["sha256"]: p["path"] for p in photos if p["sha256"] not in have}.items())
    if not todo:
        return have
    model, device = load_model()

    def read(item):
        try:
            return item[0], view_images(item[1], view)
        except (OSError, ValueError) as e:
            return item[0], type(e).__name__

    bad = 0
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(todo), batch):
            got = list(pool.map(read, todo[i:i + batch]))
            bad += sum(isinstance(ims, str) for _, ims in got)
            got = [(s, ims) for s, ims in got if not isinstance(ims, str)]
            if got:
                vec = embed_images(model, device, [im for _, ims in got for im in ims])
                k = len(got[0][1])
                vec = vec.reshape(len(got), k, -1).mean(1)
                vec /= np.linalg.norm(vec, axis=1, keepdims=True)
                have.update((s, v) for (s, _), v in zip(got, vec))
            if (i // batch) % 50 == 49:
                save(have, view, folder)
                log(f"{view}: {i + batch}/{len(todo)}", flush=True)
    save(have, view, folder)
    log(f"{view}: {len(have)} photos embedded, {bad} unreadable -> {folder}")
    return have


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bundle", type=Path)
    ap.add_argument("--view", choices=sorted(VIEWS), default="whole")
    ap.add_argument("--limit", type=int, help="only the first N photos (to time it)")
    a = ap.parse_args()
    ids = sample_ids(a.bundle)
    photos = shortlist([p for p in usable(bundle_photos(a.bundle)) if p["formation_id"] in ids])
    compute(photos[:a.limit] if a.limit else photos, a.view)


if __name__ == "__main__":
    main()
