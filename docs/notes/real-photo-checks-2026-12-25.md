# Real-photo checks, night of 25 December 2026

Run on James's Mac, which has the photos. All 20 formations with a saved
correction; all are on the exploration side. Nothing in `data/geometry` was changed.

## 1. Measured edges (phase 3, step 2)

Code: branch `claude/lucid-heisenberg-o049m1`, first at `c044d8d`, then its final version
`cdfea7f`: every edge is placed the same. Figures: `data/benchmark/edges-real-2026-12-25.csv` and
`edges-real-final-2026-12-25.csv`.

The plan (2.7) says to stop before step 4 if the map's and the photo's
positions differ by more than their stated errors on most exploration photos.
The test, fixed before any real photo was read with it: a photo differs when over 5% of its
edge points are over two stated errors apart.

**It differs on 8 of 20, so by this test the rule is not met. But the test proved too
lenient, and the result is not settled:**

| How disagreement is counted | Photos over 5% | Stop rule |
|---|---|---|
| As fixed in advance: placed points only | 8 of 20 | not met |
| Only points with room to show a disagreement | 13 of 20 | **met** |
| Every point with no step in the photo counted too | 20 of 20 | **met** |

The photo's edge is looked for no further than half the crop's width. In narrow crop that
is often less than two stated errors, so a point there can hardly ever count as
apart, yet it fills out the total. The second count leaves such points out. It was
chosen after the results were seen. The third counts points that could not
have shown a disagreement, so it is too strict. Figures:
`data/benchmark/edges-stop-rule-real-2026-12-25.csv`. Step 4 was started on the first
count and paused on the second, for James to decide.

The session's own version of the three counts (`c7dfd11`), run here, gives the same 8, 13 and 20.

**Hard synthetic photos show it too.** An earlier version of this note said the
opposite, from the first 54 synthetic photos. On the session's full set of 144, whose true edges
are perfectly sharp, 2 of 48 clean, 2 of 48 typical and 26 of 48 hard photos are over
5% by the second count. So failing the count does not by itself mean ragged edges. Of the hard photos'
points that disagree, the map is over two of its own errors from the truth in 97% and
the photo in 5%: the map's stated error is too small there, mostly in thin crop. Whether that
is the reason on real photos too is not known, as they have no known truth. See
`docs/notes/measured-edges-2026-12.md` on the session's branch.

**What the disagreement looks like** (placed points with room, a first look):

- On 17 of 20 photos the photo puts the edge further out than the map, so the map reads
  flattened crop small: 0.09 px in the middle of the 20, 0.41 px on CC-2021-GB-0021.
- That is only part of it. With each photo's own lean taken off, 11 photos are still over 5%.
- It comes in stretches along an edge, not as single stray points: a point's difference goes with that of
  the point 15 px on as well as its neighbour's.
- Being near unknown ground or in narrow crop does not explain it.
- On average the stated errors are about the right size: the typical difference is
  0.64 to 1.26 times what they state, 0.97 in the middle. What they miss is some stretches that are much worse.

Figures: `data/benchmark/edges-lean-real-2026-12-25.csv`.

By the test fixed in advance it is also close:

- with a limit of 4.5% instead of 5%, 10 of 20; with 4%, 12, which would meet it;
- counting every photo with under half its points placed as failing, 10 of 20.

| Formation | Points placed in the photo | Apart, middle | Over two errors apart | Differs |
|---|---|---|---|---|
| CC-2020-GB-0005 | 90% | 0.31 px | 5.1% | **yes** |
| CC-2020-GB-0007 | 72% | 0.34 px | 3.8% | no |
| CC-2020-GB-0014 | 86% | 0.21 px | 2.4% | no |
| CC-2020-GB-0021 | 90% | 0.26 px | 3.9% | no |
| CC-2020-GB-0023 | 86% | 0.24 px | 4.9% | no |
| CC-2020-GB-0024 | 32% | 0.46 px | 4.7% | no |
| CC-2021-GB-0001 | 21% | 0.83 px | 6.9% | **yes** |
| CC-2021-GB-0004 | 81% | 0.41 px | 7.7% | **yes** |
| CC-2021-GB-0007 | 3% | 0.61 px | 4.4% | no |
| CC-2021-GB-0010 | 61% | 0.25 px | 3.3% | no |
| CC-2021-GB-0014 | 87% | 0.20 px | 1.7% | no |
| CC-2021-GB-0015 | 82% | 0.27 px | 8.2% | **yes** |
| CC-2021-GB-0017 | 56% | 0.41 px | 4.4% | no |
| CC-2021-GB-0021 | 50% | 0.60 px | 11.2% | **yes** |
| CC-2022-GB-0004 | 80% | 0.33 px | 3.3% | no |
| CC-2022-GB-0007 | 81% | 0.42 px | 5.3% | **yes** |
| CC-2022-GB-0011 | 59% | 0.35 px | 7.8% | **yes** |
| CC-2022-GB-0012 | 56% | 0.69 px | 10.9% | **yes** |
| CC-2023-GB-0005 | 70% | 0.27 px | 1.0% | no |
| CC-2023-XX-0002 | 61% | 0.26 px | 1.8% | no |

**Many edges cannot be placed in the photo at all.** The share placed is 71% in
the middle of the 20, but 3% on CC-2021-GB-0007, 21% on CC-2021-GB-0001 and 32% on
CC-2020-GB-0024. The usual reason is that the two crops are too alike in
brightness, though the map tells them apart by colour. There the edge has only the map's position,
with its larger error. The synthetic photos do not show this.

**Placing them by colour hardly helps.** The same session's trial (`81a51d3`) places
edges by the map's own colour mix. On these 20 photos that adds 0.6% of the points in the
middle and 6.3% at most (CC-2021-GB-0001), and on all but one it places fewer points than brightness does.
On CC-2021-GB-0004 the two ways disagree on 17% of the points both place. The made pictures
had suggested much more. Figures: `data/benchmark/edges-colour-real-2026-12-25.csv`.

## 2. Pull request 95 (small discs) with today's main

`main` at `5cd6a12`, with and without pull request 95, on the 18 re-traced
formations with the corrections agreed on 24 December. Overlap with one crop map per
formation, made on `main`; the map is not truth. Figures:
`data/benchmark/pr95-real-2026-12-25.csv`.

- Measured layer: 14 of 18 score the same, 2 higher and 2 lower, by at most 0.0009.
- Tidied layer: 15 the same, 2 higher and 1 lower, by at most 0.0009.
- CC-2021-GB-0017's measured layer gains one arc, and CC-2022-GB-0012's walls are
  cut into 42 paths instead of 40. Both were seen before the ring fix (#96) too.

So the two fixes work together on real photos. The benchmark of the two together is run in the cloud.

## 3. Main against the night's branches together (synthetic photos)

`main` at `5cd6a12` against a trial copy of it with pull request 95, the OpenCV photo
reader, the size fix and the new code of steps 2 and 3 and the harder designs, as they stood at 22:00.
Default benchmark set, seed 3 only, both on the same Mac: 100 runs each, 189 layers compared.
All 792 tests pass on the trial copy. Figures: `data/benchmark/combined-2026-12-25.csv`.

- **Discs under 10 m, whole pipeline, as measured:** middle error 13.5 mm on main, 3.8 mm combined. They read
  12.8 mm small on main and 1.6 mm small combined.
- **Overlap with the truth, whole pipeline:** measured layer 21 of 60 better and 24 worse by over 0.002, level on average
  (+0.0001; from -0.024 to +0.030). Idealised layer 10 of 54 better, 10 worse, +0.003 on average (-0.064 to +0.099).
- **Vectoriser alone:** no layer worse by over 0.002.
- **Checks of planted features:** 360 of 479 pass on main, 365 combined.
- Worst: the idealised layer of `extra_disc` on a typical photo, which gains 14 m² of invented
  crop. That layer was already known to swing on small changes.

**Which branch does what** (each alone against main, same photos; whole pipeline, as measured;
better or worse by over 0.002 in overlap):

| | Better | Worse | Average | Lowest | Discs under 10 m, middle error (main 13.5 mm) |
|---|---|---|---|---|---|
| Pull request 95 | 25 of 60 | 0 | +0.0017 | -0.001 | 3.8 mm |
| OpenCV photo reader | 18 of 60 | 32 | -0.0015 | -0.024 | 13.2 mm |

- **Pull request 95** gives the disc gain. In the idealised layer 6 of 54 are better and 3 worse (lowest
  -0.015), and invented crop goes from 175 to 180 m² in all.
- **The OpenCV reader** gives nearly all the losses. It is worse on clean photos (-0.0055 on average) and
  typical ones (-0.0028), and better on hard ones (+0.0036). In the idealised layer it swings from -0.046
  to +0.097, +0.003 on average.

One seed only. Figures: `data/benchmark/branches-2026-12-25.csv`.

## 4. The false-arc fix, first version, on the 18 real formations

Branch `claude/zen-bardeen-04srg5` at `fc08054`, on `main`, against pull request 95 alone.

- **16 of 18 traces are the same.** No thin curve was lost, and no false arc was there to remove.
- **Wheel tracks looked for again** moved on CC-2022-GB-0012 and CC-2020-GB-0024, and seen on the photos the new
  places are right.
- **CC-2022-GB-0012 loses a real disc**, about 74 m²: overlap with the crop map falls from 0.860 to 0.829. The
  map still has the disc. It joins a flattened band by a thin neck, and simplifying the outline (`smooth` in
  `vectorise.py`) cuts across the neck. That fault is older than the fix, which only brings it out.
- **CC-2020-GB-0024's** measured layer falls from 0.879 to 0.873; not looked into.

So this version should not be merged. The session has been told.

## 5. The shape proposers on the 18 real formations

Branch `claude/pensive-dirac-4nox5q` at `0a2896d` (built before map version 5). Its own scores are on synthetic
photos only. There is no truth here, so this asks whether some circle, arc or straight line offered runs along the edge
the crop map shows (within 0.30 m, facing the same way, half its own length on the map's edge). Free curves are left
out, as they follow anything. Per formation: `data/benchmark/proposers-real-2026-12-26.csv`.

| | Middle | Lowest | Highest |
|---|---|---|---|
| Map edge followed by a shape | 94.9% | 78.5% (CC-2021-GB-0007) | 99.4% |
| The same, looked for 1.5 m aside (chance) | 3.6% | 0.9% | 15.2% (CC-2023-GB-0005) |
| Proposals | 2,480 | 682 | 6,255 |
| Seconds, with other work running | 30 | 13 | 61 |

- **It carries over to real crop, less well than on synthetic photos.** Under 90% on 7 of 18. On the two photos looked
  at (CC-2020-GB-0024 and CC-2021-GB-0007) what is not followed is mostly ragged rim and specks inside flattened crop.
- **The list is long**, and longest where the map is roughest. The fit has to cope with that.
- **Against main's own measured traces, 1,913 of 3,136 edges (61%) have a close proposal; 21 of 3,081 by chance.** That
  is not a miss rate. The trace is not the truth, and on the five formations looked into most of the rest are edges the
  map does not show there or shows too raggedly to face one way, or pieces of a ring that is offered whole.
- **The map is the limit**, not the detectors: an edge missing from it is not offered.

## 6. The false-arc work, later version, on the 18 real formations

Branch `claude/zen-bardeen-04srg5` at `4dfe755`, on `main`, against pull request 95 alone. It adds a fix for the lost
disc of section 4: an arc went the short way round its circle whatever its points did. It also checks that a simplified
outline still encloses what was traced, to within 6.25 m².

- **The disc is back:** CC-2022-GB-0012's overlap with the map is 0.862 (0.860 with 95 alone, 0.829 in section 4).
- **CC-2022-GB-0011's tidied layer** gets back flattened triangles it had painted over: 0.857 to 0.862.
- **CC-2020-GB-0024's measured layer** is still lower, 0.873 against 0.879.
- The other 15 are within 0.0002 in both layers. All 728 tests pass.

A flattened patch under 6.25 m² could still be lost to simplifying an outline.

## 7. The measured edges with the map's honest error: the agreed run

Branch `claude/lucid-heisenberg-o049m1` at `430372e` (code of `255f1eb`, called final before this run). Run **once**
on the 20 photos. How it would be judged was fixed first: over 5% of the points with room, on most of the photos. Per
formation: `data/benchmark/edges-map-error-real-2026-12-26.csv`.

**12 of 20 are over 5%. The plan's stop rule is met: step 4 stays stopped.**

| Photos over 5% | Before | Now |
|---|---|---|
| **Only points with room (the count agreed)** | 13 of 20 | **12 of 20** |
| Placed points only (first fixed in advance) | 8 of 20 | 3 of 20 |
| Every point | 20 of 20 | 19 of 20 |

- **The new error helped, and not enough.** The middle photo went from 6.2% to 5.3%; CC-2021-GB-0021 from 12.6% to
  5.5%. Three photos got worse, CC-2022-GB-0007 most: 5.9% to 11.2%, as its stated error became smaller.
- **It is close.** Six of the 12 lie between 5.1% and 5.9%, and one of those, CC-2021-GB-0007, rests on 51 points. The
  mark is not moved for that.
- Points with room fell from 79,845 to 74,870 (6%). Every position is the same as before.
- **What is left is not explained by the faults the synthetic photos have.** There the same error leaves 0 of 44 hard
  photos over 5%. So real photos have something more: ragged edges, or a fault of the map the synthetic photos lack.
  The map reading flattened crop small on 17 of 20 (section 1) points to the second for some of it; that is being
  looked into on `geometry/map-lean`.

## 8. The tidied layer about its own centre, on the 18 real formations

Branch `geometry/tidy-centre` at `743106c`, against `main`. The harder designs showed that the tidied layer sits off
centre. The cause: the map's small copy was made half a pixel off the point it is turned about (`_disc_map`). On a test
design 64 m across the centre found was 0.141 m off; it is now exact.

Overlap of the tidied layer with the crop map. The measured layer is the same on all 18; four have no tidied layer.

| Formation | Before | After |
|---|---|---|
| CC-2020-GB-0005 | 0.652 | 0.690 |
| CC-2020-GB-0007 | 0.822 | 0.851 |
| CC-2020-GB-0014 | 0.835 | 0.843 |
| CC-2020-GB-0021 | 0.843 | 0.869 |
| CC-2020-GB-0024 | 0.846 | 0.858 |
| CC-2021-GB-0004 | 0.860 | 0.874 |
| CC-2021-GB-0010 | 0.853 | 0.883 |
| CC-2021-GB-0015 | 0.879 | 0.886 |
| CC-2021-GB-0017 | 0.741 | 0.747 |
| CC-2021-GB-0021 | 0.925 | 0.933 |
| CC-2022-GB-0004 | 0.851 | 0.850 |
| CC-2022-GB-0011 | 0.857 | 0.889 |
| CC-2023-GB-0005 | 0.717 | 0.721 |
| CC-2023-XX-0002 | 0.819 | 0.824 |

- **13 of 14 fit better, by up to 0.038; the other is 0.0008 lower.**
- **CC-2021-GB-0017:** the thin arcs that link the discs are now all drawn, as in the photo. Some were missing.
- **CC-2021-GB-0004:** better overall, but its small triangles just right of the centre are more broken up than before.
- The saved traces with a tidied layer were made with the old centre.

### The benchmark: the centre fix alone, and with the false-arc work

Default suite, seed 3, all on this Mac, against `main`: whole pipeline, tidied layer, 18 layers a condition. "Both" adds
`claude/zen-bardeen-04srg5` at `4b37a2e`, which holds pull request 95. Every run: `data/benchmark/tidy-centre-2026-12-26.csv`.

| | main | centre fix | both |
|---|---|---|---|
| Mean overlap, clean | 0.831 | 0.909 | 0.909 |
| Mean overlap, typical | 0.817 | 0.883 | **0.897** |
| Mean overlap, hard | 0.818 | 0.867 | **0.881** |
| Invented area, clean, m² over 18 | 52 | 54 | 56 |
| Invented area, typical | 52 | 81 | **54** |
| Invented area, hard | 71 | 89 | **57** |

- **The centre fix alone:** 80 of 89 tidied layers better, 3 worse (by up to 0.022), the measured layer the same everywhere,
  all 712 tests pass. But a sharper average also sharpened the smeared wheel tracks, so there were more false arcs.
- **With the false-arc work** that is undone, and no whole-pipeline tidied layer is worse than `main`. **They belong together.**
- **One loss:** with both, the tracer alone on typical photos (stage A) reads the measured layer of `spokes` and
  `spokes_one_missing` 0.013 and 0.019 lower. That comes from the false-arc branch, not from the centre.
- **The harder designs** (seed 1, whole pipeline, centre fix alone against `main`): 32 of 33 tidied layers are better, by 0.018
  to 0.121; one on a hard photo is 0.022 worse (see the CSV). The measured layer is the same. Invented area falls a little.
- **The one that got worse is mended by the two together.** `no_linking_arcs`, seed 1, whole pipeline, with
  `claude/zen-bardeen-04srg5` at `21b52bf` (which now holds the centre fix): tidied overlap 0.813 (`main`), 0.791 (centre
  alone), 0.945 (both) on the hard photo, and 0.785, 0.873, 0.945 on the typical one. No invented area is left on either.
  The other harder designs have not been run with both.

## 9. The measured edges on the better crop map: one run

Branch `claude/lucid-heisenberg-o049m1` at `a0abc2c` (code of `8486658`, called final before this run): map version 6, which
reads each crop's brightness beside the edge, and the map's stated error set for it on synthetic photos. Run **once** on the 20
photos, with the count agreed before section 7. Per formation: `data/benchmark/edges-map6-real-2026-12-26.csv`.

**9 of 20 are over 5%. The stop rule (most of the photos) is not met, narrowly.**

| Photos over 5% | Map version 4 (section 7) | Map version 6 |
|---|---|---|
| **Only points with room (the count agreed)** | 12 of 20 | **9 of 20** |
| Placed points only | 3 of 20 | 3 of 20 |
| Every point | 19 of 20 | 20 of 20 |

- **It is a test of a new map, not a second try at the old one,** but it does follow a run that failed, and should be read
  knowing that. The map was changed for a fault shown on synthetic photos, and no setting was chosen on these photos.
- **Not from wider errors:** the stated error became smaller on 18 of 20 photos, and points with room rose from 74,870 to 77,317.
  The middle photo went from 5.3% to 4.7%.
- **It hangs on the mark.** At 4.5% instead of 5% it would be 11 of 20, and met. CC-2020-GB-0005 is over by 0.05 points,
  and CC-2021-GB-0007 rests on 63 points.
- **CC-2022-GB-0007 got worse again,** 11.2% to 14.9%. Its correction is known to be poor, and it is the one photo where map and
  photo plainly disagree.
- Few edges can be placed by brightness on some photos (3% on CC-2021-GB-0007), as before. A fit there has only the map.

Whether step 4 starts is for James.

## 10. The saved traces against main's tracer (26 December, after pull request 102)

The 18 formations traced with main's tracer (`d7f73ad`; the same tracer code as `21b52bf`) against the saved traces, both scored on the
same crop map. Twelve have a tidied layer and the same correction, so only those are compared here. CC-2022-GB-0011 was saved on another correction
and CC-2020-GB-0023 was not run. No saved trace was changed.

| Formation | Tidied, saved | Tidied, new | Seen in the picture |
|---|---|---|---|
| CC-2020-GB-0005 | 0.652 | 0.690 | cross-bars now all arcs; small gaps at some corners |
| CC-2020-GB-0007 | 0.822 | 0.851 | petals more even |
| CC-2020-GB-0014 | 0.835 | 0.843 | fewer notches at the ring, two new ones by the star |
| CC-2020-GB-0021 | 0.843 | 0.869 | little changed |
| CC-2020-GB-0024 | 0.846 | 0.857 | little changed; measured layer 0.879 to 0.873 |
| CC-2021-GB-0004 | 0.860 | 0.874 | **false strokes beside the centre** |
| CC-2021-GB-0010 | 0.853 | 0.883 | edges straighter, centre drawn as a disc |
| CC-2021-GB-0015 | 0.879 | 0.886 | little changed |
| CC-2021-GB-0017 | 0.739 | 0.745 | windows more even, one more arc found; **one arc drawn twice** |
| CC-2021-GB-0021 | 0.925 | 0.933 | little changed |
| CC-2022-GB-0004 | 0.851 | 0.850 | little changed |
| CC-2023-XX-0002 | 0.819 | 0.824 | centre cleaner; **a false hairline inside the ring** |

The three faults in bold are not in the traces made with the tracer before pull request 102, so they came with it. All three score
better on the map: the overlap does not notice a thin false piece. "None worse" in the check before the merge was by score alone.

Traced with each fix alone, all three faults come with the centre fix; the false-arc work alone has none of them. On CC-2021-GB-0017 the centre
fix alone draws the thin arcs in all eight places between the discs, as the photo's map faintly shows; with the false-arc work added, three are
dropped.

## 11. Map version 6 on grainy photos (26 December)

Section 9's 9 of 20 used map version 6, and is **not settled**. On CC-2021-GB-0017 and CC-2023-GB-0005, the two photos looked at, most of the
flattened crop version 6 adds to version 5 (72% and 76% of the pixels) lies round specks in crop the photo shows standing. Version 5 has
specks in the same places, but smaller and fewer. At the edges of broad flattened crop version 6 stays the better map on synthetic photos, coarse grain included.
How many of the other 18 are affected, and whether the count of 9 changes, is not known. The synthetic grain does not reproduce the fault.
