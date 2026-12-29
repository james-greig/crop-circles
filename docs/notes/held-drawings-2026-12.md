# The seven drawings held back on 2026-12-28 (2026-12-29)

Traced again with `main` at `7fa613c`, seven saved formations got a tidied drawing with faults the saved one does not have. James held them back.
This note finds the causes and mends the ones they share. The tidied layer only; the measured layer is not touched.

## Which change set it off

Each formation was traced here from its own photo and saved correction, with the two parts of pull request 111 turned off in turn.

- **The finer centre sets the faults off.** Without it (`finer_centre`) the drawings come out nearly as saved.
- **The thin-bar cure does not.** Without it (`exact_symmetry` as it was) little changes.

But the finer centre is not at fault. The averaged maps with and without it are almost the same. What is drawn from the map is unsteady: a shift of a few
centimetres is enough for another copy to be the flawed one.

## The causes

1. **One copy's flaw is spread to all.** Each repeat is outlined on its own, so the copies differ a little. `replicate` then takes the copy that fits the averaged
   map best and turns it round the design. The copies win by very little: 0.07 m² a copy on CC-2023-XX-0002. And the test leans the wrong way. The repeats never fall
   quite together, so averaging blunts every point. A copy with a knob or a cut-off tip fits a blunted point better than a copy with a clean one. Seen on
   CC-2020-GB-0005, CC-2021-GB-0004, CC-2021-GB-0010, CC-2021-GB-0017 and CC-2023-XX-0002.
2. **A blunted point is drawn as a round knob.** `smooth` drops a short straight edge between two others as a bump, but kept every curved one. Same formations.
3. **Pieces that meet are taken from different copies.** On CC-2020-GB-0005 the walls of a cell are paths and its curved end is an area. Each set picks its own copy, and
   the two then do not quite meet. **Not mended**, see below.

## The mend

- `copy_price`: which copy stands for a set of areas is settled by a price, as `round_outline` settles whether an outline is a circle: how far the outline lies from the map's
  edge, against how many corners it takes. Near its own corners an outline is not judged, as the map is blunt there (up to 1 m, and never more than a quarter of the shorter side).
- `_plainest`: of the copies that price can't tell apart, the one with fewest corners is taken. One with more corners has to show that they are there.
- `smooth(averaged=True)`: on an averaged map a curved edge no longer than half round a circle 1 m across is a bump too, unless it lies on a circle that was found.

No number is fitted to a formation: the 1 m, the evidence every 0.5 m and the margin of 10 are the tracer's own (`SHORT_M`, `ROUND_GRAIN_M`, `ROUND_BETTER`). The twentieth of
the outline and the quarter of a side are new, and are choices.

**Tried and dropped.** For cause 3 the paths were made exact before the rest was outlined. It closed the gap on CC-2020-GB-0005, but on 14 synthetic photos of spokes, rays and walled cells
it did harm on average (spokes hard 2: overlap 0.862 to 0.845, one shape lost). Judging all copies away from every copy's corners was tried too, and brought the knobs back.

## The marks, fixed before the check

This section was committed before any photo of the check was made. Seeds 1 to 4 were used for trials.

**The runs.** Whole pipeline, the old and the new way from the same photo (`src/benchmark/held_drawings_bench.py`), 115 photos, seeds 204 to 222, once:

- seven new designs built as the held formations are, on clean, typical, hard and rough photos, seeds 204 and 205
- the 59 designs of the finer centre's check, each on one kind of photo and one seed from 206 to 222, taken in turn. These are to show harm.

Overlap hardly sees a knob on a point. So two more things are measured. *False edges*: the per cent of drawn edges over 0.3 m from any true edge, with those true edges that far
from any drawn. *Numbers*: two for each corner of an area, one more for a curved edge.

**The marks.** Over the runs with a tidied layer:

1. **The faults are gone.** On the four designs where the right count is known (touching points, triangles on a disc, cells in a ring, slivers), at least 75% of the runs are drawn
   with exactly the design's own number of corners and curves.
2. **The new designs are drawn plainer and no worse.** A tenth fewer numbers, false edges no higher on average, and on no design higher by over 0.25 points.
3. **Edges.** At most 2% of all runs clearly worse (over 1 point more false edges), and no more than are clearly better.
4. **The older designs are no worse on average.** False edges up by at most 0.05 points, overlap down by at most 0.0005.
5. **Overlap.** At most 2% clearly worse (0.005 of overlap, 1 m² invented or a shape lost), none by over 0.02, and no order or mirror line changed.

A missed mark stays a miss.
