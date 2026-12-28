# Thin bars that vanished from the tidied layer (2026-12-27)

`finer-centre-2026-12.md` found a photo of `four_thin` whose thin bars were drawn as shapes with no area. James asked for that to be mended.

## The cause

When a design has a symmetry, the tidied layer makes its copies exact (`exact_symmetry` in `src/geometry/vectorise.py`). It gathers corners that fall within half a
metre of one another, once turned, and puts them all in one place. It never asked whether two of those corners belong to the same shape. The two corners at the end
of a bar under half a metre wide do fall that close, so they were put in one place. The bar then came to a point at that end. If it happened at both
ends, nothing was left. Wider shapes with two corners close together lost a sliver.

The step dates from 21 December. The finer centre did not cause it. A small shift of the centre can tip a bar from just over half a metre to just under.

## What was fixed before any result

This section was committed before any photo of the check was made.

**The change.** Two points of one shape are never put in one place. A point may join the others only if it stays at least half as far from each
point of its own shape as it was. The nearest are matched first, so each corner of a bar finds its own copies. Corners of different shapes may still meet, as before.
A shape with two or more corners within half a metre of the centre is no longer drawn to a point there.

**What was tried first.** On the photo where the fault was found, the lost polygons get their area back (0 to 31 m²). On photos of seeds 1 and 3 already used
on this branch, no shape loses half its area either way, and the drawings that change are level or a little better.

**The runs.** Whole pipeline, the old and the new way from the same photo on the same machine (`src/benchmark/thin_ends_bench.py`), 119 photos in all:

- ten new designs, on clean, typical and hard photos, seeds 6 and 7. Eight have thin bars, blades or arcs, 0.1 to 1 m wide. Two have wide parts with corners close together.
- the 59 designs of the finer centre's check, seed 6, each on one kind of photo taken in turn. These are to show harm, if there is any.

**The marks.** All must hold, over the runs with a tidied layer.

1. **No shape vanishes.** No polygon loses over half its area in the step that makes copies exact.
2. **No outline is twisted.** None newly crosses itself in that step.
3. **Drawings get better, not worse.** More are clearly better than clearly worse (overlap by over 0.005, over 1 m² of invented area, or a shape lost). At most 2% are
   clearly worse, and none is lower by over 0.02 in overlap.
4. **Nothing else changes.** No order and no mirror line changes, and the measured layer is identical on a sample of photos.

If no shape vanishes the old way either, the check says nothing about the cure, and this note will say so. A missed mark stays a miss.

## Results

All 119 photos gave a trace, and 109 got a tidied layer. The cure changed 18 of the 109 drawings. All four marks are kept.

| Mark | Kept? | Result |
|---|---|---|
| 1. No shape vanishes | Yes | 8 shapes on 5 photos lost over half their area the old way; none does now |
| 2. No outline is twisted | Yes | None, either way |
| 3. Drawings get better, not worse | Yes | 7 clearly better, 1 clearly worse (0.9%; the limit was 2%). The largest loss of overlap is 0.002 |
| 4. Nothing else changes | Yes | Same order and mirror line on all 109; measured layer identical on the 49 photos sampled (seeds 1 to 4) |

The old way did lose shapes on these photos, so the check does test the cure.

- **Where it helps:** thin bars and blades. The largest gains in overlap are `six_needles` hard 6 (0.860 to 0.901), `twelve_slivers` hard 7 (0.853 to 0.884) and
  `five_slats_aside` typical 7 (0.834 to 0.857).
- **The one that is worse:** `three_and_four` typical 6 has 1.2 m² more invented area (8.9 to 10.1 m²). Its overlap is level. This drawing was already poor:
  0.74 against 0.98 for the measured layer, as the whole design is tidied as 4-fold and has a 3-fold part.
- **The 59 older designs:** hardly touched. Of the 55 with a tidied layer, 3 change, and none loses over 0.001 of overlap.

## With today's main

While the check ran, main took in another change to `vectorise.py` (pull request 110: rounding undone where it does harm, and no tidied layer where averaging would lose
the thin crop). It merges into this branch without conflict. I drew the 49 sample photos with and
without it. 48 are the same in both layers. The 119 photos were run before that merge and were not run again.

The other one is `strip_ring` hard 3, where main's new check undoes the rounding. The symmetry is then read rightly (10-fold, where it was 2-fold), but the drawing
overlaps the true design less: 0.952 to 0.918 for the measured layer, 0.945 to 0.924 for the tidied one. This comes from main's change, not from the mended bars. The note
on that change (`outline-and-thin-crop-2026-12.md`) says its checks did not act in its own benchmark runs, so this is a case worth looking at.

## Limits

- Synthetic photos only, one or two seeds. No real photo was used, and no saved trace was drawn again.
- The lost shapes came from three designs: `five_slats_aside`, `eight_spokes` and `twelve_slivers`.
- The cure stops this one step from destroying thin shapes. It does not make thin shapes accurate. The scorer still counts the bars of `five_slats_aside` and
  `three_slats` as lost on clean and typical photos, in the measured layer as well as the tidied one. Those bars are 0.4 to 0.45 m wide.
- On typical photos `eight_spokes` still fits worse tidied than measured (0.82 against 0.89 on seed 7), the same before and after. I did not look into why.

## What I suggest

Keep it. Next, the false mirror lines, with their own marks and new photos. They add a symmetry that is not there, and they are most of what is left of the tidied layer's loss.

## Files

- `src/benchmark/thin_ends_bench.py`: the runs, the old way kept for comparison, and the marks. `tests/test_thin_ends.py`: the tests.
- `data/benchmark/thin-bars-seeds-6-7-2026-12-27` (`.csv` and `.md`): every run.

All 870 tests pass with that main merged in, in the tracing environment (Python 3.11), none skipped.
