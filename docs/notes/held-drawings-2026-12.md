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

## Results

The check was run once, with the tracer as committed with the marks (`c875bba`). All 115 photos gave a trace and 106 have a tidied layer.

| Mark | Kept? | Result |
|---|---|---|
| 1. The faults are gone | Yes | Right count on 25 of 31 runs (81%); 18 of 31 the old way |
| 2. The new designs are plainer and no worse | Yes | Numbers 97.4 to 84.7 (13% fewer); false edges 0.74% to 0.69%; the design that rises most, `seven_on_a_disc`, by 0.07 points |
| 3. Edges | Yes | 2 clearly better, 1 clearly worse (0.9%) |
| 4. The older designs are no worse on average | Yes | False edges 2.17% to 2.16%, overlap 0.9415 to 0.9416 |
| 5. Overlap | **No** | 4 clearly better, 1 clearly worse (0.9%), but that one, `seven_on_a_disc` hard 205, loses 0.024 (0.952 to 0.928). No order or mirror line changed |

- **The miss.** Seven triangles touch at their points, so their outer edges make one seven-sided outline. The new way left that outline as it was traced: 0.3 m too small, one
  corner drawn as two, and not turned evenly. The old way replaced it by an even one that happened to lie nearer the truth. From the shapes, no turned copy was cheap enough to
  replace the uneven outline. I did not run it again to make sure, and I changed nothing after the check.
- **The other worse run**, `seven_on_a_disc` rough 205, has 1.2 points more false edges: the new outline cuts its corners a little deeper. Its sides are straighter.
- **Cause 3 shows here too, and the mend can make it a little worse.** On both hard photos of `ten_walled_cells` an end piece and a wall stand apart at one corner of each cell. The old
  way has the pieces touching on seed 204 and nearly so on 205; the new way leaves a gap of 0.2 to 0.4 m on both. The gap is too small for these marks to catch. I saw it only by looking.

## The 17 accepted formations

Traced here in the cloud on their saved corrections, `main` (`e0b2882`) against this. The measured layer is the same in every shape on all 17, and so are every order, mirror line and
centre. Four have no tidied layer and do not change: CC-2020-GB-0023, CC-2021-GB-0007, CC-2021-GB-0014 and CC-2022-GB-0012. The other thirteen change. Area is what differs
between the two drawings; "off" is how much of the drawing disagrees with the photo's map.

| Formation | Area (m²) | Numbers | Off, `main` | Off, new | What changes |
|---|---|---|---|---|---|
| CC-2020-GB-0005 | 20.2 | 156 to 120 | 9.93% | 9.99% | See below |
| CC-2020-GB-0007 | 3.5 | 238 to 226 | 5.41% | 5.43% | Hairline differences only |
| CC-2020-GB-0014 | 25.4 | 415 to 370 | 7.94% | 7.80% | The false necks round the central pentagon are gone; one bent side is a clean curve |
| CC-2020-GB-0021 | 11.0 | 90 to 49 | 3.85% | 3.93% | Kinks in the crescents' edges are gone |
| CC-2020-GB-0024 | 22.4 | 261 to 243 | 8.77% | 8.80% | Cut-off petal tips are points again |
| CC-2021-GB-0004 | 10.1 | 201 to 180 | 6.34% | 6.40% | See below |
| CC-2021-GB-0010 | 27.0 | 295 to 235 | 5.43% | 5.46% | See below |
| CC-2021-GB-0015 | 4.2 | 475 to 469 | 6.05% | 6.05% | See below |
| CC-2021-GB-0017 | 27.0 | 288 to 218 | 7.31% | 7.35% | See below |
| CC-2021-GB-0021 | 15.5 | 288 to 208 | 3.52% | 3.60% | Round knobs on the star's points are gone |
| CC-2022-GB-0004 | 5.9 | 80 to 60 | 5.59% | 5.69% | The bent outer corners are clean |
| CC-2022-GB-0011 | 13.4 | 353 to 329 | 5.82% | 5.79% | See below |
| CC-2023-XX-0002 | 52.4 | 176 to 152 | 6.93% | 6.77% | See below |

On ten of the thirteen the drawing is off by the same or up to 0.10 points more. That is cause 1 seen from the other side: a clean point fits a blunted map a little worse than a knob does.

## Is each of the seven now as good as the saved one?

By my eye, beside the photo, on drawings made in the cloud. The Mac's drawings, which count, agree on six of the seven and not on CC-2021-GB-0017: see the next section.

| Formation | As good as saved? | Why |
|---|---|---|
| CC-2020-GB-0005 | **No** | The twelve ends are clean arcs again, not tapered pieces. But a gap of about a quarter of a metre is left at one corner of each cell (cause 3), and a small spur at the other |
| CC-2021-GB-0004 | Yes, better | Knobs and false necks gone; the inner star is cleaner than saved too |
| CC-2021-GB-0010 | Yes | Triangles clean and all tips reach. Small blunt ends are left where they meet the centre disc, as in the saved one |
| CC-2021-GB-0015 | **No** | Hardly changes. The false strip at the left, the cut at the bottom and the dents are still there |
| CC-2021-GB-0017 | Yes, with two notes | The cells have round sides and clean corners, better than saved. Between four pairs of cells the path is drawn too narrow at its outer end. The outer ring stays where it was measured |
| CC-2022-GB-0011 | Yes, here | Better than the saved one, but it already was with `main` in the cloud: the wavy edges James saw hardly show here, so this check says little about them. A few blunt points are left |
| CC-2023-XX-0002 | Yes, better | The slivers inside the ring end in points and its inner edge is round |

- **CC-2021-GB-0015** is read as two-fold, so there are only two copies, both ragged, and most strips do not match closely enough to be made copies at all. It is drawn as the averaged map
  has it. Causes 1 and 2 do not act there. I did not find a general cure.
- **CC-2021-GB-0017's outer ring** lies about 0.7 m off the design's centre in the photo. `rings_off_centre` draws it where it is seen, on purpose, with and without the finer centre.
  That is an observation and not a false detail, so I left it.

## The Mac's verdicts

Added on 2026-12-29, after the check. The saved formations were traced on the owner's Mac with this branch merged with `main` (`651f630`), and the tidied drawings compared with the saved
ones by eye. Where the two differ, the Mac's verdict stands over the cloud's.

| Formation | Cloud | Mac |
|---|---|---|
| CC-2020-GB-0005 | Not as good | Not better |
| CC-2021-GB-0004 | Better | Better |
| CC-2021-GB-0010 | As good | Better |
| CC-2021-GB-0015 | Not as good | Not better |
| CC-2021-GB-0017 | As good, with two notes | **Not better** |
| CC-2022-GB-0011 | As good, on its saved correction | Better, on the newer agreed correction |
| CC-2023-XX-0002 | Better | Better |

- So three of the seven are still not good enough: CC-2020-GB-0005, CC-2021-GB-0015 and CC-2021-GB-0017. What the Mac's drawing of CC-2021-GB-0017 gets wrong was not written down
  where this session could read it.
- Four others are also better on the Mac: CC-2020-GB-0014, CC-2020-GB-0024, CC-2021-GB-0021 and CC-2022-GB-0004.
- The measured layers of all 17 are identical to those of `main` there too. All 933 tests ran, none failed and 2 were skipped.
- No saved trace is replaced by this. James decides on each.

## Limits

- Traced in the cloud, where OpenCV reads the photos a little differently from the Mac. The faults are touchy to small shifts, so the Mac's drawings can differ.
- CC-2022-GB-0011 was traced on its saved correction. The newer one is only on the Mac.
- The seven new designs were made after the faults were seen. Their photos in the check were new, the designs were not.
- One or two photos of each design and kind. A fault as rare as the miss above can be missed.
- Of copies that can't be told apart the plainest is drawn. A true small detail near a corner that only some copies show can be lost that way. It stays in the measured layer.

## Files

- `src/benchmark/held_drawings_bench.py`: the designs, the runs, the old way kept for comparison, and the marks. `tests/test_held_drawings.py`: causes 1 and 2 on made-up shapes.
  Cause 3 has no test of its own; `ten_walled_cells` on hard photos shows it.
- `data/benchmark/held-drawings-seeds-204-222-2026-12-29` (`.csv` and `.md`): every run.

All 925 tests pass in the tracing environment (Python 3.11). Two of them (`test_build_sizes`) are skipped when run from `tests/`, and pass from the repository's root.
