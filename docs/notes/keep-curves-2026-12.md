# Thin curved paths drawn as straight pieces (2026-12-30)

A trial of ten new formations drew the petals of CC-2020-GB-0030 and the arms of CC-2021-GB-0009 as chains of short straight pieces with gaps.

## The cause

**The step that draws thin paths can only draw straight ones.** Every one of the pieces (34 on CC-2020-GB-0030, 51 on CC-2021-GB-0009) comes from `thin_paths`. It takes the middle line
of the thin flattened crop and looks for straight lines along it, each allowed 0.35 m to either side. On a circle of 13 m radius that is a piece 7 to 9 m long, then a corner or a gap,
then the next. The two steps that can draw a curve never see these paths:

- `thin_curves` looks only in crop that the map shows as standing. These paths show as flattened.
- `thin_arcs` bends only lines that `thin_crop` found, and that step looks for faint ones.

**CC-2021-GB-0009's arms are not smooth curves.** In the photo they turn at corners 4 to 6 m apart, where the thin straight lines meet them: they are the sides of hexagons, each turned
a little from the last. Straight pieces that meet at corners fit their middle lines to about 0.05 m; as many arcs miss by 0.07 to 0.08 m. Drawing them as straight pieces is right. What is
wrong there is that the pieces are too long, leave gaps and miss the corners. That is another fault, and is not mended here.

## The mend (`curved_paths` in `src/geometry/vectorise.py`)

1. The same middle lines are followed through crossings and short gaps, so that a petal's side is one line from ring to ring.
2. Each line is told twice: as straight pieces that meet at corners, and as arcs that run smoothly into each other. Both are one unbroken line, with nearly the same freedom, and each
   number either needs costs the same.
3. It is drawn as a curve only if the arcs tell it better by a set margin, it bows at least 0.3 m, and its middle line strays no more than 0.07 m from them, and no arc has a
   radius under 5 m. Everything else goes to
   `thin_paths` as before. If a trace has no such curve, nothing in it changes.

4. Steps before it (`ring_arcs`, `thin_arcs`) often draw half of such a path as an arc, up to where another path crosses it. A longer curve takes the place of those pieces. Where they
   already tell 80% of it, they stay and the curve is left out: a broken ring is still drawn as before.

5. Two kinds of line are left to the steps that already draw them: a rim that runs into wide crop at both ends, and a whole ring (see the two faults below).

Apart from that smallest radius nothing about a design's radii, centres or symmetry is assumed. A curve whose bend changes comes out as several arcs that share their ends and their direction.

**The margin.** 32 synthetic photos (seeds 310 and 311) were used to set it. On clean, typical and hard photos 104 of 108 true curves passed. None of 84 straight lines did: the nearest reached 1.4, and
6 is asked. **On rough photos hardly any curve passes (1 of 20)**: the edges there are so uneven that straight pieces tell the line about as well, and what does pass strays as a trodden trail does.

**What it cannot tell apart.** A visitor's trodden trail is flattened crop too, and some wind smoothly for 8 to 10 m. Of 160 made-up trails 2 would be drawn as a curve. They were drawn before as
straight pieces, so the crop drawn is the same, but a curve looks more like part of the design. The limits of 0.07 m and 5 m were set to keep most of them out (0.15 m and
3 m let in 8). A true curved path of a radius under 5 m is therefore still drawn as straight pieces. A chain of straight pieces 4 m long with corners of 12 degrees keeps within a few centimetres of a smooth curve, and is often drawn as one. Pieces of 5 to 8 m
with corners of 16 degrees or more stay straight, bar a rare one.

## The marks, fixed before the check

This section was committed before any photo of the check was made. Seeds 310 to 319 were used for trials.

**The runs** (`src/benchmark/curve_bench.py keys`), 119 photos, whole pipeline, the tracer without and with the mend on the same corrected photo, once:

- Twelve new designs, eight with curves (petals of two arcs, spiral arms whose bend changes, lines that bend both ways, paths 0.6 to 1.5 m wide) and four like them but straight or with
  corners. Seeds 320 to 339 each take one design on clean, typical, hard and rough photos: 80 photos.
- Every design of the default set, the harder set and the meeting set, once each, on one kind of photo in turn: 39 photos, to show harm.

It is not every design on every seed: that is 320 photos and, on this shared machine, most of a day.

A curve is *drawn as one* when arcs follow at least 80% of what can be seen of it, with no break over 0.6 m and no turn over 8 degrees from one arc to the next.

**The marks**, for the measured and the tidied layer unless said:

1. **Curves drawn as one curve** (measured; not the 1.5 m wide ones, which the tracer draws as outlines): at least 80% on clean and typical photos and 60% on hard, and more than before on each kind, rough ones too.
2. **Distance from the true edge**, along the curves: no greater on average, on each kind of photo.
3. **False curves**, on standing crop, on straight lines or on damage: no more metres than before, on each kind of photo.
4. **Straight paths stay straight**: none newly drawn as arcs over a fifth of its length, and their length on straight paths down by at most 0.005.
5. **Rings and discs**: none lost on any photo.
6. **Overlap**: no lower on average on each kind of photo, and down by over 0.005 on at most 2% of the photos.
7. **The older sets**: overlap down by at most 0.0005 on average, no fewer shapes found, no more invented.

A missed mark stays a miss.

## Results of the check

Run once, on 435574b: 119 photos, none failed. All scores: `data/benchmark/keep-curves-2026-12-30.md` and `.csv`. **Mark 3, no more false curve, is missed in three places. Every other mark is met.**

| Measured layer | Clean | Typical | Hard | Rough |
|---|---|---|---|---|
| Curves drawn as one curve, before | 0 of 128 | 1 of 90 | 37 of 120 | 1 of 139 |
| Curves drawn as one curve, now | 117 | 80 | 92 | 2 |
| Asked | 80%: 91% | 80%: 89% | 60%: 77% | more than before |
| Drawn line from the true edge, m, before and now | 0.083, 0.019 | 0.076, 0.011 | 0.049, 0.027 | 0.187, 0.182 |
| False curve, m, before and now | 0, 0 | 9.8, **10.0** | 183.2, **183.5** | 23.5, 23.5 |

- **The misses.** In the measured layer 0.25 m more false curve on typical photos and 0.25 m more on hard ones: the end of one true curve on each of two photos (bends_5 typical 334, petals_10 hard 328) runs on
  one step too far. In the tidied layer 159.5 m became 166.5 m on hard photos: all of it is one line across an empty middle (petals_6 hard 338) that the step for faint curves, `thin_curves`,
  drew before too, 16 m long, and now draws 23 m long. `curved_paths` does not draw it, but changes what that step has left to look at.
- **Straight paths**: none of 393 newly bent, in either layer, and their length on straight paths is the same to four figures.
- **Nothing lost**: no ring or disc on any photo. No photo's overlap fell by more than 0.005 (the largest fall is 0.003).
- **The older sets** (39 photos): overlap, shapes found and invented crop unchanged in the measured layer. A curve was drawn on one of them.

**Still not mended.** On rough photos curves stay straight pieces (2 of 139). Of the lines that bend both ways (bends_5) 13 of 30 are drawn as one curve: why the rest stay straight was not looked into
(perhaps three or four straight pieces tell them about as well). Curves 1.5 m wide are drawn as outlines, as before.

## Two faults the real formations showed, and a second check

The check above has no wheels and no large standing areas inside an outline, so it missed two faults that the real formations showed at once:

- **A curve painted out.** Curves were drawn before the areas. On CC-2021-GB-0009 the standing middle, an area drawn later, painted out an arm that had become a curve. Curves are now drawn after the areas.
- **A wheel's rim and hub taken for curves.** On CC-2020-GB-0007 (an accepted trace) two stretches of rim between blades, and the whole ring round the hub, were cut out as curves. Two hub circles were lost
  and stubs were left where the blades meet. A line that runs into crop over 2.6 m wide at both ends (there 3.7 to 4.1 m; at petals' ends 1.8 m at most) is now left to the area's outline, and a line that goes
  round one circle for 300 degrees is left to the steps that find rings. That formation is now traced exactly as before.

The marks were met or missed by code that has since changed. So the same 119 runs are made once more on seeds nobody has used, 360 to 379, with **the same marks**. This section was committed before any of
those photos was made. The first check's misses stand as they are.

## Results of the second check

Run once, on 255472a: 119 photos, none failed. All scores: `data/benchmark/keep-curves-second-2026-12-30.md` and `.csv`. **Six marks are missed: marks 1, 3 and 4.**

| Measured layer | Clean | Typical | Hard | Rough |
|---|---|---|---|---|
| Curves drawn as one curve, before | 0 of 128 | 1 of 90 | 37 of 120 | 4 of 139 |
| Curves drawn as one curve, now | 114 | 82 | 86 | **4** |
| Asked | 80%: 89% | 80%: 91% | 60%: 72% | more than before |
| Drawn line from the true edge, m, before and now | 0.079, 0.015 | 0.075, 0.008 | 0.050, 0.026 | 0.187, 0.178 |
| False curve, m, before and now | 11.0, 11.0 | 3.8, 3.8 | 153.0, 153.0 | 27.0, **28.2** |

The misses:

- **Mark 1, rough, measured**: no more curves drawn as one than before, 4 and 4. The mend does next to nothing on rough photos in this layer.
- **Mark 3, rough, measured**: 1.25 m more false curve, at the end of one true curve (bends_5 369).
- **Mark 3, hard, tidied**: 91.2 to 102.2 m. All 11 m are one curve that is not part of the design (bends_5 360), on standing crop and damage. Before, the tidied layer had nothing there. The measured layer
  draws something there both ways, now as straight pieces. This is the most serious miss: a shape added to the tidied layer.
- **Marks 3 and 4, rough, tidied**: 3.0 to 12.5 m, and one of 393 straight lines newly bent. Both are one arm of cornered_arms 361, whose inner corners are drawn as one curve over 35% of its length.
- **Mark 3, clean, tidied**: 0.25 m, at one curve's end (bends_5 377).

Every other mark is met. No ring or disc was lost. In the measured layer no straight line was bent, and overlap fell by more than 0.005 on 2 of 119 photos, both spiral_4 on rough photos (0.007 and 0.011), which
the mark allows. The older sets are unchanged in the measured layer.

No code was changed after this check.

## The real formations

The 17 formations with accepted traces, with their saved corrections, and the ten drafts were traced privately with the old code and the new. No saved trace or draft was changed. 23 of the 27 come out the same. Four change:

- **CC-2020-GB-0030**: 14 of 16 petal sides are curves in the measured layer and all 16 in the tidied one.
- **CC-2020-GB-0009**: the upper half of the small ring is one curve, and a false line is gone. The lower half is still straight pieces.
- **CC-2023-GB-0003**: six petal sides and a stretch of the ring are curves in the measured layer, three petal sides in the tidied one. Most petals stay straight; most are under 8 m long.
- **CC-2021-GB-0009**: one stretch of an arm is a curve in the measured layer. Its other pieces shift a little, and one faint line at the right no longer shows, a small loss. The tidied layer is the same.

Main's change to how far outside the ring the tracer reads was merged in (9c5559d) without conflicts before these were traced; four of them were traced with their saved extents.

## False curves in the tidied layer

The second check's worst misses were false curves in the tidied layer. They had two causes, and both come to the same: **the tidied layer is drawn from a map averaged over the design's repeats, so that map is the same at
every repeat, yet each place was judged by itself.**

- **A rounded arm** (cornered_arms, rough, seed 361, 9.5 m). `curved_paths` read four of the five arms whole, and straight pieces told them far better (by 22 to 28, as chi squared). The fifth was broken by a gap. Its
  short part, one corner long, passed as a curve.
- **A curve on nothing** (bends_5, hard, seed 360, 11 m). `curved_paths` did not draw it. The older search for faint curves, `thin_curves`, did. It tries circles at random, and what it is given had
  changed a little. It found the curve at one of its five places, though the averaged map is the same at all five.

**The mend.** Both steps now ask the repeats:

- `curved_paths` leaves a curve out if more of its repeats are told better by straight pieces than are curves (`_denied`). A repeat that was not read, or that neither tells better, does not count. On true curves (bends_5, the hardest of
  them) the repeats came out from 0.2 to 6.6 in favour of the curve, never against.
- A faint curve found only on the averaged map is drawn only if it was found at more than half its places (`CURVE_PLACES`).

The measured layer is not touched: nothing is averaged there, and each place stands for itself. No curve is ever added by this.

**What it changes in main's tracer.** The second rule also acts where `curved_paths` draws nothing. Two older tests held that a faint curve found at two of its six places is kept. They now ask for four. On the eleven
build photos of designs with true faint curves nothing changed: where such a curve came from the averaged map, it was found at every one of its places.

**Not mended.** The 23 m line across an empty middle in the first check (petals_6, hard, seed 338) stays: it goes through the middle and does repeat. Main draws 16 m of it.

### The marks, fixed before its check

This section was committed before any photo of this check was made. Tried on seeds 312 to 319 and on the three photos above.

84 photos, the tidied layer only, once, seeds 380 to 399 (`curve_bench.py keys --tidied`): the twelve new designs twice on hard and on rough photos and once on a clean or typical one, and the two designs with faint curves
(`loose_curves`, `linking_arcs`) three times on each kind. Each is drawn three ways: by main's tracer, before this mend, and now.

- **A. False curves**: no more metres than main's tracer, on each kind of photo.
- **B. Straight lines newly bent**, against main: none.
- **C. Curves drawn as one curve**: at least 98% of those before this mend, on each kind.
- **D. Designs with faint curves**: no fewer shapes found than by main, and no photo's overlap down by over 0.005.
- **E. Rings and discs lost**, against main: none.
- **F. Overlap**: on each kind no more than 0.0005 below main's or below that before this mend.

A missed mark stays a miss.

### Result of that check: three marks missed

Run once, on 564c463: 84 photos, none failed, one without a tidied layer. Scores: `data/benchmark/keep-curves-tidied-2026-12-30.md`. Marks B, C, E and F are met. **A is missed on clean, typical and hard photos, and D on overlap.**

| False curve, m | Main's tracer | Before the mend | Now |
|---|---|---|---|
| Clean | 279.5 | 283.3 | **283.3** |
| Typical | 274.3 | 290.0 | **290.0** |
| Hard | 453.0 | 454.8 | **454.8** |
| Rough | 215.0 | 215.0 | 215.0 |

What was behind it:

- **Most of that is not false.** All of it is on `loose_curves`, whose true faint curves the scorer did not know: they are in the design, but not in its list of lines. Where the figure rose, more of the true curves was drawn,
  but for a few metres on one typical photo.
- **One photo was made worse in truth** (loose_curves, hard, seed 398: overlap 0.787 to 0.759). With the scorer put right it goes from no false curve to 46.5 m. A curved path, read at one place, shifted the luck of the
  search for faint curves. It found a false one, which was then copied round the design.
- **The mend left out one true curve and nothing else** (bends_5, hard, seed 386). Two of its repeats came out better straight by 0.4 and 0.8, which is a tie, but counted as straight.

### The mend as it now is

1. **The two searches no longer touch each other.** In the tidied layer the search for faint curves is given what it would be if no curved path had been read. This was also the cause of the false curve on bends_5 360. So
   the rule that a faint curve be found at more than half its places is taken out again: nothing was left for it to do, and main's search stays as it was. The two older tests are as they were.
2. **A repeat counts as straight only if it is plainly so**: straight pieces tell it better by the same margin (6) that a curve needs, or as a whole it bows less than the 0.3 m any curve must.
3. The scorer counts a design's own thin arcs as true.

The measured layer is still not touched.

### The second check of the tidied layer

The same 84 runs on seeds nobody has used, 400 to 419, with **the same marks**, committed before any of those photos was made. "Before" now stands for this code without the repeats deciding together. The misses above stand as they are.

### Result of the second check: one mark missed

Run once, on 1b6c3a2: 84 photos, none failed, four rough ones without a tidied layer. Scores: `data/benchmark/keep-curves-tidied-second-2026-12-30.md`. **There is no more false curve than main's tracer draws, on any kind of photo.**

| Tidied layer | Clean | Typical | Hard | Rough |
|---|---|---|---|---|
| False curve, m, main and now | 55.8, 55.8 | 33.8, 33.8 | 96.5, 96.5 | 102.3, 102.3 |
| Curves drawn as one, main and now | 0, 43 of 45 | 0, 27 of 32 | 0, 132 of 154 | 0, 88 of 131 |
| Overlap, main and now | 0.896, 0.920 | 0.888, 0.916 | 0.867, 0.900 | 0.844, 0.865 |

- **The miss, mark D**: one photo's overlap is down by 0.0057 where 0.005 is allowed (linking_arcs, typical, seed 400). Two of its five true curves are now drawn as curves. The other three are still straight pieces,
  which fit a little less well than before, and fewer shapes are found on that photo (0.75, before 0.92). Over all the photos of the two designs more are found, 0.66 against 0.59.
- **The repeats deciding together** acted on one photo of the 84 (bends_5, rough, seed 416). It left out a curve, and the overlap rose from 0.877 to 0.883.

**Still open.** The tidied layer can draw some repeats of a design as curves and others as straight pieces. The false curves main's tracer draws are still there: this work adds none, and takes none away.

**The real formations** were all traced again with this code: all 27 come out the same as in "The real formations" above, in both layers.

## Tests

All 68 test files pass on 1b6c3a2 (953 tests, 2 skipped). New ones are in `tests/test_curved_paths.py` and `tests/test_vectorise.py`: a curve inside a standing area is not painted out, repeats decide together, a tie is not
straight, and the search for faint curves is given the same with curved paths and without.
