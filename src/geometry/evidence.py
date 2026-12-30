"""The evidence record: everything needed to make a formation's correction and map again, and to check them.

    python3 src/geometry/evidence.py list                  # every saved correction: its record, or "legacy"
    python3 src/geometry/evidence.py show <formation id>   # the current record, in short
    python3 src/geometry/evidence.py check                 # nothing altered, removed or out of order
    python3 src/geometry/evidence.py map <formation id>    # add the crop map of a traced formation
    python3 src/geometry/evidence.py again <formation id>  # solve again from the record and its photo, and compare

Step 0 of docs/phase-3-plan.md (sections 1.1 to 1.4, agreed 2026-12-23). The fields are in docs/data-model.md.

    data/geometry/evidence/<formation>/<date>-<hash>.json          a record
    data/geometry/evidence/<formation>/edges-<hash>.json.gz        measured edges (step 2 writes them)
    data/geometry/evidence/index.csv                               which record is current
    data/geometry/evidence/decisions.csv                           James's accept and reject decisions

A record is never changed: its name carries the hash of its bytes, write() will not replace a file, and read()
refuses one whose bytes no longer give its name. When a photo is solved again a new record is added; it names the
one it replaces and says why. When something is added to a record (its map, its edges) the same is done, the rest
carried over as it was (add). Both lists only grow: each row holds the hash of the row before it (analysis/ledger.py),
so a changed, dropped or reordered row shows.

Only numbers go in the repository. The corrected image and the map are kept in the private cache, under names that
are their hashes (<cache>/evidence/<formation>/).

A correction with no record is "legacy" (source): that is read off it, never written into it, and what it lacks is
listed, not filled in.

No record is written for a holdout formation, by any route. Writing real records at all is off (PAUSED) until James
switches it on; the software and its tests came first.

Standard library only, but for making a map or a camera again (the tracing environment, README.md).
"""

import argparse
import copy
import csv
import gzip
import hashlib
import importlib
import inspect
import io
import json
import math
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from analysis import ledger  # noqa: E402

REAL = REPO / "data" / "geometry" / "evidence"
ROOT = REAL                  # tests and the benchmark point this somewhere else

# Writing real records is off: the plan has James see the new image path compared on the Mac first
# (rectify.py compare). Set to "" to switch it on: every photo solved after that adds a record.
PAUSED = ("writing evidence records is not switched on yet: OpenCV's corrected images are still to be compared with "
          "sips's on the Mac (docs/phase-3-plan.md, step 0)")

FORMAT, VERSION = "crop-circles evidence record", 1
EDGES_FORMAT, EDGES_VERSION = "crop-circles measured edges", 1
DRAWS = 200                  # times the camera's points are redrawn within their noise, every draw kept
DIGITS = 7                   # significant digits kept of the draws and the refits: moves a point by 0.02 mm, where the
                             # draws themselves spread it by about 100 mm
LINE = 118                   # a list of numbers is wrapped at this many characters

INDEX = ["added_at", "formation_id", "record", "sha256", "replaces", "why"]
DECISIONS = ["decided_at", "formation_id", "record", "sha256", "about", "decision", "note"]
SECTIONS = ("photo", "marks", "ring_edge", "tramlines", "homography", "camera", "correction", "map", "edges")
KEYS = ("format", "version", "formation_id", "made_at", "replaces") + SECTIONS + ("not_measured", "how_made")

EDGE_TOL_PX = 0.05           # 1.4: points measured in the photo agree within this ...
ERROR_SHARE = 0.1            # ... and fitted numbers within this share of their own stated error

RECORD_NAME = re.compile(r"^(CC-\d{4}-[A-Z]{2}-\d{4})/(\d{4}-\d{2}-\d{2})-([0-9a-f]{16})$")
FID = re.compile(r"^CC-\d{4}-[A-Z]{2}-\d{4}$")
SHA = re.compile(r"^[0-9a-f]{64}$")


# ---------------------------------------------------------------- the file

def plain(v):
    """v as JSON gives it back: tuples as lists, numpy's numbers and arrays as plain ones."""
    return json.loads(json.dumps(v, allow_nan=False,
                                 default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)))


def _has_dict(v):
    return isinstance(v, dict) or isinstance(v, list) and any(_has_dict(x) for x in v)


def _text(v, pad):
    if isinstance(v, dict) and v:
        inner = ",\n".join(f"{pad} {json.dumps(k, ensure_ascii=False)}: {_text(x, pad + ' ')}" for k, x in v.items())
        return "{\n" + inner + f"\n{pad}}}"
    if isinstance(v, list) and _has_dict(v):
        return "[\n" + ",\n".join(f"{pad} {_text(x, pad + ' ')}" for x in v) + f"\n{pad}]"
    one = json.dumps(v, ensure_ascii=False, allow_nan=False)
    if not isinstance(v, list) or len(pad) + len(one) <= LINE:
        return one
    lines, line = [], ""
    for i, x in enumerate(v):                    # numbers and points: as many to a line as fit
        item = _text(x, pad + " ") + ("," if i < len(v) - 1 else "")
        if line and len(pad) + len(line) + len(item) + 2 > LINE:
            lines.append(line)
            line = item
        else:
            line = f"{line} {item}" if line else item
    return "[\n" + "\n".join(f"{pad} {ln}" for ln in lines + [line]) + f"\n{pad}]"


def to_bytes(record):
    """The bytes a record is saved as, and whose sha256 is its hash. The same content gives the same bytes."""
    return (_text(record, "") + "\n").encode()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def file_sha256(path):
    return sha256(Path(path).read_bytes())


def record_name(record):
    """<formation>/<date>-<hash>, the name a record goes by: the file's, without .json."""
    return f"{record['formation_id']}/{record['made_at'][:10]}-{sha256(to_bytes(record))[:16]}"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- how something was made

def settings_of(module):
    """Every setting of a module: its constants in capitals that are numbers, words, or lists of them."""
    def simple(v):
        if isinstance(v, (list, tuple)):
            return all(simple(x) for x in v)
        if isinstance(v, dict):
            return all(isinstance(k, str) and simple(x) for k, x in v.items())
        return v is None or isinstance(v, (bool, int, float, str))
    return {k: plain(v) for k, v in sorted(vars(module).items())
            if re.match(r"^[A-Z][A-Z0-9_]*$", k) and simple(v)}


def _module(name):
    """A module of this package, or None where what it needs is not installed."""
    try:
        return importlib.import_module(f"geometry.{name}")
    except ImportError:
        return None


def _git(*args):
    try:
        r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def code(modules):
    """The code that ran: the commit, which source files differ from it, and the hash of each module's file."""
    changed = _git("status", "--porcelain", "--", "src")
    return {"commit": _git("rev-parse", "HEAD"),
            "changed_since": None if changed is None else [ln.split(maxsplit=1)[1] for ln in changed.splitlines()],
            "files": {f"src/geometry/{m}.py": file_sha256(REPO / "src" / "geometry" / f"{m}.py") for m in modules}}


def packages():
    """Versions of what the numbers were worked out with. OpenCV's own JPEG reader is named too: two can differ."""
    out = {"python": platform.python_version(), "system": f"{platform.system()} {platform.machine()}"}
    for name in ("numpy", "scipy", "cv2"):
        try:
            out[{"cv2": "opencv"}.get(name, name)] = importlib.import_module(name).__version__
        except ImportError:
            pass
    if "opencv" in out:
        import cv2
        jpeg = re.search(r"^\s*JPEG:\s*(.+)$", cv2.getBuildInformation(), re.M)
        out["opencv_jpeg"] = jpeg.group(1).strip() if jpeg else None
    if sys.platform == "darwin":
        out["macos"] = platform.mac_ver()[0]           # sips comes with it
    return out


def made(sections, modules, seeds, at):
    """One entry of how_made: which sections were made together, and with what. Their settings are beside them."""
    return {"sections": list(sections), "at": at, "code": code(modules), "packages": packages(), "seeds": seeds}


# ---------------------------------------------------------------- the sections

def _digits(rows):
    return [[float(f"{v:.{DIGITS}g}") for v in r] for r in rows]


def camera_section(sol, entries, n_set, even_asked, why):
    """Both camera fits in full, from camera.solve's answer: used for the image, or refused (why)."""
    from geometry import camera
    offered = [i + 1 for i, e in enumerate(entries) if e.get("ok") and e.get("tracks_px")]
    fitted = [offered[k] for k in sol["kept"]]
    said = camera.describe(sol)
    fits, draws, without = {}, {}, {}
    for name, key in (("tracks_only", "tracks"), ("ring_assumed", "ring")):
        f = sol[name]
        if not f:
            fits[name] = None
            continue
        at = {"k": "k", "across": "m_per_px_across", **({"overall": "m_per_px"} if key == "ring" else {})}
        fits[name] = {
            "parameters": dict(zip(f["names"], f["x"])), "covariance": f["cov_x"],
            "lens_centre_px": f["centre"], "lens_radius_px": f["R"], "evenly_spaced": f["even"],
            "spacings_from_first": f["mult"], "lens_held": f["lens_held"], "not_measured": f["not_measured"],
            "track_rms_sd": f["track_rms"], "track_points_discounted": f["track_points_discounted"],
            "ring_rms_px": f["ring_rms_px"], "cost": f["cost"],
            "at_formation": {label: {"value": sol["numbers"][key][k], "sd": camera.spread(sol, key, k)}
                             for k, label in at.items()}}
        draws[name] = _digits(d[key]["camera"] for d in sol["samples"])
        without[name] = _digits(d[key]["camera"] for d in sol["jackknife"])
    return {
        "used": not why, "why_not": why, "version": camera.VERSION, "settings": settings_of(camera),
        "tramline_set": n_set, "tramlines_offered": offered, "tramlines_fitted": fitted, "even_asked": even_asked,
        "fit_for_image": None if why else "ring_assumed", "formation_at_px": sol["at"],
        "fits": fits, "ring_pull": said.get("ring_pull"), "possible_shift_pct": said.get("possible_shift_pct"),
        "draws": dict({"count": len(sol["samples"]), "seed": sol["seed"], "columns": list(camera.CAMERA + camera.RING)},
                      **draws),
        "leave_one_out": dict({"tramline_left_out": fitted if sol["jackknife"] else [],
                               "columns": list(camera.CAMERA + camera.RING)}, **without),
        "gauges": [dict(g, tramline=t, metres=m) for g, t, m in zip(sol["gauges"], fitted, said["gauges_m"])],
        "track_noise_px": sol["noise_px"], "notes": said["notes"], "assumptions": sol["assumptions"]}


def _map_section(m, digest, rectified_sha256):
    from geometry import cropmap
    info = dict(m["info"])
    return {"sha256": digest, "version": info.pop("version"), "light": info.pop("light"),
            "colour_weights_rgb": m["inputs"]["weights_rgb"], "unknown_pct": info.pop("unknown_pct"),
            "assumptions": info.pop("assumptions"), "figures": info,
            "made_from": {"corrected_image_sha256": rectified_sha256,
                          **{k: v for k, v in m["inputs"].items() if k not in ("weights_rgb", "light")}},
            "settings": cropmap.settings()}


def not_measured(record):
    """What this record does not measure: [{item, reason, effect}], read off the rest of it and nothing else."""
    out = []

    def no(item, reason, effect):
        out.append({"item": item, "reason": reason, "effect": effect})
    cam, ring, m = record["camera"], record["ring_edge"], record["map"]
    unknown = {r["by"] for c in record["marks"]["made"]["circles"] for r in c} | \
              {t["by"] for g in record["marks"]["made"]["tramlines"] for t in g}
    if "unknown" in unknown:
        no("who or what made the marks", "not saved when they were made",
           "a mark made by hand cannot be told from one made by software")
    if not ring["found"]:
        no("the outer ring's edge", ring["why"], "the correction rests on the marks as clicked")
    elif ring["seen"] < 1:
        no(f"the outer ring's edge along {1 - ring['seen']:.0%} of the way round",
           "no edge could be placed there", "the ring's shape there is not known, and the camera did not use it")
    no("how round the outer ring is", "one photo cannot tell an oval ring from a tilted view: the stretch along the "
       "tramlines is set by assuming the ring round", "absolute roundness is untestable; if the ring is oval, every "
       "other shape is given the opposite ovalness, and only differences between rings are measured")
    if not cam["used"]:
        no("the camera", cam["why_not"], "the lens is not taken out, and the correction and its error come from the "
           "homography solve alone")
    what = {"k": "the lens", "a": "stretch (a)", "b": "stretch (b)", "l1": "tilt (l1)", "l2": "tilt (l2)"}
    for name, f in (cam.get("fits") or {}).items():
        for p in (f or {}).get("not_measured", []):
            no(f"{what[p]}, in the {name} fit", "the data barely narrow what was assumed before the fit",
               "stretch along the tramlines: one direction only" if p in "ab" and name == "tracks_only"
               else "that fit's value for it is mostly the starting assumption")
    if cam.get("fits") and not cam["leave_one_out"]["tramline_left_out"]:
        no("how far the tramlines disagree with each other", "fewer than three were fitted",
           "the size can be badly wrong with a small stated error")
    no("size in metres", "taken from an assumed wheel spacing" if cam["used"] else "this record holds no scale",
       "sizes are quoted at 10%; ratios do not depend on it")
    no("the lie of the ground", "assumed flat", "a slope or a hollow bends every shape across it")
    if cam["used"]:
        no("lens distortion of any other kind", "one radial term, centred on the photo, is all that is fitted",
           "a cropped photo's lens centre is off the middle, and is not looked for")
    if m is None:
        no("which crop is flattened", "no map has been added to this record", "nothing here says what the design is")
    else:
        for reason, pct in m["unknown_pct"].items():
            if pct:
                no(f"the crop over {pct:g}% of the area mapped", reason, "whether it is flattened is not known there")
        no("which flattened crop is design and which is damage", "a photo shows both alike",
           "the map says flattened, never whose doing")
    if record["edges"] is None:
        no("where the edges of the crop are", "no measured edges have been added to this record",
           "shapes cannot be fitted to it yet")
    return out


def _reading(details, width, height):
    """The photo as each reader decoded it: OpenCV finds the ring and the tracks, image_tool() draws the image."""
    from geometry import rectify
    used = dict(details["read"], **{"for": "the corrected image"})
    if _module("ringedge") is None:
        return [used]
    if used["tool"] == "opencv" and used["size_px"] == [width, height]:
        found = dict(used)
    else:
        w, h, bpp, rows = rectify.read_image(details["path"], None, "opencv")
        found = {"tool": "opencv", "size_px": [w, h], "pixels_sha256": rectify.pixels_sha256(w, h, bpp, rows)}
    return [dict(found, **{"for": "the outer ring's edge and the wheel tracks"}), used]


def from_correction(rec, details, replaces=None, made_at=None):
    """A record of a correction: rec as rectify.solve_photo returns it, details as it filled them."""
    from geometry import homography as hg, rectify
    made_at = made_at or now()
    res, fid = rec["result"], rec["formation_id"]
    width, height = rec["photo_size"]
    path = Path(details["path"])
    photo_sha = file_sha256(path)
    if rec["photo_sha256"] and rec["photo_sha256"] != photo_sha:
        raise ValueError(f"{fid}: the photo in the cache is not the one listed (its hash differs)")
    ringedge = _module("ringedge")
    finder = _module("wheeltracks") if res["tramline_finder"] == rectify.FIELD_NAME else _module("tramlines")
    marks = {k: v for k, v in rec["marks"].items() if k != "made"}
    cam = details["camera"]
    if cam.get("solution"):
        entries = details["snapped"][cam["set"] - 1]
        camera = camera_section(cam["solution"], entries, cam["set"], cam["even_asked"], cam["why"])
    else:
        camera = {"used": False, "why_not": cam["why"]}
    seeds = {"homography's error": hg.uncertainty, **({"ring edge": ringedge.find} if ringedge else {}),
             **({"tramlines": finder.find} if finder is _module("wheeltracks") and finder else {}),
             **({"camera's draws": _module("camera").solve} if _module("camera") else {})}
    seeds = {k: inspect.signature(f).parameters["seed"].default for k, f in seeds.items()}
    modules = ["evidence", "rectify", "homography"] + [m for m, there in (
        ("ringedge", ringedge), ("wheeltracks", finder is _module("wheeltracks")), ("camera", _module("camera")),
        ("automark", res["auto_tramlines"] and res["tramline_finder"] != rectify.FIELD_NAME)) if there] + ["tramlines"]
    record = {
        "format": FORMAT, "version": VERSION, "formation_id": fid, "made_at": made_at, "replaces": replaces,
        "photo": {"url": rec["photo_url"], "file_sha256": photo_sha, "file_bytes": path.stat().st_size,
                  "size_px": [width, height], "read_as": _reading(details, width, height)},
        "marks": dict(marks, snap=details["snap"], made=rectify.made_by(rec["marks"])),
        "ring_edge": dict(res["ring"], circles_used=details["circles"], version=ringedge and ringedge.VERSION,
                          settings=settings_of(ringedge) if ringedge else None),
        "tramlines": {"finder": res["tramline_finder"], "version": finder and finder.VERSION,
                      "settings": settings_of(finder) if finder else None,
                      "none_marked": res["auto_tramlines"] is not None,
                      "sets": [{"evenly_spaced_as_marked": bool(e), "lines": g} for e, g in zip(
                          rec["marks"]["even"] or [True] * len(details["snapped"]), details["snapped"])],
                      "used": {"lines": res["tramlines"], "even": res["tramline_even"], "spacing": res["spacing"]}},
        "homography": dict({"H": details["H_solve"]},
                           **{k: res[k] for k in ("projective", "constraints", "before", "after", "tramline_check")},
                           **details["homography"]),
        "camera": camera,
        "correction": {"from": "camera" if camera["used"] else "homography", "H": res["H"], "lens": res["lens"],
                       "px_per_m": res["camera"].get("px_per_m"), "distance_error_pct": res["distance_error_pct"],
                       "steps": details["steps"], "image": details["image"],
                       "settings": {"rectify": settings_of(rectify), "homography": settings_of(hg)}},
        "map": None, "edges": None, "not_measured": [],
        "how_made": [made([s for s in SECTIONS if s not in ("map", "edges")], modules,
                          seeds, made_at)]}
    record = plain(record)
    record["not_measured"] = not_measured(record)
    return record


# ---------------------------------------------------------------- is a record whole

def _numbers(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _points(v):
    return isinstance(v, list) and all(isinstance(p, list) and len(p) == 2 and all(map(_numbers, p)) for p in v)


def _matrix(v, n, m=None):
    return (isinstance(v, list) and len(v) == n
            and all(isinstance(r, list) and len(r) == (m or n) and all(map(_numbers, r)) for r in v))


def problems(record):
    """What is wrong with a record, in words; empty when nothing is."""
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)
        return ok
    if not need(isinstance(record, dict) and record.get("format") == FORMAT, "not an evidence record"):
        return out
    if not need(record.get("version") == VERSION, f"version {record.get('version')}, this code reads {VERSION}"):
        return out
    for k in KEYS:
        need(k in record, f"no {k}")
    need(set(record) <= set(KEYS), "unknown: " + ", ".join(sorted(set(record) - set(KEYS))))
    if out:
        return out
    try:
        if plain(record) != record:
            out.append("holds something JSON does not keep as it is")
        need(bool(FID.match(record["formation_id"])), "formation_id")
        need(datetime.fromisoformat(record["made_at"]).tzinfo is not None, "made_at has no time zone")
        r = record["replaces"]
        need(r is None or (RECORD_NAME.match(r["record"]) and SHA.match(r["sha256"]) and r["why"].strip()),
             "replaces: the record, its hash and why")
        need(r is None or r["record"].startswith(record["formation_id"] + "/"), "replaces another formation's record")
        p = record["photo"]
        need(SHA.match(p["file_sha256"]) and p["read_as"] and all(SHA.match(x["pixels_sha256"]) for x in p["read_as"]),
             "photo: its hashes")
        mk = record["marks"]
        need(all(map(_points, mk["circles"])) and all(_points(ln) and len(ln) == 2 for g in mk["tramlines"] for ln in g),
             "marks: points")
        need([sum(x["points"] for x in c) for c in mk["made"]["circles"]] == [len(c) for c in mk["circles"]]
             and [len(g) for g in mk["made"]["tramlines"]] == [len(g) for g in mk["tramlines"]],
             "marks: who made each")
        ring = record["ring_edge"]
        need(ring["found"] or ring["why"], "ring_edge: not found, and no reason")
        need(all(map(_points, ring["circles_used"])), "ring_edge: circles_used")
        for s in record["tramlines"]["sets"]:
            for e in s["lines"]:
                need(e["ok"] or e["why"], "tramlines: a line not used, and no reason")
                need(len(e.get("tracks_px", [[], []])) == 2 and all(map(_points, e.get("tracks_px", []))),
                     "tramlines: the wheel tracks' points")
        cam = record["camera"]
        need(cam["used"] or cam["why_not"], "camera: not used, and no reason")
        need(not cam["used"] or cam.get("fits"), "camera: used, and no fits")
        for name, f in (cam.get("fits") or {}).items():
            if f is None:
                continue
            need(_matrix(f["covariance"], len(f["parameters"])), f"camera: {name}'s covariance")
            n = 7 + (3 if name == "ring_assumed" else 0)
            need(_matrix(cam["draws"][name], cam["draws"]["count"], n), f"camera: {name}'s draws")
            need(_matrix(cam["leave_one_out"][name], len(cam["leave_one_out"]["tramline_left_out"]), n),
                 f"camera: {name}'s refits")
        c = record["correction"]
        need(_matrix(c["H"], 3), "correction: H")
        need(c["steps"] and all(s["step"] and s["did"] for s in c["steps"]), "correction: its steps")
        need(SHA.match(c["image"]["pixels_sha256"]) and SHA.match(c["image"]["file_sha256"]), "correction: image hashes")
        m = record["map"]
        need(m is None or (SHA.match(m["sha256"]) and m["version"] and m["light"] and m["settings"]
                           and isinstance(m["unknown_pct"], dict)), "map")
        e = record["edges"]
        need(e is None or (SHA.match(e["sha256"]) and e["file"] == edges_name(record["formation_id"], e["sha256"])),
             "edges: file and hash")
        need(record["not_measured"] == not_measured(record), "not_measured does not follow from the rest")
        covered = [s for h in record["how_made"] for s in h["sections"]]
        need(sorted(covered) == sorted(s for s in SECTIONS if record[s] is not None),
             "how_made does not cover each section once")
        for h in record["how_made"]:
            need(h["code"]["files"] and h["packages"].get("python") and "seeds" in h, "how_made: code and versions")
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
        out.append(f"cannot be read through: {type(e).__name__} {e}")
    return out


# ---------------------------------------------------------------- reading and writing

def _root(root):
    return Path(root or ROOT)


def allow(fid, root=None):
    """Raise unless a record of this formation may be written here."""
    from geometry import pick
    if not FID.match(fid):
        raise ValueError(f"not a formation id: {fid}")
    side = pick.splits().get(fid)
    if side == "holdout":
        raise ValueError(f"{fid} is in the holdout: no evidence record is made for it (docs/phase-3-plan.md, 1.3)")
    if _root(root).resolve() != REAL.resolve():
        return
    if PAUSED:
        raise ValueError(PAUSED)
    if side != "explore":
        raise ValueError(f"{fid} is not an exploration formation")
    changed = code([])["changed_since"]
    if changed is None or changed:
        raise ValueError("commit the code first: a record names the commit that made it, and "
                         + (", ".join(changed) + " differ" if changed else "git cannot say which that is"))


def index(root=None):
    return ledger.read(_root(root) / "index.csv")


def current(fid, root=None):
    """{"record", "sha256"} of a formation's current record, or None."""
    rows = [r for r in index(root) if r["formation_id"] == fid]
    return {"record": rows[-1]["record"], "sha256": rows[-1]["sha256"]} if rows else None


def _line(text):
    return " ".join(str(text).split())


def _add_row(root, fid, ref, replaces, why):
    ledger.append(_root(root) / "index.csv", INDEX,
                  [{"added_at": now(), "formation_id": fid, "record": ref["record"], "sha256": ref["sha256"],
                    "replaces": replaces or "", "why": _line(why)}])


def write(record, root=None):
    """Add a record and make it the current one. Returns {"record", "sha256"}. It must name the record that is
    current now as the one it replaces; nothing already there is touched."""
    fid = record["formation_id"]
    allow(fid, root)
    wrong = problems(record)
    if wrong:
        raise ValueError(f"{fid}: not a whole record: " + "; ".join(wrong))
    was, rep = current(fid, root), record["replaces"]
    if (was and was["record"]) != (rep and rep["record"]) or (was and was["sha256"] != rep["sha256"]):
        raise ValueError(f"{fid}: must replace the current record, {was['record'] if was else 'and there is none'}")
    if record["edges"]:
        read_edges(record["edges"], root)
    data = to_bytes(record)
    ref = {"record": record_name(record), "sha256": sha256(data)}
    path = _root(root) / f"{ref['record']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:                       # never over another file
        f.write(data)
    _add_row(root, fid, ref, rep and rep["record"], rep["why"] if rep else "first record")
    return ref


def _name(ref):
    return ref if isinstance(ref, str) else ref["record"]


def read(ref, root=None):
    """A record by its name or its {"record", "sha256"}. Refused if a byte of it has changed."""
    name = RECORD_NAME.match(_name(ref))
    if not name:
        raise ValueError(f"not a record's name: {_name(ref)}")
    data = (_root(root) / f"{name.group(0)}.json").read_bytes()
    got = sha256(data)
    if not got.startswith(name.group(3)) or (not isinstance(ref, str) and got != ref["sha256"]):
        raise ValueError(f"{name.group(0)}: altered since it was written (its hash is now {got[:16]})")
    record = json.loads(data)
    if record["formation_id"] != name.group(1) or record["made_at"][:10] != name.group(2):
        raise ValueError(f"{name.group(0)}: its name is not its content's")
    return record


def make_current(ref, why, root=None):
    """Go back to an earlier record: one more row in the index; nothing is removed."""
    record = read(ref, root)
    fid = record["formation_id"]
    allow(fid, root)
    if not _line(why):
        raise ValueError("say why")
    known = {r["record"]: r["sha256"] for r in index(root)}
    if _name(ref) not in known:
        raise ValueError(f"{_name(ref)} is not in the index")
    was = current(fid, root)["record"]
    if was != _name(ref):
        _add_row(root, fid, {"record": _name(ref), "sha256": known[_name(ref)]}, was, why)


def decide(ref, about, decision, note="", root=None):
    """Add James's decision on what was made from a record ("correction" or "trace") to the list of them."""
    if about not in ("correction", "trace") or decision not in ("accepted", "rejected"):
        raise ValueError(f"{about}: {decision}")
    if isinstance(ref, str):
        ref = {"record": ref, "sha256": sha256(to_bytes(read(ref, root)))}
    fid = read(ref, root)["formation_id"]
    allow(fid, root)
    ledger.append(_root(root) / "decisions.csv", DECISIONS,
                  [{"decided_at": now(), "formation_id": fid, "record": ref["record"], "sha256": ref["sha256"],
                    "about": about, "decision": decision, "note": _line(note)}])


def add(fid, sections, why, modules, seeds=None, root=None, made_at=None):
    """A new record like the current one but for these sections ({name: content}: a map, or edges). Returns its ref."""
    allow(fid, root)
    was = current(fid, root)
    if not was:
        raise ValueError(f"{fid}: no evidence record to add to")
    if not sections or not set(sections) <= {"map", "edges"}:
        raise ValueError("only a map or edges are added to a record; anything else is solved again")
    old = read(was, root)
    made_at = made_at or now()
    new = dict(copy.deepcopy(old), made_at=made_at, replaces=dict(was, why=_line(why)), **plain(sections))
    if "map" in sections and "edges" not in sections and old["edges"]:
        new["edges"] = None                          # they were found with the map this one replaces
    runs = [dict(h, sections=[s for s in h["sections"] if s not in sections and new[s] is not None])
            for h in new["how_made"]]
    new["how_made"] = [h for h in runs if h["sections"]] + [plain(made(sections, modules, seeds or {}, made_at))]
    new["not_measured"] = not_measured(new)
    return write(new, root)


# ---------------------------------------------------------------- the measured edges' file

EDGE_KEYS = ("id", "closed", "flattened_on", "map_px", "map_sd_px", "photo_px", "photo_sd_px", "unseen")
EDGES_KEYS = ("format", "version", "formation_id", "photo_pixels_sha256", "map_sha256", "coordinates", "method", "edges")
COORDINATES = "photo pixels as stored, x right and y down, the top-left pixel's centre at 0, 0"


def edges_name(fid, sha):
    return f"{fid}/edges-{sha[:16]}.json.gz"


def edges_problems(doc):
    """What is wrong with a measured edges document (docs/data-model.md), in words; empty when nothing is."""
    out = []
    try:
        if doc.get("format") != EDGES_FORMAT or doc.get("version") != EDGES_VERSION:
            return ["not measured edges of a version this code reads"]
        if set(doc) != set(EDGES_KEYS):
            return ["keys: " + ", ".join(sorted(set(doc) ^ set(EDGES_KEYS)))]
        if plain(doc) != doc:
            out.append("holds something JSON does not keep as it is")
        if not FID.match(doc["formation_id"]):
            out.append("formation_id")
        if not (SHA.match(doc["photo_pixels_sha256"]) and SHA.match(doc["map_sha256"])):
            out.append("the hashes of the photo's pixels and the map")
        if doc["coordinates"] != COORDINATES:
            out.append("coordinates")
        if not {"name", "version", "settings"} <= set(doc["method"]):
            out.append("method: name, version and settings")
        if len({e["id"] for e in doc["edges"]}) != len(doc["edges"]):
            out.append("two edges have one id")
        for e in doc["edges"]:
            if set(e) != set(EDGE_KEYS):
                out.append(f"edge {e.get('id')}: keys")
                continue
            n = len(e["map_px"])
            hidden = set()
            for u in e["unseen"]:
                if not (0 <= u["from"] <= u["to"] < n and str(u["why"]).strip()):
                    out.append(f"edge {e['id']}: an unseen stretch")
                hidden |= set(range(u["from"], u["to"] + 1))
            sd = lambda v: v is None or _numbers(v) and v >= 0  # noqa: E731
            if not (n >= 2 and _points(e["map_px"]) and isinstance(e["closed"], bool)
                    and e["flattened_on"] in ("left", "right")
                    and [len(e[k]) for k in EDGE_KEYS[3:7]] == [n] * 4 and all(map(sd, e["map_sd_px"] + e["photo_sd_px"]))
                    and _points([p for p in e["photo_px"] if p is not None])):
                out.append(f"edge {e['id']}: its points")
                continue
            for i, (p, s) in enumerate(zip(e["photo_px"], e["photo_sd_px"])):
                if (p is None) != (s is None) or (p is None and i not in hidden) or (p is not None and i in hidden):
                    out.append(f"edge {e['id']}, point {i}: placed in the photo with an error, or in an unseen stretch")
                    break
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        out.append(f"cannot be read through: {type(e).__name__} {e}")
    return out


def edges_document(record, method, edges):
    """A measured edges document for a record: edges as docs/data-model.md says, method {name, version, settings}."""
    if not record["map"]:
        raise ValueError(f"{record['formation_id']}: edges are found with the map, and this record has none")
    return plain({"format": EDGES_FORMAT, "version": EDGES_VERSION, "formation_id": record["formation_id"],
                  "photo_pixels_sha256": record["photo"]["read_as"][0]["pixels_sha256"],
                  "map_sha256": record["map"]["sha256"], "coordinates": COORDINATES, "method": method, "edges": edges})


def write_edges(doc, root=None):
    """Save measured edges and return a record's "edges" section for them (add). The hash is of the JSON inside, not
    of the compressed file: compressors differ, the content does not."""
    allow(doc["formation_id"], root)
    wrong = edges_problems(doc)
    if wrong:
        raise ValueError(f"{doc['formation_id']}: not whole: " + "; ".join(wrong))
    data = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    ref = {"file": edges_name(doc["formation_id"], sha256(data)), "sha256": sha256(data), "edges": len(doc["edges"]),
           "points": sum(len(e["map_px"]) for e in doc["edges"])}
    path = _root(root) / ref["file"]
    if path.exists():                                # the same content, or it would have another name
        read_edges(ref, root)
        return ref
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=9, mtime=0) as z:
        z.write(data)
    with path.open("xb") as f:
        f.write(buf.getvalue())
    return ref


def read_edges(ref, root=None):
    """The measured edges a record names. Refused if they have changed."""
    data = gzip.decompress((_root(root) / ref["file"]).read_bytes())
    if sha256(data) != ref["sha256"]:
        raise ValueError(f"{ref['file']}: altered since it was written")
    return json.loads(data)


def add_edges(fid, method, edges, why, modules, root=None):
    """Measured edges, saved and put in a new record that replaces the current one. Returns its ref."""
    was = current(fid, root)
    if not was:
        raise ValueError(f"{fid}: no evidence record to add to")
    doc = edges_document(read(was, root), method, edges)
    return add(fid, {"edges": write_edges(doc, root)}, why, modules, root=root)


# ---------------------------------------------------------------- the pipeline's records

def _cache():
    from geometry import rectify
    return rectify.photo_fetch.CACHE_ROOT / "evidence"


def keep(path, fid, sha):
    """A copy of a corrected image or a map in the private cache, under its hash."""
    to = _cache() / fid / f"{sha[:16]}{Path(path).suffix}"
    if not to.exists():
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, to)
    return to


def changes(old, new):
    """What differs between two records of one formation, in words: why it came out different, if it did."""
    out = []
    if old["photo"]["file_sha256"] != new["photo"]["file_sha256"]:
        out.append("another photo")
    if {k: v for k, v in old["marks"].items() if k != "made"} != {k: v for k, v in new["marks"].items() if k != "made"}:
        out.append("other marks")
    if settings_differ(old, new):
        out.append("other settings (" + ", ".join(settings_differ(old, new)) + ")")
    a, b = old["how_made"][0], new["how_made"][0]
    if a["code"]["files"] != b["code"]["files"]:
        out.append("other code")
    if a["packages"] != b["packages"]:
        out.append("other software versions")
    return out


def record_correction(rec, details, why=None, root=None):
    """Write the record of a correction just made (rectify.solve_photo, with details). Returns its ref."""
    from geometry import rectify
    fid = rec["formation_id"]
    was = current(fid, root)
    record = from_correction(rec, details)
    if was:
        since = changes(read(was, root), record)
        record["replaces"] = dict(was, why=_line(why or "solved again: " + (", ".join(since) or "nothing changed")))
    ref = write(record, root)
    keep(rectify.IMAGES / f"{fid}.jpg", fid, record["correction"]["image"]["file_sha256"])
    return ref


def map_differs(record):
    """Why this code would not make a record's crop map as it was made, in words: another map version, other settings.
    Empty when it would, or when the record has no map. Read off the record; nothing in it is changed."""
    from geometry import cropmap
    m = record["map"]
    if not m:
        return ""
    was = {f"{k}.{s}": v for k, d in m["settings"].items() for s, v in d.items() if s != "VERSION"}
    now_ = {f"{k}.{s}": v for k, d in cropmap.settings().items() for s, v in d.items() if s != "VERSION"}
    other = [k for k in sorted(set(was) | set(now_)) if was.get(k) != now_.get(k)]
    said = [f"made by map version {m['version']}, and this code makes version {cropmap.VERSION}"
            ] if m["version"] != cropmap.VERSION else []
    return "; ".join(said + (["other settings (" + ", ".join(other) + ")"] if other else []))


def record_map(fid, light="field", why=None, root=None):
    """Make the crop map of a formation from its current record's correction and the draft traced on it, and add it.
    Where the record has a map already, the new record says what made the old one different (map_differs); the old
    record stays as it was.
    Refused where the saved correction, the image or the draft is not that record's. Returns (ref, digest)."""
    from geometry import cropmap, rectify, trace
    allow(fid, root)
    was = current(fid, root)
    rec, draft = rectify.load(fid), trace.load_draft(fid)
    if not was or not rec or not draft:
        raise ValueError(f"{fid}: needs an evidence record, a saved correction and a draft")
    old = read(was, root)
    c = old["correction"]
    image = rectify.IMAGES / f"{fid}.jpg"
    if rec["result"]["H"] != c["H"] or draft["work"]["h_out"] != c["H"] or file_sha256(image) != c["image"]["file_sha256"]:
        raise ValueError(f"{fid}: the saved correction, its image or the draft is not the current record's")
    m, _ = cropmap.for_formation(fid, light)
    digest = cropmap.digest(m)
    with tempfile.TemporaryDirectory() as tmp:
        cropmap.save(m, Path(tmp) / "map.npz")
        keep(Path(tmp) / "map.npz", fid, digest)
    said = "crop map made again: the old one was " + (map_differs(old) or "made by the same map version and settings")
    ref = add(fid, {"map": _map_section(m, digest, c["image"]["file_sha256"])},
              why or (said if old["map"] else "crop map added"),
              ["evidence", "cropmap", "vectorise", "trace", "rectify", "homography"], root=root)
    return ref, digest


def source(rec):
    """Where a saved correction's evidence is: {"status": "recorded", "record", "sha256"}, or {"status": "legacy",
    "lacks": what it does not hold}. Read off the correction; nothing is written into it or guessed."""
    if rec.get("evidence"):
        return dict({"status": "recorded"}, **rec["evidence"])
    res = rec.get("result") or {}
    cam, ring = res.get("camera") or {}, res.get("ring") or {}
    lacks = ["who made the marks" if not (rec.get("marks") or {}).get("made") else None,
             "the outer ring's edge" if not ring.get("found") else "the ring edge's settings",
             "a camera and its lens" if not cam.get("used") else "both camera fits in full, their draws and refits",
             "the wheel tracks' points", "the corrected image's hash", "the correction's steps", "the crop map",
             "the code, versions and settings that made it"]
    return {"status": "legacy", "lacks": [x for x in lacks if x]}


LEGACY = "legacy: no evidence record"


def named(rec, root=None):
    """How a trace names the evidence it is drawn from: the record's name, or LEGACY. The saved correction must be
    the record's own, or the name would lead to other evidence."""
    if not rec.get("evidence"):
        return LEGACY
    if read(rec["evidence"], root)["correction"]["H"] != rec["result"]["H"]:
        raise ValueError(f"{rec['formation_id']}: the saved correction is not the one in {rec['evidence']['record']}")
    return rec["evidence"]["record"]


# ---------------------------------------------------------------- doing it again

def camera_again(record):
    """The camera fitted again from the record's own numbers (no photo needed): a camera section."""
    from geometry import camera, rectify
    cam = record["camera"]
    if not cam.get("fits"):
        raise ValueError(f"{record['formation_id']}: no camera was fitted ({cam['why_not']})")
    entries = record["tramlines"]["sets"][cam["tramline_set"] - 1]["lines"]
    w, h = record["photo"]["size_px"]
    sol = camera.solve([entries[i - 1]["tracks_px"] for i in cam["tramlines_offered"]],
                       rectify.outermost(record["ring_edge"]["circles_used"]), w, h, even=cam["even_asked"],
                       samples=cam["draws"]["count"], seed=cam["draws"]["seed"])
    return plain(camera_section(sol, entries, cam["tramline_set"], cam["even_asked"],
                                "refused: " + "; ".join(camera.doubts(sol)) if camera.doubts(sol) else None))


def _camera_numbers(section):
    """A camera section's fits as camera.fit gives them, for camera.lens_and_homography."""
    f = section["fits"][section["fit_for_image"]]
    p = f["parameters"]
    return {"p": [p[k] for k in ("k", "a", "b", "l1", "l2")], "gauge_units": math.exp(p["log_gauge"]),
            "centre": f["lens_centre_px"], "R": f["lens_radius_px"]}


def correction_again(record, camera_section_=None):
    """{"H", "lens", "size_px"} worked out again from the record's camera (or one fitted again), or its
    homography where that was used: what turns the photo into the corrected image."""
    from geometry import homography as hg, rectify
    cam = camera_section_ or record["camera"]
    w, h = record["photo"]["size_px"]
    lens, h_sol = None, record["homography"]["H"]
    if cam["used"]:
        from geometry import camera
        lens, h_sol = camera.lens_and_homography(_camera_numbers(cam))
        h_sol = h_sol.tolist()
    ring = record["ring_edge"]
    t, out_w, out_h = rectify.output_frame(h_sol, w, h, rectify.with_outline(ring, ring["circles_used"]), lens)
    return {"H": [[float(f"{v:.10g}") for v in row] for row in hg.mat_mul(t, h_sol)], "lens": lens,
            "size_px": [out_w, out_h]}


def map_again(record, image):
    """The hash of the crop map made again from the record and its corrected image. Refused, saying why, where this
    code makes another version of the map or has other settings: its hash would differ, with nothing wrong in the record."""
    import cv2
    from geometry import cropmap
    m, c = record["map"], record["correction"]
    if map_differs(record):
        run = next(h for h in record["how_made"] if "map" in h["sections"])
        raise ValueError(f"{record['formation_id']}: its crop map cannot be checked with this code: {map_differs(record)}. "
                         f"That is no fault in the record. It was made at commit {run['code']['commit']}")
    if file_sha256(image) != m["made_from"]["corrected_image_sha256"]:
        raise ValueError(f"{image}: not the corrected image the map was made from")
    bgr = cv2.imread(str(image))
    f = m["made_from"]
    shown = cropmap.seen(c["H"], c["lens"], record["photo"]["size_px"], c["image"]["size_px"])
    return cropmap.digest(cropmap.crop_map(bgr, f["frame"], m["colour_weights_rgb"], f["ring_m"], f["tramlines"], shown,
                                           m["light"], f["centre_m"]))


def solve_again(record, photo):
    """The whole correction made again from the record's marks and the photo: a new record, not saved."""
    from geometry import rectify
    if file_sha256(photo) != record["photo"]["file_sha256"]:
        raise ValueError(f"{photo}: not the photo the record was made from")
    marks = dict(record["marks"])
    if {x["by"] for c in marks["made"]["circles"] for x in c} | {x["by"] for g in marks["made"]["tramlines"] for x in g} \
            == {"unknown"}:
        del marks["made"]
    details = {}
    with tempfile.TemporaryDirectory() as tmp:
        rec = rectify.solve_photo(record["formation_id"], record["photo"]["url"], record["photo"]["file_sha256"],
                                  Path(photo), *record["photo"]["size_px"], marks, details,
                                  (record["camera"].get("draws") or {}).get("count"), Path(tmp) / "corrected.jpg")
        return from_correction(rec, details)


def settings_differ(old, new):
    """The settings and versions, of the sections both records have, that are not the same."""
    out = []
    for s in SECTIONS:
        a, b = old[s] or {}, new[s] or {}
        if not a or not b:
            continue
        if a.get("version") != b.get("version"):
            out.append(f"{s} version")
        sa, sb = a.get("settings") or {}, b.get("settings") or {}
        if any(isinstance(v, dict) for v in sa.values()) and s in ("correction", "map"):      # by module
            sa, sb = ({f"{m}.{k}": v for m, d in x.items() for k, v in d.items()} for x in (sa, sb))
        out += [k if s in ("correction", "map") else f"{s}.{k}" for k in sorted(set(sa) | set(sb)) if sa.get(k) != sb.get(k)]
    tools = [[x["tool"] for x in r["photo"]["read_as"] + [r["correction"]["image"]]] for r in (old, new)]
    if tools[0] != tools[1]:
        out.append("image tool")
    return out


def compare_cameras(old, new):
    """Checks (compare's) of two camera sections: every fitted number, draw and refit against its stated error."""
    out = []
    if not old.get("fits") or not new.get("fits") or old["used"] != new["used"]:
        same = bool(old.get("fits")) == bool(new.get("fits")) and old["used"] == new["used"]
        return [{"item": "whether a camera was fitted and used", "difference": 0 if same else 1, "tolerance": 0,
                 "unit": "", "ok": same}]

    def check(item, diffs, unit="of its stated error"):
        worst = max(diffs, default=0.0)
        out.append({"item": item, "difference": worst, "tolerance": ERROR_SHARE, "unit": unit, "ok": worst <= ERROR_SHARE})
    same = old["tramlines_fitted"] == new["tramlines_fitted"] and old["draws"]["count"] == new["draws"]["count"]
    out.append({"item": "the tramlines fitted, and how many draws", "difference": 0 if same else 1, "tolerance": 0,
                "unit": "", "ok": same})
    for name in ("tracks_only", "ring_assumed"):
        a, b = old["fits"][name], new["fits"][name]
        if a is None or b is None or list(a["parameters"]) != list(b["parameters"]):
            check(f"{name}: what was fitted", [0.0 if a == b else math.inf])
            continue
        names = list(a["parameters"])
        sd = {k: math.sqrt(max(a["covariance"][i][i], 1e-300)) for i, k in enumerate(names)}
        check(f"{name}: parameters", [abs(a["parameters"][k] - b["parameters"][k]) / sd[k] for k in names])
        check(f"{name}: their errors", [abs(math.sqrt(max(b["covariance"][i][i], 0)) / sd[k] - 1)
                                        for i, k in enumerate(names)])
        check(f"{name}: lens and scale at the formation",
              [abs(v["value"] - b["at_formation"][k]["value"]) / max(v["sd"], 1e-300) for k, v in a["at_formation"].items()])
        cols = old["draws"]["columns"]
        for part in ("draws", "leave_one_out"):
            if same:
                check(f"{name}: {part.replace('_', ' ')}", [abs(u - v) / sd[c] for ra, rb in zip(old[part][name], new[part][name])
                                                            for c, u, v in zip(cols, ra, rb)])
    return out


def _apart(item, a, b):
    """The largest distance between two lists of points, px; infinite where there are not as many."""
    d = max((math.dist(p, q) for p, q in zip(a, b)), default=0.0) if len(a) == len(b) else math.inf
    return {"item": item, "difference": d, "tolerance": EDGE_TOL_PX, "unit": "px", "ok": d <= EDGE_TOL_PX}


def compare(old, new):
    """Whether a record made again matches (docs/phase-3-plan.md, 1.4): {"same": nothing in what was measured
    differs, hashes and all (the same software), "agree": every number within its tolerance (other software),
    "hashes": {what: same?}, "checks": [{item, difference, tolerance, unit, ok}], "settings_differ": [...]}.

    Points measured in the photo must be within EDGE_TOL_PX, and as many; camera numbers within ERROR_SHARE of their
    stated error. The correction is held to EDGE_TOL_PX too, at the photo's corners that are not past the horizon and
    at the ring."""
    from geometry import rectify
    hashes = {"photo file": old["photo"]["file_sha256"] == new["photo"]["file_sha256"]}
    for a, b in zip(old["photo"]["read_as"], new["photo"]["read_as"]):
        hashes[f"photo's pixels, for {a['for']}"] = a["pixels_sha256"] == b["pixels_sha256"]
    for k in ("pixels_sha256", "file_sha256"):
        hashes[f"corrected image's {k.split('_')[0]}"] = old["correction"]["image"][k] == new["correction"]["image"][k]
    for s in ("map", "edges"):
        if old[s] and new[s]:
            hashes[s] = old[s]["sha256"] == new[s]["sha256"]
    ca, cb = old["ring_edge"]["circles_used"], new["ring_edge"]["circles_used"]
    checks = [_apart("circles used", [[0, 0]] * len(ca), [[0, 0]] * len(cb))]
    checks += [_apart(f"circle {i + 1}'s points", a, b) for i, (a, b) in enumerate(zip(ca, cb))]
    tracks = lambda r: [t for s in r["tramlines"]["sets"] for e in s["lines"] if e["ok"]  # noqa: E731
                        for t in e.get("tracks_px", [])]
    ta, tb = tracks(old), tracks(new)
    checks.append(_apart("wheel tracks found", [[0, 0]] * len(ta), [[0, 0]] * len(tb)))
    checks += [_apart(f"wheel track {i + 1}'s points", a, b) for i, (a, b) in enumerate(zip(ta, tb))]
    checks += compare_cameras(old["camera"], new["camera"])
    w, h = old["photo"]["size_px"]
    ca, cb = old["correction"], new["correction"]
    at = [p for p in [(0, 0), (w, 0), (w, h), (0, h)] if rectify.apply_w(ca["H"], p)[1] > 0.1] + \
        [p for c in old["ring_edge"]["circles_used"] for p in c]
    checks.append(_apart("the correction", *[[rectify.to_corrected({"result": c}, p) for p in at] for c in (ca, cb)]))
    return {"same": all(old[s] == new[s] for s in SECTIONS if old[s] and new[s]),
            "agree": all(c["ok"] for c in checks), "hashes": hashes, "checks": checks, "settings_differ": settings_differ(old, new)}


# ---------------------------------------------------------------- the whole folder

def check(root=None):
    """Everything wrong with the folder, in words: a file changed or gone, a row changed, a record nothing names."""
    from geometry import pick
    root, out = _root(root), []
    side = pick.splits()
    for name, fields in (("index.csv", INDEX), ("decisions.csv", DECISIONS)):
        bad = ledger.verify(root / name, fields)
        if bad:
            out.append(bad)
    rows, now_, edges = index(root), {}, set()
    for r in rows:
        fid = r["formation_id"]
        if side.get(fid) == "holdout":
            out.append(f"{fid}: a record of a holdout formation")
        if (now_.get(fid) or "") != r["replaces"]:
            out.append(f"{r['record']}: the index has it replace {r['replaces'] or 'nothing'}, "
                       f"but {now_.get(fid) or 'nothing'} was current")
        now_[fid] = r["record"]
        try:
            record = read({"record": r["record"], "sha256": r["sha256"]}, root)
            out += [f"{r['record']}: {p}" for p in problems(record)]
            if record["edges"]:
                edges.add(record["edges"]["file"])
                doc = read_edges(record["edges"], root)
                out += [f"{record['edges']['file']}: {p}" for p in edges_problems(doc)]
                if record["map"] is None or doc["map_sha256"] != record["map"]["sha256"]:
                    out.append(f"{r['record']}: its edges were not found with its map")
        except (OSError, ValueError, KeyError) as e:
            out.append(f"{r['record']}: {e}")
    known = {r["record"] for r in rows}
    for r in ledger.read(root / "decisions.csv"):
        if r["record"] not in known:
            out.append(f"decisions.csv: {r['record']} is not in the index")
    for p in sorted(root.glob("CC-*/*")) if root.exists() else []:
        name = p.relative_to(root).as_posix()
        if name not in edges and (not name.endswith(".json") or name[:-5] not in known):
            out.append(f"{name}: nothing names it")
    return out


def listing(root=None):
    """[(formation, status, record or what is lacking)] for every saved correction."""
    from geometry import rectify
    out = []
    for p in sorted(rectify.OUT_DIR.glob("CC-*.json")):
        s = source(json.loads(p.read_text()))
        out.append((p.stem, s["status"], s.get("record") or "lacks " + ", ".join(s["lacks"])))
    return out


def summary(record):
    cam = record["camera"]
    lines = [f"{record_name(record)}", f"  made {record['made_at']}"
             + (f", replaces {record['replaces']['record']}: {record['replaces']['why']}" if record["replaces"] else "")]
    f = (cam.get("fits") or {}).get("ring_assumed")
    if f:
        k, s = f["at_formation"]["k"], f["at_formation"]["m_per_px"]
        lines.append(f"  camera {'used' if cam['used'] else 'refused'}: lens {k['value']:+.4f} (sd {k['sd']:.4f}), "
                     f"{s['value']:.4f} m a photo px (sd {100 * s['sd'] / s['value']:.2f}%), {cam['draws']['count']} draws")
    else:
        lines.append(f"  camera not fitted: {cam['why_not']}")
    lines += [f"  {i + 1}. {s['step']}: {s['did']}" for i, s in enumerate(record["correction"]["steps"])]
    m = record["map"]
    lines.append(f"  map: {m['sha256'][:16] + ' (map version ' + str(m['version']) + ')' if m else 'none'}; "
                 f"edges: {record['edges']['sha256'][:16] if record['edges'] else 'none'}")
    lines += [f"  not measured: {n['item']} ({n['reason']}): {n['effect']}" for n in record["not_measured"]]
    return "\n".join(lines)


def main():
    from geometry import rectify
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["list", "show", "check", "map", "again"])
    ap.add_argument("formation_id", nargs="?")
    ap.add_argument("--light", choices=("field", "local"), default="field", help="map: how the light is modelled")
    ap.add_argument("--why", help="map: why it is added")
    a = ap.parse_args()
    if a.command == "list":
        rows = listing()
        for fid, status, more in rows:
            print(f"{fid}  {status:8}  {more}")
        print(f"{sum(s == 'recorded' for _, s, _ in rows)} with an evidence record, "
              f"{sum(s == 'legacy' for _, s, _ in rows)} legacy")
        return
    if a.command == "check":
        wrong = check()
        print("\n".join(wrong) or f"{len(index())} rows in the index, nothing wrong")
        raise SystemExit(1 if wrong else 0)
    if not a.formation_id:
        ap.error(f"{a.command} needs a formation id")
    try:
        if a.command == "map":
            ref, digest = record_map(a.formation_id, a.light, a.why)
            print(f"{ref['record']}: map {digest}")
            return
        was = current(a.formation_id)
        if not was:
            raise SystemExit(f"{a.formation_id}: no evidence record")
        record = read(was)
        if a.command == "show":
            print(summary(record))
            return
        m = rectify.photo_fetch.read_manifest().get(record["photo"]["url"])
        if not m or not m.get("path"):
            raise SystemExit(f"{a.formation_id}: its photo is not in the cache")
        got = compare(record, solve_again(record, rectify.photo_fetch.DIR / m["path"]))
    except ValueError as e:
        raise SystemExit(str(e))
    print("the same in every hash and number" if got["same"] else
          "agrees within the tolerances" if got["agree"] else "does NOT agree")
    print("\n".join(f"  {k}: {'same' if v else 'differs'}" for k, v in got["hashes"].items()))
    print("\n".join(f"  {c['item']}: {c['difference']:.2g} (allowed {c['tolerance']:g}) {c['unit']}"
                    for c in got["checks"] if c["difference"]))
    if got["settings_differ"]:
        print("  settings that differ: " + ", ".join(got["settings_differ"]))
    if record["map"]:
        print("  crop map: not made again" + (f" ({map_differs(record)})" if map_differs(record) else ""))


if __name__ == "__main__":
    main()
