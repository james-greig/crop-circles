"""Correct the perspective of each picked photo (vectorisation step 2).

    python3 src/geometry/rectify.py mark             # local page at http://127.0.0.1:8766
    python3 src/geometry/rectify.py mark --holdout   # holdout formations too
    python3 src/geometry/rectify.py solve <formation id>   # solve again from saved marks
    python3 src/geometry/rectify.py status

On the page, for the photo picked for a formation (src/geometry/pick.py):
  - click points around the edge of a circle or ring (5 or more, spread all
    the way round; more circles, and both edges of a ring, are better);
  - optionally click two points along each of several tramlines that are
    parallel on the ground (a set of 2 or more); if they are consecutive
    tramlines, one line each through the middle of its pair of wheel
    tracks, mark the set evenly spaced (key e): most designs' rings are
    nearly concentric, which leaves a tilt across the tramlines that only
    their spacing pins down;
  - solve: src/geometry/homography.py finds the correction that makes the
    circles round and the tramlines parallel, and the page shows the
    corrected image, how round the circles came out, and the likely error
    of distances across the design;
  - accept, or reject with a note (sloping ground, design out of view, ...).

Saved per formation in data/geometry/rectify/<formation id>.json: the
marks (photo pixels), the correction H (photo pixels -> corrected pixels of
the corrected image) and its quality figures, and the decision. Only
numbers: the corrected image is derived from the photograph, so it stays in
the private cache (<cache>/rectified/<formation id>.jpg). The scale in
metres is the next step.

Exploration formations only unless --holdout is given (docs/analysis.md).
"""

import argparse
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
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "src" / "ingest"))
from geometry import homography as hg  # noqa: E402
from geometry import pick  # noqa: E402
import photo_fetch  # noqa: E402

OUT_DIR = REPO / "data" / "geometry" / "rectify"
IMAGES = photo_fetch.CACHE_ROOT / "rectified"
READ_MAX = 2400        # photos larger than this (longer side) are read downscaled for warping
OUT_MAX = 2000         # longer side of the corrected image, at most
MAX_POINTS = 600
STATUSES = ("solved", "accepted", "rejected")
ID = re.compile(r"^CC-\d{4}-[A-Z]{2}-\d{4}$")


# ---------------------------------------------------------------- images

def read_image(path, max_side=None):
    """(width, height, bytes per pixel, rows of BGR(A) bytes, top row first), via sips."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "x.bmp"
        cmd = ["sips", "-s", "format", "bmp"] + (["-Z", str(max_side)] if max_side else []) + \
              [str(path), "--out", str(out)]
        subprocess.run(cmd, capture_output=True, check=True)
        data = out.read_bytes()
    offset = int.from_bytes(data[10:14], "little")
    w = int.from_bytes(data[18:22], "little", signed=True)
    h = int.from_bytes(data[22:26], "little", signed=True)
    bpp = int.from_bytes(data[28:30], "little") // 8
    if bpp not in (3, 4):
        raise ValueError(f"{bpp * 8}-bit BMP")
    row_len = ((bpp * 8 * w + 31) // 32) * 4
    rows = [data[offset + y * row_len: offset + y * row_len + w * bpp] for y in range(abs(h))]
    if h > 0:
        rows.reverse()
    return w, abs(h), bpp, rows


def write_bmp(path, width, height, rows):
    """24-bit BMP from rows of BGR bytes, top row first."""
    row_len = ((24 * width + 31) // 32) * 4
    pad = b"\x00" * (row_len - 3 * width)
    body = b"".join(bytes(r) + pad for r in reversed(rows))
    header = b"BM" + (54 + len(body)).to_bytes(4, "little") + b"\x00" * 4 + (54).to_bytes(4, "little")
    info = b"".join(v.to_bytes(4, "little", signed=True) for v in (40, width, height)) + \
        (1).to_bytes(2, "little") + (24).to_bytes(2, "little") + b"\x00" * 24
    Path(path).write_bytes(header + info + body)


def warp(src, inv, out_w, out_h, scale=1.0):
    """Corrected image rows (BGR bytes): each output pixel looks up its photo point through inv, bilinear.

    src is read_image()'s result; scale converts photo pixels to src pixels
    (below 1 when the photo was read downscaled).
    """
    sw, sh, bpp, rows = src
    (a, b, c), (d, e, f), (g, h, i) = inv
    out = []
    for y in range(out_h):
        line = bytearray(3 * out_w)
        yc = y + 0.5
        nx, ny, nw = b * yc + c, e * yc + f, h * yc + i
        for x in range(out_w):
            xc = x + 0.5
            w = g * xc + nw
            if w <= 0:
                continue
            px = (a * xc + nx) / w * scale - 0.5
            py = (d * xc + ny) / w * scale - 0.5
            if px < 0 or py < 0 or px >= sw - 1 or py >= sh - 1:
                continue
            x0, y0 = int(px), int(py)
            fx, fy = px - x0, py - y0
            r0, r1 = rows[y0], rows[y0 + 1]
            k0, k1 = x0 * bpp, x0 * bpp + bpp
            for ch in range(3):
                top = r0[k0 + ch] + (r0[k1 + ch] - r0[k0 + ch]) * fx
                bot = r1[k0 + ch] + (r1[k1 + ch] - r1[k0 + ch]) * fx
                line[3 * x + ch] = int(top + (bot - top) * fy + 0.5)
        out.append(line)
    return out


MARGIN = 0.75          # the corrected image shows the circles' area plus this share of its size each side


def output_frame(h, width, height, circles):
    """(T, out_w, out_h): T maps corrected units to pixels of the corrected image.

    Framed on the marked circles, with MARGIN each side (but no further than
    the photo reaches), at a scale that keeps the largest circle as many
    pixels across as it spans in the photo: the correction neither throws
    away the design's detail nor invents it. At most OUT_MAX pixels a side.
    """
    pts = [p for c in circles for p in c]
    mu, mv = zip(*[hg.apply(h, p) for p in pts])
    box = [min(mu), min(mv), max(mu), max(mv)]
    bw, bh = box[2] - box[0], box[3] - box[1]
    box = [box[0] - MARGIN * bw, box[1] - MARGIN * bh, box[2] + MARGIN * bw, box[3] + MARGIN * bh]
    cs = [apply_w(h, p) for p in [(0, 0), (width, 0), (width, height), (0, height)]]
    if all(w > 0.1 for _, w in cs):          # the photo's own edges, where they are not beyond the horizon
        cu, cv = [p[0] for p, _ in cs], [p[1] for p, _ in cs]
        box = [max(box[0], min(cu)), max(box[1], min(cv)), min(box[2], max(cu)), min(box[3], max(cv))]

    def span(points):
        return max(math.dist(p, q) for p in points for q in points)
    biggest = max(circles, key=lambda c: span([hg.apply(h, p) for p in c]))
    k = span(biggest) / span([hg.apply(h, p) for p in biggest])
    bw, bh = box[2] - box[0], box[3] - box[1]
    k = min(k, OUT_MAX / max(bw, bh))
    t = [[k, 0, -k * box[0]], [0, k, -k * box[1]], [0, 0, 1]]
    return t, max(1, round(bw * k)), max(1, round(bh * k))


def apply_w(h, p):
    x, y = p
    w = h[2][0] * x + h[2][1] * y + h[2][2]
    return hg.apply(h, p), w


def render(photo, h_out, out_w, out_h, width, height, dest):
    """Write the corrected image to dest (JPEG)."""
    big = max(width, height)
    src = read_image(photo, READ_MAX if big > READ_MAX else None)
    scale = src[0] / width
    rows = warp(src, hg.mat_inv(h_out), out_w, out_h, scale)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        bmp = Path(tmp) / "out.bmp"
        write_bmp(bmp, out_w, out_h, rows)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90", str(bmp), "--out", str(dest)],
                       capture_output=True, check=True)


# ---------------------------------------------------------------- records

def record_path(fid):
    return OUT_DIR / f"{fid}.json"


def load(fid):
    p = record_path(fid)
    return json.loads(p.read_text()) if p.exists() else None


def _compact(text):
    """Put innermost number lists on one line: points and matrix rows stay readable."""
    return re.sub(r"\[\s+([-0-9.eE,\s]+?)\s+\]",
                  lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]", text)


def save(rec):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    record_path(rec["formation_id"]).write_text(_compact(json.dumps(rec, indent=1)) + "\n")


def picked_photo(fid):
    """(photo URL, manifest record) of the photo picked for a formation, or (None, None)."""
    p = pick.read_picks().get(fid)
    if not p or p["verdict"] != "picked":
        return None, None
    return p["photo_url"], photo_fetch.read_manifest().get(p["photo_url"])


def clean_marks(marks, width, height):
    """Validated circles and tramline sets, as lists of [x, y] rounded to 0.1 px."""
    def pt(p):
        x, y = float(p[0]), float(p[1])
        if not (math.isfinite(x) and math.isfinite(y)) or not (-1 <= x <= width + 1 and -1 <= y <= height + 1):
            raise ValueError("point outside the photo")
        return [round(x, 1), round(y, 1)]
    circles = [[pt(p) for p in c] for c in marks.get("circles", []) if c]
    sets = marks.get("tramlines", [])
    flags = list(marks.get("even") or []) + [False] * len(sets)
    kept = [(g, bool(e)) for g, e in zip(sets, flags) if g]
    tramlines = [[[pt(a), pt(b)] for a, b in g] for g, _ in kept]
    if sum(map(len, circles)) + 2 * sum(map(len, tramlines)) > MAX_POINTS:
        raise ValueError("too many points")
    return {"circles": circles, "tramlines": tramlines, "even": [e for _, e in kept]}


def solve_formation(fid, marks=None):
    """Solve (from new marks, or the saved ones), render the corrected image, save. Returns the record."""
    url, m = picked_photo(fid)
    if not url or not m or m.get("outcome") != "ok":
        raise ValueError(f"{fid}: no picked photo in the cache")
    width, height = m["width"], m["height"]
    if not width or not height:
        out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(photo_fetch.DIR / m["path"])],
                             capture_output=True, text=True).stdout
        width, height = (int(v) for v in re.findall(r"pixel(?:Width|Height): (\d+)", out))
    old = load(fid) or {}
    if marks is None:
        marks = old.get("marks") or {}
    marks = clean_marks(marks, width, height)
    result = hg.solve(marks["circles"], marks["tramlines"], width, height, marks["even"])
    unc = hg.uncertainty(marks["circles"], marks["tramlines"], width, height, result, even=marks["even"])
    circles = [c for c in marks["circles"] if len(c) >= hg.MIN_POINTS]
    t, out_w, out_h = output_frame(result["H"], width, height, circles)
    h_out = hg.mat_mul(t, result["H"])
    render(photo_fetch.DIR / m["path"], h_out, out_w, out_h, width, height, IMAGES / f"{fid}.jpg")
    rec = {
        "formation_id": fid, "photo_url": url, "photo_sha256": m["sha256"], "photo_size": [width, height],
        "marks": marks,
        "result": {
            "H": [[float(f"{v:.10g}") for v in row] for row in h_out], "out_size": [out_w, out_h],
            "projective": result["projective"], "constraints": result["constraints"], "spacing": result["spacing"],
            "before": result["before"], "after": result["after"],
            "noise_px": unc["noise_px"], "distance_error_pct": unc["distance_error_pct"],
            "solved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "status": "solved", "note": old.get("note", ""), "reviewed_at": None,
    }
    save(rec)
    return rec


def outlines(rec, n=96):
    """Each marked circle's best-fit circle, drawn back onto the photo: lists of [x, y] in photo pixels."""
    h = rec["result"]["H"]
    inv = hg.mat_inv(h)
    out = []
    for c in rec["marks"]["circles"]:
        if len(c) < hg.MIN_POINTS:
            continue
        fit = hg.fit_circle([hg.apply(h, p) for p in c])
        if not fit:
            continue
        cx, cy, r = fit
        out.append([[round(v, 1) for v in hg.apply(inv, (cx + r * math.cos(2 * math.pi * k / n),
                                                         cy + r * math.sin(2 * math.pi * k / n)))]
                    for k in range(n + 1)])
    return out


def decide(fid, status, note=""):
    rec = load(fid)
    if not rec or "result" not in rec:
        raise ValueError(f"{fid}: solve before deciding")
    if status not in ("accepted", "rejected"):
        raise ValueError(status)
    rec["status"], rec["note"] = status, note.replace("\n", " ").strip()
    rec["reviewed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save(rec)
    return rec


def queue(include_holdout=False):
    """Picked formations not yet accepted or rejected, in the order they were picked."""
    side = pick.splits()
    out = []
    for fid, p in pick.read_picks().items():
        if p["verdict"] != "picked" or side.get(fid) not in pick.allowed_sides(include_holdout):
            continue
        rec = load(fid)
        if rec and rec.get("status") in ("accepted", "rejected"):
            continue
        out.append(fid)
    return out


# ---------------------------------------------------------------- page

PAGE = (Path(__file__).resolve().parent / "rectify_page.html")


def make_handler(include_holdout):
    skipped = set()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            if isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self, fid):
            return bool(ID.match(fid)) and pick.splits().get(fid) in pick.allowed_sides(include_holdout)

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path == "/":
                skipped.update(q.get("skip", []))
                todo = [f for f in queue(include_holdout) if f not in skipped]
                fid = q.get("f", [""])[0] or (todo[0] if todo else "")
                if not fid:
                    return self._send(200, "<p style='font:16px sans-serif'>Nothing to correct: pick photos first "
                                           "(<code>python3 src/geometry/pick.py review</code>).</p>")
                if not self._allowed(fid) or picked_photo(fid)[0] is None:
                    return self._send(404, "no picked photo for that formation (or it is in the holdout)",
                                      "text/plain")
                url, m = picked_photo(fid)
                rec = load(fid) or {}
                state = {"fid": fid, "left": len(todo), "photo_url": url, "size": [m["width"], m["height"]],
                         "marks": rec.get("marks") or {"circles": [], "tramlines": [], "even": []},
                         "result": rec.get("result"), "status": rec.get("status"), "note": rec.get("note", ""),
                         "outlines": outlines(rec) if rec.get("result") else [],
                         "holdout": include_holdout}
                page = PAGE.read_text().replace("/*STATE*/null", json.dumps(state))
                return self._send(200, page)
            m = re.match(r"^/(photo|rectified)/(CC-\d{4}-[A-Z]{2}-\d{4})(?:\.jpg)?$", u.path)
            if m and self._allowed(m.group(2)):
                kind, fid = m.groups()
                if kind == "photo":
                    _, rec = picked_photo(fid)
                    p = photo_fetch.DIR / rec["path"] if rec and rec.get("path") else None
                else:
                    p = IMAGES / f"{fid}.jpg"
                if p and p.exists():
                    ext = p.suffix.lstrip(".")
                    return self._send(200, p.read_bytes(), pick.TYPES.get(ext, "image/jpeg"))
            return self._send(404, "not found", "text/plain")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n).decode() or "{}")
                fid = body.get("formation_id", "")
                if not self._allowed(fid):
                    raise ValueError("unknown formation, or in the holdout")
                if self.path == "/solve":
                    rec = solve_formation(fid, body.get("marks") or {})
                    return self._send(200, json.dumps({"result": rec["result"], "outlines": outlines(rec)}),
                                      "application/json")
                if self.path == "/decide":
                    decide(fid, body.get("status", ""), body.get("note", ""))
                    return self._send(200, json.dumps({"ok": True}), "application/json")
                return self._send(404, "not found", "text/plain")
            except (ValueError, KeyError, TypeError, ZeroDivisionError, subprocess.CalledProcessError) as e:
                return self._send(400, json.dumps({"error": str(e)}), "application/json")

    return Handler


def serve(include_holdout=False, port=8766):
    if not shutil.which("sips"):
        print("rectify needs macOS sips to read and write images")
        return
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(include_holdout))
    print(f"mark at http://127.0.0.1:{port}  ({len(queue(include_holdout))} picked formations to correct; "
          f"Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def status():
    recs = [json.loads(p.read_text()) for p in sorted(OUT_DIR.glob("*.json"))] if OUT_DIR.exists() else []
    by = {}
    for r in recs:
        by[r["status"]] = by.get(r["status"], 0) + 1
    picked = sum(p["verdict"] == "picked" for p in pick.read_picks().values())
    errs = sorted(r["result"]["distance_error_pct"] for r in recs
                  if r["status"] == "accepted" and r["result"].get("distance_error_pct") is not None)
    print(f"picked photos: {picked}; corrections: {len(recs)} {by}")
    if errs:
        print(f"accepted: likely distance error median {errs[len(errs) // 2]}%, worst {errs[-1]}%")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["mark", "solve", "status"])
    ap.add_argument("formation_id", nargs="?")
    ap.add_argument("--holdout", action="store_true", help="include holdout formations")
    ap.add_argument("--port", type=int, default=8766)
    a = ap.parse_args()
    if a.command == "mark":
        serve(a.holdout, a.port)
    elif a.command == "solve":
        if not a.formation_id:
            ap.error("solve needs a formation id")
        r = solve_formation(a.formation_id)["result"]
        print(json.dumps({k: r[k] for k in ("projective", "before", "after", "noise_px", "distance_error_pct")},
                         indent=1))
    else:
        status()


if __name__ == "__main__":
    main()
