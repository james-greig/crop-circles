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
