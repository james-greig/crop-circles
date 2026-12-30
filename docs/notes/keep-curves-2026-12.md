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

**Still not mended.** On rough photos curves stay straight pieces (2 of 139). Of the lines that bend both ways (bends_5) 13 of 30 are drawn as one curve: three or four straight pieces tell many of them about as well, and the margin
then leaves them straight. Curves 1.5 m wide are drawn as outlines, as before.

## Two faults the real formations showed, and a second check

The check above has no wheels and no large standing areas inside an outline, so it missed two faults that the real formations showed at once:

- **A curve painted out.** Curves were drawn before the areas. On CC-2021-GB-0009 the standing middle, an area drawn later, painted out an arm that had become a curve. Curves are now drawn after the areas.
- **A wheel's rim and hub taken for curves.** On CC-2020-GB-0007 (an accepted trace) two stretches of rim between blades, and the whole ring round the hub, were cut out as curves. Two hub circles were lost
  and stubs were left where the blades meet. A line that runs into crop over 2.6 m wide at both ends (there 3.7 to 4.1 m; at petals' ends 1.8 m at most) is now left to the area's outline, and a line that goes
  round one circle for 300 degrees is left to the steps that find rings. That formation is now traced exactly as before.

The marks were met or missed by code that has since changed. So the same 119 runs are made once more on seeds nobody has used, 360 to 379, with **the same marks**. This section was committed before any of
those photos was made. The first check's misses stand as they are.
