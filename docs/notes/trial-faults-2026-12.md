# The faults of ten real formations, as a benchmark (2026-12-30)

Ten new real formations were traced on 30 December 2026 and none came out fault-free. This adds 16 invented designs, with known shapes, whose
photos show the same kinds of fault, and records how today's tracer does on them. Nothing in the tracer was changed.

"Today's tracer" is `main` at `10bbc09`. Pull request 123 has since been merged (`061bfcd`): it draws parts outside the ring, but only within an outline
marked round the whole design. No outline is marked here, and eight of these photos, one from each of eight designs, gave identical results on the newer
`main`. To test that change, run the set with `--extent`. Figures are for the measured layer (the trace as read from
the photo) unless they say otherwise. There are 256 photos: 16 designs, seeds 340-343, clean, typical, hard and rough.

## In short

- **Parts outside the main ring are almost never drawn:** 9 of 800 found. All nine are one disc that straddles the ring.
- **On light or changing tractor tracks the size can be badly wrong.** Of 32 photos, 7 gave no trace. Six more came out 12% to 36% wrong in size.
  On two of those six the tracer said its size was good to 0.3% or 0.4%; on the other four it did say the size was unreliable.
- **Light tracks are drawn as design** on typical photos: 33 false shapes, 121 m², in four photos.
- **A low sun costs about a fifth of the overlap** with the true design: 0.72 to 0.79, against 0.91 to 0.98 without it.
- **Thin paths are lost first.** Spiral arms 0.4 m wide: 17 of 64 found. Arms 0.7 m wide: 51 of 64. Curved petals 0.6 m wide: 221 of 288.
- **Small standing tufts are never shown** on clean or typical photos. The cells they stand in are kept.
- **The controls are clean.** With bare field, trails or uneven crop round the ring, one small false shape was drawn outside it in 48 photos.

## The designs

All are in `src/benchmark/trial.py`. Sizes, counts and places are made up; only the kind of fault comes from the real ones. The tracer is given the
main ring and nothing else, as a person would mark it.

| Design | What it is | The fault it is for |
|---|---|---|
| `outer_discs` | Six discs round the ring, one place left empty | Separate parts outside the ring |
| `outer_petals` | Eleven petals of thin curved path standing on the ring | Thin parts outside it |
| `outer_points` | Nine flattened points on the ring, every third one longer | Solid parts joined to it |
| `straddling_rings` | Four small rings across the ring, one with a disc, one half filled | Parts half in, half out |
| `crossing_ring` | A second ring crossing the first, with a disc at its centre | A second large ring |
| `disc_chain` | Ever smaller discs leading away, the last by itself | Parts far from the ring |
| `nothing_outside` | Ring, six discs, a centre disc, bare field | Control: nothing should be drawn out there |
| `nothing_outside_trails` | The same, with trampled trails to the ring | Control |
| `nothing_outside_patchy` | The same, with patches of paler and darker crop | Control |
| `diamonds` | Seven blocks of three diamonds, one of each three standing | Control for the next two |
| `diamonds_shadow` | The same under a low sun | Shadow along edges, patches of shade |
| `diamonds_tufts` | The same, with 175 small standing tufts in seven cells | Fine texture |
| `light_tracks` | `nothing_outside`, with tracks paler than the crop | Tracks drawn as design, size lost |
| `changing_tracks` | `nothing_outside`, with tracks that go from pale to unseen to dark | The same |
| `curved_petals` | Eighteen thin arcs, 0.6 m wide, between two rings | Thin curves |
| `spiral_arms` | Eight arms, 0.7 m and 0.4 m wide in turn | Thin curves |

A design and its control have the same camera, tramlines and noise for a seed, so a difference between them comes from the fault alone.

## How the photos were made real

The light, tracks and tufts were measured on the photos of the ten, and drawn at those values (`src/benchmark/light.py`). They were committed
(`0e82a93`) before this baseline was run, and have not been changed since.

| What | Measured | Drawn |
|---|---|---|
| Shadow beside standing crop (CC-2023-GB-0019) | 0.45 to 0.9 m wide, 0.12 to 0.5 of the crop's brightness | 0.6 to 1.0 m reach (less where the edge is not square to the sun), 0.15 to 0.45 |
| Shade in its flattened ring | 0.83 to 1.15 of the middle, in most places | Spread of 8% |
| One side of that photo against the other | About 0.6 as bright | 0.6 to 0.8 |
| Light tracks (CC-2021-GB-0009, CC-2020-GB-0030) | 0.6 and 1.3 of the way from standing to flattened brightness; one dark edge 0.2 to 0.4 m wide | The same range; edge 0.25 m |
| Tufts (CC-2020-GB-0016) | 0.32 m across, 0.7 m apart in rows 0.6 m apart | The same |
| Uneven standing crop (eight photos) | Strays by 0.1 to 0.35 of the crop contrast, 0.7 on the worst | 0.1 to 0.35 |

The changing tracks follow CC-2020-GB-0016, whose tracks come and go, but how strongly was a choice, not a measurement.

## Results: today's tracer

"Found" means at least 80% of the part's middle is drawn, and the crop close round it is not. A shape that crosses the ring counts as one part on each side.

| Condition | Photos traced | Found inside | Found outside | False shapes inside | False shapes outside | Overlap inside, middle |
|---|---|---|---|---|---|---|
| clean | 60 of 64 | 573 of 596 (96%) | 3 of 200 | 8 (27 m²) | 0 | 0.978 |
| typical | 64 of 64 | 603 of 628 (96%) | 2 of 200 | 32 (124 m²) | 3 (1 m²) | 0.971 |
| hard | 62 of 64 | 580 of 612 (95%) | 3 of 200 | 95 (279 m²) | 0 | 0.925 |
| rough | 63 of 64 | 508 of 620 (82%) | 1 of 200 | 34 (40 m²) | 3 (3 m²) | 0.877 |

84 of the 95 false shapes on hard photos are visitors' trampling, which every hard photo has. They are not one of this set's faults.

Parts found by design, inside and outside together, four photos in each cell unless it says so:

| Design | clean | typical | hard | rough |
|---|---|---|---|---|
| `outer_discs`, outside | 0 of 24 | 0 of 24 | 0 of 24 | 0 of 24 |
| `outer_petals`, outside | 0 of 88 | 0 of 88 | 0 of 88 | 0 of 88 |
| `outer_points`, outside | 0 of 36 | 0 of 36 | 0 of 36 | 0 of 36 |
| `straddling_rings`, outside | 3 of 24 | 2 of 24 | 3 of 24 | 1 of 24 |
| `crossing_ring`, outside | 0 of 8 | 0 of 8 | 0 of 8 | 0 of 8 |
| `disc_chain`, outside | 0 of 20 | 0 of 20 | 0 of 20 | 0 of 20 |
| `diamonds` | 88 of 88 | 88 of 88 | 88 of 88 | 86 of 88 |
| `diamonds_shadow` | 88 of 88 | 79 of 88 | 79 of 88 | 68 of 88 |
| `diamonds_tufts` | 88 of 88 | 88 of 88 | 87 of 88 | 82 of 88 |
| `light_tracks` | no trace | 32 of 32 | 32 of 32 | 32 of 32 |
| `changing_tracks` | 32 of 32 | 32 of 32 | 16 of 16 (2 photos) | 24 of 24 (3 photos) |
| `curved_petals`, petals only | 60 of 72 | 70 of 72 | 62 of 72 | 29 of 72 |
| `spiral_arms`, 0.7 m arms | 15 of 16 | 15 of 16 | 14 of 16 | 7 of 16 |
| `spiral_arms`, 0.4 m arms | 6 of 16 | 4 of 16 | 7 of 16 | 0 of 16 |

Overlap with the true design inside the ring, middle of four photos:

| Design | clean | typical | hard | rough |
|---|---|---|---|---|
| `diamonds` | 0.98 | 0.98 | 0.95 | 0.91 |
| `diamonds_shadow` | 0.79 | 0.77 | 0.75 | 0.72 |
| `diamonds_tufts` | 0.95 | 0.95 | 0.92 | 0.88 |

Tufts shown: 0, 0, 13 and 77 of 700 (clean, typical, hard, rough). On rough photos that is mostly the cells breaking up: 12% of the crop
round the tufts is left standing too.

### Size, on light and changing tracks

The tracer reads its size from the gap between the wheel tracks. **The table of parts does not show this fault, because the scorer sets size aside
before it matches shapes.** Size error in %, seeds 340, 341, 342, 343:

| Design | clean | typical | hard | rough |
|---|---|---|---|---|
| `nothing_outside` (dark tracks) | 0.0, 0.1, 0.1, -0.1 | -0.1, -0.2, 0.1, 0.1 | -0.1, 0.0, 0.0, 0.0 | -2.3, 0.6, -0.6, -0.2 |
| `light_tracks` | no trace, all four | 0.1, **12.4, 17.4, 15.4** | 0.0, 0.0, 0.1, 0.0 | -0.6, -0.6, -0.7, 1.3 |
| `changing_tracks` | -0.2, -0.1, -1.5, **32.6** | 1.3, -2.7, -1.0, **35.8** | no trace, -0.8, no trace, -0.9 | 1.0, **-28.0**, -1.0, no trace |

- The two `changing_tracks` errors on seed 343 came with a stated uncertainty (one standard deviation) of 0.3% and 0.4%. A wrong size stated with
  confidence is the most serious thing found here. The -2.7% was also stated as good to 0.2%.
- The other four came with 116% to 166%, so the tracer knew.
- The wheels are drawn at exactly the same gauge on all three designs, so the error is the tracer's reading. Its cause was not traced.
- The seven photos with no trace: five stopped with "no tramline to scale from", which is a fair refusal. Two crashed: `changing_tracks` hard 342
  (`drop_doubles` in `trace.py`, two paths without a width) and rough 343 (`metres_per_unit` in `camera.py`, a division by zero).

## Limits

- Four seeds, and one design or two for each fault. Enough to see a fault, not to fix its rate to a few per cent.
- The shadow and the tufts were each measured on one real photo, the light tracks on two.
- Two clean results are worse than the typical ones: no trace on light tracks, and fewer petals. The reason was not looked into.
- A photo that stops leaves its parts out of the counts. Compare two tracers on the photos both traced, and count the stops apart.
- The hard condition's own trampling hides false shapes of other kinds. Use typical and rough photos to judge those.

## How to run

```
PY=~/research/crop-circles-env/bin/python; export OPENBLAS_NUM_THREADS=1
$PY src/benchmark/run.py one spiral_arms typical B --seed 340 --out <dir> --measured      # one photo: one to two minutes
$PY src/benchmark/run.py all --set trial --seeds 340-343 --jobs 2 --out <dir>             # all 256: about three and a half hours
$PY src/benchmark/run.py report <dir> --csv <file> --md <file>
```

`all` skips photos already done, so it can be stopped and started again. Seeds 340-349 are for work. 350-359 have not been run and are kept for a final check.

Full results: `data/benchmark/trial-main-2026-12-30.csv` and `.md`. Tests: `tests/test_trial.py`.
