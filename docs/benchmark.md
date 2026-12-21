# Tracing benchmark

Phase 1 of the vectoriser rebuild (docs/vectoriser-review-2026-12.md). It
replaces judging traces by eye on a few photos with a score against known
truth. Every later change to the tracing pipeline is judged on this score.

```bash
~/research/crop-circles-env/bin/python src/benchmark/run.py all --jobs 6 --out <dir>   # the suite
~/research/crop-circles-env/bin/python src/benchmark/run.py report <dir> --csv <file>   # a table
~/research/crop-circles-env/bin/python src/benchmark/run.py one star typical B          # one run
```

## What it is

- **True designs** (`src/benchmark/designs.py`): 20 designs, each known
  exactly in metres, written down by hand. No real formation is used, so the
  benchmark cannot weaken the sealed holdout. Each design carries **probes**,
  the features a measuring instrument must not lose, invent or alter. The
  designs are:
  - symmetric references (5, 6 and 8 discs in a ring);
  - deliberate asymmetries:
    - an extra disc;
    - a missing disc;
    - one disc 20% smaller;
    - one disc moved 1 m;
    - a ring of eight "bits" reading 10110100;
    - a missing spoke;
  - deliberate imperfections:
    - discs with hand-built radius and centre errors;
    - a design built 3% out of round;
  - other geometry:
    - concentric rings at golden-ratio radii;
    - two rings 1.2 m apart;
    - a thin outer ring;
    - spokes;
    - a pinwheel of arcs;
    - a straight-edged star with a standing centre;
    - standing islands;
    - overlapping circles;
    - a pictogram without an outer ring, which the pipeline does not
      support yet.
- **Synthetic photos** (`src/benchmark/render.py`). The field is drawn on
  the ground with:
  - textured standing crop;
  - flattened crop whose brightness depends on the direction it was laid,
    swirled around circles and along paths;
  - tramlines as pairs of bare wheel tracks 1.9 m apart and 24 m apart;
  - optionally a light gradient, cloud shadows, and visitors' trampled
    paths and patches.

  A pinhole camera then photographs it, with tilt, barrel distortion,
  resolution, noise and JPEG compression, and the marks a person would
  click (outer ring and tramlines) are added with click noise. There are
  three conditions:

  | Condition | Tilt | px/m | Lens | Light | Damage | JPEG |
  |---|---|---|---|---|---|---|
  | clean | overhead | 11 | none | even | none | 92 |
  | typical | 15° | 11 | slight barrel | gradient, lay sheen | none | 85 |
  | hard | 30° | 7 | barrel | gradient, sheen, cloud shadows | 3 paths and patches | 75 |

  11 px/m is the median of the photos traced so far.
- **Two stages** (`src/benchmark/run.py`):
  - **A, the vectoriser alone**, on the exact overhead image, its frame, the
    true outer ring and the true tramlines. This is what it does with a
    perfect correction.
  - **B, the whole pipeline**, as a real formation goes: perspective
    correction from the marks (`rectify.solve_photo`), automatic scale from
    the wheel gauge, tracing, and the vectoriser.
- **Scoring** (`src/benchmark/score.py`). Every trace layer (measured and,
  where made, idealised) is carried back to the ground through the exact
  chain that made it: ground, photo, corrected image, the vectoriser's
  rounding, then the trace's metres. Every error is therefore counted where
  it lands. The trace's own metric scale is scored apart, since ratios do
  not depend on it. Radii are compared with the true map measured the same
  way, so the measuring's own bias cancels; the scorer gives the truth
  itself exactly zero error (`tests/test_benchmark.py`). The scores are:

  | Score | Meaning |
  |---|---|
  | recall | share of the design's elements the trace has (each shape's visible part, at least 80% covered, or left standing) |
  | precision | found elements over found elements plus invented pieces |
  | missed_m2, invented_m2 | whole pieces only: more than 0.3 m inside, 1 m² or more; visitors' damage counts as flattened, not as invented |
  | damage_traced_m2 | trace over visitors' damage: flattened, but not the design |
  | area_err_pct, iou | flattened area and overlap against the design |
  | edge_med_m, edge_p90_m | distance from the trace's edges to the true edges |
  | radius_err_med_pct, radius_err_max_pct | every true circular edge refitted from the trace on the ground, over the edges the trace shows at least half of |
  | roundness_pct | how far the outer edge is out of round in the trace's own metres (true value 0, or 3 for the out-of-round design) |
  | scale_err_pct, anisotropy_pct | the trace's metres against the ground's, and its stretch in one direction |
  | probes | each case's probes, pass or fail |

## Limits

- Synthetic crop is cleaner than real crop. There is no lodging, no weeds,
  no drill rows and no uneven ripening, and the edges are sharp. A good
  score here is necessary, not sufficient. Real photos are scored by
  repeatability and two-photo agreement (next part of phase 1).
- The camera is an ideal pinhole on flat ground.
- One seed per run. Differences of a few tenths of a percent between runs
  are noise.

## Baseline (2026-12-21)

The pipeline as of PR #43 (the commit this benchmark was added on): 20 designs,
stage A in two conditions and stage B in three, seed 1. All 100 runs completed.
Per-run scores are in `data/benchmark/baseline-2026-12-21.csv`. Every probe in
every run is in `data/benchmark/baseline-2026-12-21.md`.

| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | -3.7 | 0.00 | 0.73 | 0.00 | 0.0 | 49 of 51 |
| A | clean | idealised | 17 | 1.00 | 1.00 | 0.0 | 0.0 | -3.2 | 0.05 | 0.46 | 0.00 | 0.0 | 28 of 43 |
| A | typical | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | -4.4 | 0.00 | 0.86 | 0.03 | 0.0 | 49 of 51 |
| A | typical | idealised | 17 | 1.00 | 1.00 | 0.0 | 0.0 | -5.5 | 0.05 | 1.27 | 0.03 | -0.0 | 28 of 43 |
| B | clean | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | -3.0 | 0.00 | 0.50 | 0.01 | 0.1 | 49 of 51 |
| B | clean | idealised | 17 | 1.00 | 1.00 | 0.0 | 0.0 | -2.3 | 0.05 | 0.55 | 0.01 | 0.1 | 28 of 43 |
| B | typical | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | -3.2 | 0.00 | 0.53 | 0.02 | 2.4 | 48 of 51 |
| B | typical | idealised | 18 | 1.00 | 0.75 | 0.0 | 6.2 | 4.7 | 0.10 | 0.67 | 0.01 | 2.4 | 26 of 45 |
| B | hard | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | 7.5 | 0.07 | 0.70 | 0.03 | 3.6 | 47 of 51 |
| B | hard | idealised | 16 | 1.00 | 0.61 | 0.0 | 15.8 | 14.0 | 0.23 | 0.80 | 0.14 | 3.6 | 15 of 41 |

Medians over the designs; probes passed are totals. The idealised layer exists
only where the vectoriser found symmetry.

### What the baseline shows

1. **The measured layer finds what is there.**
   - Recall and precision are 1.0 for every supported design in clean and
     typical conditions, in both stages, except the spokes along a tramline
     (point 4).
   - Edges are within 5 cm of the truth at the median.
   - Radii are within about 1% (median 0.5–0.9%).
   - Every asymmetry probe passes on the measured layer in every condition:
     - the extra, missing, small and moved discs;
     - the eight bits;
     - the missing spoke.
2. **The idealised layer erases every asymmetry.**
   - It fills in the missing disc and the missing spoke.
   - It drops the extra disc.
   - It makes the small disc full size.
   - It puts the moved disc back.
   - It turns all four 0 bits into 1.
   - It averages the hand-built discs to one radius (3.46 m against 3.25–3.67 m).

   It passes 28 of 43 probes against 49 of 51 for the measured layer, and
   in hard conditions it invents 16 m² (median). This is what it was built
   to do. It confirms phase 0: the idealised design is a drawing of the
   intended design, never a measurement.
3. **The outer ring is made round, so its shape is not measured.**
   - A design built 3% out of round is traced round (0.01–0.03%) in every
     run. The trace's metres are stretched 3% in one direction to make it so
     (`anisotropy_pct`).
   - In stage A the vectoriser measures the 3% (`out_of_round_pct` 3.0–3.1)
     and then rounds it away (`round_up`).
   - In stage B it never sees it. The perspective correction treats the
     clicked outer-ring points as lying on a true circle, so the photo
     reaches the vectoriser already round (`out_of_round_pct` 0.1–0.7).
   - Rounding can also add error. On the round star in typical light, the
     vectoriser read 1.95% out of round and stretched a round design by
     that much.
   - Any study of how round formations are cannot use these traces until
     both steps are changed.
4. **Design along a tramline is removed with the wheel tracks.** The north
   and south spokes of the spoke designs lie on a tramline. The tramline
   removal cut most of one spoke and part of the other away (recall
   0.85–0.86 in stage A and stage B clean).
5. **Flattened areas come out 3–4% small.** In clean and typical conditions
   edges sit 2–4 cm inside the truth (a 4 m disc measures 3.96 m). The bias
   is the same in every design, so ratios are barely affected, but absolute
   areas are.
6. **Scale from the wheel gauge is off by 2.4% (typical) and 3.6% (hard).**
   It is 0.1% in clean conditions. Each condition has one camera, so this
   is one draw, not a rate. More seeds will tell whether it is bias or
   spread.
7. **Visitors' damage becomes design.**
   - In hard conditions, 13–23 m² (median 20 m²) of trampled paths and
     patches are traced as flattened design in each formation, and area
     error rises to +7.5%.
   - Nothing in the pipeline tells damage from design.
   - Symmetry detection also fails on two designs in hard conditions (order
     1 found for the flower and for the ring missing a disc, against 6 in
     the other conditions).
8. **Formations without an outer ring are not supported** (the pictogram
   case). The pictogram is traced at recall 0–0.2. It is kept in the suite
   so support can be measured when it comes.

### Still to do in phase 1

- More seeds per run, to tell bias from spread.
- Repeatability on real exploration formations: the same photo traced again
  with the clicked marks perturbed by their measured click error.
- Two-photo agreement on the exploration pairs.

## History

- The benchmark's own first run had one error. In the concentric-rings
  design each ring's standing centre painted over the rings inside it, so
  its photo lacked two rings. The design now lists rings outermost first;
  `designs.library()` says why. Those five runs were repeated.
