# Proposers: suggested shapes for the fit to start from (2026-12-25)

Step 3 of [the phase 3 plan](../phase-3-plan.md) (2.2, 2.6). The code is
`src/geometry/propose.py`; its first lines define the output for step 4. The scorer is
`src/benchmark/propose_bench.py`. Nothing here is wired into the tracer: no saved trace,
page or existing file has changed.

A proposal is a place for the fit to start. It is not a finding. Proposals
overlap and contradict each other on purpose, and nothing chooses between them.

## In short

Seeds 1 and 2, 237 synthetic photos, none failed. The table is the suite without the pictogram
(38 photos a condition).

| | Clean | Typical | Hard |
|---|---|---|---|
| **True shapes proposed** | 99.7% (315 of 316) | 99.7% (315 of 316) | 99.1% (313 of 316) |
| True edges proposed | 99.8% (495 of 496) | 99.8% (495 of 496) | 99.2% (492 of 496) |
| the same, within half the distance | 99.8% | 99.8% | 98.6% |
| Proposals for each true edge | 45 | 44 | 64 |
| of which close | 5.0 | 5.2 | 5.3 |

- **Thin spokes laid away from the light are all proposed**, in every condition
  (88 of 88 edges on hard photos). Today's map alone gives 81 of 88.
- **Flawed shapes are proposed as often as their neat twins**: 90 of 90 edges against 102 of 102.
- **The score is not luck.** Each true edge was also moved 1.5 m aside, to
  where there is none, and looked for again: 0 of 2,964 were "found".
- **Still missed:** six edges in the suite, all in the pinwheel, and three in the
  thin-line set. All are listed below.
- **The price is a long list.** About nine proposals in ten are not close to any one true edge,
  and an empty field gives thousands on clean and typical photos. The fit and its score must throw them out.
- **Only synthetic photos were tried.** No real photo was, so this says nothing yet about real crop.

## What "close enough" means

A true edge counts as proposed when one proposal of the right kind:

- lies within **0.30 m** of at least **80%** of the part of the edge that can be seen;
- faces the same way (flattened crop on the same side);
- has at least half of its own length along that edge.

0.30 m is half the narrowest path in the suite, so one side of a path cannot
pass for the other there. In the thin-line set (paths of 0.2–0.8 m) only the facing rule tells them apart.
The middle distance of the best proposal is 0.014 m, and 95% are within 0.08 m.

A round edge needs a circle or arc, a straight one a line. Free curves are counted
apart, as an outline passes near everything the map shows. A shape counts only
when every edge of it that can be seen is proposed.

I chose these limits; the plan does not give any. They should be checked against how
far off the step 4 fit can start and still settle.

## How it works

It runs the detectors that table 2.6 keeps, by name, from `vectorise.py`. Each edge they
suggest is then fitted again to its own points, so a ring's two edges have two centres and a path can
widen. Outlines also give straight pieces, and arcs where pieces bend as one. Pieces in line are offered as
one across gaps of up to 1, 3, 6 and 12 m, as well as apart; the gap is listed as not seen.
Crop under a wheel track is unknown and is never filled in.

**Two additions of mine, for James to know about.** Neither is in the plan:

1. **A second map.** The detectors run on today's map, and again on one that splits the photo by
   brightness against the standing crop close by. On hard photos it lifts suite
   edges from 96.0% to 99.2%, and the thin-line set from 83.8% to 95.6%.
   It makes the list about twice as long, and takes longer. Every proposal says which map it came from.
2. **A second look for circles** with narrow crop taken off, or narrow gaps closed. Without
   it the disc in the middle of twelve spokes was missed, as the spokes break up its rim. The circles found are still fitted
   to the full map's points.

Today's map includes `thin_crop`, which is newer than table 2.6 and not in it. `thin_arcs`,
`round_sided` and `round_outline` are also newer; they are not used.

**The input** is one function, `look()`. When step 2's measured edges are ready they can
replace it, and the rest need not change.

## Neat habits found in the kept detectors

| Detector | Habit | What was done |
|---|---|---|
| `find_circles` | looks harder round centres already found (`concentric_edges`) | switched off |
| `find_circles`, `thin_ring_pairs` | give a thin ring one centre, the mean of two | each edge fitted again on its own |
| `ring_arcs` | measures every piece of a ring from one centre | used only for where the ring shows |
| `thin_paths` | carries ends on over unseen crop, joins corners, drops paths standing alone | switched off |
| `standing_walls` | keeps a short wall only if it meets another | not called; every wall is offered |
| **`thin_ring_pairs`** | **pairs only circles whose centres are within 0.5 m** | **cannot be avoided from outside**; both circles are still offered alone |
| **`thin_curves`** | **drops a curve that meets no flattened crop** | **cannot be avoided from outside** |
| **`small_discs`, `large_discs`** | **one disc for each place** | **cannot be avoided from outside**; outlines there are offered too |

None of the last three was the cause of a miss in this test.

## By kind and size

Every kind and size is at 100% in every condition, except these:

| Edge | Clean | Typical | Hard |
|---|---|---|---|
| Suite: end of a 4 m band (straight) | 47 of 48 | 47 of 48 | 46 of 48 |
| Suite: arc of a 4 m band, radius 10 m or more | 36 of 36 | 36 of 36 | 34 of 36 |
| Thin lines: curved path under 0.5 m wide | 12 of 12 | 12 of 12 | 9 of 12 |

Those at 100% include discs under 3 m in radius (30 edges), rings under
0.8 m wide (48 in the suite) and spokes 0.6 m wide (276). In the thin-line set, straight paths of 0.2 m to
0.8 m are all proposed, 4 edges for each width and condition.
The full tables are in `data/benchmark/proposers-2026-12-25.md`.

## Flawed shapes and their neat twins

| Flaw | Neat | Flawed |
|---|---|---|
| centres 10–30 cm apart | 36 of 36 | 36 of 36 |
| one radius off | 18 of 18 | 18 of 18 |
| edge made oval | 12 of 12 | 12 of 12 |
| one spoke turned | 24 of 24 | 24 of 24 |
| one spoke missing | 12 of 12 | nothing to propose |

- **Missing spoke:** the scorer also looked for it where the neat twin has it. Nothing was
  proposed there (0 of 12 edges).
- **Departures set** (discs built off true, bowed paths): 46 of 46 edges in each condition. Within half
  the distance it is 42 of 46: a circle or line cannot lie closer to a shape that far off true. The fit
  will need its free curve there, which is always offered.

## Every true edge with no proposal

| Photo | Edge | Why |
|---|---|---|
| Pinwheel, clean, seed 2 | end of band 8 | 47% of its 4 m lies under a wheel track |
| Pinwheel, typical, seed 2 | the same | the same |
| Pinwheel, hard, seed 2 | the same | the same |
| Pinwheel, hard, seed 2 | end of band 11 | 60% of what can be seen lies under a wheel track |
| Pinwheel, hard, seed 2 | arc of band 8 | the map shows it all; the arc offered follows 77% of it, or runs on into the next band |
| Pinwheel, hard, seed 1 | arc of band 13 | the same, 56% |
| Thin curves, hard, seed 1 | one side of curve 2, under 0.5 m wide | the longest arc offered follows 77% of it |
| Thin curves, hard, seed 1 | both sides of curve 12, under 0.5 m wide | 76% and 75% |

No edge was missed for being laid away from the light. Eight of the nine are followed by a free curve. The exception is
the arc of band 13.

Band and curve numbers are places in the design's list, counted from 0, as in
`proposers-2026-12-25-missed.csv`.

**The pictogram**, scored apart, gets 2, 2 and 1 of 14 edges (clean, typical, hard).
Today's tracer looks only inside the marked outer ring. The pictogram has none, so 12 of
its 14 edges lie outside the area looked at. It is not supported, as before.

## Proposals where there is no design

Mean for each photo:

| | On the design | On damage | On wheel tracks | On nothing |
|---|---|---|---|---|
| Suite, clean | 517 | 0 | 7 | 62 |
| Suite, typical | 511 | 0 | 6 | 56 |
| Suite, hard | 588 | 176 | 38 | 31 |
| Bare ring, clean / typical / hard | 209 / 221 / 295 | 0 / 0 / 203 | 8 / 22 / 118 | 65 / 54 / 72 |
| **Empty field, clean / typical** | 0 | 0 | 236 / 227 | **4,313 / 2,867** |
| Empty field, hard | 0 | 233 | 1 | 41 |

- **The empty field is the weak spot.** Today's map always splits a photo in two. With
  nothing flattened, it splits the crop's own texture. The hard photo escapes only because
  its damage gives the map something to split on. "Nothing here" has to come from the
  measured edges (step 2) or the score (step 5), not from the proposers.
- **Damage is proposed as readily as design.** That is intended: telling them apart is step 5's job.

## Time

About **21–23 seconds a photo** with the machine otherwise idle (three photos of one design),
and 26–30 with four photos at once (39 at most in the suite). An empty clean field takes up to 98.
Most of it is `find_circles`, run four times.

## Which detectors helped

2,922 true edges, pictogram left out. "Only" means no other detector had a close one.

| Detector | Proposals | Edges it was close to | Only it |
|---|---|---|---|
| `outline_edges` (and pieces put together) | 115,061 | 2,821 | 453 |
| `find_circles` | 3,088 | 1,498 | 5 |
| `thin_paths` | 11,188 | 960 | 49 |
| `large_discs` | 1,537 | 773 | 0 |
| `small_discs` | 674 | 528 | 0 |
| `thin_ring_pairs`, `ring_arcs` | 1,062 | 520 | 0 |
| `thin_paths` on standing crop | 23,462 | 0 | 0 |
| `thin_curves` | 90 | 0 | 0 |

- **Three quarters of the list is outlines.** If step 4 needs a shorter list, start there.
- **Paths of standing crop could not be tested**: none of these designs has one.
- **`thin_curves` found nothing** the maps had not already shown.

## How it was run, and what it does not show

- **Settings were chosen on seed 1.** Seed 2 was scored once, afterwards, with
  nothing changed: true shapes 99.4%, 99.4% and 98.7% (clean, typical, hard; 157, 157 and 156 of 158). Seeds
  101–108 were not run, and the scorer refuses them.
- **The thin-line set was run on seed 1 only.**
- **The input is what today's tracer would get**, from the whole pipeline: photo, marks, correction.
  To save time the older line tracer's searches are skipped. On three hard photos an earlier version of
  that shortcut and this one gave identical maps; neither was compared with the pipeline run in full.
- **Scored on `main` at `7557b6b`**, before the map changes merged later that day (pull requests 79 and 97).
- **Empty fields use the exact overhead picture**, because the pipeline stops when there is no ring to mark.

To run it again (inputs are kept in the private cache):

```bash
python src/benchmark/propose_bench.py all --set suite,twins,departures,empty --seeds 1-2 --out DIR
```

```bash
python src/benchmark/propose_bench.py all --set thin --seeds 1 --out DIR
```

```bash
python src/benchmark/propose_bench.py report DIR --csv data/benchmark/proposers-DATE
```

Reports: `data/benchmark/proposers-2026-12-25.md`, and the same name with `-runs`, `-edges`,
`-missed` and `-twins` (CSV).
