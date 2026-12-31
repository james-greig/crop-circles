# Parts the tidied drawing dropped after they had been found (2026-12-31)

Two of the nine drafts made from smaller photos lost parts in the tidied layer that the measured layer has. Both designs turn three-fold, and both tidied drawings
lost only some of the repeats. The averaged map holds all of them, so the loss had to come after it. A picture of each step showed where. The tidied layer only; the measured layer is not touched.

## The causes

1. **A ring's two edges were given one radius** (CC-2023-GB-0023, the top small ring). A thin ring that crosses another is drawn as two circles, a flattened one with a standing one on it.
   `exact_symmetry` gives circles whose centres are copies of one point the mean of their radii. Two circles about the *same* centre passed for copies too, so both became 9.556 m
   and the ring had no width left. It drew nothing.
2. **Paths stayed under an area drawn over them** (CC-2024-GB-0007, six of nine). Areas are drawn after paths. `repaint_covered` brings back what an area covers whole, give or take
   0.25 m, but a path runs on into what it meets. These six stuck out of the area at one end, so they were not asked about, though the area hid nearly all of each.

## The mend

- `_one_radius`: circles about one place (within the 0.5 m that `exact_symmetry` already uses) are never copies of one another. Where a centre has several, each shares its radius with those of its kind (flattened, standing, ring) nearest
  it in size at the other centres. Where every centre has one, nothing changes.
- `_uncover`: after `repaint_covered` has done what it did before, each path that a later area still lies over is asked about on its own. It is drawn after that area if the drawing then matches
  the averaged map better, and stays hidden if not.

Neither has a new number to set.

**Found on a trial photo.** The first version asked for exactly the same centre. On `four_rings_crossing` (hard, seed 1) the ring's two circles came out 4 mm apart and it vanished as before.

**Left as it is.** A third way to lose parts turned up in a trial design whose star repeats nine-fold and whose paths repeat three-fold: `band_symmetries` averages the outer part nine ways,
and the ends of the paths, there in three copies of nine, go. That is a choice made before anything is drawn, on another question (which order a ring has), and neither formation has it.
The design was changed to one that is three-fold throughout.

## The marks, fixed before the check

This section was committed before any photo of the check was made. Seeds 1 to 4 were used for trials.

**The runs.** Whole pipeline, the old and the new way from the same photo (`src/benchmark/kept_parts_bench.py`), 131 photos, seeds 420 to 439, once: six new designs with such rings and paths,
on clean, typical, hard and rough photos, three seeds; and the 59 designs of the finer centre's check, each on one kind of photo and one seed. These are to show harm.

**The marks.** Over the runs with a tidied layer:

1. **Parts are kept.** On the new designs the true shapes lost are at least halved.
2. **The new designs are drawn better.** Overlap higher on average, and at most 2% clearly worse (0.005 of overlap, 1 m² invented or a shape lost).
3. **The older designs come to no harm.** At most 2% clearly worse. On no run at all is overlap down by over 0.02, or an order or mirror line changed.
4. **False edges** (per cent of drawn edges over 0.3 m from any true one, and the reverse) no higher on average, and at most 2% of runs clearly worse (over 1 point).

A missed mark stays a miss.

## Results

The check was run once, with the tracer as committed with the marks (`2931873`). All 131 photos gave a trace and 126 have a tidied layer. Every mark is kept.
Figures by run: `data/benchmark/kept-parts-check-2026-12-31.csv`.

| Mark | Kept? | Result |
|---|---|---|
| 1. Parts are kept | Yes | True shapes lost on the new designs 47 to 9 (72 runs) |
| 2. The new designs are drawn better | Yes | Overlap 0.937 to 0.953, none clearly worse |
| 3. The older designs come to no harm | Yes | 54 runs, none clearly worse, no order or mirror line changed |
| 4. False edges | Yes | 1.74% to 0.90%, none clearly worse |

- **The nine still lost** are on three rough photos, and both ways lose them. On the two looked at (eight of the nine) the cause is another: a thin path comes out of rough crop faint and broken, and the search for paths takes
  only part of it or none.
- **On 23 of the 54 older runs** 109 radii in all move by 1.6 cm at most (7 by over 1 cm), and nothing else changes: circles that lie one inside the other used to be given one radius.
- **What this does not show.** The new designs were made to have the two faults, so the size of the gain says nothing about how often real drawings have them. For that, see the real formations.

## The real formations

Every saved formation with a correction, old way and new from the same input: 26 have a tidied drawing.

- CC-2023-GB-0023: the ring is back. Overlap with the photo's crop map 0.654 to 0.735.
- CC-2024-GB-0007: the six paths are back. 0.827 to 0.857.
- CC-2021-GB-0009: one spiral arm reaches its outer end again. 0.845 to 0.847.
- CC-2021-GB-0002, CC-2021-GB-0017 and CC-2026-GB-0009 change by 0.4 m² or less, and the other 20 not at all.

The first three are drafts and were traced again. No accepted trace was replaced.

**Tests.** `test_core.py` and `test_vectorise.py` had their `unittest.main()` in the middle, so run as files they left out the 36 tests after it. It now stands at the end of both.
