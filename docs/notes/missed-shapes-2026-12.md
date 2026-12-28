# Shapes missed on rough photos (28 December 2026)

James asked why the tracer misses shapes on rough photos, and for the biggest cause to be mended.

## Mostly they are not missed: they are drawn in pieces

114 rough synthetic photos, seeds 41-59. A shape counts as found when one drawn edge follows each of its edges, at least 80% of it within 0.3 m.
Today's tracer finds 34.5% of the shapes. But 89.7% of the true edge has some drawn line within 0.3 m. The rest of the gap is lines that are broken or
wobble.

**The biggest cause**: a thin straight path was kept as a path only if one end came within 2 m of a ring or another path. One that stands alone was
handed to the areas, and came out as a ragged outline with gaps. Of the 1,368 edges of 0.8 m paths that show well enough to judge, 926 were drawn mostly by outlines, and 5% of those
were found; of the 496 drawn by paths, 50%.

## The mend

`thin_paths` now also keeps a path that meets nothing (`ALONE_*`) if it is at least 5 m long, the map has flattened crop along at least 80% of it, its
centre line bows no more than 0.15 m off straight, and it does not run from one wide area to another. That crop is drawn either way: the rule
only settles whether as one path or as a ragged outline.

The last two limits came from a real photo. Without them, on CC-2020-GB-0007, nine pieces of a ring between the spokes became straight
paths. They are arcs, and bow 0.3 m. The synthetic score had not shown it.

Tried and dropped: judging how even a path's width is by thirds of its length (135 shapes against 133 on 19 photos: not worth a rule).

## On photos already seen (seeds 41-59)

| | before | after |
|---|---|---|
| Shapes found, of 1,450 | 500 (34.5%) | 773 (53.3%) |
| Edges of thin straight paths found, of 1,706 | 365 | 894 |
| All other edges found, of 1,050 | 520 | 520 |
| True edge followed by some line | 89.7% | 89.3% |
| Line on nothing, m | 2,206 | 1,826 |

No photo has fewer shapes found. **All but one of the 273 gained are on the three designs made of free-standing straight paths** (`meeting_*`), which are half the photos.
The other eight designs hardly change, so the size of the gain says as much about the test's designs as about the tracer.

## On the 17 saved formations

The measured and the shown layer are the same on 16. On CC-2020-GB-0023 one path 7.5 m long, drawn in two broken pieces before, is one path; the
outline beside it is cut differently at the junction. Nothing saved has been replaced.

## The check: marks set before it was run

Seeds 109-127, never used, once: `rough_bench.py keys --seeds 109-127` (114 photos). Old tracer (`f56507a`) and new on the same photo, by
`src/benchmark/lone_paths_bench.py`.

1. Shapes found rise by at least 10 points.
2. Edges that are not of thin straight paths: no fewer found, less 1% of those found before.
3. Line on nothing is no more than before, and true edge followed by some line falls by no more than 1 point.
4. No design has fewer shapes found.
