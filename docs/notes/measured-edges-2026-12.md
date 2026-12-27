# Measured edges (phase 3, step 2; December 2026)

Code: `src/geometry/boundaries.py`, tests `tests/test_boundaries.py`, benchmark
`src/benchmark/edge_bench.py`. Nothing in `data/geometry` was changed, no real
record was written (`evidence.PAUSED` is untouched), and step 4 was not started.
First built on `main` at `7557b6b`, with map version 4; now merged with map version 6.

**In short**

- On synthetic photos the edges work. Placed in the photo, an edge lies within 4.4 mm of the
  truth on clean photos, 5.3 mm on typical and 11.2 mm on hard ones (middle error). That is a third
  or more better than the map's own position. Planted departures of 5–20 cm are kept.
- On real photos many edges cannot be placed in the photo at all: 71% of points are placed in
  the middle photo of 20, and only 3% in the worst.
- **The plan's stop rule is not settled.** By the test fixed in advance it is not met (8 of 20
  photos). By a fairer count, chosen after the results were seen, it is met (13 of 20).
  Step 4 should wait for James.
- **The map's stated error has since been made honest** on synthetic photos, without moving any edge
  ("The map's stated error, set again", below).
- **With that error 12 of 20 real photos disagree, by the count agreed beforehand. The stop rule is met: step 4 stays
  stopped.** (Run on the Mac by another session, on `430372e`.)
- **A better crop map (version 6) is now merged into this branch**, and the map's error was set once more for it
  ("With map version 6", below). The real photos are to be run once on it, as a new map.

## What it does

1. **Finds** each edge with the probability map, at its 50% line. The line is cut
   wherever the map is unknown (wheel tracks, low contrast, outside the photo).
   Nothing is joined across a cut.
2. **Places** it in the photo as taken, at a point every 3 px. The brightness of
   each crop is read 2–5 px its own side of the edge, near that spot. The edge
   is where the photo passes halfway between the two. It is looked for no more
   than 4 px from the map's edge, nor past the middle of the crop on either side.
3. **Keeps both positions**, in photo pixels, each with its stated error. A point the
   photo cannot place keeps only the map's position, and says why.

No point is moved towards a circle, a line, a centre or its neighbours. Neighbours
are used only to read how bright each crop is, and which way the edge runs. Two
kinds of small thing are left out, and counted: closed specks under 12 px round,
and cut-off pieces under 3 px long.

## Synthetic photos

These figures are for the first finished version (`cdfea7f`), with map version 4. The map's stated error, and then the
map itself, have changed since: see the two later sections.

How they were scored:

- The whole correction runs, then the map, then the edges. Edges are held against the
  design's true outline, through the true camera.
- 20 library designs on seeds 1 and 2, and the two designs with planted departures on
  seeds 1–4, each clean, typical and hard: 144 photos. Seeds 101–108 were not run.
- Settings were chosen on seeds 1 and 2 of the departures and the first designs of seed 1,
  before the rest were scored. They were fixed before any real photo was read.
- The vectoriser itself is skipped to save time; the line tracer's ring and tramlines are
  used instead. One photo done both ways gave the same middle error within 0.2 mm.

Full tables: `data/benchmark/edges-2026-12-25.md`; per photo: `edges-2026-12-25.csv`.

| | Clean | Typical | Hard |
|---|---|---|---|
| Middle error, map | 6.7 mm | 8.7 mm | 19.1 mm |
| **Middle error, photo** | **4.4 mm** | **5.3 mm** | **11.2 mm** |
| 95% within, map | 20 mm | 33 mm | 110 mm |
| **95% within, photo** | **13 mm** | **17 mm** | **48 mm** |
| False ovalness of round discs laid in a swirl, map: middle (largest) | 2 (8) mm | 27 (40) mm | 87 (152) mm |
| **... photo** | **1 (5) mm** | **2 (13) mm** | **10 (77) mm** |
| Standing centres, false ovalness, map | 4 (9) mm | 5 (18) mm | 7 (60) mm |
| **... photo** | **2 (4) mm** | **2 (7) mm** | **8 (15) mm** |
| Thin paths (under 1 m wide), middle error, map | 6.9 mm | 13.4 mm | 47.4 mm |
| **... photo** | **4.5 mm** | **5.2 mm** | **11.9 mm** |
| Planted departures within the plan's mark (2 cm; 4 cm on hard), photo | 44 of 44 | 43 of 44 | 41 of 44 |
| Truth within two stated errors, map | 99.3% | 98.5% | 92.9% |
| **... photo** | **97.9%** | **97.4%** | **95.2%** |
| Stated over real error, photo (1 is honest; the plan allows 2.5) | 1.19 | 1.14 | 1.06 |
| True edge found, map | 98.9% | 99.8% | 97.9% |
| **... placed in the photo** | **98.0%** | **99.1%** | **95.2%** |
| False edge, photo: metres a photo (most) | 0 | 0 | 0.33 (6.8) |
| Time to measure the edges, seconds a photo | 0.3 | 0.3 | 0.3 |

"True edge found" leaves out the pictogram, as the plan does: its map covers only the part
round one circle, so 34–45% of its edge is found. The full tables include it.

- **False ovalness (plan test 2).** Crop laid in a swirl makes the map read round discs as
  oval, by 27 mm on typical photos. The photo's position removes most of it.
- **Planted departures.** Flaws of 5, 10, 15 and 20 cm read 48–57, 96–105, 148–151 and 191–210 mm
  in the middle. All four misses are on seed 4. Three are discs with 80–87 degrees hidden under
  wheel tracks, where a wave has to be guessed across the gap; the fourth is a 5 cm bow read as 8 mm.
- **Stated errors.** The multipliers were set on seeds 1–2 (photo 1.15, map 0.8). On photos not used to
  set them the photo's figures hold: 97.6%, 97.3% and 95.0% within two (seeds 2–4, which include six of the
  photos used). The map's falls to 92.9% on hard photos, just under the plan's 93%.

## Real photos

This cloud machine cannot reach the photos' site, so the 20 exploration formations
were read on James's Mac by another session, with this code (`c044d8d`, `81a51d3`,
`7d10919`). Its write-up is `docs/notes/real-photo-checks-2026-12-25.md` on branch
`geometry/real-checks-2026-12-25`. **I have its figures, not the photos, and have not checked them
myself.** Later commits change how things are counted and one reason's
wording, not where any edge is placed.

"Over two" is the share of points whose two positions are over two stated errors apart.

| Formation | Placed in the photo | Too alike in brightness | Apart, middle | Fixed in advance: over two | Points with room | All, no step counted |
|---|---|---|---|---|---|---|
| CC-2020-GB-0005 | 90% | 2% | 0.31 px, 2.7 cm | **5.1%** | **6.0%** | **10.9%** |
| CC-2020-GB-0007 | 72% | 18% | 0.34 px, 3.0 cm | 3.8% | 4.6% | **7.7%** |
| CC-2020-GB-0014 | 86% | 2% | 0.21 px, 1.7 cm | 2.4% | 2.9% | **8.3%** |
| CC-2020-GB-0021 | 90% | 1% | 0.26 px, 2.2 cm | 3.9% | 4.5% | **8.6%** |
| CC-2020-GB-0023 | 86% | 6% | 0.24 px, 2.1 cm | 4.9% | **6.3%** | **9.6%** |
| CC-2020-GB-0024 | 32% | 59% | 0.46 px, 4.0 cm | 4.7% | **7.5%** | **9.0%** |
| CC-2021-GB-0001 | 21% | 75% | 0.83 px, 4.6 cm | **6.9%** | **9.7%** | **8.5%** |
| CC-2021-GB-0004 | 81% | 9% | 0.41 px, 3.2 cm | **7.7%** | **8.8%** | **14.0%** |
| CC-2021-GB-0007 | 3% | 90% | 0.61 px, 5.5 cm | 4.4% | **17.6%** | **11.1%** |
| CC-2021-GB-0010 | 61% | 23% | 0.25 px, 2.1 cm | 3.3% | 4.8% | **12.9%** |
| CC-2021-GB-0014 | 87% | 0% | 0.20 px, 1.7 cm | 1.7% | 2.4% | **8.2%** |
| CC-2021-GB-0015 | 82% | 6% | 0.27 px, 2.7 cm | **8.2%** | **9.9%** | **13.1%** |
| CC-2021-GB-0017 | 56% | 30% | 0.41 px, 4.1 cm | 4.4% | **9.4%** | **12.3%** |
| CC-2021-GB-0021 | 50% | 41% | 0.60 px, 4.7 cm | **11.2%** | **12.6%** | **12.6%** |
| CC-2022-GB-0004 | 80% | 8% | 0.33 px, 2.5 cm | 3.3% | **6.1%** | **12.6%** |
| CC-2022-GB-0007 | 81% | 14% | 0.42 px, 3.3 cm | **5.3%** | **5.9%** | **9.1%** |
| CC-2022-GB-0011 | 59% | 33% | 0.35 px, 3.1 cm | **7.8%** | **10.6%** | **12.7%** |
| CC-2022-GB-0012 | 56% | 39% | 0.69 px, 5.9 cm | **10.9%** | **11.5%** | **11.6%** |
| CC-2023-GB-0005 | 70% | 14% | 0.27 px, 2.7 cm | 1.0% | 2.9% | **12.3%** |
| CC-2023-XX-0002 | 61% | 9% | 0.26 px, 2.2 cm | 1.8% | 4.1% | **10.5%** |
| **over 5%** | | | | **8 of 20** | **13 of 20** | **20 of 20** |

CC-2021-GB-0007's 17.6% rests on 68 points only.

### Many real edges cannot be placed at all

The share placed is 71% in the middle photo, but 3% on CC-2021-GB-0007, 21% on CC-2021-GB-0001,
32% on CC-2020-GB-0024 and 50% on CC-2021-GB-0021. Nearly all of the loss is "the two crops are too
alike in brightness here", although the map, which uses a mix of colours, tells the crops apart.
**The synthetic photos do not show this:** they lose at most 0.1% of points that way, so nothing
above says how the edges do on such a photo. There, the edge has only the map's position. No limit
was loosened to raise the share.

### Colour does not rescue them

The map tells the two crops apart by a mix of colours, so I tried placing edges by
that mix (`edge_bench.py colour`, and `real --colour`). On made pictures whose crops differ only in
colour it looked good: brightness placed nearly nothing; colour placed 27–100% of a
disc's points, with a middle error of 0.2–0.6 px. On the 20 real photos it hardly helped:

- it placed points brightness could not for 0.6% of points in the middle photo, and 6.3% at most
  (CC-2021-GB-0001);
- on 19 of 20 photos it placed fewer points than brightness did;
- where both placed a point they mostly agreed, but 16.8% were over two stated errors apart on
  CC-2021-GB-0004, and 7.6% on CC-2020-GB-0024.

**The made pictures were kinder than real photos.** Colour is not used in any record;
the option stays only so that the trial can be repeated.

## The stop rule

The plan: stop before step 4 if real edges are so ragged that map and photo differ
by more than their stated errors on most exploration photos. It does not say how to
count, so I had to choose. The first count was fixed before any real photo was read.
**The other two were chosen after seeing the results.** A photo differs when over 5% of its points do.

| How it is counted | Real photos over 5% | Stop rule |
|---|---|---|
| Fixed in advance: placed points only | 8 of 20 | not met |
| Only points with room to show a disagreement; no step in the photo counts as one | 13 of 20 | met |
| Every point; no step counts as disagreement | 20 of 20 | met |

- The first is too lenient. In narrow crop the search stops at half the crop's width,
  often less than two stated errors, so those points can hardly ever disagree, yet
  they fill the total.
- The third is too strict: it counts points that could not have shown a step.
- The second is the fairest of the three, but it was suggested by the results themselves.

**The same counts on the synthetic photos**, whose true edges are perfectly sharp:

| | Clean | Typical | Hard |
|---|---|---|---|
| Fixed in advance | 2 of 48 | 2 of 48 | 26 of 48 |
| Only points with room | 2 of 48 | 2 of 48 | 26 of 48 |
| Every point | 2 of 48 | 2 of 48 | 27 of 48 |

- So over half the hard photos fail as well, with no ragged edge in them. A photo over 5% does not by
  itself mean ragged edges. All the clean and typical failures are one design, the thin outer ring.
- **There, the error that is too small is the map's.** Of the hard photos' points that disagree (and
  had room to), the map is over two of its own stated errors from the truth in 97%, the photo in 5%, and the
  photo is the nearer in 99%. The map's stated error comes only from how sharply its odds
  change. It knows nothing of the crop's own shading or of very thin crop. On thin paths in hard photos
  only 66% of its positions are within two stated errors, against 95% of the photo's.
- Whether that is also the reason on real photos **cannot be told from here**: there is no truth to hold
  either position against. The real photos may have the map's fault, ragged edges, or both.
- At this point the map's error was left alone, so as not to change the ruler after seeing the result. It was then set
  again under terms fixed beforehand, using synthetic photos only (next section).

**So the rule is not settled by a figure alone. It is for James to decide, and step 4 should wait.**

My recommendation: do not start the joint fit yet. The map's error is now honest on synthetic photos (next
section). Run the same three counts on the real photos once with it, and judge by "only points with room".
*(Since done: 12 of 20, so the rule is met. See "With map version 6".)* Whatever the answer, a fit will have to work with many edges that have only the map's position.

## The map's stated error, set again

The code of commit `255f1eb`, for map version 4. **All the marks set beforehand are met, and no edge moved.**

**The terms, fixed before the work** with the session that runs the real photos:

- work from causes a point can know without the truth, not one multiplier for all;
- set it on synthetic photos of seeds 1–4, and check it once on seeds 5–6, not looked at before. No real-photo
  figure was used to choose anything;
- marks: at least 93% of the map's positions within two stated errors, on clean, typical and hard photos and on the
  thin paths of each; stated over real error no more than 2.5;
- judge disagreement by "only points with room", and report how many points have room. A pass got by losing points
  is not a pass.

**What makes the map wrong.** It reads each crop's brightness from wide patches of that crop near by. A thin path has
none, so the map borrows a level from elsewhere in the photo. The stated error is now built from five causes:

| Cause | What the point knows |
|---|---|
| Blunt edge | how fast the map's odds change across it (all that was used before) |
| Shading | how the crop's brightness here differs from its average over about 3 m |
| Grain | how speckled the crop is here |
| Narrow crop | the width of the narrower crop |
| Borrowed level | whether there is wide crop of its own within about 1 m, and how much levels vary over the photo |

**How the sizes were set.** The recipe was committed before any photo of seeds 3–6 was scored. The five were fitted
together on seeds 1–4. All were then raised by the same factor, the smallest in steps of 0.05 that put 94% within two
in every group. That factor came out at 1.35. It is a common multiplier, needed because large errors are commoner than
the fit assumes; the thin paths on typical photos set it.

**The check on seeds 5–6** (132 photos, scored once, nothing changed after):

| | Clean | Typical | Hard |
|---|---|---|---|
| Map within two stated errors, before | 99.2% | 98.2% | 90.9% |
| **... after** | **98.1%** | **97.6%** | **96.3%** |
| On thin paths, before | 99.9% | 93.3% | 63.6% |
| **... after** | **98.5%** | **94.7%** | **98.7%** |
| Stated over real error, before | 1.97 | 1.57 | 1.11 |
| **... after** | **1.21** | **1.12** | **1.11** |
| On thin paths, after | 1.25 | 0.79 | 1.18 |
| Middle stated error, px, before and after | 0.21, 0.13 | 0.22, 0.16 | 0.22, 0.22 |
| Photos over 5%, points with room, before | 2 of 44 | 2 of 44 | 10 of 44 |
| **... after** | **1 of 44** | **0 of 44** | **0 of 44** |
| Photos over 5%, fixed in advance, before and after | 2, 1 | 2, 0 | 10, 0 |
| Photos over 5%, every point, before and after | 2, 1 | 2, 0 | 16, 1 |
| Points with room, before | 86,001 | 85,789 | 62,787 |
| ... after | 86,001 | 85,756 | 60,876 |

- **The pass does not come from losing points.** Hard photos lose 3% of their points with room. Of the 2,012 placed
  points there that were apart with room before, 1,812 now agree, 200 are still apart and none dropped out for want
  of room.
- **It is not a blanket widening.** The middle error is smaller on clean and typical photos and the same on hard ones. It
  grew where the map was wrong: on hard photos' thin paths, from 0.19 to 0.57 px.
- On seeds 1–4, which set it, photos over 5% with room went from 4, 4 and 36 of 88 to 2, 0 and 2. All that remain, there
  and on seeds 5–6, are the thin outer ring.
- **No edge moved.** On all 264 photos of seeds 1–4 every edge, point and reason is identical to `cdfea7f`'s. On
  seeds 5–6 every scored position is.

**What to keep in mind**

- The shading cause is read from the photo's brightness, which is also what places the photo's edge. So the stated error
  tends to be larger where the two positions differ. It is told neither the direction nor the size of that difference, but a real
  fault that comes with uneven crop will be harder to see as a disagreement.
- Thin paths on typical photos are the weakest group: 94.7% within two, but the usual error there is larger than stated (0.79).
- It is honest for the faults the synthetic photos have. They have hardly any edges with too little contrast in brightness,
  so on such real edges the map's error is a guess: the shift a cause can claim is held at 2 px.
- A pass on real photos would mean "no more disagreement than the stated errors allow". It would not show the real edges
  are sharp.

**New photos also showed more misread flaws.** Positions did not change, but on seeds 5–6 the photo's positions read 22 of 22, 21 of
22 and 17 of 22 planted departures within the plan's mark (clean, typical, hard), against 41 of 44 on hard photos of
seeds 1–4. Of the six misses, four are waves on discs with 68–88 degrees hidden in one piece. One is the 5 cm bow on seed 5, not
measured because half its path is hidden. The last is the same bow on seed 6, which reads 121 mm
in the photo and 41 mm in the map. No point there is badly wrong: they are 0–55 mm out, as much as the bow itself. But
wheel tracks leave one point a side in the last quarter of the path, and those two swing the fitted curve. It is too few points,
not a fault in placing them.

Reports: `data/benchmark/edges-map-error-before-after-2026-12-25.csv` (all the figures above, both sets of seeds),
and the full tables for the final version in `edges-map-error-seeds-1-4-2026-12-25` and `edges-map-error-seeds-5-6-2026-12-25`
(`.csv`, `.md`).

## With map version 6

Final version: the code of commit `8486658`. **All the marks are met again.**

**Why again.** With the error above, the real photos were run once (`430372e`): 12 of 20 were over 5% by "only points
with room" (13 before), 3 of 20 by placed points only, 19 of 20 by every point. **So the stop rule is met.** That is in section 7 of
`docs/notes/real-photo-checks-2026-12-25.md` on branch `geometry/real-checks-2026-12-25`. I have its figures, not the photos.
Meanwhile another session found that the map read each crop's brightness from too far away (`docs/notes/map-lean-2026-12.md`).
Version 6 reads it beside the edge. That changes what makes the map wrong, so its stated error had to be set again.

**This was asked for after a real result that failed.** No real figure was used to set anything here, but the next real run must be
read as a test of a new map, not a second try at the old one. The 12 of 20 stands for version 4 (version 5 gives the same maps on all 20 photos).

**What was done.** The same recipe and marks, with no cause added: fitted on seeds 1–4, committed, then checked once on seeds
7–8, which nobody had used. The common factor came out at 1.3 (1.35 before); thin paths on hard photos set it.

| Weight, after the common factor | Version 4 | Version 6 |
|---|---|---|
| Blunt edge | 0.36 | 0.25 |
| Shading | 1.58 | 0.33 |
| Grain | 1.37 | 1.53 |
| Narrow crop | 2.77 | 2.09 |
| Borrowed level | 1.37 | 0.80 |

Shading now counts for little, which is what version 6 was built to do. That also removes most of the worry above that a
real fault in unevenly lit crop could hide in the stated error.

**The check on seeds 7–8** (132 photos, scored once, nothing changed after). "Old" is the error set for version 4, on the same
version 6 maps:

| | Clean | Typical | Hard |
|---|---|---|---|
| Map within two stated errors, old | 98.2% | 98.8% | 97.1% |
| **... new** | **95.9%** | **96.7%** | **95.2%** |
| On thin paths, old | 98.8% | 99.3% | 98.6% |
| **... new** | **96.7%** | **96.7%** | **96.5%** |
| Stated over real error, old | 1.22 | 1.36 | 1.44 |
| **... new** | **1.03** | **1.10** | **1.14** |
| On thin paths, old | 1.32 | 1.46 | 2.56 |
| **... new** | **1.10** | **1.08** | **1.70** |
| Middle stated error, px, old and new | 0.13, 0.11 | 0.16, 0.13 | 0.21, 0.17 |
| Photos over 5%, points with room, old and new | 0, 1 of 44 | 0, 0 of 44 | 0, 2 of 44 |
| Points with room, old and new | 86,719, 86,719 | 85,278, 85,278 | 60,819, 61,635 |
| Middle position error, map | 6.5 mm | 7.3 mm | 15.4 mm |
| Middle position error, photo | 4.3 mm | 5.4 mm | 11.4 mm |
| Planted departures within the plan's mark, photo | 22 of 22 | 22 of 22 | 22 of 22 |

- **The new error is smaller, so it makes the test on real photos stricter, not easier.** The old one would now be too wide:
  2.56 times the real error on hard photos' thin paths, past the plan's 2.5.
- The three photos over 5% are all the thin outer ring.
- **The better map, on the same photos** (seeds 1–4, pictures identical): the map's middle error on hard photos goes from 20.2 to
  15.6 mm, and the false ovalness of swirled discs from 88 to 19 mm. The photo's positions hardly change: 11.4 and 11.5 mm. The code
  that places them is the same; only where the search starts has moved.
- On thin paths in hard photos the error is now stated wider than it need be (1.70), within the plan's limit.
- What was said above still holds: on real edges with little contrast in brightness, the map's error is a guess.

Reports: `data/benchmark/edges-map6-before-after-2026-12-25.csv`, and `edges-map6-seeds-1-4-2026-12-25` and
`edges-map6-seeds-7-8-2026-12-25` (`.csv`, `.md`).

## Faults

- **Low contrast in brightness:** the edge is not placed (above). The largest fault on real photos.
- **The map's stated error was too small** on hard photos, mostly in thin crop. Put right on synthetic photos (above);
  its size on real edges with little contrast is still a guess.
- **A bow seen by few points can be misread:** 5 cm reads 121 mm on one hard photo (above). Nothing in the file warns of it.
- **Corners and joins are rounded.** Within 0.5 m of one, the photo's middle error is 6, 10 and 29 mm
  (clean, typical, hard), against 4, 5 and 11 mm elsewhere. It is also why a 5 cm bow reads 54–57 mm.
- **Swirled discs on hard photos** can still read up to 77 mm oval.
- **Narrow crop:** under about 2.5 px wide an edge is not placed, and says so.
- **The thin outer ring on hard photos:** only 81–82% of its true edge is found. Most of the loss is the map's.
- **Very grainy crop:** on the made pictures of the colour trial, 90–91% of brightness positions were within two stated
  errors where the grain was a third of the crops' difference. So the photo's error may be a little small there.
- Found in passing, not fixed: `cropmap.for_formation` draws the wheel tracks in the draft's frame before the ring's
  rounding, while the full trace moves its tramline layer with it. One unfound track's strip shifts slightly.

## What the file format cannot hold

`evidence.py`'s format was followed as it is. It has no place for:

- a link between the two ends of an edge cut by a wheel track, or how long the gap is. Hidden
  edge shows only as two marked ends, and an edge hidden all along leaves nothing;
- how many specks were left out, and how long they were;
- how alike neighbouring points' errors are. A fit that treats points as independent will claim too
  small a margin;
- the room a point had to move, which the fairer count needs.

Real files are larger than the plan's 35–70 KB: 76–305 KB, 116 KB in the middle.

## Unsettled

- Whether step 4 starts. The stop rule is met with map version 4; version 6 is still to be run on the real photos.
- Why real edges have so little contrast in brightness, and whether the map alone is good enough there.
- The size of the map's error on real photos: there is no truth to hold it against.

## To run it again on the Mac

```bash
git fetch origin claude/lucid-heisenberg-o049m1 && git switch --detach origin/claude/lucid-heisenberg-o049m1
```

```bash
~/research/crop-circles-env/bin/python src/benchmark/edge_bench.py real --csv data/benchmark/edges-real-final.csv --md data/benchmark/edges-real-final.md
```

It takes the photos from the cache; `python3 src/benchmark/fetch_photos.py` fetches any that are missing.
Its report gives all three counts for each formation, and how many points have room. The count to judge by was fixed
beforehand: **only points with room, over 5% of them, on most of the 20 photos**. The report's own closing line still speaks of the
test fixed in advance.
