"""Pick the photo to trace for each formation (vectorisation step 1).

    python3 src/geometry/pick.py rank      # score every fetched photo -> data/geometry/photo_candidates.csv
    python3 src/geometry/pick.py review    # local page at http://127.0.0.1:8765 to confirm picks
    python3 src/geometry/pick.py review --holdout   # holdout formations too (see below)
    # in review, /?f=<formation id> reopens one formation to correct its pick
    python3 src/geometry/pick.py status

Tracing wants a near-vertical aerial photo, as large as possible. Each
fetched photo (src/ingest/photo_fetch.py) is scored from:
  - its filename and credit: Temporary Temples marks overhead shots "OH";
    DJI and drone names, and drone and aerial photographers' credits, mean
    aerial; "ground", "gs" mean a ground shot; "tn_", "sm", "-768x512"
    mean a thumbnail or a resized copy; "pano" a panorama (usually oblique);
  - its pixels, from a 24 x 24 copy made with macOS `sips` (skipped where
    sips is missing): sky or a horizon in the top rows means an oblique or
    ground shot; few colours, mostly white, means a drawing;
  - its size: the shorter side in pixels;
  - whether the same image is listed for several formations (a stock
    picture, not a photo of this one).
Near-copies within a formation (the same picture at two sizes, by a 64-bit
average hash) are collapsed to the largest.

Drawings (GEOM, diagram, sketch, plan, geometry, or drawing-like pixels) are
ranked separately, as a reference: they are reconstructions, idealised by
whoever drew them, so tracing them would make layouts look more accurate
than they are. The photo is what gets traced.

A person confirms every pick (docs/vectorisation.md): `review` shows each
formation's candidates, best first, and appends the decision to
data/geometry/photo_picks.csv (the latest row per formation counts). Photos
are served only to this computer (127.0.0.1) from the private cache.

Review shows exploration formations only, unless --holdout is given:
looking at holdout designs before the confirmatory tests run weakens the
seal (docs/analysis.md, Sealed holdout).
"""

import argparse
import csv
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "ingest"))
import photo_fetch  # noqa: E402

PHOTOS_CSV = REPO / "data" / "index" / "photos.csv"
FORMATIONS_CSV = REPO / "data" / "index" / "formations.csv"
SPLIT_CSV = REPO / "data" / "analysis" / "split.csv"
GEOMETRY = REPO / "data" / "geometry"
CANDIDATES = GEOMETRY / "photo_candidates.csv"
PICKS = GEOMETRY / "photo_picks.csv"
PIXELS = photo_fetch.DIR / "pixels.jsonl"     # pixel statistics, by sha256 of the photo

CAND_FIELDS = ["formation_id", "role", "rank", "photo_url", "kind", "width", "height", "score", "why"]
PICK_FIELDS = ["formation_id", "verdict", "photo_url", "diagram_url", "note", "reviewed_at"]
VERDICTS = ("picked", "none_usable")

GRID = 24                  # pixel statistics are taken on a GRID x GRID copy
SHARED_LIMIT = 3           # the same image for this many formations or more is a stock picture
NEAR_COPY_BITS = 6         # average-hash distance at or under this is the same picture
TOP_N = 12                 # candidates kept per formation and role

# filename words (split on anything not a letter) -> what they say about the photo
WORDS = {
    "overhead": {"oh", "overhead", "vertical", "aerial", "air", "sat", "satellite", "birdseye"},
    "drone": {"dji", "drone", "mavic", "phantom", "uav", "kite", "pole", "gyro", "heli", "helicopter"},
    "ground": {"ground", "gs", "floor", "lay", "lays", "stalk", "stalks", "node", "nodes", "sample", "samples"},
    "thumb": {"tn", "sm", "small", "thumb", "thumbnail", "thumbs", "mini", "icon"},
    "pano": {"pano", "panorama"},
    "diagram": {"geom", "geometry", "diagram", "diag", "sketch", "plan", "drawing", "drawn", "draw",
                "schematic", "construction", "reconstruction"},
}
AERIAL_CREDIT = re.compile(r"drone|flyer|gyro|aerial|heli|\bair\b|skies|sky", re.I)
RESIZED = re.compile(r"-\d{2,4}x\d{2,4}$")     # WordPress copies: name-768x512.jpg


# ---------------------------------------------------------------- filename and credit

def name_words(url):
    stem = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1])
    stem = re.sub(r"\.\w+$", "", stem)
    words = set(re.findall(r"[a-z]+", stem.lower()))
    # camelCase and letter-digit runs: "Honeystreet4diagram", "tn_P6130083", "uk2003be2sm"
    words |= {w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", stem)}
    for w in list(words):          # run-together words: "Honeystreet4diagram" -> diagram
        for key in ("diagram", "sketch", "geom", "drone", "aerial", "thumb", "pano"):
            if key in w and w != key:
                words.add(key)
    if re.fullmatch(r"[a-z]{2}\d{2,4}[a-z]{2}\d*sm\d*", stem.lower()):   # Lucy Pringle thumbnails: uk00bxsm
        words.add("sm")
    return words, bool(RESIZED.search(stem))


def name_cues(url, credit=""):
    """{cue: True} from the filename and credit: overhead, drone, ground, thumb, pano, diagram, resized."""
    words, resized = name_words(url)
    cues = {k for k, ws in WORDS.items() if words & ws}
    if resized:
        cues.add("resized")
    if credit and AERIAL_CREDIT.search(credit):
        cues.add("drone")
    return cues


# ---------------------------------------------------------------- pixels

def read_bmp(data):
    """(width, height, [rows of (r, g, b)], top row first) from an uncompressed 24- or 32-bit BMP."""
    if data[:2] != b"BM":
        raise ValueError("not a BMP")
    offset = int.from_bytes(data[10:14], "little")
    w = int.from_bytes(data[18:22], "little", signed=True)
    h = int.from_bytes(data[22:26], "little", signed=True)
    bpp = int.from_bytes(data[28:30], "little")
    if bpp not in (24, 32):
        raise ValueError(f"{bpp}-bit BMP")
    step, row_len = bpp // 8, ((bpp * w + 31) // 32) * 4
    rows = []
    for y in range(abs(h)):
        start = offset + y * row_len
        rows.append([(data[start + x * step + 2], data[start + x * step + 1], data[start + x * step])
                     for x in range(w)])
    if h > 0:                       # stored bottom row first
        rows.reverse()
    return w, abs(h), rows


def _sat(r, g, b):
    hi, lo = max(r, g, b), min(r, g, b)
    return 0 if hi == 0 else (hi - lo) / hi


def _skylike(r, g, b):
    bright = (r + g + b) / 3
    blue = b >= r + 12 and b >= g - 6 and bright > 110
    overcast = bright > 190 and _sat(r, g, b) < 0.12
    return blue or overcast


def pixel_stats(rows):
    """Statistics of a small RGB grid that say what kind of picture it is.

    white, dark   share of near-white and near-black pixels
    colours       distinct colours at 4 levels per channel (a drawing has few)
    sat           mean saturation
    sky_top       share of sky-like pixels in the top sixth (a horizon: oblique or ground shot)
    sky_bottom    the same in the bottom sixth (if both are high, it is a pale picture, not sky)
    ahash         64-bit average hash of an 8 x 8 grey copy, as hex
    """
    px = [p for row in rows for p in row]
    n = len(px)
    band = max(1, len(rows) // 6)
    top = [p for row in rows[:band] for p in row]
    bottom = [p for row in rows[-band:] for p in row]
    grey = [[(r * 299 + g * 587 + b * 114) / 1000 for r, g, b in row] for row in rows]
    h, w = len(grey), len(grey[0])
    cells = []
    for by in range(8):
        for bx in range(8):
            ys = range(by * h // 8, max(by * h // 8 + 1, (by + 1) * h // 8))
            xs = range(bx * w // 8, max(bx * w // 8 + 1, (bx + 1) * w // 8))
            vals = [grey[y][x] for y in ys for x in xs]
            cells.append(sum(vals) / len(vals))
    mean = sum(cells) / 64
    bits = "".join("1" if c > mean else "0" for c in cells)
    return {
        "white": round(sum(min(p) > 225 for p in px) / n, 3),
        "dark": round(sum(max(p) < 35 for p in px) / n, 3),
        "colours": len({(r >> 6, g >> 6, b >> 6) for r, g, b in px}),
        "sat": round(sum(_sat(*p) for p in px) / n, 3),
        "sky_top": round(sum(_skylike(*p) for p in top) / len(top), 3),
        "sky_bottom": round(sum(_skylike(*p) for p in bottom) / len(bottom), 3),
        "ahash": f"{int(bits, 2):016x}",
    }


def hamming(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def drawing_like(st):
    return st["white"] >= 0.35 and (st["colours"] <= 6 or st["sat"] < 0.08)


def has_horizon(st):
    return st["sky_top"] >= 0.5 and st["sky_bottom"] < 0.2


def read_pixels():
    out = {}
    if PIXELS.exists():
        for line in PIXELS.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                out[rec["sha256"]] = rec
    return out


def update_pixels(manifest, log=print, batch=200):
    """Compute pixel statistics for fetched photos that have none yet. Returns how many were added."""
    if not shutil.which("sips"):
        log("sips not found: pixel statistics skipped (macOS only); ranking uses names and sizes")
        return 0
    have = read_pixels()
    todo = {}
    for rec in manifest.values():
        if rec.get("outcome") == "ok" and rec["sha256"] not in have:
            todo.setdefault(rec["sha256"], photo_fetch.DIR / rec["path"])
    items = list(todo.items())
    added = 0
    with tempfile.TemporaryDirectory() as tmp, PIXELS.open("a") as out:
        for i in range(0, len(items), batch):
            chunk = items[i:i + batch]
            for p in Path(tmp).iterdir():
                p.unlink()
            subprocess.run(["sips", "-s", "format", "bmp", "-z", str(GRID), str(GRID),
                            *[str(p) for _, p in chunk], "--out", tmp],
                           capture_output=True)
            for sha, path in chunk:
                bmp = Path(tmp) / (path.stem + ".bmp")
                try:
                    st = pixel_stats(read_bmp(bmp.read_bytes())[2])
                except (OSError, ValueError, IndexError):
                    st = {"error": "unreadable"}
                out.write(json.dumps({"sha256": sha, **st}) + "\n")
                added += 1
            if len(items) > batch:
                log(f"pixels: {min(i + batch, len(items))}/{len(items)}", flush=True)
    return added


# ---------------------------------------------------------------- scoring

def classify(cues, st):
    """kind of picture: diagram, overhead, drone, oblique, ground, or photo (no evidence either way)."""
    if "diagram" in cues or (st and drawing_like(st)):
        return "diagram"
    if "ground" in cues:
        return "ground"
    if "overhead" in cues:
        return "overhead"
    if st and has_horizon(st):
        return "oblique"
    if "drone" in cues:
        return "drone"
    if "pano" in cues:
        return "oblique"
    return "photo"


KIND_SCORE = {"overhead": 3.0, "drone": 1.5, "photo": 0.0, "oblique": -2.0, "ground": -4.0, "diagram": 0.0}


def score(cues, st, width, height, shared):
    """(kind, score, reasons). Higher is better for tracing."""
    kind = classify(cues, st)
    s, why = KIND_SCORE[kind], [kind]
    short = min(width or 0, height or 0)
    if short:
        size = max(-3.0, min(2.5, math.log2(short / 400)))
        s += size
        why.append(f"{short}px")
    else:
        s -= 1
        why.append("size unknown")
    if cues & {"thumb", "resized"}:
        s -= 1
        why.append("thumbnail" if "thumb" in cues else "resized copy")
    if "pano" in cues and kind != "oblique":
        s -= 1
        why.append("panorama")
    if st and kind not in ("oblique", "diagram") and st.get("sky_top", 0) >= 0.3:
        s -= 1
        why.append("some sky")
    if shared >= SHARED_LIMIT:
        s -= 3
        why.append(f"same image for {shared} formations")
    return kind, round(s, 2), why


def collapse(cands):
    """Drop near-copies (same picture at another size), keeping the largest."""
    kept = []
    for c in sorted(cands, key=lambda c: -(c["width"] or 0) * (c["height"] or 0)):
        h = c.get("ahash")
        if h and any(k.get("ahash") and hamming(h, k["ahash"]) <= NEAR_COPY_BITS for k in kept):
            continue
        kept.append(c)
    return kept


def rank(log=print):
    """Score every fetched photo; write data/geometry/photo_candidates.csv. Returns counts."""
    manifest = photo_fetch.read_manifest()
    update_pixels(manifest, log)
    pixels = read_pixels()
    with PHOTOS_CSV.open(newline="") as f:
        rows = list(csv.DictReader(f))
    per_image = {}
    for r in rows:
        rec = manifest.get(r["photo_url"])
        if rec and rec.get("outcome") == "ok":
            per_image.setdefault(rec["sha256"], set()).add(r["formation_id"])

    by_formation = {}
    seen = set()
    for r in rows:
        rec = manifest.get(r["photo_url"])
        if not rec or rec.get("outcome") != "ok" or (r["formation_id"], rec["sha256"]) in seen:
            continue
        seen.add((r["formation_id"], rec["sha256"]))
        st = pixels.get(rec["sha256"])
        st = None if not st or "error" in st else st
        cues = name_cues(r["photo_url"], r.get("credit") or "")
        if r.get("how") == "img" and "thumb" not in cues and (rec.get("width") or 0) < 300:
            cues.add("thumb")
        kind, s, why = score(cues, st, rec.get("width"), rec.get("height"), len(per_image[rec["sha256"]]))
        by_formation.setdefault(r["formation_id"], []).append({
            "formation_id": r["formation_id"], "role": "diagram" if kind == "diagram" else "photo",
            "photo_url": r["photo_url"], "kind": kind, "width": rec.get("width"), "height": rec.get("height"),
            "score": s, "why": "; ".join(why), "ahash": (st or {}).get("ahash")})

    out = []
    for fid in sorted(by_formation):
        for role in ("photo", "diagram"):
            cands = collapse([c for c in by_formation[fid] if c["role"] == role])
            cands.sort(key=lambda c: (-c["score"], c["photo_url"]))
            for i, c in enumerate(cands[:TOP_N], 1):
                out.append({**{k: c[k] for k in CAND_FIELDS if k in c}, "rank": i})
    GEOMETRY.mkdir(parents=True, exist_ok=True)
    with CANDIDATES.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAND_FIELDS)
        w.writeheader()
        w.writerows(out)
    kinds = {}
    for c in out:
        if c["rank"] == 1 and c["role"] == "photo":
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    log(f"rank: {len(by_formation)} formations with fetched photos; best photo by kind {kinds}; "
        f"{sum(c['role'] == 'diagram' and c['rank'] == 1 for c in out)} with a drawing "
        f"-> {CANDIDATES.relative_to(REPO)}")
    return {"formations": len(by_formation), "best_kind": kinds}


# ---------------------------------------------------------------- picks

def read_picks():
    """{formation_id: latest pick row}."""
    out = {}
    if PICKS.exists():
        with PICKS.open(newline="") as f:
            for r in csv.DictReader(f):
                out[r["formation_id"]] = r
    return out


def add_pick(formation_id, verdict, photo_url="", diagram_url="", note=""):
    if verdict not in VERDICTS:
        raise ValueError(verdict)
    new = not PICKS.exists()
    GEOMETRY.mkdir(parents=True, exist_ok=True)
    with PICKS.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PICK_FIELDS)
        if new:
            w.writeheader()
        w.writerow({"formation_id": formation_id, "verdict": verdict, "photo_url": photo_url,
                    "diagram_url": diagram_url, "note": note.replace("\n", " ").strip(),
                    "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})


def splits():
    with SPLIT_CSV.open(newline="") as f:
        return {r["formation_id"]: r["split"] for r in csv.DictReader(f) if r.get("split")}


def read_candidates():
    out = {}
    if CANDIDATES.exists():
        with CANDIDATES.open(newline="") as f:
            for r in csv.DictReader(f):
                out.setdefault(r["formation_id"], []).append(r)
    return out


def pending_photos():
    """{formation_id: photos listed but not yet fetched}."""
    manifest = photo_fetch.read_manifest()
    out = {}
    with PHOTOS_CSV.open(newline="") as f:
        for r in csv.DictReader(f):
            if r["photo_url"] not in manifest:
                out[r["formation_id"]] = out.get(r["formation_id"], 0) + 1
    return out


def allowed_sides(include_holdout):
    return {"explore", "holdout"} if include_holdout else {"explore"}


def queue(include_holdout=False):
    """Formations to review, in order: all photos fetched first, then the most promising best photo first."""
    side = splits()
    cands, picks, pending = read_candidates(), read_picks(), pending_photos()
    best = {f: max(float(c["score"]) for c in cs if c["role"] == "photo")
            for f, cs in cands.items() if any(c["role"] == "photo" for c in cs)}
    todo = [f for f in best if side.get(f) in allowed_sides(include_holdout) and f not in picks]
    return sorted(todo, key=lambda f: (pending.get(f, 0) > 0, -best[f], f))


# ---------------------------------------------------------------- review page

FILE_NAME = re.compile(r"^[0-9a-f]{40}\.(jpg|png|gif|webp|tif|bmp)$")
TYPES = {"jpg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp",
         "tif": "image/tiff", "bmp": "image/bmp"}

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Pick: {fid}</title>
<style>
body{{font:14px/1.4 -apple-system,system-ui,sans-serif;margin:16px;background:#111;color:#ddd}}
h1{{font-size:18px;margin:0 0 4px}} .meta{{color:#999;margin-bottom:12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}}
.card{{background:#1d1d1d;border:2px solid #333;border-radius:6px;padding:8px}}
.card.sel{{border-color:#4caf50}} .card.dsel{{border-color:#4a90d9}}
.card img{{width:100%;height:260px;object-fit:contain;background:#000;cursor:pointer}}
.why{{color:#aaa;font-size:12px;margin:4px 0}} .k{{font-weight:600;color:#fff}}
button{{font:inherit;padding:6px 12px;margin:2px;border-radius:4px;border:1px solid #555;background:#2a2a2a;color:#eee;cursor:pointer}}
button.go{{background:#2e7d32;border-color:#2e7d32}} h2{{font-size:15px;margin:18px 0 8px}}
.bar{{position:sticky;top:0;background:#111;padding:8px 0;z-index:2}} input{{font:inherit;width:320px}}
a{{color:#8ab4f8}}
</style></head><body>
<form method="post" action="/pick" class="bar">
<h1>{fid} &nbsp;<span class="meta">{left} left to review{holdout}</span></h1>
<div class="meta">{about}</div>
<input type="hidden" name="formation_id" value="{fid}">
<input type="hidden" name="photo_url" id="photo_url"><input type="hidden" name="diagram_url" id="diagram_url">
<button class="go" name="verdict" value="picked" id="save">Save pick (Enter)</button>
<button name="verdict" value="none_usable">None usable (0)</button>
<a href="/?skip={fid}">Skip for now (s)</a>
<input name="note" placeholder="note (optional)">
<span class="meta" id="chosen"></span>
</form>
<p class="meta">Click a photo, or press its number, to choose it for tracing: as near to straight down as possible,
the whole design in view, sharp. A drawing is optional, for reference only. Click an image's link to open it full size.</p>
<h2>Photos</h2><div class="grid">{photos}</div>
{diagrams}
<script>
const photos=[...document.querySelectorAll('.card[data-role=photo]')];
function choose(card){{const role=card.dataset.role, url=card.dataset.url;
 document.querySelectorAll('.card[data-role='+role+']').forEach(c=>c.classList.remove(role=='photo'?'sel':'dsel'));
 card.classList.add(role=='photo'?'sel':'dsel'); document.getElementById(role+'_url').value=url;
 document.getElementById('chosen').textContent='photo #'+(photos.indexOf(document.querySelector('.sel'))+1||'-');}}
document.querySelectorAll('.card').forEach(c=>c.querySelector('img').onclick=()=>choose(c));
if(photos.length) choose(photos[0]);
document.addEventListener('keydown',e=>{{if(e.target.tagName=='INPUT')return;
 if(e.key>='1'&&e.key<='9'&&photos[e.key-1])choose(photos[e.key-1]);
 if(e.key=='0'){{document.querySelector('button[value=none_usable]').click();}}
 if(e.key=='s')location='/?skip={fid}';
 if(e.key=='Enter'){{e.preventDefault();document.getElementById('save').click();}}}});
</script></body></html>"""


def _card(c, i, local):
    p = local.get(c["photo_url"])
    src = f"/img/{p.name}" if p else ""
    return (f'<div class="card" data-role="{c["role"]}" data-url="{html.escape(c["photo_url"], quote=True)}">'
            f'<img src="{src}" loading="lazy" alt="">'
            f'<div><span class="k">#{i}</span> {html.escape(c["kind"])} · {c["width"]}×{c["height"]} · '
            f'score {c["score"]}</div><div class="why">{html.escape(c["why"])}</div>'
            f'<a href="{src}" target="_blank">full size</a> · '
            f'<a href="{html.escape(c["photo_url"], quote=True)}" target="_blank" rel="noreferrer">source</a></div>')


def formation_info():
    out = {}
    with FORMATIONS_CSV.open(newline="") as f:
        for r in csv.DictReader(f):
            out[r["id"]] = r
    return out


def make_handler(include_holdout):
    info = formation_info()
    skipped = set()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store" if ctype.startswith("text") else "max-age=3600")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            if u.path.startswith("/img/"):
                name = u.path[5:]
                p = photo_fetch.FILES / name
                if not FILE_NAME.match(name) or not p.exists():
                    return self._send(404, b"not found", "text/plain")
                return self._send(200, p.read_bytes(), TYPES[name.rsplit(".", 1)[1]])
            if u.path != "/":
                return self._send(404, b"not found", "text/plain")
            q = urllib.parse.parse_qs(u.query)
            skipped.update(q.get("skip", []))
            todo = [f for f in queue(include_holdout) if f not in skipped]
            all_cands = read_candidates()
            asked = q.get("f", [""])[0]          # reopen one formation, e.g. to correct its pick
            if asked:
                if asked not in all_cands or splits().get(asked) not in allowed_sides(include_holdout):
                    return self._send(404, b"no candidates for that formation (or it is in the holdout)",
                                      "text/plain")
                fid = asked
            elif not todo:
                return self._send(200, b"<p style='font:16px sans-serif'>Nothing left to review. "
                                  b"Run <code>pick.py rank</code> again as more photos arrive.</p>")
            else:
                fid = todo[0]
            cands = all_cands[fid]
            manifest = photo_fetch.read_manifest()
            local = {c["photo_url"]: photo_fetch.local_path(c["photo_url"], manifest) for c in cands}
            photos = [c for c in cands if c["role"] == "photo"]
            diagrams = [c for c in cands if c["role"] == "diagram"]
            r = info.get(fid, {})
            picks_now = read_picks()
            about = " · ".join(x for x in [r.get("name"), r.get("date_found"), r.get("country"), r.get("crop"),
                                            f"{r['diameter_m']} m" if r.get("diameter_m") else ""] if x)
            body = PAGE.format(
                fid=fid, left=len(todo), about=html.escape(about) + (
                    f" · already reviewed: {picks_now[fid]['verdict']}" if fid in picks_now else ""),
                holdout=" · includes holdout" if include_holdout else "",
                photos="".join(_card(c, i, local) for i, c in enumerate(photos, 1)),
                diagrams=("<h2>Drawings (reference only, optional)</h2><div class='grid'>"
                          + "".join(_card(c, i, local) for i, c in enumerate(diagrams, 1)) + "</div>")
                if diagrams else "")
            self._send(200, body.encode())

        def do_POST(self):
            if self.path != "/pick":
                return self._send(404, b"not found", "text/plain")
            n = int(self.headers.get("Content-Length") or 0)
            form = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}
            fid, verdict = form.get("formation_id", ""), form.get("verdict", "")
            cands = read_candidates().get(fid)
            urls = {c["photo_url"] for c in cands or []}
            photo, diagram = form.get("photo_url", ""), form.get("diagram_url", "")
            if not cands or verdict not in VERDICTS or (photo and photo not in urls) or \
                    (diagram and diagram not in urls) or (verdict == "picked" and not photo):
                return self._send(400, b"bad pick: choose a photo, or None usable", "text/plain")
            if verdict == "none_usable":
                photo = diagram = ""
            add_pick(fid, verdict, photo, diagram, form.get("note", ""))
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

    return Handler


def review(include_holdout=False, port=8765):
    if not CANDIDATES.exists():
        print("no candidates yet: run `pick.py rank` first")
        return
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(include_holdout))
    print(f"review at http://127.0.0.1:{port}  ({len(queue(include_holdout))} formations to review; Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def status():
    side, cands, picks, pending = splits(), read_candidates(), read_picks(), pending_photos()
    for s in ("explore", "holdout"):
        ids = {f for f, v in side.items() if v == s}
        with_c = {f for f in ids if f in cands}
        done = {f for f in ids if f in picks}
        picked = sum(picks[f]["verdict"] == "picked" for f in done)
        waiting = sum(1 for f in with_c if pending.get(f))
        print(f"{s}: {len(ids)} formations; {len(with_c)} with ranked photos ({waiting} still waiting on more); "
              f"reviewed {len(done)} ({picked} picked, {len(done) - picked} none usable)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["rank", "review", "status"])
    ap.add_argument("--holdout", action="store_true", help="review holdout formations too")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    if a.command == "rank":
        rank()
    elif a.command == "review":
        review(a.holdout, a.port)
    else:
        status()


if __name__ == "__main__":
    main()
