# Thin features in the tracer (2026-12-24)

Flattened features under about 4 px wide in the photo were often lost. This
note says why, what changed, how thin a feature can now be, and what got
worse. It is to be folded into `docs/benchmark.md` later.

**The real-photo check found a fault in the widths, put right on 25 December:**
see "Widths on coarse crop". The tables after it are from before
that change. On hard photos their stray areas are too good: see there.

"Before" is `main` at `041588e`. "After" is this change. `main` has since changed
its correction code (`94146eb`); see "How it was run". "Hard" photos are
the benchmark's hardest: 30° tilt, 7 px a metre, damage and cloud shadow.

## In short

| Measured layer | Before | After |
|---|---|---|
| **Area traced where nothing is flattened**, suite, seeds 1–4 (400 runs) | 201 m² | 105 m² |
| the same, seeds 5–6, never used for choosing settings (200 runs) | 124 m² | 65 m² |
| Visitors' damage traced as design, seeds 1–4 | 1,199 m² | 1,128 m² |
| Design lost, seeds 1–4 | 4,398 m² | 4,140 m² |
| Overlap with the true design, hard photos (median) | 0.894 | 0.905 |
| Hard photos: features 0.2–0.5 m wide found, seeds 1–4 (80) | 34 | 76 |

- No measured trace in the suite lost more than 0.002 of overlap.
- `thin_outer_ring`: the ring is now traced whole on hard seeds 1–4.
- Most of the "design lost" that is left is the pictogram, which has no outer
  ring and is not supported.
- **The check on seeds 5–6 found a fault in the change**, in the idealised
  layer only. It is fixed; see "The untouched check".
- **Worse:** 7 of 361 idealised traces on seeds 1–4, some thin lines on streaky crop, and
  a few hard photos, by up to 5.6 m² of stray area (seeds 7–8). See "What got worse".

## Widths on coarse crop (2026-12-25)

**The fault.** On two of the 20 real photos (CC-2021-GB-0001 and
CC-2023-GB-0005) paths came out at half their width or less, and were called
certain. The crop there is coarse: each reading across a path finds one clump of
plants, not the path. The middle of many such readings is a clump's width.

**The rule.** Readings of a real path agree. Where the middle half of the
readings along a path spans more than 0.35 of their median (`WIDTH_SPREAD`), the
path keeps the width the map gave it and carries `"width_uncertain": true`. The
crop beside a path is also read further out (`WIDTH_ROOM_PX`, 6 px in all, 2
before).
- The span is 0.57–0.74 on the two bad photos, 0.10–0.34 on good ones and under
  0.06 on synthetic ones. Any limit from 0.30 to 0.40 gives much the same.
- **It was chosen on these real photos and synthetic seeds 1–2**, so they are no
  untouched check of it. Synthetic seeds 9–10 are.

**Straight paths against the crop map, all 20 real photos** (250 paths with
standing crop either side; the map is made by separate code, but is not truth):

| | `main` | Before the rule | With it |
|---|---|---|---|
| Under half the map's width and called certain | 8 | 41 | 5 |
| More than 30% off and called certain | 34 | 65 | 11 |
| Marked uncertain | – | 5 | 75 |

**Overlap with the crop map, measured layer:**

| | `main` | Before the rule | With it |
|---|---|---|---|
| CC-2021-GB-0001 | 0.642 | 0.564 | 0.639 |
| CC-2023-GB-0005 | 0.718 | 0.713 | 0.717 |
| CC-2020-GB-0023 | 0.780 | 0.753 | 0.761 |
| The other 17 | | | within 0.004 of `main` |

- CC-2020-GB-0023 gains thin design lines that show plainly in the photo and
  that the map mostly reads as standing. Some wide paths there lose a little at
  their edges. Its idealised layer covers 14% more than `main`'s, with some lines
  running too far, and needs a look before it is accepted.
- **Nudged marks (4 tries each) and second photos:** about level with `main`. The
  worst overlap fell most on CC-2020-GB-0005 (0.857 → 0.829) and rose most on
  CC-2023-XX-0002 (0.943 → 0.953).

**Synthetic, hard photos.** All three versions use `main`'s newer correction code
(`8c62b40`):

| Suite, measured layer | Overlap (median) | Stray m² | Damage traced m² | Design lost m² |
|---|---|---|---|---|
| Seeds 9–10 (40 runs): `main` | 0.869 | 439 | 626 | 909 |
| before the rule | 0.888 | 217 | 580 | 754 |
| **with it** | 0.877 | 387 | 600 | 754 |
| Seeds 1–4 (80 runs): before the rule | 0.904 | 71 | 1,125 | 937 |
| **with it** | 0.901 | 100 | 1,150 | 936 |

- **Against `main` on seeds 9–10:** 24 of 40 better by more than 0.005, none worse
  by that much. The largest rise in stray area is `star` seed 9, 25 → 40 m².
- **Against the version before the rule it looks worse**, and that is the rule
  taking back a gain that was not real. Nearly all the difference is 25 arcs, 24
  of them where nothing is flattened: standing crop and wheel tracks. They were
  drawn at under half the map's width and called certain. Now they have the map's
  width and say it is uncertain. That they are traced at all is a fault of the
  older arc step, not of the widths.
- **Where the rule applies, the map's width is nearer the truth.** Medians, on
  the same hard photos: design paths (7) 0.64 → 1.16 m, truly 1.09 m; damage
  paths (138) 0.58 → 0.77 m, truly 0.85 m.
- **Idealised layer, seeds 9–10:** about level with `main` in overlap (3 of 34
  better, 1 worse by 0.039). Stray area 994 → 1,136 m², design lost 703 →
  467 m². Before the rule stray was 777 m². The false arcs are copied round by
  the symmetry, so each counts many times.
- **Idealised layer, typical photos, seeds 1–2 (B):** 10 of 36 worse than before
  the rule, by up to 0.067 (`extra_disc` seed 1), stray 471 → 654 m², for the
  same reason. Not compared with `main`.
- **Clean and typical photos, measured layer:** no trace moved by more than
  0.0004 in the suite.
- **Ladder:** as many features found as before the rule, and their widths as
  accurate. A few 0.2–0.3 m ones now say "unknown". Against that, 4 of 18 hard
  runs are worse by more than 0.005, by 0.017 at most.

## The cause

The notes blamed the colour mix. That is only part of it.

Share of the 0.5 m ring still shown after each step on `main`, hard
`thin_outer_ring` (2.6–3.6 px wide in the photo):

| Seed | Colour mix | Edges placed | Tracks removed | Opened | Closed | Specks out |
|---|---|---|---|---|---|---|
| 1 | 72% | 72% | 70% | 58% | 59% | 54% |
| 2 | 73% | 74% | 74% | 60% | 60% | 56% |
| 3 | 80% | 80% | 78% | 58% | 59% | 52% |
| 4 | 96% | 96% | 96% | 69% | 69% | 63% |

- **The colour mix** hides 4–28% of the ring.
- **`clean` then takes 15–33 points more.** It opens the map by 3 px, which
  removes anything narrower, and drops loose pieces under 1 m².
- Stage A uses no colour mix, and lost thin spokes too, in the cleaning.
- **Brightness does still show such features.** On hard seed 1 the ring stands
  out from the crop by 35–86 grey levels (5th to 75th percentile) with 4
  levels of noise.
- The steps after the map are not to blame for the loss: given the true map,
  they trace everything down to 1.1 px. They did make straight paths about
  1.5 px too wide, even from a perfect map.

Two more faults showed on the way:
- **Widths were wrong and did not say so.** On hard photos a 0.3 m feature came
  out about twice as wide.
- **The score could not see it.** Its invented and missed areas are trimmed
  0.3 m at each edge, so nothing narrower than 0.6 m counts. `run.py` now also
  reports stray, lost and damage areas with thin pieces included.

## The change

All in `src/geometry/vectorise.py`. The steps before it are untouched.

**`thin_crop`**, straight after the cleaning, puts back thin lines the photo's
brightness shows:
- a line must stand out from the crop on both sides, over 2 m, at any angle;
- it must be at least 4 m long;
- it must keep within 6 cm (rms) of a smooth curve over each 6 m, for two
  thirds of its length. A trampled path wanders more;
- it must not run along a wheel track, nor be one of a pair a wheel gauge
  apart and parallel to the tramlines;
- **it must be stronger than the grain's own lines.** Grain makes as many dark
  lines as bright ones, and a design makes only one kind. So lines standing
  out the wrong way are counted as a control, and lines are taken only from
  the strength at which the control is 5% or less. Lines along the tramlines
  are judged apart, as the crop is drilled that way.

No gap is joined, and nothing about circles, straightness or symmetry is asked.
A line that another line crosses counts as one line only if the photo shows it
all the way through the crossing. What the map already shows is left alone.

**`thin_arcs`** traces a thin line that bends as one arc on the circle its own
points lie on. `main` traced some as chords.

**`measure_widths`** reads the width of thin paths, thin curves and thin rings
from the brightness across them, half way up, and takes off the photo's own
blur (measured at the edges of wide flattened crop).
- **Where the photo cannot tell the width, the shape carries
  `"width_uncertain": true`.** Its width is then the most it can be, not a
  measurement. This happens when the line looks less than 1.25 times as wide
  as a hair would. It also happens where the readings along the line disagree;
  the width is then the map's (see "Widths on coarse crop").
- Anything that reads widths should leave these out. No analysis does so yet.

**Idealised layer:** copies of a path all take the middle of the widths the
photo could tell (`replicate`), and copies of a thin arc their mean
(`exact_arcs`). The measured layer does not pass through this code.

## How thin a feature can be

The library had nothing for this, so there are three new designs:
`thin_rings`, `thin_paths` and `thin_curves`, each 0.8 to 0.2 m wide. They are
run with `run.py all --set thin`, are not part of the suite, and do not change
the existing cases or seeds.

"Found" means at least 80% of the feature is traced. The width error is the
median over features whose width the trace says it knows.

**Hard photos, seeds 1–4:**

| Width | In the photo | Rings | Straight | Curved | Width error before | after |
|---|---|---|---|---|---|---|
| 0.8 m | 4.6–6.5 px | 4 → 4 of 4 | 8 → 8 of 8 | 7 → 8 of 8 | +1 to +24% | −1 to +1% |
| 0.6 m | 3.3–5.0 px | 4 → 4 | 8 → 8 | 5 → 8 | +11 to +22% | −3 to +7% |
| 0.5 m | 2.9–4.3 px | 2 → 4 | 4 → 8 | 6 → 8 | +10 to +36% | −4 to +4% |
| 0.4 m | 2.1–3.5 px | 1 → 4 | 5 → 7 | 3 → 8 | +37 to +52% | −5 to +4% |
| 0.3 m | 1.7–2.8 px | 1 → 4 | 1 → 7 | 4 → 8 | +89 to +101% | −1 to +6%, rings unknown |
| 0.2 m | 1.1–2.0 px | 3 → 4 | 0 → 8 | 4 → 6 | +114 to +189% | unknown (one path: +55%) |

(The width error columns give the range over the three kinds.)

**Clean and typical photos, seeds 1–4** (stages A and B, 16 rings and 32 of
each path at each width):

| Width | In the photo | Rings | Straight | Curved | Width error before | after |
|---|---|---|---|---|---|---|
| 0.8 m | 8.1–10.0 px | 16 → 16 | 32 → 32 | 32 → **31** | +2 to +19% | +2 to +3% |
| 0.6 m | 5.9–7.7 px | 16 → 16 | 32 → 32 | 32 → 32 | +2 to +20% | −1 to +5% |
| 0.5 m | 5.2–6.4 px | 16 → 16 | 32 → 32 | 30 → 30 | +7 to +26% | −1 to +8% |
| 0.4 m | 3.8–5.3 px | 16 → 16 | 25 → 28 | 23 → 29 | +5 to +36% | 0 to +5% |
| 0.3 m | 2.9–4.2 px | 12 → 16 | 17 → 29 | 17 → 29 | +11 to +37% | +1 to +8% |
| 0.2 m | 2.0–3.0 px | 6 → 16 | 1 → 32 | 15 → 32 | +51 to +69% | +2 to +19% |

- **The limit now:** on hard photos, lines down to about 2 px are found and
  measured, and lines of 1.1–2 px are mostly found with their width marked
  unknown. Nothing under 1.1 px was tested.
- **What is still missed on clean and typical photos** runs close to a
  tramline and nearly along it, where thin lines are left out on purpose. The
  two missed on hard photos at 0.2 m are 1.5–1.9 px wide, and one of them
  is 60% traced and the other 72%.
- **Stray area on this ladder** (60 runs): 114 → 30 m². On hard photos
  69 → 24 m², of which on wheel tracks 13 → 7 m². The largest left is
  `thin_paths` hard seed 1, 9.7 m² (19.6 before).

## The full suite, seeds 1–4

| Stage, photo | Overlap (median) | Stray m² | on wheel tracks | Damage traced m² | Design lost m² |
|---|---|---|---|---|---|
| A clean | 0.987 → 0.987 | 0 → 0 | 0 → 0 | none | 723 → 716 |
| A typical | 0.970 → 0.970 | 53.1 → 26.2 | 1.4 → 0.8 | none | 949 → 944 |
| B clean | 0.979 → 0.980 | 34.9 → 21.2 | 19.8 → 14.7 | none | 778 → 774 |
| B typical | 0.973 → 0.973 | 0 → 0 | 0 → 0 | none | 769 → 765 |
| B hard | 0.894 → 0.905 | 113.2 → 58.0 | 8.6 → 6.0 | 1,199 → 1,128 | 1,179 → 941 |

Totals over 80 runs a row, measured layer.
- **Measured layer, 400 runs:** 258 unchanged in overlap, 94 better by more
  than 0.005, none worse by that much. No probe changed.
- Stray area fell in 57 runs and rose in 6. Traced damage fell in 57 and rose
  in 15, by 2.2 m² at most (flower, hard seed 4).
- Median area error on hard photos: 5.4% → 4.3%.
- **Idealised layer, 361 runs:** 74 better and 7 worse by more than 0.005.
  Stray area 5,380 → 3,943 m². Four probes were gained and two lost.

**`thin_outer_ring`, hard photos** (the ring is 0.50 m wide):

| Seed | Overlap | Design lost m² | Ring before | Ring after |
|---|---|---|---|---|
| 1 | 0.860 → 0.923 | 1.8 → 0 | 17 pieces, 0.42–0.73 m wide | one ring, 0.48 m |
| 2 | 0.834 → 0.924 | 9.0 → 0 | 2 pieces, 85°, 0.71–0.72 m | one ring, 0.48 m |
| 3 | 0.839 → 0.932 | 7.3 → 0 | 3 pieces, 153°, 0.61–0.68 m | one ring, 0.47 m |
| 4 | 0.862 → 0.910 | 14.1 → 12.2 | 21 pieces, 0.42–0.69 m | one ring, 0.48 m |

What seed 4 still loses is most of one 4.5 m disc, not a thin feature, and
`main` loses it too.

## The untouched check, seeds 5–6

These seeds were not looked at until the settings were frozen. This is what
the frozen version did:

| Stage, photo | Overlap (median) | Stray m² | on wheel tracks | Damage traced m² | Design lost m² |
|---|---|---|---|---|---|
| A clean | 0.984 → 0.984 | 0 → 0 | 0 → 0 | none | 392 → 392 |
| A typical | 0.941 → 0.942 | 45.6 → 17.8 | 2.2 → 1.0 | none | 523 → 523 |
| B clean | 0.978 → 0.978 | 0.8 → 0.8 | 0 → 0 | none | 381 → 381 |
| B typical | 0.976 → 0.976 | 1.4 → 1.4 | 0 → 0 | none | 350 → 350 |
| B hard | 0.849 → 0.863 | 75.7 → 45.3 | 11.2 → 6.5 | 614 → 569 | 850 → 639 |

- **Measured layer, 200 runs:** 56 better by more than 0.005 and none worse
  by that much (largest fall 0.0013). One probe gained (`flower` hard 6).
- **Single photos that got worse:** stray area rose in 5 runs, by 1.2 m² at
  most (`spokes` hard 6), traced damage in 5, by 1.5 m² at most
  (`missing_disc` hard 6), and design lost in 9, by 0.6 m² at most.
- **`thin_outer_ring` hard:** the ring is one whole ring on both seeds, 0.48
  and 0.47 m wide. Overlap 0.858 → 0.912 and 0.868 → 0.912. About 11 m² of
  other design is still lost on each, against 16–18 m² before.
- **Ladder (30 runs):** hard features 0.2–0.5 m wide found 20 → 39 of 40.
  Stray area 62 → 13 m². All 30 measured traces better. Widths that the trace
  says it knows are 3% too narrow to 7% too wide.

**Idealised layer: a fault in the change.** The frozen version was worse in 4
of 180 runs, all `spokes_one_missing`, by up to 0.080 (typical A seed 5,
0.801 → 0.721).
- The symmetry paints in the missing spoke, as on `main`. The new code then
  read that spoke's width from standing crop: 0.23–0.27 m, sometimes marked
  as known. Copying could make it every spoke's width. The others had been
  read at 0.64 m.
- **The fix:** copies share the middle of the widths the photo could tell. It
  is a rule, with no setting to choose.
- **It makes seeds 5–6 no longer untouched for the idealised layer.** Their
  reports are kept as first run. The measured layer does not use this code:
  every suite and ladder run on seeds 1–6 (690) was repeated with the final
  version, and all 690 measured results are identical.
- With the fix, 2 of 180 are worse, by up to 0.018 (both
  `spokes_one_missing`), 46 better; stray area 2,100 → 1,616 m². The missing
  spoke is still painted in.
- On the ladder the fix cut the idealised traces that are worse than `main`'s
  from 14 to 4 of 33 (seeds 1–4) and from 9 to 2 of 16 (seeds 5–6).

## Fresh seeds 7–8, with the fix

New seeds, run once with the final version: every hard photo, and the two
spoke designs in every condition (56 runs).
- **Measured layer:** 49 better by more than 0.005, none worse at all.
  Overlap on hard photos 0.883 → 0.900. Design lost 878 → 702 m².
- **Stray area 96 → 73 m²**, and damage traced as design 582 → 542 m².
- **Two photos gained a false line**, the largest rises in stray area in any
  measured suite run:
  - `thin_outer_ring` hard 8, 0.4 → 5.9 m²: a 15 m arc from the older
    `thin_curves` step, its width marked unknown.
  - `close_rings` hard 7, 10.6 → 14.3 m²: a 7 m arc from the new
    `thin_arcs` step.
- Traced damage rose in 8 runs, by 2.5 m² at most (`hand_built_discs` hard 7).
- **Idealised layer:** 23 of 53 better, none worse by more than 0.005. Stray
  area 3,104 → 1,857 m². It rose most on `thin_outer_ring` hard 8 (0 → 51 m²,
  while design lost fell from 92 m² to 0) and `spokes_one_missing` hard 8
  (71 → 99 m²).


## What got worse

- **Idealised layer, `thin_outer_ring` hard.** Seed 4: overlap 0.845 → 0.816,
  stray 8.8 → 47.2 m². Seed 1: 0.849 → 0.830, stray 6.4 → 42.7 m². In seed 4
  the ring itself is now right. The stray area there is damage paths, traced
  as arcs and copied round by the symmetry.
- **Idealised layer, `spokes_one_missing` hard seed 4: the missing spoke is
  filled in.** With the spokes traced better, the tracer now settles on
  12-fold symmetry (2-fold before) and paints the spoke that is not there. The
  measured layer has it right. Overlap still rose, 0.627 → 0.744. The same
  happens on hard seed 6 (0.622 → 0.744).
- **Idealised layer, `spokes` hard seed 2:** one spoke's probe now fails (75%
  of the spot flattened, 100% before). Overlap rose, 0.662 → 0.808.
- The other five worse idealised traces fell by 0.018 at most:
  `spokes_one_missing` (typical A seed 4, clean A seed 3 and clean B seed 2),
  `star` hard seed 4 and `spokes` clean B seed 2.
- **Idealised layer on the ladder, seeds 1–4:** 4 of 33 traces worse, by 0.012
  at most, 20 better. Some curves are lost: on `thin_curves` clean B seed 1,
  7.5 → 22.2 m² of design. In these designs neighbours differ in width on
  purpose, and the averaging makes them alike.
- **Measured layer, false lines on two fresh photos**, 5.6 and 3.7 m² of stray
  area: see "Fresh seeds 7–8".
- **Measured layer, single photos, seeds 1–4.** Stray area rose most on
  `spokes_one_missing` hard seed 1 (0.4 → 1.8 m²), then `ring_6_discs` and
  `pinwheel` typical A seed 3 (0.5–0.6 m² each).
- **One 0.8 m curve** on a clean photo is no longer found (73% traced).
- **One 0.2 m path** on a hard photo claims a width it does not have (55% too
  wide). The other 7 say "unknown".

## Photos harder than the benchmark's

Fourteen stage A photos made to fool the tracer, by a script outside the
repository. Both versions traced the same photos.

| Photo | Stray m² before | after | Design lost m² before | after |
|---|---|---|---|---|
| Wheel tracks as bright as chalk, all marked: `ring_6_discs` typical 1 | 0 | 0 | 0 | 0 |
| the same, hard 1 | 0.7 | 0 | 0.6 | 0.6 |
| the same, tramline marks 0.8 m off: `spokes` typical 1 | 5.7 | 4.9 | 5.2 | 5.2 |
| the same, one tramline not marked: `ring_6_discs` typical 1 | 70.8 | 51.8 | 0 | 0 |
| the same, hard 1 | 71.1 | 52.0 | 0.6 | 0.6 |
| Streaky crop: `ring_6_discs` typical 1 | 61.1 | 52.5 | 44.0 | 44.0 |
| typical 2 | 30.8 | 29.7 | 8.5 | 8.5 |
| typical 11 | 6.2 | 4.5 | 8.2 | 8.2 |
| hard 1 | 34.8 | 27.0 | 60.7 | 60.4 |
| **hard 2** | 28.8 | **44.9** | 13.4 | 13.5 |
| **hard 11** | 13.9 | **16.8** | 36.6 | 13.2 |
| hard 12 | 36.4 | 29.3 | 20.0 | 16.0 |
| Streaky crop: `spokes` typical 11 | 44.9 | 11.5 | 16.8 | 12.3 |
| **`spokes` hard 11** | 21.9 | **25.7** | 48.5 | 1.8 |

- **On streaky crop both versions trace lines that are not there, and in 3 of
  9 photos the new one traces more.** In hard seed 2, `thin_crop` added only
  179 px, half of it real. The rest comes from the older `thin_curves` step,
  which then chose more false arcs. That step deserves its own fix.
- An unmarked tramline with chalk-bright tracks is still traced as paths.
- On these photos tracing took about a third longer (median, 20 → 28 s, on a
  busy machine).

## Tried and rejected

- **No grain control.** On streaky crop it added 117 m of lines.
- **A grain control that ignored lines along tramlines.** It missed streaks
  along the drilled rows, the way real ones run.
- **A looser wander rule** (12 cm over 4 m). It traced a trampled path as
  design.
- **Testing wander on the 2 m-filtered line.** The filter irons the wandering
  out.
- **Letting `thin_paths` trace the added curves.** It made chords of them.
- **Adding thin crop where the map already shows a line.** It fattened them.
- **A keener blur estimate** (25th percentile). It claimed widths it could not
  know. The median is used.
- **Leaving thin rings' widths to the map's edges.** Up to 37% too wide, with
  no warning.
- **A second full circle search.** 67 s a run.

## Limits

- Thin lines close to a tramline and nearly along it are still lost.
- Isolated stretches under 4 m, and zigzags with sides under 6 m, are not
  looked for.
- A thin arc can stop 0.25–1 m short of what it runs into.
- A trampled path that bends gently passes the wander test and is traced.
- Damage already in the map before this step is still traced.
- A ring that shows most of the way round is still drawn as a full ring by the
  older circle step, whose rule is unchanged.

## Settings and seeds

Settings were chosen on seeds 1 and 2 and frozen before seeds 3–6 were run.
The width fix came after seeds 5–6, and has no setting. Seeds 7–8 were run
once, after it. The rule for coarse crop came last; seeds 9–10 are its check.

## How it was run

- Linux, 4 cores, Python 3.11 with the pinned packages; a stand-in for `sips`
  that saves 4:4:4 JPEGs. No photos were fetched. Holdout untouched.
- **The baseline was not one plain `run.py all` run.** That was stopped after
  71 of 400 runs to save time. The rest came from a small driver, outside the
  repository, that does everything before the vectoriser once and then traces
  with `main`'s `vectorise.py` and with the new one. In the 71 cases run both
  ways, `main`'s results are identical.
- **Seeds 1–8 in the tables below "Widths on coarse crop" were run without
  `main`'s newer correction code** (`94146eb`, wheel tracks placed by brightness).
  The runs of 25 December have it (macOS): suite and ladder, hard seeds 1–4 and
  9–10, clean and typical seeds 1–2, and ladder clean and typical seeds 1–4.
  Seeds 5–8 were not repeated with the width rule. `main` itself was run on hard
  seeds 9–10 only, and its stray areas were added from its saved traces.
- Do not compare the `seconds` in these runs: the second half reuses work.

Reports in `data/benchmark/`, each `.csv` and `.md`, dated `2026-12-24`:

| | Before | After |
|---|---|---|
| Suite, seeds 1–4 | `thin-features-base` | `thin-features` |
| Suite, seeds 5–6 | `thin-features-check-base` | `thin-features-check` |
| Ladder, seeds 1–4 | `thin-ladder-base` | `thin-ladder` |
| Ladder, seeds 5–6 | `thin-ladder-check-base` | `thin-ladder-check` |
| Seeds 5–6 with the width fix | as above | `thin-features-check-fixed`, `thin-ladder-check-fixed` |
| Fresh seeds 7–8 | `thin-features-fresh-base` | `thin-features-fresh` |

The seeds 5–6 reports without "fixed" are from before the width fix. All of
these are from before the rule for coarse crop. Its reports are dated
`2026-12-25`:

| | `main` | Before the rule | With it |
|---|---|---|---|
| Suite | `thin-widths-main` (hard seeds 9–10) | `thin-widths-base` | `thin-widths` |
| Ladder | | `thin-widths-ladder-base` | `thin-widths-ladder` |
| Real photos, nudged marks and pairs | `repeat-thin-widths-base` | | `repeat-thin-widths` |

Tests: `tests/test_thin_crop.py`. Two of its 22 came with the rule for coarse
crop, and one of those fails without it. Of the other 20, with `main`'s
`vectorise.py`, 7 fail on the result itself and 9 stop with an error, as the
new functions or their records are not there. All 544 tests pass on this branch
merged with `main` at `8c62b40`.
