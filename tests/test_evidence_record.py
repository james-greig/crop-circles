"""The evidence record (src/geometry/evidence.py): never edited in place, any change shows, and a result can be made
again from it. (tests/test_evidence.py is about the evidence people report, not this.)

Run: python3 -m unittest discover tests    # the synthetic photo's tests need the tracing environment
"""

import copy
import csv
import gzip
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geometry import evidence as ev, rectify as rf, trace  # noqa: E402

try:
    import cv2
    import numpy as np
    import scipy  # noqa: F401
    from benchmark import designs, render
    from geometry import camera, cropmap
except ImportError:
    cv2 = np = designs = render = camera = cropmap = None

FID, HELD = "CC-0000-BM-0001", "CC-0000-BM-0002"
A, B = "a" * 64, "b" * 64
IDENTITY = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
RING = [[50.0, 10.0], [90.0, 50.0], [50.0, 90.0], [10.0, 50.0], [22.0, 22.0]]


def small(made_at="2026-12-26T10:00:00+00:00", replaces=None):
    """A whole record made by hand: a correction from its marks alone, as plain python3 would have it."""
    marks = {"circles": [RING], "tramlines": [], "even": []}
    r = {"format": ev.FORMAT, "version": ev.VERSION, "formation_id": FID, "made_at": made_at, "replaces": replaces,
         "photo": {"url": "synthetic", "file_sha256": A, "file_bytes": 10, "size_px": [100, 100],
                   "read_as": [{"tool": "opencv", "size_px": [100, 100], "pixels_sha256": B, "for": "the corrected image"}]},
         "marks": dict(marks, snap=True, made=rf.made_by(marks)),
         "ring_edge": {"found": False, "why": "turned off", "circles_used": [RING], "version": None, "settings": None},
         "tramlines": {"finder": None, "version": None, "settings": None, "none_marked": False, "sets": [],
                       "used": {"lines": [], "even": [], "spacing": None}},
         "homography": {"H": IDENTITY}, "camera": {"used": False, "why_not": "no tramline snapped"},
         "correction": {"from": "homography", "H": IDENTITY, "lens": None, "px_per_m": None, "distance_error_pct": 1.0,
                        "steps": [{"step": "marks", "did": "used"}],
                        "image": {"tool": "opencv", "size_px": [100, 100], "pixels_sha256": A, "file_sha256": B},
                        "settings": {"rectify": {"MARGIN": 0.75}}},
         "map": None, "edges": None, "not_measured": [],
         "how_made": [{"sections": [s for s in ev.SECTIONS if s not in ("map", "edges")], "at": made_at,
                       "code": {"commit": "c", "changed_since": [], "files": {"x.py": A}},
                       "packages": {"python": "3.9"}, "seeds": {}}]}
    r["not_measured"] = ev.not_measured(r)
    return json.loads(json.dumps(r))                                   # nothing shared between its parts


def with_map(r):
    r = copy.deepcopy(r)
    r["map"] = {"sha256": A, "version": 4, "light": "field", "colour_weights_rgb": None, "settings": {"cropmap": {}},
                "unknown_pct": {"wheel track": 5.5}}
    r["how_made"].append(dict(r["how_made"][0], sections=["map"]))
    r["not_measured"] = ev.not_measured(r)
    return r


def an_edge(**kw):
    return dict({"id": "e1", "closed": False, "flattened_on": "left", "map_px": [[1.0, 2.0], [2.0, 2.0], [3.0, 2.5]],
                 "map_sd_px": [0.2, 0.2, None], "photo_px": [[1.1, 2.0], [2.1, 2.0], None],
                 "photo_sd_px": [0.05, 0.05, None], "unseen": [{"from": 2, "to": 2, "why": "wheel track"}]}, **kw)


METHOD = {"name": "test", "version": 1, "settings": {}}


class Folder(unittest.TestCase):
    """A folder of its own, and a split in which HELD is in the holdout."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for p in (mock.patch.object(ev, "ROOT", self.root),
                  mock.patch("geometry.pick.splits", lambda: {FID: "explore", HELD: "holdout"})):
            p.start()
            self.addCleanup(p.stop)

    def path(self, ref):
        return self.root / f"{ref['record']}.json"


class Hash(unittest.TestCase):
    def test_the_same_content_gives_the_same_bytes_and_reads_back_whole(self):
        r = small()
        self.assertEqual(ev.to_bytes(r), ev.to_bytes(copy.deepcopy(r)))
        self.assertEqual(json.loads(ev.to_bytes(r)), r)
        self.assertEqual(ev.to_bytes(json.loads(ev.to_bytes(r))), ev.to_bytes(r))

    def test_long_lists_are_wrapped_and_keep_every_digit(self):
        v = {"p": [[i / 7, -i / 3] for i in range(100)], "n": [], "d": {}, "deep": [[[1, 2], [3, 4]] * 40]}
        text = ev.to_bytes(v)
        self.assertEqual(json.loads(text), v)
        self.assertLessEqual(max(map(len, text.decode().splitlines())), ev.LINE + 2)

    def test_any_changed_value_changes_the_hash(self):
        r = small()

        def leaves(v, at=()):
            if isinstance(v, (dict, list)) and v:
                for k in (v if isinstance(v, dict) else range(len(v))):
                    yield from leaves(v[k], at + (k,))
            else:
                yield at, v
        seen = {ev.sha256(ev.to_bytes(r))}
        n = 0
        for at, v in list(leaves(r)):
            new = copy.deepcopy(r)
            d = new
            for k in at[:-1]:
                d = d[k]
            d[at[-1]] = (not v if isinstance(v, bool) else math.nextafter(v, 9e9) if hasattr(math, "nextafter") and
                         isinstance(v, float) else v + 1 if isinstance(v, (int, float)) else f"{v} ")
            seen.add(ev.sha256(ev.to_bytes(new)))
            n += 1
        self.assertEqual(len(seen), n + 1)

    def test_what_json_cannot_hold_is_refused(self):
        with self.assertRaises(ValueError):
            ev.to_bytes({"x": float("nan")})


class AppendOnly(Folder):
    def test_a_record_is_named_by_date_and_hash_and_indexed(self):
        r = small()
        ref = ev.write(r)
        self.assertEqual(ref["record"], f"{FID}/2026-12-26-{ref['sha256'][:16]}")
        self.assertEqual(ev.sha256(self.path(ref).read_bytes()), ref["sha256"])
        self.assertEqual(ev.read(ref), r)
        self.assertEqual(ev.current(FID), ref)
        self.assertEqual(ev.check(), [])

    def test_solving_again_adds_and_leaves_the_first_as_it_was(self):
        one = ev.write(small())
        was = self.path(one).read_bytes()
        rows = (self.root / "index.csv").read_bytes()
        two = ev.write(small("2026-12-27T10:00:00+00:00", dict(one, why="other marks")))
        self.assertEqual(self.path(one).read_bytes(), was)
        self.assertTrue((self.root / "index.csv").read_bytes().startswith(rows))
        self.assertEqual(ev.current(FID), two)
        self.assertEqual([r["replaces"] for r in ev.index()], ["", one["record"]])
        self.assertEqual(ev.index()[-1]["why"], "other marks")
        self.assertEqual(ev.check(), [])

    def test_a_record_must_replace_the_current_one_and_say_why(self):
        one = ev.write(small())
        later = "2026-12-27T10:00:00+00:00"
        for replaces in (None, dict(one, why=" "), dict(one, sha256=A, why="x"),
                         {"record": f"{FID}/2026-12-26-{'0' * 16}", "sha256": A, "why": "x"}):
            with self.assertRaises(ValueError):
                ev.write(small(later, replaces))
        self.assertEqual(len(ev.index()), 1)
        self.assertEqual(ev.check(), [])

    def test_a_file_already_there_is_never_written_over(self):
        r = small()
        path = self.root / f"{ev.record_name(r)}.json"
        path.parent.mkdir(parents=True)
        path.write_text("something else")
        with self.assertRaises(FileExistsError):
            ev.write(r)
        self.assertEqual(path.read_text(), "something else")
        self.assertEqual(ev.index(), [])

    def test_an_edited_record_is_refused_and_reported(self):
        ref = ev.write(small())
        path = self.path(ref)
        path.write_bytes(path.read_bytes().replace(b"90.0", b"90.1", 1))
        with self.assertRaisesRegex(ValueError, "altered"):
            ev.read(ref)
        with self.assertRaisesRegex(ValueError, "altered"):
            ev.read(ref["record"])
        self.assertIn("altered", " ".join(ev.check()))

    def test_a_missing_or_unnamed_file_and_an_edited_list_are_reported(self):
        one = ev.write(small())
        ev.write(small("2026-12-27T10:00:00+00:00", dict(one, why="x")))
        (self.root / FID / f"2026-12-28-{'0' * 16}.json").write_text("{}")
        self.assertIn("nothing names it", " ".join(ev.check()))
        (self.root / FID / f"2026-12-28-{'0' * 16}.json").unlink()
        rows = (self.root / "index.csv").read_text()
        (self.root / "index.csv").write_text(rows.replace(",x,", ",a better reason,"))
        self.assertIn("chain broken at line 3", " ".join(ev.check()))
        (self.root / "index.csv").write_text(rows)
        self.path(one).unlink()
        self.assertIn(one["record"], " ".join(ev.check()))

    def test_going_back_adds_a_row_and_removes_nothing(self):
        one = ev.write(small())
        two = ev.write(small("2026-12-27T10:00:00+00:00", dict(one, why="x")))
        ev.make_current(one["record"], "the ring's edge is worse")
        self.assertEqual(ev.current(FID), one)
        self.assertEqual(ev.read(two)["replaces"]["record"], one["record"])
        self.assertEqual(ev.check(), [])
        ev.write(small("2026-12-28T10:00:00+00:00", dict(one, why="again")))
        self.assertEqual(ev.check(), [])

    def test_decisions_go_in_their_own_list(self):
        ref = ev.write(small())
        was = self.path(ref).read_bytes()
        ev.decide(ref, "correction", "rejected", "sloping\nground")
        ev.decide(ref["record"], "correction", "accepted")
        rows = list(csv.DictReader((self.root / "decisions.csv").read_text().splitlines()))
        self.assertEqual([(r["decision"], r["note"]) for r in rows], [("rejected", "sloping ground"), ("accepted", "")])
        self.assertEqual({r["sha256"] for r in rows}, {ref["sha256"]})
        self.assertEqual(self.path(ref).read_bytes(), was)
        self.assertEqual(ev.check(), [])
        with self.assertRaises(ValueError):
            ev.decide(ref, "correction", "maybe")

    def test_a_decision_on_the_page_reaches_the_list(self):
        ref = ev.write(small())
        with mock.patch.object(rf, "OUT_DIR", self.root / "rectify"):
            rf.save({"formation_id": FID, "result": {}, "evidence": ref})
            rf.decide(FID, "rejected", "the wrong ring")
        self.assertIn("the wrong ring", (self.root / "decisions.csv").read_text())

    def test_the_holdout_is_refused_everywhere(self):
        r = dict(small(), formation_id=HELD)
        with self.assertRaisesRegex(ValueError, "holdout"):
            ev.write(r)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_real_records_are_paused_and_need_committed_code(self):
        with mock.patch.object(ev, "ROOT", ev.REAL):
            with self.assertRaisesRegex(ValueError, "not switched on"), mock.patch.object(ev, "PAUSED", "not switched on"):
                ev.allow(FID)
            with mock.patch.object(ev, "PAUSED", ""):
                with mock.patch.object(ev, "code", lambda m: {"changed_since": ["src/x.py"]}):
                    with self.assertRaisesRegex(ValueError, "commit the code"):
                        ev.allow(FID)
                with mock.patch.object(ev, "code", lambda m: {"changed_since": []}):
                    ev.allow(FID)
                    with self.assertRaisesRegex(ValueError, "exploration"):
                        ev.allow("CC-0000-BM-0003")


class Whole(unittest.TestCase):
    def test_a_whole_record_has_no_problems(self):
        self.assertEqual(ev.problems(small()), [])
        self.assertEqual(ev.problems(with_map(small())), [])

    def test_what_is_missing_or_wrong_is_named(self):
        def bad(change, r=None):
            r = r or small()
            change(r)
            return " ".join(ev.problems(r))
        self.assertIn("no camera", bad(lambda r: r.pop("camera")))
        self.assertIn("unknown: extra", bad(lambda r: r.update(extra=1)))
        self.assertIn("version", bad(lambda r: r.update(version=99)))
        self.assertIn("no reason", bad(lambda r: r["camera"].update(why_not=None)))
        self.assertIn("image hashes", bad(lambda r: r["correction"]["image"].update(file_sha256="")))
        self.assertIn("steps", bad(lambda r: r["correction"].update(steps=[])))
        self.assertIn("who made each", bad(lambda r: r["marks"]["made"]["circles"][0][0].update(points=4)))
        self.assertIn("not_measured", bad(lambda r: r["not_measured"].pop()))
        self.assertIn("each section once", bad(lambda r: r["how_made"].pop(), with_map(small())))
        self.assertIn("time zone", bad(lambda r: r.update(made_at="2026-12-26T10:00:00")))

    def test_not_measured_says_what_why_and_so_what(self):
        r = with_map(small())
        for n in r["not_measured"]:
            self.assertEqual(sorted(n), ["effect", "item", "reason"])
            self.assertTrue(all(n.values()))
        text = json.dumps(r["not_measured"])
        self.assertIn("the crop over 5.5% of the area mapped", text)
        self.assertIn("absolute roundness is untestable", text)
        self.assertIn("no tramline snapped", text)

    def test_changes_name_what_differs(self):
        a, b = small(), small()
        self.assertEqual(ev.changes(a, b), [])
        b["marks"]["circles"][0][0][0] += 1
        b["correction"]["settings"]["rectify"]["MARGIN"] = 1.0
        self.assertEqual(ev.changes(a, b), ["other marks", "other settings (rectify.MARGIN)"])


class Edges(Folder):
    def test_saved_by_the_hash_of_what_is_inside(self):
        ev.write(with_map(small()))
        ref = ev.add_edges(FID, METHOD, [an_edge()], "edges measured", ["evidence"])
        e = ev.read(ref)["edges"]
        path = self.root / e["file"]
        self.assertEqual(ev.sha256(gzip.decompress(path.read_bytes())), e["sha256"])
        self.assertIn(e["sha256"][:16], path.name)
        self.assertEqual((e["edges"], e["points"]), (1, 3))
        doc = ev.read_edges(e)
        self.assertEqual(doc["edges"], [an_edge()])
        self.assertEqual((doc["photo_pixels_sha256"], doc["map_sha256"]), (B, A))
        self.assertEqual(ev.check(), [])
        self.assertNotIn("where the edges", json.dumps(ev.read(ref)["not_measured"]))
        self.assertEqual(ev.write_edges(doc), e)                         # the same edges are the same file
        path.write_bytes(gzip.compress(gzip.decompress(path.read_bytes()).replace(b"2.1", b"2.2")))
        with self.assertRaisesRegex(ValueError, "altered"):
            ev.read_edges(e)
        self.assertIn("altered", " ".join(ev.check()))

    def test_edges_need_a_map(self):
        ev.write(small())
        with self.assertRaisesRegex(ValueError, "no"):
            ev.add_edges(FID, METHOD, [an_edge()], "x", ["evidence"])

    def test_a_new_map_drops_the_edges_found_with_the_old_one(self):
        ev.write(with_map(small()))
        ev.add_edges(FID, METHOD, [an_edge()], "edges", ["evidence"])
        new = dict(with_map(small())["map"], sha256=B)
        r = ev.read(ev.add(FID, {"map": new}, "map again", ["evidence"]))
        self.assertIsNone(r["edges"])
        self.assertEqual(sorted(s for h in r["how_made"] for s in h["sections"]),
                         sorted(s for s in ev.SECTIONS if s != "edges"))
        self.assertEqual(ev.check(), [])

    def test_only_a_map_or_edges_are_added(self):
        ev.write(small())
        with self.assertRaises(ValueError):
            ev.add(FID, {"camera": {}}, "x", ["evidence"])

    def test_problems_are_named(self):
        doc = ev.edges_document(with_map(small()), METHOD, [an_edge()])
        self.assertEqual(ev.edges_problems(doc), [])
        for change in ({"photo_px": [[1.1, 2.0], None, None]}, {"photo_px": [[1.1, 2.0], [2.1, 2.0], [3.0, 2.0]]},
                       {"map_sd_px": [0.2]}, {"flattened_on": "inside"}, {"unseen": [{"from": 2, "to": 3, "why": "x"}]},
                       {"unseen": [{"from": 2, "to": 2, "why": ""}]}, {"photo_sd_px": [0.05, -1.0, None]}):
            self.assertTrue(ev.edges_problems(dict(doc, edges=[an_edge(**change)])), change)
        self.assertTrue(ev.edges_problems(dict(doc, edges=[an_edge(), an_edge()])))
        self.assertTrue(ev.edges_problems(dict(doc, coordinates="metres")))


class Legacy(Folder):
    def test_saved_corrections_without_a_record_are_legacy_as_read(self):
        saved = sorted((ev.REPO / "data" / "geometry" / "rectify").glob("CC-*.json"))
        self.assertTrue(saved)
        for p in saved:
            was = p.read_bytes()
            rec = json.loads(was)
            s = ev.source(rec)
            self.assertEqual(s["status"], "recorded" if rec.get("evidence") else "legacy", p.name)
            if s["status"] == "legacy":
                self.assertEqual(("a camera and its lens" in s["lacks"]),
                                 not (rec["result"].get("camera") or {}).get("used"), p.name)
                self.assertIn("the wheel tracks' points", s["lacks"])
                self.assertEqual(ev.named(rec), ev.LEGACY)
            self.assertEqual(p.read_bytes(), was)

    def test_a_trace_is_told_the_record_only_while_the_correction_is_its_own(self):
        ref = ev.write(small())
        rec = {"formation_id": FID, "evidence": ref, "result": {"H": IDENTITY}}
        self.assertEqual(ev.source(rec)["status"], "recorded")
        self.assertEqual(ev.named(rec), ref["record"])
        rec["result"]["H"] = [[2.0, 0.0, 0.0]] + IDENTITY[1:]
        with self.assertRaisesRegex(ValueError, "not the one"):
            ev.named(rec)


class StandardLibrary(unittest.TestCase):
    def test_the_core_imports_without_numpy_or_opencv(self):
        code = ("import sys\nfor m in ('numpy', 'cv2', 'scipy'): sys.modules[m] = None\n"
                "from geometry import evidence, homography, rectify, shapes, trace, tramlines\n"
                "print(evidence.settings_of(rectify)['MARGIN'], evidence.packages().get('numpy'))")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ev.REPO / "src")
        self.assertEqual((r.stdout.strip(), r.stderr), (f"{rf.MARGIN} None", ""))


DRAWS = 4


@unittest.skipIf(np is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class Synthetic(Folder):
    """A synthetic photo with a lens, tilted, corrected once with everything kept; each test starts from that."""

    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.work)
        ph = render.photo(render.scene(designs.by_name()["star"], "typical", 1))
        cls.photo, (cls.w, cls.h) = cls.work / "photo.jpg", ph["size"]
        cv2.imwrite(str(cls.photo), ph["image"], [cv2.IMWRITE_JPEG_QUALITY, 95])
        cls.marks = ph["marks"]
        at = "2026-12-26T09:00:00+00:00"
        cls.marks["made"] = {"circles": [[{"points": 12, "by": "the benchmark", "at": [at, at]}]],
                             "tramlines": [[{"by": "the benchmark", "at": at}] * len(g) for g in cls.marks["tramlines"]]}
        cls.kept = {}
        with mock.patch.object(ev, "DRAWS", DRAWS), mock.patch.object(rf, "_IMAGE_TOOL", "opencv"):
            cls.rec = rf.solve_photo(FID, "synthetic", ev.file_sha256(cls.photo), cls.photo, cls.w, cls.h, cls.marks,
                                     cls.kept, image=cls.work / "rectified" / f"{FID}.jpg")
        cls.record = ev.from_correction(cls.rec, cls.kept)

    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(rf, "IMAGES", self.work / "rectified"), mock.patch.object(rf, "OUT_DIR", self.root / "rectify"),
                  mock.patch.object(rf, "_IMAGE_TOOL", "opencv"), mock.patch.object(ev, "DRAWS", DRAWS),
                  mock.patch.object(ev, "ROOT", self.root / "evidence"),
                  mock.patch.object(rf.photo_fetch, "CACHE_ROOT", self.root / "cache"),
                  mock.patch.object(trace, "DRAFTS", self.root / "drafts")):
            p.start()
            self.addCleanup(p.stop)

    def test_what_the_correction_drops_reaches_the_record(self):
        r = self.record
        self.assertEqual(ev.problems(r), [])
        self.assertTrue(all("tracks_px" not in e for g in self.rec["result"]["snapped"] for e in g))
        ok = [e for e in r["tramlines"]["sets"][0]["lines"] if e["ok"]]
        self.assertGreaterEqual(len(ok), 3)
        self.assertTrue(all(len(t) > 5 for e in ok for t in e["tracks_px"]))
        cam = r["camera"]
        self.assertTrue(cam["used"])
        for name, n in (("tracks_only", 7), ("ring_assumed", 10)):
            f = cam["fits"][name]
            self.assertEqual(len(f["covariance"]), len(f["parameters"]))
            self.assertEqual(np.array(cam["draws"][name]).shape, (DRAWS, n))
            self.assertEqual(np.array(cam["leave_one_out"][name]).shape, (len(cam["tramlines_fitted"]), n))
        self.assertAlmostEqual(cam["fits"]["ring_assumed"]["parameters"]["k"], render.CONDITIONS["typical"]["lens"], delta=0.01)
        self.assertTrue(r["ring_edge"]["found"])
        self.assertEqual(r["ring_edge"]["version"], 1)
        self.assertEqual(r["ring_edge"]["settings"]["NEAR_PX"], 3.0)
        self.assertEqual(r["ring_edge"]["circles_used"], self.rec["result"]["circles"])
        self.assertEqual(r["marks"]["made"], self.marks["made"])
        steps = [s["step"] for s in r["correction"]["steps"]]
        self.assertEqual(steps, ["marks", "outer ring", "tramlines", "homography solve", "camera", "correction chosen",
                                 "frame", "photo read", "drawn", "saved"])
        how = r["how_made"][0]
        self.assertEqual(how["packages"]["numpy"], np.__version__)
        self.assertIn("src/geometry/camera.py", how["code"]["files"])
        self.assertEqual(how["seeds"]["camera's draws"], 0)
        text = json.dumps(r["not_measured"])
        self.assertIn("in the tracks_only fit", text)
        self.assertIn("one direction only", text)
        self.assertNotIn("who or what made the marks", text)

    def test_the_hashes_are_of_the_pixels(self):
        read = {x["for"]: x for x in self.record["photo"]["read_as"]}
        img = cv2.imread(str(self.photo))
        want = rf.pixels_sha256(self.w, self.h, 3, [bytes(row.tobytes()) for row in img])
        self.assertEqual({x["pixels_sha256"] for x in read.values()}, {want})
        image = self.record["correction"]["image"]
        self.assertEqual(image["file_sha256"], ev.file_sha256(self.work / "rectified" / f"{FID}.jpg"))

    def test_the_camera_and_correction_come_again_from_the_record_alone(self):
        ref = ev.write(self.record)
        r = ev.read(ref)
        again = ev.camera_again(r)
        self.assertEqual(again, r["camera"])
        for cam in (None, again):
            got = ev.correction_again(r, cam)
            self.assertEqual(got["H"], r["correction"]["H"])
            self.assertEqual(got["size_px"], r["correction"]["image"]["size_px"])
            self.assertEqual(got["lens"], r["correction"]["lens"])

    def test_the_whole_solve_comes_again_from_the_photo_and_touches_nothing(self):
        rf.save(dict(self.rec, note="as saved"))
        saved = rf.record_path(FID).read_bytes()
        image = (self.work / "rectified" / f"{FID}.jpg").read_bytes()
        r = ev.read(ev.write(self.record))
        new = ev.solve_again(r, self.photo)
        got = ev.compare(r, new)
        self.assertTrue(got["same"], got)
        self.assertTrue(got["agree"])
        self.assertTrue(all(got["hashes"].values()))
        self.assertEqual(got["settings_differ"], [])
        self.assertEqual(rf.record_path(FID).read_bytes(), saved)
        self.assertEqual((self.work / "rectified" / f"{FID}.jpg").read_bytes(), image)
        with self.assertRaisesRegex(ValueError, "not the photo"):
            ev.solve_again(dict(r, photo=dict(r["photo"], file_sha256=A)), self.photo)

    def test_compare_holds_to_the_tolerances(self):
        """Nudges under the tolerances agree (but are not "the same"); nudges over them do not."""
        def nudged(change):
            new = copy.deepcopy(self.record)
            change(new)
            return ev.compare(self.record, new)

        def ring(px):
            def f(r):
                r["ring_edge"]["circles_used"][0][3][0] += px
            return f

        def track(px):
            def f(r):
                next(e for e in r["tramlines"]["sets"][0]["lines"] if e["ok"])["tracks_px"][1][2][1] += px
            return f

        def lens(share):
            def f(r):
                fit = r["camera"]["fits"]["ring_assumed"]
                fit["parameters"]["k"] += share * math.sqrt(fit["covariance"][0][0])
            return f
        for change, small_, large in ((ring, 0.04, 0.06), (track, 0.04, 0.06), (lens, 0.09, 0.11)):
            near, far = nudged(change(small_)), nudged(change(large))
            self.assertEqual((near["same"], near["agree"]), (False, True), change.__name__)
            self.assertEqual((far["same"], far["agree"]), (False, False), change.__name__)

        def fewer(r):
            r["ring_edge"]["circles_used"][0].pop()
        self.assertFalse(nudged(fewer)["agree"])

        def setting(r):
            r["ring_edge"]["settings"]["NEAR_PX"] = 4.0
        self.assertEqual(nudged(setting)["settings_differ"], ["ring_edge.NEAR_PX"])

        def tool(r):
            r["correction"]["image"]["tool"] = "sips"
        self.assertEqual(nudged(tool)["settings_differ"], ["image tool"])

    def test_solving_a_formation_adds_a_record_each_time(self):
        def solved(fid, url, sha, path, w, h, marks=None, details=None, *a, **kw):
            details.update(self.kept)
            return copy.deepcopy(self.rec)
        photo = {"outcome": "ok", "width": self.w, "height": self.h, "sha256": "", "path": "photo.jpg"}
        with mock.patch.object(rf, "picked_photo", lambda fid: ("synthetic", photo)), \
                mock.patch.object(rf, "solve_photo", solved), mock.patch.object(ev, "PAUSED", ""):
            one = rf.solve_formation(FID)["evidence"]
            two = rf.solve_formation(FID, why="to see it again")["evidence"]
            three = rf.solve_formation(FID)["evidence"]
        self.assertEqual(rf.load(FID)["evidence"], three)
        self.assertEqual(ev.read(two)["replaces"], dict(one, why="to see it again"))
        self.assertEqual(ev.read(three)["replaces"]["why"], "solved again: nothing changed")
        self.assertEqual(ev.check(), [])
        kept = list((self.root / "cache" / "evidence" / FID).iterdir())
        self.assertEqual([p.name for p in kept], [ev.read(one)["correction"]["image"]["file_sha256"][:16] + ".jpg"])

    def test_while_paused_solving_does_what_it_did(self):
        got = []
        photo = {"outcome": "ok", "width": self.w, "height": self.h, "sha256": "", "path": "photo.jpg"}
        with mock.patch.object(rf, "picked_photo", lambda fid: ("synthetic", photo)), \
                mock.patch.object(ev, "PAUSED", "paused"), \
                mock.patch.object(rf, "solve_photo", lambda *a, **kw: got.append((len(a), kw)) or {}):
            rf.solve_formation(FID)
        self.assertEqual(got, [(7, {})])                                   # no details asked for: solved and saved as before
        self.assertFalse((self.root / "evidence").exists())

    def draft(self):
        """What trace.py would hand the map, without tracing: the frame, the ring and the tramlines."""
        res = self.rec["result"]
        ppm = res["camera"]["px_per_m"]
        ring = np.array([rf.to_corrected(self.rec, p) for p in res["ring"]["outline"]])
        (cx, cy), s = ring.mean(0), trace.WORK / ppm
        R = float(np.hypot(*(ring - [cx, cy]).T).mean()) / ppm
        work = {"px_per_m": trace.WORK, "scale_from_corrected": s, "h_out": res["H"], "colour_map": {},
                "centre_px": [(cx + 0.5) * s - 0.5, (cy + 0.5) * s - 0.5]}
        f = trace.frame({"work": work})
        trams = [{"type": "path", "id": f"t{i}", "width": 0.25,
                  "points": [trace.to_m(f, rf.to_corrected(self.rec, p)) for p in ln]}
                 for i, ln in enumerate(res["tramlines"][0])]
        return {"formation_id": FID, "work": work, "design": {"tramlines": trams, "shapes": [
            {"type": "ring", "cx": 0.0, "cy": 0.0, "r_in": R - 1.0, "r_out": R, "fill": "flat"}]}}

    def test_a_map_is_added_and_comes_again_from_the_record(self):
        one = ev.record_correction(self.rec, self.kept)
        rf.save(dict(self.rec, evidence=one))
        trace.save_draft(self.draft())
        two, digest = ev.record_map(FID)
        r, was = ev.read(two), ev.read(one)
        self.assertEqual(ev.check(), [])
        self.assertEqual(r["replaces"], dict(one, why="crop map added"))
        self.assertEqual({s: r[s] for s in ev.SECTIONS if s != "map"}, {s: was[s] for s in ev.SECTIONS if s != "map"})
        m = r["map"]
        self.assertEqual((m["sha256"], m["version"], m["light"]), (digest, cropmap.VERSION, "field"))
        self.assertEqual(sorted(m["unknown_pct"]), sorted(cropmap.REASONS.values()))
        self.assertEqual(m["settings"]["cropmap"]["ROI_R"], cropmap.ROI_R)
        self.assertIn("EDGE_LOCAL_M", m["settings"]["vectorise"])
        self.assertEqual([h["sections"] for h in r["how_made"]][1], ["map"])
        cache = self.root / "cache" / "evidence" / FID
        self.assertEqual(cropmap.digest(cropmap.load(cache / f"{digest[:16]}.npz")), digest)
        self.assertEqual(ev.map_again(r, cache / f"{r['correction']['image']['file_sha256'][:16]}.jpg"), digest)
        three, _ = ev.record_map(FID)
        self.assertEqual(ev.read(three)["replaces"]["why"],
                         "crop map made again: the old one was made by the same map version and settings")
        other = self.draft()
        other["work"]["h_out"] = IDENTITY                                   # traced on another correction
        trace.save_draft(other)
        with self.assertRaisesRegex(ValueError, "not the current record's"):
            ev.record_map(FID)


    def test_a_map_of_an_older_version_stays_as_made_and_is_never_called_a_mismatch(self):
        one = ev.record_correction(self.rec, self.kept)
        rf.save(dict(self.rec, evidence=one))
        trace.save_draft(self.draft())
        newer = {"EDGE_NEAR_M", "EDGE_PRIOR", "EDGE_BLUR_PX", "NARROW_SHOWN", "CHANCE"}         # version 5 had none of them
        now, had = cropmap.settings(), cropmap.settings()
        had["cropmap"] = dict({k: v for k, v in had["cropmap"].items() if k not in newer}, VERSION=5)
        with mock.patch.object(cropmap, "VERSION", 5), mock.patch.object(cropmap, "settings", lambda: had):
            two, digest = ev.record_map(FID)
        before = self.path(two).read_bytes()
        old = ev.read(two)
        self.assertEqual((old["map"]["version"], old["map"]["sha256"]), (5, digest))
        self.assertEqual(ev.check(), [])                                    # whole, whatever version this code makes
        said = ev.map_differs(old)
        self.assertRegex(said, rf"^made by map version 5, and this code makes version {now['cropmap']['VERSION']}; ")
        self.assertIn("cropmap.EDGE_NEAR_M", said)
        self.assertIn("map version 5", ev.summary(old))
        image = self.root / "cache" / "evidence" / FID / f"{old['correction']['image']['file_sha256'][:16]}.jpg"
        with self.assertRaisesRegex(ValueError, "made by map version 5.*no fault in the record.*made at commit"):
            ev.map_again(old, image)
        self.assertEqual(ev.current(FID), two)                              # looking changes nothing
        three, _ = ev.record_map(FID)
        new = ev.read(three)
        self.assertEqual((new["map"]["version"], ev.map_differs(new)), (cropmap.VERSION, ""))
        self.assertEqual(new["replaces"], dict(two, why=f"crop map made again: the old one was {said}"))
        self.assertIn("map version", ev.compare(old, new)["settings_differ"])
        self.assertEqual(self.path(two).read_bytes(), before)
        self.assertEqual(ev.check(), [])

    def path(self, ref):
        return self.root / "evidence" / f"{ref['record']}.json"


@unittest.skipIf(np is None, "needs numpy, SciPy and OpenCV (the tracing environment)")
class CameraRefused(unittest.TestCase):
    def test_a_refused_fit_is_kept_with_its_reason(self):
        t = [[[float(x), 100.0 * j + 10 * i + 0.3 * (x % 3)] for x in range(0, 400, 10)] for j in range(3) for i in (0, 1)]
        entries = [{"ok": True, "tracks_px": [t[2 * j], t[2 * j + 1]]} for j in range(3)]
        ring = [[200 + 80 * math.cos(a), 150 + 80 * math.sin(a)] for a in np.linspace(0, 6, 12)]
        sol = camera.solve([e["tracks_px"] for e in entries], ring, 400, 300, samples=2)
        c = ev.plain(ev.camera_section(sol, entries, 1, False, "refused: a test"))
        self.assertEqual((c["used"], c["why_not"], c["fit_for_image"]), (False, "refused: a test", None))
        self.assertTrue(c["fits"]["tracks_only"]["parameters"])


if __name__ == "__main__":
    unittest.main()
