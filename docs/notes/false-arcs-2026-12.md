# Pull request 95 with today's main, and arcs that are not there (2026-12-25)

Pull request 95 has since been merged (main at 98b42b7), and so has the code of part 2 (21b52bf, pull request 102).
One change has been made since 21b52bf, to that check of curves (c88bd17), with a count of what it refuses. It needs a new pull request.

## Part 1: is pull request 95 safe to merge?

**Yes, for the measured layer it is safe and better. The tidied layer is level, with a small
rise in invented area on hard photos.** No shape is lost in either layer.

Pull request 95 (small discs no longer read 0.14 px small) was merged onto main at 7557b6b, which
already has pull request 96 (the round-ring fix). There was no conflict, and all 711 tests pass on
the merged code. Then main and the merged code each traced all 20 designs on this one machine:
stage B, clean, typical and hard, seeds 3 and 4, 120 pairs, none failed.

Means over the 19 designs with an outer ring (38 runs a condition measured, 34 tidied), main to merged:

| Layer | Photos | Shapes found | Overlap | Invented m² | Stray m² (thin pieces too) |
|---|---|---|---|---|---|
| measured | clean | 99.6% → 99.6% | 0.9866 → 0.9879 | 0.04 → 0.04 | 0.25 → 0.25 |
| measured | typical | 100% → 100% | 0.9706 → 0.9723 | 0 → 0 | 0 → 0 |
| measured | hard | 98.4% → 98.4% | 0.9097 → 0.9119 | 0 → 0 | 0.25 → 0.25 |
| tidied | clean | 95.6% → 95.6% | 0.8551 → 0.8553 | 2.99 → 3.03 | 5.4 → 5.5 |
| tidied | typical | 93.8% → 93.8% | 0.8419 → 0.8431 | 3.69 → 3.70 | 11.8 → 11.2 |
| tidied | hard | 96.2% → 96.2% | 0.8514 → 0.8524 | 4.61 → 4.88 | 23.5 → 24.1 |

Radius error, middle of all edges of that size (minus: too small). In brackets, the share within
0.05 m or 0.5%:

| Edge radius | Photos | Measured | Tidied |
|---|---|---|---|
| under 3 m | clean | -11 → +2 mm (90 → 90%) | -287 → -280 mm (0 → 0%) |
| under 3 m | typical | -19 → -2 mm (100 → 100%) | -316 → -305 mm (0 → 0%) |
| under 3 m | hard | -70 → -70 mm (20 → 30%) | -341 → -341 mm (0 → 0%) |
| 3-10 m | clean | -10 → +3 mm (98.2 → 97.6%) | -18 → -7 mm (79 → 79%) |
| 3-10 m | typical | -15 → -2 mm (100 → 97.6%) | -19 → -16 mm (74 → 81%) |
| 3-10 m | hard | -32 → -16 mm (77 → 92%) | -51 → -31 mm (46 → 71%) |
| over 25 m | all | no change | no change |

- **Overlap, measured:** rises in 66 runs and falls in 10, by 0.0009 at most. It is the same gain
  pull request 95 reported on its own, so the ring fix does not disturb it.
- **Slightly worse:** on clean and typical photos 1-2 discs in 50 now fall outside the tight limit.
  The share stays over the plan's 95% mark.
- **Invented area, tidied, hard photos:** up in 12 runs and down in 1. Single runs move by up to
  3.7 m² (stray up to 23 m²). Part 2 finds that swing's main cause, which main has as well.
- **Not run:** the real photos (this machine cannot reach their site; commands at the end).

Both sides were given the same corrected photos (`src/benchmark/arc_bench.py`): nothing in
`vectorise.py` can change the correction, so it was worked out once. That gave exactly the scores
of `run.py` on the 36 runs done both ways. Reports: `pr95-merge-base-2026-12-25` (main) and
`pr95-merge-2026-12-25` (merged) in `data/benchmark/`.

## Part 2: arcs that are not there

### Where they come from

False arcs drawn by the old code (main at 98b42b7, which has pull request 95), 20 designs, seeds 1-4, whole pipeline:

| Photos | Measured layer | Tidied layer |
|---|---|---|
| clean | 6 (all on wheel tracks) | 0 |
| typical | 0 | 75, in 18 of 72 runs |
| hard | 41 (39 on trampled paths) | 195, in 35 of 72 runs |

So the tidying made most of them. On typical photos the measured layer has none at all to copy.

1. **Wheel tracks smeared round the design by the tidying: nearly all of them.** The step that looks for
   thin curves leaves out wheel tracks when it reads the photo, but the tidied layer looks on a colour map
   averaged over the symmetry, and there the tracks had not been taken out. Each left a faint copy at every
   turn, and pieces of those copies fit circles. On `ring_5_discs`, typical, seed 3, that made 13 false arcs
   on a design with none. The measured layer had none in that photo: symmetry did not copy an arc, it made one.
2. **One strong streak, averaged round.** On hard photos a trampled path or a patch of glare at one place is
   strong enough to show in the average at every place.
3. **Mirror images.** Averaging over a mirror line gives a true curve with no mirror image a false one.
4. **A wheel track lost, then read as a curve (measured layer).** On `spokes`, clean, seed 3, the search for a
   marked tramline's tracks caught a spoke 6 degrees off. The real track stayed in the photo and was drawn as
   a 15 m arc.
5. **Trampled paths (measured layer, hard photos).** What the older arc step draws falsely on hard photos lies
   on visitors' paths, 5-7 m long each. The crop there really is flattened and curved.

### What was changed (`src/geometry/vectorise.py`)

- Wheel tracks are painted out, with the crop beside them, before the averaging for this search (`fill_tracks`).
- A curve found on the averaged map only is drawn only if the photo bears it out: at more than half its places
  round the design it must stand out twice as much as at the turns in between, and 2.3 times the noise (`in_photo`). This compares the photo with
  itself; no symmetry is assumed to be right, and mirror images do not count.
- A pair of tracks found over 1 degree from the turn at least two others agree on is looked for again near that
  turn (`all_tracks`). If nothing is there, it is kept as found and marked in doubt, and no thin curve is drawn
  along it.
- **A lost disc, found by the real photos.** With tracks better placed, CC-2022-GB-0012 lost its largest inner
  disc. The fault was older, in the step that simplifies outlines (`smooth`), and a disc joined to a ring by a
  narrow neck brought it out. An arc went the short way round between its corners even where its own points went
  the other way, and an outline could become a circle when only 90% of it lay on one. Both are fixed, and a
  simplified outline that takes in or leaves out over 6.25 m² is now drawn plainer.
- **The tidied layer's centre.** Another session's fix (`geometry/tidy-centre`, 743106c) is merged in at its request:
  the tidied layer was averaged about a point 0.14 m from the design's centre. Alone it sharpens the smeared wheel
  tracks and so draws more false arcs; the two belong together.
- Everything left out or redrawn is counted in the trace's `info` (`curves_not_in_photo`, `curves_on_loose_tracks`,
  `tracks_looked_for_again`, `outlines_kept_plainer`).

Tests that fail on the old code: `tests/test_false_arcs.py`, `tests/test_outline_kept.py` and one in
`tests/test_tidied_parts.py`.

### Changed since 21b52bf, the version on main

- **Main's check drops some true faint curves.** It averages the ridge along a curve. Turned to the places in between,
  a curve passes the edges of discs, and a few bright spots there raised the figure it had to beat.
- **It now uses the middle value along the curve, which must also be 2.3 times the noise.** On hard photos the false curves
  that passed reached 1.9, bar one at 2.6; true faint curves reached 2.7 or more.
- **Six true faint curves in a made-up photo**, at four faintnesses, 8 seeds each, 192 true curves in all:

| Code | True curves drawn | False arcs |
|---|---|---|
| before the false-arc work (centre fix in) | 163 | 679 |
| 21b52bf (main) | 157 | 0 |
| now | 192 | 0 |

- **The harder benchmark photos improve too:** false tidied arcs on hard photos, seeds 1-4, go from 6 (main) to 1; seeds 5-6 from 1 to 0.
  One run gets worse: `bit_ring`, hard, seed 1, has that one false arc.

### Before and after

Old is main at 98b42b7, before the false-arc work; new is this branch. Both on this one machine, whole pipeline, same
corrected photos. Seeds 1-4 were used for tuning. Seeds 5-6 were first run on 21b52bf, unseen; one of their photos was then
among 12 used to screen the last change, so that change was confirmed on seeds 7-8. Seeds 101-108 were not run. The last commit adds only
the count of refused curves: 9 runs repeated with it gave the same shapes.

**Tidied layer**

| Runs | Photos | False arcs | Shapes found | Overlap | Invented m² | Stray m² |
|---|---|---|---|---|---|---|
| seeds 1-4 | clean | 0 → 0 | 91.5% → 94.7% | 0.830 → 0.909 | 2.9 → 3.1 | 5.2 → 5.4 |
| seeds 1-4 | typical | 75 → 0 | 89.7% → 93.7% | 0.811 → 0.899 | 3.9 → 3.0 | 13.5 → 5.3 |
| seeds 1-4 | hard | 195 → 1 | 90.8% → 93.2% | 0.812 → 0.893 | 6.2 → 2.8 | 26.9 → 5.1 |
| **seeds 5-6** | clean | 0 → 0 | 89.7% → 94.4% | 0.828 → 0.905 | 2.9 → 3.0 | 5.2 → 5.4 |
| **seeds 5-6** | typical | 23 → 0 | 89.1% → 94.6% | 0.819 → 0.905 | 3.4 → 3.0 | 11.0 → 5.3 |
| **seeds 5-6** | hard | 64 → 0 | 93.2% → 94.6% | 0.809 → 0.863 | 5.9 → 2.7 | 21.3 → 5.6 |
| **seeds 7-8** | typical | 55 → 0 | 88.8% → 93.2% | 0.802 → 0.897 | 2.8 → 3.0 | 18.9 → 5.3 |
| **seeds 7-8** | hard | 205 → 14 | 89.8% → 92.6% | 0.753 → 0.880 | 26.1 → 2.7 | 78.2 → 5.4 |
| departures 5-6 | clean | 0 → 0 | 96.9% → 100% | 0.860 → 0.942 | 0 → 0 | 0.4 → 0 |
| departures 5-6 | typical | 19 → 0 | 100% → 100% | 0.797 → 0.942 | 11.4 → 0 | 57.1 → 0 |
| departures 5-6 | hard | 4 → 0 | 100% → 100% | 0.829 → 0.875 | 3.6 → 0.5 | 18.8 → 3.9 |
| twins 5 | clean | 0 → 0 | 95.7% → 98.6% | 0.820 → 0.925 | 0 → 0 | 2.7 → 2.5 |
| twins 5 | typical | 4 → 0 | 89.2% → 98.6% | 0.823 → 0.931 | 0.1 → 0 | 6.0 → 2.4 |
| twins 5 | hard | 38 → 0 | 95.7% → 98.6% | 0.771 → 0.872 | 3.9 → 0 | 36.1 → 2.5 |

**Measured layer**

| Runs | Photos | False arcs | Shapes found | Overlap | Invented m² |
|---|---|---|---|---|---|
| seeds 1-4 | clean | 6 → 5 | 95.4% → 95.4% | 0.958 → 0.959 | 0.06 → 0 |
| seeds 1-4 | typical | 0 → 0 | 95.3% → 95.3% | 0.943 → 0.943 | 0 → 0 |
| seeds 1-4 | hard | 41 → 41 | 94.1% → 94.1% | 0.876 → 0.876 | 0 → 0 |
| **seeds 5-6** | clean | 0 → 0 | 96.0% → 96.0% | 0.956 → 0.956 | 0 → 0 |
| **seeds 5-6** | typical | 0 → 0 | 96.0% → 96.0% | 0.955 → 0.955 | 0 → 0 |
| **seeds 5-6** | hard | 33 → 33 | 93.7% → 94.8% | 0.843 → 0.849 | 0.1 → 0.1 |
| **seeds 7-8** | typical | 0 → 0 | 94.3% → 94.3% | 0.948 → 0.948 | 0 → 0 |
| **seeds 7-8** | hard | 9 → 9 | 93.9% → 93.9% | 0.875 → 0.874 | 0 → 0 |
| departures 5-6 | hard | 3 → 3 | 100% → 100% | 0.883 → 0.883 | 0 → 0 |
| twins 5 | clean, typical | 0 → 0 | 100% → 100% | 0.979 → 0.979 | 0 → 0 |
| twins 5 | hard | 2 → 2 | 94.5% → 99.0% | 0.863 → 0.890 | 0 → 0 |

- **The 14 left on seeds 7-8** are pieces of ring under 1 m long, 13 m in all, in one run (`close_rings`, hard, seed 7). They come
  from the ring step and the old code draws them too. All 191 false thin curves on those photos are gone.
- **Which change did what (seeds 1-4, tidied).** The false-arc work of 21b52bf without the centre fix takes the arcs to 0, 0 and 8,
  and overlap to 0.830, 0.822 and 0.843. The centre fix brings the rest of the overlap and all the extra shapes found.
- **The outline fix restores shapes** in the measured layer on four designs, hard, seed 5: `bit_ring` and the rings of
  5, 6 and 8 discs, each about 20-50 m² of lost crop.
- **Disc sizes, tidied:** 3-10 m edges within the tight limit go from 78, 77 and 72% to 88, 87 and 85% (clean, typical,
  hard; seeds 1-4). The measured layer's are unchanged.
- **Slightly worse.** The tidied layer of clean photos invents 0.1-0.2 m² more, from the centre fix (`moved_disc`, up to
  1.7 m²). `bit_ring`, hard, seed 6, tidied, misses one shape more, also from the centre fix. The hand-placed discs of
  `hand_built_discs` are evened out more: in 5 runs one disc of the tidied layer sits 0.20-0.29 m from its true place
  (0.01-0.18 m before). The measured layer keeps them where they are. `concentric_rings`, hard,
  seed 4, measured, is 0.016 lower: a track moved to its right place, and the paths over damage are drawn afresh.
  `spokes`, hard, seed 8, measured, is 0.021 lower: its hub is drawn as a 34-sided outline, no longer as a circle.

### How steady it is

`src/benchmark/arc_bench.py` traces the same photo of the same design with every disc made 2 and 1 cm smaller, unchanged,
and 1 and 2 cm larger, and reports how far the invented area swings between the five. All 20 designs, tidied layer:

| Seed | Photos | Mean swing, m² | Largest, m² | Largest swing of stray m² |
|---|---|---|---|---|
| 1 | typical | 0.55 → 0.07 | 3.9 → 0.5 | 29.9 → 0.5 |
| 1 | hard | 2.01 → 0.03 | **9.4 → 0.3** | 19.4 → 11.3 |
| 5 | typical | 0.68 → 0.05 | 4.5 → 0.3 | 16.9 → 0.3 |
| 5 | hard | 0.41 → 0.07 | 2.9 → 0.7 | 9.2 → 0.8 |

The old code reproduces the swing of up to 10 m². It was the false arcs: which smeared pieces passed as a circle changed
with a centimetre. The 11.3 left is that one arc on `bit_ring`, which comes and goes. The measured layer never swung, before
or after. To run it again:

```bash
~/research/crop-circles-env/bin/python src/benchmark/arc_bench.py all --seeds 1 --conditions typical,hard --jobs 4 --out ~/research/crop-circles-cache/benchmark/nudges
```

```bash
~/research/crop-circles-env/bin/python src/benchmark/arc_bench.py report ~/research/crop-circles-cache/benchmark/nudges
```

### True curves

- **The thin set has the real arcs** (`thin_curves`, `thin_rings`, `thin_paths`). Seeds 1-2 and seeds 5-6, measured
  layer: true arcs drawn come to the same total length, old and new, on every condition (2,100 m clean, 2,200 m typical,
  1,900 m hard).
- `thin_curves` and `thin_rings`: no measured shape lost. Tidied `thin_curves` finds 28% → 52% of its shapes.
- `thin_paths`, hard, seed 1, measured: one narrow straight path no longer counts as found, though overlap rises 0.795 →
  0.826. It is the only fall in shapes found on the thin set.
- `pinwheel`: every shape still found, in both layers, on seeds 1-4, and none lost on seeds 5-6. Tidied overlap 0.873 → 0.960.
- **Faint curves:** more are drawn than before the work (table above). On 24 further photos, not used to set it
  (3 faintnesses, seeds 9-16), 143 of 144 true curves are drawn, against 125 before, with 1 false arc against 507.

### Real photos

This machine cannot reach the photos' site, so I did not run them. Another session ran earlier versions of
this branch on the 18 re-traced formations on James's Mac, against pull request 95 without this fix, and
reported (4dfe755; I have not seen the photos or the traces):

- CC-2022-GB-0012's disc is back (overlap with the crop map 0.862, 0.860 before); on the version before that
  (fc08054) it had gone.
- CC-2022-GB-0011's tidied layer 0.857 to 0.862; 15 others within 0.0002.
- CC-2021-GB-0017 and CC-2020-GB-0021 keep every thin curve they had before (but see below). No false arc was removed on these 18, so the gain
  above rests on the synthetic photos, and CC-2021-GB-0017's extra measured arc is not explained here.
- **Known fault:** CC-2020-GB-0024's measured layer 0.879 to 0.873. Its second ring is now two circles, the
  inner one half a metre off centre. It began when a tramline's tracks moved to their right place. A made-up
  ring with notches did not reproduce it: `round_outline` refuses such an outline. Not fixed.

The same session then ran 21b52bf, now on main. It reports 14 tidied layers better, none
worse by over 0.001, and the measured layer lower (by 0.005) on CC-2020-GB-0024 only. It has also checked every tidied
layer with the centre fix alone: 13 of 14 fit the crop map better, by up to 0.038.

It ran c88bd17 too, which draws the same shapes as this commit: every trace is identical to main's, in both layers.

- **CC-2021-GB-0017 loses three real thin arcs in the tidied layer.** Eight link its four large and four small discs. The
  centre fix alone draws all eight; main and this version drop three, and draw one place twice.
- **The loss is reproduced** on a made-up design: eight 0.3 m arcs, 4-fold, grainy crop, four fainter than the others.
  Without the check against the photo all eight are drawn on the six photos with light or medium grain; with it, none to six.
  So `in_photo` drops them: a
  curve must show at more than half its places, which is three of four, and here it does not.
- **The doubled arc is not reproduced** in 27 such photos.
- **No fair setting saves them.** I scored 138 such arcs, 37 other true faint curves and 149 false ones from damaged photos by today's
  test and nine others. The best got back 43% of the grainy arcs at the price of 2 of the false ones, and lost some faint curves drawn now.
  So the check is left as it is, and `curves_not_in_photo` says how many it refused. The arcs a photo shows
  plainly are still drawn, in both layers.

To run them on the Mac, old code against new, from the repository:

```bash
git fetch origin && git worktree add ../cc-old 98b42b7 && git worktree add ../cc-new origin/claude/zen-bardeen-04srg5
```

```bash
python3 ../cc-new/src/benchmark/fetch_photos.py
```

```bash
~/research/crop-circles-env/bin/python ../cc-old/src/benchmark/repeat.py all --tries 1 --out ~/research/crop-circles-cache/benchmark/arcs-old
```

```bash
~/research/crop-circles-env/bin/python ../cc-new/src/benchmark/repeat.py all --tries 1 --out ~/research/crop-circles-cache/benchmark/arcs-new
```

```bash
~/research/crop-circles-env/bin/python ../cc-new/src/benchmark/repeat.py report ~/research/crop-circles-cache/benchmark/arcs-new
```

Run the last one on `arcs-old` too. These write to the private cache only; no saved trace is touched.
98b42b7 is main with pull request 95, before this fix.

### Not fixed

- **False arcs on trampled paths (measured layer, hard photos): 41 before, 41 after.** The crop there is flattened and
  curved, as a design's would be. Telling them apart needs a test of whether a path belongs to the design, and one that
  leaned on symmetry would break the rule. They are not carried into the tidied layer.
- **True arcs lost in grainy crop, tidied layer** (CC-2021-GB-0017, above). The choice is between these and the false
  arcs. Look at `curves_not_in_photo` before using a tidied trace.
- **CC-2021-GB-0017's extra measured arc** is not explained. No curve of that formation changed.
- **Tidied false arcs left on hard photos:** one on `bit_ring`, seed 1, and the short ring pieces on `close_rings`, seed 7.
- **A small loss on spokes, tracer alone (stage A), measured layer.** Typical, seed 3: `spokes` 0.936 → 0.923,
  `spokes_one_missing` 0.947 → 0.928. It is not chance: 5 of the 6 runs that change there fall.
  - *Cause:* clearing a wheel track off the map (`remove_tracks`) gives the strip under it the crop on its two sides. Where
    a narrow path crosses the strip at a shallow angle, both sides are standing, so the path is cut as well. The old code
    had that track 5 degrees off; now it is in its right place, through the hub, and cuts more of the spokes.
  - *Effect:* the same shapes are found, moved by 5 cm at most.
  - *Not mended:* the weakness is older and applies to every tramline. A repair has to tell a path from a wheel track
    under the track itself, which touches every photo and needs its own benchmark run.
- **`linking_arcs`, typical, seed 1 (harder designs): "cut to 36% and 57%" is not a cut.** The measured layer draws all five
  arcs whole, before and after, on seeds 1-3. The tidied layer never draws these arcs as arcs: before and after the
  centre fix each is two or three straight pieces, and the score counts the length where a straight piece happens
  to lie on the arc. With the centre moved, the pieces fall elsewhere (arcs of 67-96% become 36-100%).
  - *Cause:* the arc step that draws them in the measured layer (`thin_arcs`) is switched off when the layer is averaged;
    the straight-path step then takes them.
  - *Next step:* let the tidied layer draw thin arcs as arcs. Switching the older step on would also bring in the
    trampled paths, so it needs the same check against the photo.
- **CC-2020-GB-0024's second ring** (above).
- **Invented area of about 3 m² on clean photos** in the tidied layer: designs that are not symmetric, averaged as if they were.

Reports in `data/benchmark/`: `false-arcs-base-*` (old) and `false-arcs-*` (new), dated 2026-12-25: `suite` (seeds 1-4),
`fresh` (5-6), `fresh-7-8`, `thin`, `thin-fresh`, `departures`, `twins`, `nudges` and `nudges-fresh`.
