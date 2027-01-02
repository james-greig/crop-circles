# Tracing benchmark

Phase 1 of the vectoriser rebuild (docs/vectoriser-review-2026-12.md). It
replaces judging traces by eye on a few photos with a score against known
truth. Every later change to the tracing pipeline is judged on this score.

**Every score here from synthetic photos dated before 2026-12-25 was taken on
pictures that drew shapes 4–38 mm too large.** They are fixed. The new
baseline, and how far the old numbers still hold, are in
[Corrected pictures and new scores](#corrected-pictures-and-new-scores-2026-12-25).

```bash
~/research/crop-circles-env/bin/python src/benchmark/run.py all --jobs 6 --out <dir>   # the suite
~/research/crop-circles-env/bin/python src/benchmark/run.py report <dir> --csv <file>   # a table
~/research/crop-circles-env/bin/python src/benchmark/run.py one star typical B          # one run
~/research/crop-circles-env/bin/python src/benchmark/run.py all --set twins --stages B --measured --seeds 1-3 --out <dir>   # or departures, empty
~/research/crop-circles-env/bin/python src/benchmark/run.py rescore <dir> --out <dir2>   # saved traces, scored again
~/research/crop-circles-env/bin/python src/benchmark/repeat.py all --out <dir>           # real photos, nudged marks
~/research/crop-circles-env/bin/python src/benchmark/repeat.py pairs --out <dir>         # second photos of pairs
~/research/crop-circles-env/bin/python src/benchmark/repeat.py report <dir> --csv <file> --md <file>
~/research/crop-circles-env/bin/python src/benchmark/map_bench.py all --jobs 6 --seeds 1-4 --out <dir>   # the probability map
~/research/crop-circles-env/bin/python src/benchmark/map_bench.py report <dir> --csv <file> --md <file>
~/research/crop-circles-env/bin/python src/benchmark/grain_bench.py --seeds 1-4 --jobs 4 --out <dir>    # the same, on coarse grain
~/research/crop-circles-env/bin/python src/benchmark/pair_bench.py all --jobs 6 --seeds 1-4 --out <dir>  # two photos together
~/research/crop-circles-env/bin/python src/benchmark/pair_bench.py report <dir> --csv <file> --md <file>
~/research/crop-circles-env/bin/python src/benchmark/ring_bench.py all --jobs 6 --seeds 1-4 --out <dir>  # the outer ring's edge
~/research/crop-circles-env/bin/python src/benchmark/track_bench.py all --jobs 6 --out <dir>  # the tramline finders
```

## On another machine (a cloud session)

The benchmark needs four packages (not torch or transformers) and no private data except, for
`repeat.py`, 22 photos. The photos are never committed; they are fetched
again from their original addresses.

```bash
python3.11 -m venv ~/research/crop-circles-env
~/research/crop-circles-env/bin/pip install numpy==2.4.6 opencv-python-headless==5.1.0.95 scipy==1.17.1 scikit-image==0.26.0
python3 src/benchmark/fetch_photos.py    # repeat.py only: 22 photos, 40 MB, about 5 minutes
```

- `CC_CACHE` sets where the cache goes (default
  `~/research/crop-circles-cache`).
- `fetch_photos.py` takes only the photos `repeat.py` reads, all of
  exploration formations, and refuses a holdout one. It obeys robots.txt,
  waits between requests, and checks each photo against the SHA-256 its
  record was solved on. Fetch once per machine, not once per run.
- The machine must be allowed to reach the site the photos come from.
- **Compare like with like.** Other processors and OpenCV builds can round
  differently. Before judging a change there, run `main` and the change on
  the same machine; do not compare with the reports in `data/benchmark/`.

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

- **Pass-mark scores** (`src/benchmark/passmarks.py`): the rows of the
  phase 3 plan's table (2.7) that the scores above do not cover. What a trace
  gives no answer to is scored "not given".
- **Three more sets of designs**: planted departures from round and straight
  (`designs.departures`), empty fields (`designs.empty_fields`) and twins that
  differ by one flaw (`src/benchmark/twins.py`). They are run with `--set`
  and are not part of the suite.

## Limits

- Synthetic crop is cleaner than real crop. There is no lodging, no weeds,
  no drill rows and no uneven ripening, and the edges are sharp. A good
  score here is necessary, not sufficient. Real photos are scored by
  repeatability and two-photo agreement (below).
- The camera is an ideal pinhole on flat ground.
- The baseline is one seed per run. Typical and hard conditions were then
  run with four seeds (below); clean conditions vary little between seeds.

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
   It is 0.1% in clean conditions. Four seeds show this is mostly bias
   from the lens (see "Spread over seeds").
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

## Spread over seeds (2026-12-22)

Typical and hard conditions, both stages, were run with seeds 2–4 as well as
seed 1. A seed draws a new camera position and direction, tramlines, light,
noise and damage. All 280 runs completed. Results are in
`data/benchmark/seeds-2026-12-22.csv`, and every probe is in
`data/benchmark/seeds-2026-12-22.md`.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Radius err median % | Damage traced m² |
|---|---|---|---|---|---|---|---|
| A | typical | 4 | 0.0 | 0.2 to 3.4 | −4.3 to +5.2 | 0.74 to 0.86 | 0 |
| B | typical | 4 | +1.8 to +3.0 | 0.2 to 0.6 | −4.3 to −3.2 | 0.53 to 0.76 | 0 |
| B | hard | 4 | +0.5 to +3.6 | 0.5 to 0.8 | +0.9 to +7.6 | 0.41 to 0.70 | 16.7 to 20.1 |

Each seed's median over the designs, lowest to highest. The pictogram is
left out.

1. **The wheel-gauge scale is biased high, and the lens causes most of it.**
   - In typical conditions every seed reads +1.8 to +3.0%, so this is a
     bias, not spread.
   - The correction is a plain homography with no lens model. Barrel
     distortion therefore survives into the corrected image, and the wheel
     gauge measured on it comes out off.
   - On one design (ring of six discs, seed 1), turning only the lens off
     brings the error from +2.4% to −0.3% (typical) and from +3.6% to +0.9%
     (hard). Turning only the tilt off leaves +1.3% and +4.7%.
   - Every absolute size in every trace carries this bias, at whatever
     distortion the real camera had.
2. **The vectoriser's rounding can add a stretch to every design.** In one
   of the four light draws (stage A, typical, seed 3), the rounding step
   read the outer ring as 3.4% out of round (median over designs, all of
   them truly round). It then stretched each trace 3.4% in one direction,
   and the area error went from −4% to +5%. Uneven light on the ring is
   enough to cause this.
3. **The measured layer stays reliable across seeds.**
   - Recall is 1.0 in every seed.
   - Measured-layer probes pass in 193–195 of 204 checks in typical
     conditions and 187 of 204 in hard. The failures are:
     - the out-of-round design, in every run;
     - the pictogram;
     - six others, in hard conditions or the stretched seed (a 0 bit
       trampled, three discs about 0.1 m small, a ring and a disc
       0.12–0.13 m large).
   - The idealised layer passes 99 of 180 (typical) and 64 of 168 (hard).
4. **Damage is traced as design in every hard seed:** 17–20 m² per formation.

## Repeatability on real photos (2026-12-22)

A real formation has no truth, so here the measure is spread, not error
(`src/benchmark/repeat.py`):
- Each exploration formation with a saved single-photo correction is
  corrected and traced again from its saved marks (try 0).
- It is then traced four more times with the marks nudged by click error:
  1.5 px on each outer-ring point and 3 px on each tramline end, the same
  click noise the synthetic photos use.
- Each try is carried onto try 0 through the photo, so only what the
  pipeline did differently is counted.

Results are in `data/benchmark/repeat-2026-12-22.csv` and `.md`. Only
exploration formations are used (the tracer refuses the rest), and nothing
in `data/geometry/` is written.

1. **Only 9 of the 20 saved corrections can be traced again.**
   - Eight stop with "no tramline to scale from". Their accepted traces
     took the wheel gauge from an automatic correction of the same photo
     (`automark.py`) that was never saved:
     - CC-2020-GB-0007 and CC-2020-GB-0024;
     - CC-2021-GB-0017 and CC-2021-GB-0021;
     - CC-2022-GB-0004 and CC-2022-GB-0007;
     - CC-2023-GB-0005 and CC-2023-XX-0002.
   - Three have a tramline mark outside the photo (known since phase 0).
   - Of the nine, eight reproduce their accepted trace's outer diameter
     within 2%. In the ninth, CC-2020-GB-0023, the re-trace no longer
     finds the outer ring as a circle.
2. **A click-sized nudge can move the scale by up to 22%.**
   - When a nudge changes which tramlines the correction finds, the wheel
     gauge is measured on different tracks and jumps. CC-2020-GB-0014
     measured 23.7 px in three tries and 17.3 px in two.
   - Five of the nine formations had a try more than 2% off in scale
     (CC-2020-GB-0005, -0014, -0021, -0023 and CC-2022-GB-0011). That is
     beyond what a click should cause.
   - The tracer states the scale as "about 10% uncertain", but the jumps
     are not random spread. They are the wrong tracks being measured, and
     nothing flags them.
3. **The symmetry found flips with a click in four of the nine.**
   - CC-2020-GB-0005 goes from 12-fold to none, CC-2020-GB-0014 from 5 to
     none, CC-2020-GB-0021 from 6 to none, and CC-2020-GB-0023 between 2
     and 10.
   - The flips come with the scale jumps above.
   - The idealised layer is built on this symmetry, so the intended design
     on the site can change with a click.
4. **Where the scale holds, the trace holds.**
   - CC-2021-GB-0004, CC-2021-GB-0010, CC-2022-GB-0011 and CC-2022-GB-0012
     overlap their own try 0 at IoU 0.91–0.96.
   - 90% of edges move less than 0.10–0.23 m, and at most one piece of
     1 m² or more appears or goes.
   - Single circles can still change a lot: up to 31% (CC-2021-GB-0007)
     and 13% (CC-2022-GB-0012), where a small circle's fit changes.
5. Two otherwise stable formations failed on one nudged try each.
   CC-2022-GB-0011 found no ring where the circles were marked, and
   CC-2021-GB-0010 found no tramline to scale from.

## Two-photo agreement (2026-12-22)

Each formation photographed twice (`data/geometry/rectify/pairs/`) gets two
independent traces: the second photo is corrected and traced on its own
from its own marks, as is the first. The second trace is then carried onto
the first through the photo-to-photo map that the pair's registration
found. That map was fitted on the design's edges, so its misfit (median
1.2 px for CC-2020-GB-0005 and 5.5 px for CC-2021-GB-0010) sets a floor on
the overlap. Size and symmetry are compared without the map.

| Formation | IoU | Pieces lost / added | Edge p90 m | Scale apart % | Outer radius m | Symmetry |
|---|---|---|---|---|---|---|
| CC-2020-GB-0005 | 0.66 | 7 / 0 | 0.54 | 26.5 | 32.0 / 40.3 | 12-fold / none |
| CC-2021-GB-0010 | 0.88 | 0 / 0 | 0.34 | 3.1 | 33.6 / not traced as a circle | 5-fold / 5-fold |

- **CC-2020-GB-0005: the two photos give two different formations.** One
  is 26% larger than the other, 12-fold symmetric against none, with seven
  pieces missing. The second photo's trace says its outer ring was 52% out
  of round before the vectoriser made it round. That correction is badly
  wrong, and the rounding hid it (baseline point 3).
- **CC-2021-GB-0010 agrees.** Both traces find the same 5-fold symmetry
  and overlap as well as the registration allows, with sizes 3.1% apart.

Two pairs are too few for a rate; they show what can go wrong.

## What phase 1 tells phase 2

Phase 1 is done: the instrument now has a score. In order of harm, it
says:
1. **Scale is the weakest link.**
   - The wheel gauge is measured on whichever tracks the correction found,
     and nothing checks it. A click can move it by 22%.
   - Uncorrected lens distortion adds a further +2–3%.
   - Scale must come with a real uncertainty, from every track measured,
     with outliers shown and the lens modelled or bounded.
2. **Traces must be reproducible from what is saved.** Eleven of twenty
   cannot be re-run. Every input to a trace has to be saved with it,
   including the automatic correction and the tracks the gauge used.
3. **Nothing in the measured layer may be made round,** in the correction
   or the vectoriser (baseline point 3; spread point 2). Out-of-roundness
   is a measurement, and its size also reveals a bad correction
   (CC-2020-GB-0005).
4. **Design along a tramline must not be removed** with the wheel tracks.
5. **Symmetry must be a tested, stable result.** Right now it changes with
   a click, so whatever is built on it does too.
6. **Damage must be told apart from design,** or at least flagged.

These are phase 2 (evidence and measured boundaries) and phase 3 (fitted
geometry with uncertainties) of the review. Each change is judged by
running this benchmark again.

## The camera (phase 2, 2026-12-22)

`src/geometry/camera.py` is phase 2's camera, scored by
`src/benchmark/camera_bench.py`. It is not yet wired into the correction:
traces still use the old one.

**What it fits.**
- **Model:** a homography plus one radial lens term (the division model,
  centred on the photo).
- **Fitted to:** the wheel tracks themselves. Each track is kept as its own
  run of points, followed along a gentle curve because the lens bows it.
- **Constraints:**
  - every track is straight on the ground, which fixes the lens and assumes
    nothing about the design;
  - all tracks are parallel;
  - each tramline's two tracks are one gauge apart;
  - optionally, the tramlines are evenly spaced.
- **Two fits:**
  - `tracks_only`;
  - `ring_assumed`, which also takes the outer ring as a circle.
- **Unmeasured numbers:** whatever the data cannot fix is reported as not
  measured. With tracks in one direction, that is always the stretch along
  them, so roundness is never measured from one photo.
- **Robustness:**
  - Stray track points (paths, shadows) are weighted down, and the share is
    reported.
  - A tramline whose gauge disagrees with the others is left out, with a
    note, but only when the others agree among themselves.
  - Assuming the ring round is flagged when it pulls the camera away from
    the tracks.
- **Uncertainty** combines three things:
  - every point redrawn within its measured noise;
  - the fit's whole covariance, carried through, which counts what only the
    starting assumptions hold;
  - leaving out one tramline at a time.

**Synthetic photos.** 3 designs × 3 conditions × 4 seeds
(`data/benchmark/camera-2026-12-22.{csv,md}`):

| Condition | Lens k error | Scale across tracks, error % | Scale, ring assumed, error % | Current correction, error % | Position error after best fit, new / current |
|---|---|---|---|---|---|
| clean | 0.0001 | 0.05 (−0.06 to 0.12) | 0.00 (−1.5 to 1.5) | 0.04 (−1.6 to 1.5) | 0.027 / 0.027 m |
| typical | 0.0001 | −0.06 (−0.15 to 0.06) | −0.23 (−1.6 to 1.0) | 1.57 (0.1 to 3.4) | 0.073 / 0.093 m |
| hard | 0.0004 | −0.76 (−1.5 to 2.1) | −0.77 (−3.0 to 4.0) | 1.17 (−1.6 to 4.7) | 0.093 / 0.249 m |

Medians, with ranges in brackets.

- **Lens:** recovered in every photo but one. In that photo (`out_of_round`,
  hard, seed 1), 21% of the track points were strays; the stated sd does not
  cover that miss.
- **Scale across the tramlines,** which the gauge measures directly:
  - the +1.6% bias that phase 1 traced to the lens is gone;
  - the stated sd covers the error in 33 of 36 photos.
- **Overall scale with the ring assumed:**
  - covered in 9 of 12 photos for each of the two round designs;
  - covered in only 4 of 12 for the 3% out-of-round design. Assuming that
    ring round imposes a false shape, and the uncertainty cannot know that.
    This is why `tracks_only` is kept, and why the ring assumption is a
    separate, labelled fit.
- **Position error:** in hard conditions, it falls from 25 cm to 9 cm.

**Real photos.** These are the 20 exploration formations, each run with the
saved marks and with four nudges by click error, as in repeatability
(`data/benchmark/camera-real-2026-12-22.md`).

| Formation | Tramlines kept | New: scale spread % | New: stated sd % | Tries covered | Current: scale spread % |
|---|---|---|---|---|---|
| CC-2020-GB-0014 | 2–3 | 0.7 | 1.4 | 5 of 5 | 20.5 |
| CC-2020-GB-0021 | 4 | 1.6 | 1.2 | 5 of 5 | 15.2 |
| CC-2021-GB-0004 | 5 | 0.4 | 1.2 | 5 of 5 | 1.2 |
| CC-2021-GB-0007 | 5–6 | 0.5 | 1.1 | 5 of 5 | 1.6 |
| CC-2021-GB-0010 | 4–5 | 0.9 | 1.6 | 4 of 4 | 0.3 |
| CC-2021-GB-0014 | 2 | 0.5 | 0.3 | 4 of 4 | 4.8 |
| CC-2021-GB-0015 | 5 | 1.4 | 2.3 | 4 of 4 | 0.9 |
| CC-2022-GB-0011 | 3–4 | 1.3 | 1.7 | 5 of 5 | 99.6 |
| CC-2022-GB-0012 | 2 | 1.2 | 1.0 | 5 of 5 | 1.5 |
| CC-2020-GB-0005 | 1 or 3 | 41.9 | 0.9 (86 with one) | 5 of 5 | 5.2 |
| CC-2020-GB-0023 | 1–2 | 16.1 | 0.5 (23 with one) | 3 of 5 | 4.1 |
| CC-2021-GB-0001 | 1–2 | 10.5 | 8.7 | 2 of 4 | 16.8 |

What the table shows:
- **Steady where it counts.** With two or more tramlines on every try, the
  new scale moves at most 1.6% with a click. The current correction moves
  up to 20% (and 99.6% on CC-2022-GB-0011) because it measures the gauge on
  wrong track pairs.
- **CC-2020-GB-0014:** one tramline's gauge measured 0.24 of the others'.
  It was left out, with a note.
- **One tramline cannot fix the perspective.** The scale at the formation
  then depends on starting assumptions, and the stated sd says so (16–86%).
  The scale should not be trusted there, and is not claimed.
- **Two tramlines can't be compared with each other** in the uncertainty,
  so it can be too small. CC-2020-GB-0023 has 2 of 5 tries uncovered. The
  result carries a note saying so.
- **Eight formations have no tramline marks saved.** Their scale came from
  the automatic marking, so the camera cannot run on them yet. This is the
  reproducibility point from phase 1. It is fixed when the camera is wired
  into the correction and fed the automatically found tracks.

## The camera wired in (2026-12-22)

The correction now uses the camera (`rectify.USE_CAMERA`).
- **The lens:** it is taken out of the photo before the homography. The
  record keeps it as `result.lens`, and every mapping between photo and
  trace goes through it.
- **The scale:** it comes from the `ring_assumed` fit, with its stated sd,
  and the trace's scale method says so. A photo with no tramline marks
  gets the automatic marking's tramlines as seeds, recorded as
  `auto_tramlines`. The saved marks are not changed.
- **Fallbacks:** the old correction is used when the camera cannot run.
- **Pairs:** pair correction refused a record with a lens at this point. It
  models the lens now: see "Pair correction with the lens".
- **Saved corrections:** those under `data/geometry/rectify` have not been
  re-solved.

**Synthetic, stage B.** Same 180 runs as phase 1's spread over seeds
(`data/benchmark/wired-2026-12-22.{csv,md}`, against
`seeds-2026-12-22`). Measured layer:

| Condition | Scale err % (median) | Seed medians, phase 1 | Seed medians, now | Probes passed, phase 1 / now |
|---|---|---|---|---|
| clean | 0.0 | 0.1 | 0.0 | 49 / 49 of 51 |
| typical | −0.3 | 1.8 to 3.0 | −0.5 to 0.0 | 193 / 193 of 204 |
| hard | −0.6 | 0.5 to 3.6 | −1.0 to 1.2 | 187 / 182 of 204 |

- **Scale:** the bias phase 1 found (+2%) is gone.
- **Shapes:** the trace's shapes change little. Edge and radius errors are
  as before.
- **Hard probes, 5 fewer.** Two come from one run, star/hard/seed 2. There,
  the measured trace drew the whole inside of the ring as one flattened disc
  (2,032 m² invented, overlap 0.21). The camera's scale on that run was
  −0.64%, and the corrected photo is right, so the fault is in the
  vectoriser.
  - It did not happen on the same seed in phase 1: the camera changed the
    draft slightly, which exposed a fault already in the vectoriser.
  - flower/typical/seed 1 shows a smaller case of it: the standing centre
    was filled (23 m²).
  - Both break the rule that geometry is never silently added. Both are
    fixed; see "The outline fix" below.
- **Idealised probes:** typical falls from 99 to 88 of 180; hard rises from
  64 of 168 to 83 of 180. The idealised layer is the site drawing, not the
  measurement.

**Real photos, repeatability** (`data/benchmark/repeat-wired-2026-12-22.{csv,md}`,
against `repeat-2026-12-22`):

- **16 formations run, up from 10.** Seven of the eight without tramline
  marks now run, on the automatic seeds.
  - The three that could not run before still cannot: CC-2021-GB-0001,
    -0014 and -0015 fail with "point outside the photo".
  - CC-2023-XX-0002 now gets past the scale, then finds no ring where the
    circles were marked.
- **Scale with a click, steadier on most:**
  - CC-2020-GB-0014: 22.1% → 0.7%
  - CC-2020-GB-0021: 15.1% → 1.5%
  - CC-2022-GB-0011: 4.4% → 1.5%
  - CC-2021-GB-0007: 1.6% → 0.5%
- **Worse where one try finds one tramline.** These tries are marked as
  uncertain, not hidden:
  - CC-2020-GB-0005, try 3: 42.9%, stated sd 89.8%.
  - CC-2020-GB-0023, try 2: −14.2%, stated sd 14.9%.
- **CC-2020-GB-0024** runs for the first time, but roughly. It finds six
  tramlines, yet the stated sd is 27–31% on three tries, and the trace's
  area moves up to 112%.
- **Two photos of one formation:** each photo is traced on its own and the
  two are compared.
  - CC-2021-GB-0010: scale agrees to 0.7% (phase 1: 3.1%).
  - CC-2020-GB-0005: 47% (phase 1: 27%). Its second photo has fewer than
    three tramlines.

## The outline fix (2026-12-22)

Both faults came from one step: `vectorise.smooth`, which fits each
outline's edges to shared lines and circles.

- **star/hard/seed 2:** a thin sliver of flattened crop ran along the
  ring's inner edge. Every edge of it lay on the ring's inner circle. The
  old rule treated "all edges on one circle" as "this outline is that
  circle" and drew the whole circle: a flattened disc 28.7 m across. The
  sliver covered about a twentieth of the way round.
- **flower/typical/seed 1:** a wheel track runs through the 3 m standing
  centre, so its outline was a circle and a short straight edge. Its two
  corners landed on the same point, giving a shape with no area, so the
  centre vanished under the flattened petals.

The rule now:
- An outline becomes a circle only if all of it lies within 0.4 m of that
  circle and it goes at least 90% of the way round (`ROUND_SHARE`).
- An outline whose corners collapse to fewer than three distinct points is
  kept as traced, not turned into a larger shape or dropped.

Tests: `tests/test_construct.py`, class `OneCircleOutlines`. The first two
tests fail on the old code.

**Synthetic** (`data/benchmark/outline-fix-2026-12-22.{csv,md}`, stages A
and B, seeds 1–4). Against `wired-2026-12-22` (stage B) and
`seeds-2026-12-22` (stage A), only the two runs above change:

| Run | Overlap | Invented m² | Probes |
|---|---|---|---|
| star/hard/seed 2, before | 0.21 | 2,032 | 1 of 3 |
| star/hard/seed 2, after | 0.85 | 0 | 3 of 3 |
| flower/typical/seed 1, before | 0.96 | 23.3 | 2 of 3 |
| flower/typical/seed 1, after | 0.98 | 0 | 3 of 3 |

- Measured probes, stage B: typical 193 → 194 of 204; hard 182 → 184 of
  204.
- The idealised layer, and all of stage A, are unchanged.
- **Real photos** (`data/benchmark/repeat-outline-fix-2026-12-22.{csv,md}`,
  against `repeat-wired-2026-12-22`): of 124 rows, one changed.
  CC-2020-GB-0005, try 1, intended layer: invented 27.2 → 0 m², overlap
  0.84 → 0.87. Two-photo agreement is unchanged.
- **Still open:** five hard runs invent 5.7–10.1 m² each. They are
  concentric_rings/3, extra_disc/3, out_of_round/1, ring_5_discs/3 and
  spokes_one_missing/1, and all five did so before the fix.

## The probability map (2026-12-22)

`src/geometry/cropmap.py` maps each pixel near the formation to a
probability of flattened crop, or to unknown with a reason. The trace does
not read it yet. `src/benchmark/map_bench.py` scores it against truth:
- 240 overhead runs (stage A: 20 designs, clean, typical and hard, seeds
  1–4);
- 120 whole-pipeline runs (stage B: seeds 1–2), with truth carried through
  the true camera;
- each run mapped both ways, light "field" and "local".

Results are in `data/benchmark/maps-2026-12-22.{csv,md}`. Medians over
runs; "threshold" is the vectoriser's threshold, on the same pixels:

| Stage | Condition | Wrong %, threshold | Wrong %, field | Wrong %, local | Calibration error, field / local | Flattened area read / true, field / local |
|---|---|---|---|---|---|---|
| A | clean | 0.24 | 0.24 | 0.23 | 0.002 / 0.002 | 1.005 / 1.007 |
| A | typical | 0.53 | 0.53 | 0.33 | 0.004 / 0.003 | 0.997 / 1.002 |
| A | hard | 1.80 | 1.82 | 1.26 | 0.015 / 0.011 | 0.969 / 0.992 |
| B | clean | 0.40 | 0.40 | 0.40 | 0.003 / 0.003 | 1.008 / 1.012 |
| B | typical | 0.48 | 0.48 | 0.39 | 0.004 / 0.003 | 1.001 / 1.006 |
| B | hard | 1.67 | 1.66 | 1.74 | 0.012 / 0.014 | 1.040 / 1.062 |

- **The field map** reads each pixel as the threshold does, and adds a
  probability that is honest to within about 1 point (calibration error).
- **Local light** is better on every design across all runs, the flower
  included (0.43 → 0.27%). The prototype's flower problem does not show at
  the median. The exception is hard whole-pipeline photos, where local
  light is slightly worse; the colour mix below dominates there.
- **The learnt colour mix widens thin flattened features.** On hard
  whole-pipeline photos the tracer learns a mix of about 0.8 × red
  − 0.6 × green. In that mix bare soil (42.5) reads almost exactly like
  flattened crop (44), and every edge gains about a pixel each side.
  - Mapping the same photos on plain brightness:
    - concentric_rings/hard/2: area read 1.31 → 1.02 of true, wrong
      3.9 → 2.1%;
    - spokes/hard/2: area 1.22 → 1.00, wrong 3.9 → 2.3%.
  - The traces carry the same bias: concentric_rings hard area error
    +29–40%, spokes +32–39% (`outline-fix-2026-12-22`). Designs with broad
    shapes (star, ring_6_discs) are not affected.
  - This is the tracer's colour choice (`trace.colour_map`), not the map's.
    The trace's side is fixed in "The colour-mix fix" below; the map still
    reads the mix as it is.
- **Wheel tracks:**
  - 100% of true track pixels are marked unknown on overhead runs, and
    99.9% on typical whole-pipeline runs.
  - Clean whole-pipeline runs: 72% (median). The synthetic marking clicks
    at most three tramlines, and unmarked tramlines are not searched.
  - Hard: 95%.
- **Low contrast:**
  - No synthetic map is called low contrast.
  - Of 18 real traced formations, one is: CC-2020-GB-0023 (gain 0.006, the
    limit 0.02). The design is plain in the photo, but the learnt colour
    mix (mostly green − red) barely separates ripe standing wheat from
    flattened crop. The current trace of it was thresholded on that same
    mix with no warning.
- **Limits:**
  - The map covers 1.15 radii of the largest ring about its centre. The
    pictogram (off-centre circles, no outer ring) is mapped round one 6 m
    disc only. On hard photos that disc's sheen splits it in two: 20–29%
    wrong, as the threshold (21–29%).
  - One whole-pipeline run failed before mapping: pictogram/hard/2 (no
    ring in the draft).
- **Found on the way:** the phase 1 harness (`run.py`, stage A) passes the
  largest circle's radii about the design's centre. For the pictogram that
  circle is at x = −20 m, so its stage A trace scores are partly an
  artifact. Stage B is not affected. The map benchmark passes the centre.

## The colour-mix fix (2026-12-22)

**Why thin features came out too wide.** JPEG stores colour at half
resolution, so the edges of the tracer's learnt colour mix are soft. On a
thin flattened feature the mix never reaches its full reading, and its 50%
line falls outside the feature. Without JPEG (a lossless test), concentric
rings read 8% too large instead of 21%. Our own save of the corrected image
adds nothing; the first compression, by the camera or the website, does.

**Tried and rejected: choosing brightness or the mix per formation.** The
trace read whichever showed the two crops more clearly. It chose brightness
on every synthetic photo, and brightness loses crop in shadow: on 58 hard
runs, overlap 0.865 → 0.806, missed area 365 → 601 m². Stopped and
reverted.

**The fix: colour decides the crop, brightness places the edge**
(`vectorise.place_edges`):
- The learnt mix still decides which crop each pixel is, since it holds up
  in shadow.
- Only pixels within 2 px of its edges can change (`EDGE_BAND_PX`). Each
  goes to the crop whose brightness it is nearer. Each crop's brightness
  is taken from its own pixels clear of the edge, within about 3 m
  (Gaussian, `EDGE_LOCAL_M`), so shadows and gradients are followed.
- Where the two crops nearby differ by less than 2 noise sd
  (`EDGE_MIN_SD`), the colour edge stays.
- It runs only where the tracer learnt a mix, so stage A is unaffected by
  it.

**A second bias, found on the way: half a pixel.** Contour points and
edge-pixel centres lie half a pixel inside a mask, so every circle and
outline fitted to them was half a pixel too small. That is about −3% area
on a disc and −10% on a thin ring. With edges placed right, this
shrinkage was what remained. `vectorise.edge_out` moves those points half
a pixel out, onto the edge, before circles, discs and outlines are fitted.
It changes every trace, stage A and real photos included.

Tests: `tests/test_vectorise.py`, class `PlaceEdges`. The key-shape test's
bars are now 1.5 m wide, not 1.2 m. 1.2 m is just under the 1.3 m path
limit (`THIN_M`), and with the fix the bar came out as a path. The test is
about corners, so it now uses a bar clearly wider than a path.

**Synthetic** (`data/benchmark/halfpixel-2026-12-22.{csv,md}`, seeds 1–4,
against `outline-fix-2026-12-22`). Measured layer, medians; missed and
invented are totals over 80 runs; the last column counts runs whose overlap
rose or fell by more than 0.005:

| Stage | Condition | Overlap | Area error % (abs) | Radius error % | Missed m² | Invented m² | Better / worse |
|---|---|---|---|---|---|---|---|
| A | clean | 0.962 → 0.987 | 3.73 → 1.19 | 0.76 → 0.21 | 844 → 842 | 0 → 0 | 71 / 1 |
| A | typical | 0.947 → 0.970 | 4.56 → 0.53 | 0.80 → 0.21 | 887 → 886 | 69 → 70 | 61 / 1 |
| B | clean | 0.962 → 0.978 | 3.31 → 0.64 | 0.66 → 0.10 | 558 → 562 | 3 → 4 | 73 / 3 |
| B | typical | 0.950 → 0.969 | 3.96 → 0.56 | 0.61 → 0.07 | 608 → 620 | 0 → 0 | 71 / 2 |
| B | hard | 0.861 → 0.883 | 3.93 → 5.63 | 0.68 → 0.29 | 795 → 807 | 46 → 35 | 73 / 1 |

- **Thin features:** concentric_rings/hard/1 area +40.1 → +7.7%, overlap
  0.68 → 0.82.
- **Hard area error rose (+3.1 → +5.3%, signed median).** The radii are
  right; the area includes flattened crop that is there but not in the
  design. Visitors' damage the trace keeps is 16 m² per run (median),
  about 3%. Extra paths and patches the half-pixel shrinkage used to hide
  make up the rest.
- **Probes passed, measured layer:** hard stage B 184 → 189 of 204; the
  rest unchanged.
- **The idealised layer:** radius error falls everywhere (stage B clean
  0.57 → 0.09%) and area error in clean and typical. Overlap is mixed in
  stage B (clean 0.863 → 0.849, 10 runs better and 11 worse), as the
  idealisation's own choices move with the measured shapes.
- **What got worse:**
  - **thin_outer_ring:** the 0.5 m ring is traced either as a ring or as
    20 straight pieces. The ring search lays one circle down its middle,
    and whether that is split into the two edges depends on the seed.
    That was so before: overlap above 0.95 in 7 of 20 runs then, and in
    11 of 20 now, but on different seeds. Clean/B/1 and /4 fell
    0.95 → 0.90. This is the older open fault, not a new one.
  - The pictogram, three runs fall 0.006–0.015, all at overlap about
    0.24 (the harness artifact noted under "The probability map").
  - pinwheel/typical/A/3 0.880 → 0.850, concentric_rings/clean/B/3
    0.926 → 0.913.

**Tried for the thin ring and not kept:**
- A rule that brightness may place an edge only where each crop has enough
  clear pixels nearby. It stops the ragged edges on the 0.5 m ring, but it
  undid most of the gain on hard concentric rings (+7.7 → +25.3%).
- Searching for circles on the raw contour points and fitting only the
  final circle on moved points. The ring was found in 8 of 20 runs, the
  same as before the fix.

**Real photos** (`data/benchmark/repeat-halfpixel-2026-12-22.{csv,md}`,
against `repeat-outline-fix-2026-12-22`). Each try is compared with that
photo's own trace from the saved marks:
- Steadier:
  - CC-2020-GB-0024: overlap 0.47–0.84 → 0.87–0.88, area change
    12.6–111.9% → 4.5–5.8%;
  - CC-2020-GB-0023: 0.77–0.83 → 0.87–0.97;
  - CC-2020-GB-0005: 0.72–0.81 → 0.81–0.87;
  - CC-2023-GB-0005: largest radius change 33–49% → 0.9–23%.
- Slightly less steady:
  - CC-2020-GB-0014: 0.942–0.947 → 0.932–0.936;
  - CC-2022-GB-0007: 0.75–0.78 → 0.72–0.75;
  - CC-2022-GB-0011: largest radius change 3–9% → 11–20%.
- The same four formations fail as before (photo bounds, and no ring found
  for CC-2023-XX-0002).

**Two photos of one formation:**
- CC-2021-GB-0010: overlap 0.881 → 0.883. But the second photo's outer ring
  (about 0.8 m wide) is now traced as straight pieces, not a circle. This
  is the thin-ring fault above, on a real photo.
- CC-2020-GB-0005: overlap 0.577 → 0.470. The second photo's trace never
  finds the outer ring, in either version. The first photo's trace now
  does (a ring, more circles, fewer leftover pieces), so the two agree
  less.

**Still open:**
- Thin rings: a ring up to about twice the circle search's tolerance wide
  (0.25 m each side, so about 0.5 m; 0.8 m on CC-2021-GB-0010) is found as
  a ring or traced as straight pieces by chance. The search's part of this
  is fixed in "The thin-ring split" below.
- The probability map still reads the learnt mix without edge placement.

## The thin-ring split (2026-12-23)

**The fault.** The circle search takes edge points within a tolerance of a
circle (up to 0.25 m). On a ring about 0.5 m wide, one circle laid down the
middle, its centre a little off, runs along the inner edge on one side and
the outer edge on the other, and takes both. The old test for this
(`mid_of_ring`) needed the crop flattened along 80% of that middle circle.
On a ragged map it seldom was, so whether the ring was split into its two
edges, or dropped and traced as about 20 straight pieces, depended on the
search's random seed.

**The fix** (`vectorise.two_edges`, replacing `mid_of_ring`). Each edge
point records which way the crop changes across it: flattened inside
(a disc's or a ring's outer edge) or flattened outside (a ring's inner
edge), from the map's gradient (`vectorise.mask_normals`). A found circle
whose points include at least 15% of each kind is fitted again as two
circles, each from points of one kind only. They replace it only if they
are more than about a pixel apart and each goes round like a found circle
(at least 200 degrees, as every circle must). Otherwise the search goes on
exactly as before. Where the crop changes one way along part of one circle
and the other way along the rest, both kinds lie on the same circle and it
is kept whole.

**Tests.** `tests/test_vectorise.py`, class `ThinRings`:
- a circle down the middle of a 0.5 m ring, centre 0.2 m off, is split
  into edges at 20.0 and 20.5 m;
- a disc's edge, and a circle with the crop changing both ways along it,
  are not split;
- a 0.5 m ring with edges ragged by about a pixel and broken in twelve
  places is found on 4 rings × 3 seeds. The old search found both edges in
  2 of these 12; this test fails on it.

**Results** (`data/benchmark/thinring-2026-12-23.{csv,md}`, against
`halfpixel-2026-12-22`; 400 runs, none failed):
- 9 runs changed (11 rows, measured and idealised). Overlap rose in every
  one and fell in none. Two idealised rows moved further from the true
  area while their overlap rose: thin_outer_ring typical/A/1 +2.4 → −2.6%
  and typical/B/4 +0.1 → −3.3%. Medians are unchanged except stage B clean
  (overlap 0.978 → 0.979) and the idealised layer (stage B clean
  0.849 → 0.860).
- thin_outer_ring, ring found (overlap above 0.95): 11 → 14 of 20. All
  clean runs now find it:
  - clean/B/1 0.899 → 0.982 (area +7.1 → +0.6%);
  - clean/B/4 0.895 → 0.980 (+8.2 → +0.8%);
  - clean/A/2 0.894 → 0.984 (+6.3 → +1.2%).
- concentric_rings, hard: seed 3 0.702 → 0.759 (+25.2 → +13.5%), seed 2
  0.796 → 0.820 (+13.4 → +12.2%).
- Real photos (`repeat-thinring-2026-12-23`): 1 of 124 rows changed,
  CC-2020-GB-0007 try 2, idealised layer: overlap 0.890 → 0.900, outer
  diameter change −10.2 → 0.0%. Two-photo agreement is unchanged.

**Still open: the six thin_outer_ring runs that still fail** (typical/B/3
and /4, hard/B/1 to /4) fail after the search. Followed on typical/B/3 and
hard/B/1:
- The search now finds both edges (typical/B/3: 29.40 and 29.89 m).
- The step that keeps only circles explaining enough of the map
  (`choose_circles`, 0.3 m band per circle) drops them. On typical/B/3 the
  ring between them is flattened along 79%, so it explains a band 0.29 m
  wide. The ring in the map is nearly whole, but after correction it is
  not quite a circle, and a 0.5 m ring leaves no room for that. On
  hard/B/1 the ring is also broken in the map (48% flattened between the
  edges) and the circles drift off it at one side.
- Fitting each edge with the search's own tolerance, not about a pixel,
  found the hard run's edges too (it had found them but they went round
  too little), but neither run was kept, so it was reverted.
- What remains is a ring that is not round after correction, or is broken
  in the map. Forcing it to a circle would add geometry the photo does not
  show; how to trace it (as arcs, or by letting the circle follow the
  correction's leftover error) is a design question, not done here.
- CC-2021-GB-0010's second photo still traces its 0.8 m ring as straight
  pieces; the same question.

## Ring arcs (2026-12-23)

**The fault.** After the thin-ring split, six thin_outer_ring runs and
CC-2021-GB-0010's second photo still traced a thin ring as straight pieces.
The search found both edges, but `choose_circles` dropped them: the ring is
broken in the map, or not quite round there, and two circles 0.5 m apart do
not explain enough of it.

**The fix** (`vectorise.thin_ring_pairs`, `ring_arcs`, `ring_arc_shape`).
Agreed with James: such a ring is traced as arcs rather than forced to a
circle. A ring qualifies only if its two edges were found about one centre
(dropped by `choose_circles`, or found by the split but going round less
than a circle must, at least 120 degrees each), no kept circle lies on it,
crop is flattened across it along at least half of it, and the crop just
outside it on both sides is mostly standing. Then:
- it is cut into pieces of at most 15 degrees;
- each piece takes its inner and outer radius from the edge points in its
  own stretch (median, by which way the crop changes), so the arcs follow
  a ring that is not round;
- where the map shows no flattened crop across it for 0.3 m or more it is
  left open: no geometry is added across a gap;
- the arcs are painted before the straight-path step, so no chords are
  drawn over them.

While the split fits each edge on its own it now uses the search's own
tolerance (up to 0.25 m), not about a pixel: each edge takes points of its
own kind only, so the other edge's points cannot join it. This is what
lets the hard runs' edges, and CC-2021-GB-0010's second photo's, be found.

**A fault found on the way.** The first full run (`arcs-2026-12-23`, kept
in the private cache only) failed on CC-2020-GB-0007 try 4: a ring piece a
ray or two long (0.3 degrees) was turned into metres by fitting a circle
through nine points of itself, which gave a circle 0.07 m across;
symmetry averaging then gave it a negative radius. Ring pieces are now
turned into metres about the ring's own centre with its own radii, as
circles are (`ring_arc_shape`). The runs that had ring arcs were re-run;
the figures below are from that.

**Tests** (`tests/test_vectorise.py`, `ThinRings`):
- a round 0.5 m ring is still kept as two circles, with no arcs;
- a ring 1% out of round becomes arcs all the way round, each within
  0.1 m of the ring and no wider than 15 degrees;
- a 20-degree gap is left open;
- ring pieces of 15, 0.3 and 0.06 degrees keep the ring's centre and
  radii in metres (the old conversion gave the two short ones inner
  radii of 0.49 m and −0.2 m).

**Results** (`data/benchmark/arcs-2026-12-23.{csv,md}`, against
`thinring-2026-12-23`; 400 runs, none failed):
- 18 runs changed (22 rows). Overlap rose in 16 runs. Medians are
  unchanged except stage B typical idealised (0.833 → 0.837).
- thin_outer_ring, ring found (overlap above 0.95): 14 → 16 of 20.
  - typical/B/3 0.902 → 0.963 (area +6.0 → +2.3%);
  - typical/B/4 0.910 → 0.964 (+7.3 → +2.2%);
  - hard/B/1 0.827 → 0.858 and hard/B/2 0.830 → 0.846: now arcs, but
    broken where the map is.
- Typical overhead seed 3, where thinner rings had been chords:
  concentric_rings 0.717 → 0.756, small_disc 0.872 → 0.908, out_of_round
  0.880 → 0.919, hand_built_discs 0.879 → 0.917, ring_8_discs
  0.904 → 0.914.
- One run fell: star typical/A/1, 0.898 → 0.884. Its outer ring is now
  found as two circles (29.07 and 30.10 m; true 29.0 and 30.0) where it
  was an outline missing 2.7 m². Nothing is missed now, and the area
  error is +3.5 → −1.0%, but the outer circle lies 0.10 m outside the true
  edge, a band too thin to count as a piece that lowers the overlap.
- Five clean thin_outer_ring rows moved by 0.0003 or less.
- Real photos (`repeat-arcs-2026-12-23`): six formations changed. The
  failure on CC-2020-GB-0007 try 4 is gone (the six other failed runs
  failed before too, for reasons upstream of the vectoriser).
  - Steadier across tries: CC-2020-GB-0007 (measured overlap with try 0
    0.89/0.88 → 0.91/0.90 on tries 2 and 3), CC-2020-GB-0023 try 2
    (0.866 → 0.882).
  - Less steady: CC-2020-GB-0005 try 2 measured (0.863 → 0.846),
    CC-2022-GB-0007 tries 2 and 4 (0.753 → 0.735, 0.750 → 0.736; tries 1
    and 3 rose a little), and CC-2020-GB-0007 try 4 idealised, which now
    has 24 m² the base trace lacks (4.5 before).
  - CC-2021-GB-0010's second photo now traces its outer ring, as two
    circles at 33.54 and 34.17 m (first photo: 33.08–34.14 m). The two
    photos' outer diameters agree to 0.09%; before, the ring was not a
    circle in one of them. Their overlap is 0.883 → 0.876.

**Still open.**
- thin_outer_ring hard/B/3 and /4: the search finds less than half of
  either edge. This section first blamed the camera fit's leftover error.
  **That was wrong** (measured later the same day):
  - once the outer ring is rounded up, the true ring is round to
    0.006–0.024 m in the corrected photo;
  - the map shows only 42–53% of the ring on hard seeds 1–4, against 81–83%
    on typical seeds 3 and 4;
  - on the hard photos the ring is 2.6–3.6 px wide, and JPEG keeps colour at
    half resolution. Around half the ring the learnt colour mix has a
    contrast of only 7.5–10.7, where brightness has 43–88.
  So the fix belongs in the map: letting brightness show what is too thin
  for the colour mix.
- The 15-degree piece is a choice. On a 1%-oval ring, 30, 15 and 10 degree
  pieces all put the radii within 0.1 m; 15 was taken as the middle.
- Thin curves that are not rings (`curve_shape`) are still turned into
  metres by fitting a circle through the curve's own points, which fails
  the same way on a very short curve. No benchmark run has hit it.

## Pair correction with the lens (2026-12-23)

**What it does** (`src/geometry/pair.py`). Two photos that were each
corrected with the camera can now be corrected together:
- each photo's lens is taken out before the photos are lined up, and the map
  between them (G) is between lens-free points; the record keeps both lenses.
  Pairs saved before this have none, and are read as before;
- one camera is fitted to both photos' wheel tracks and ring marks, a
  tramline both show counting once. Photo 1's lens is held at its own
  measured value: photo 2 says nothing about it;
- a tramline the two photos put 0.4–3 m apart is left out, and the record
  says so: one photo has snapped to the wrong track, and which is not known.

**A fault found on the way, in the camera fit.** Where tramlines are taken as
evenly spaced, the fit has to count how many are missing between those found.
It counted in the uncorrected photo, where perspective shrinks far gaps, so a
missing tramline on the near side was miscounted, and the lens ran to its
limit to make up for it (8 of 16 test views, plus one with a smaller error).
It now counts after a first fit that does not assume even spacing. Where the
gaps are not whole numbers of one spacing it drops the assumption and says
so. All 16 views come out right.

**Fits now refused or flagged** (`camera.doubts`). The stated uncertainty
cannot show these:
- wheel gauges more than 15% apart with no majority to settle it: refused.
  CC-2020-GB-0005's second photo had gauges of 2.62 and 1.90 m and a size of
  94.5 m, stated to 1.5%; the first photo says 62.7 m. Sound fits spread up
  to 8%. A wrong gauge that tilt can explain away is not caught.
- a lens at its limit: refused (CC-2023-XX-0002, one tramline);
- ring marks more than 4.5 px (rms) off any circle: kept, with a note.
A refused photo gets the older correction, and its record says why.

**Synthetic pairs** (`src/benchmark/pair_bench.py`,
`data/benchmark/pairs-2026-12-23.{csv,md}`). 5 designs × 2 conditions × 4
seeds, but the designs share cameras, so there are only 8 independent pairs
of cameras. Medians, largest in brackets:

| Condition | Correction | Scale, % | Shape, m | Scale within 2 stated sd, round designs |
|---|---|---|---|---|
| typical | each alone | 0.20 (1.6) | 0.053 (0.37) | 32 of 32 |
| typical | together | 0.33 (1.6) | 0.039 (0.34) | 24 of 32 |
| hard | each alone | 0.91 (3.5) | 0.058 (0.49) | 17 of 24 |
| hard | together | 0.39 (1.9) | 0.036 (0.41) | 16 of 24 |

- Shape improves by about a third. Scale improves on hard photos, mostly one
  camera pair whose first photo shows three tramlines; on typical photos it
  does not.
- **The joint scale's stated uncertainty is too small.** It leaves out the
  held lens and how well the photos were lined up; the record says so.
- Points land 0.02–0.19 px from where the same ground is in the other photo.
- 5 pairs (hard, seed 3) were refused although they lined up to 0.15 px: one
  photo shows two tramlines, too few to confirm the turn. (Mended with
  the tramline finder, below.)
- The largest errors are the 3% out-of-round design. Two photos do not help:
  both assume its ring round.

**Real pairs** (in scratch; the saved pairs are unchanged):
- CC-2020-GB-0005: 62.7 m from the first photo alone, 63.1 and 63.5 m
  together. The shared tramlines agree to 0.05 m.
- CC-2021-GB-0010: 68.0 and 68.6 m alone, 69.0 and 69.4 m together. One
  tramline is left out (0.78 m apart). The photos line up less well here
  (median 5 px left on the design), so this is not clearly better.

**Saved corrections solved again** (in scratch; nothing accepted was
replaced):
- All 20 solve now. Three failed at first because their tramlines were drawn
  past the photo's edge; such a line is now cut at the edge.
- Of the nine with a wheel-gauge size before, the size moved by −3.0 to
  +3.3%. Shape moved by up to 3.3% of the radius.
- The gap-counting fix changed one: CC-2020-GB-0024 (82.4 → 81.7 m).
- CC-2022-GB-0007's saved correction is badly wrong, and is mended.
- Seven of the 19 the camera corrects have ring marks 9–30 px off a circle.
  Drawn on the photo, the marked circles of CC-2021-GB-0017 and
  CC-2020-GB-0024 miss the real outer ring, so their sizes cannot be trusted
  under either correction. Better ring marks come before replacing these.

## Short curves, and the pictogram's centre (2026-12-23)

Two small faults, one in the tracer and one in this benchmark.

### Short thin curves

**The fault.** `curve_shape` turned a thin curve into metres by fitting a
circle through nine points of the curve itself, each rounded to the
millimetre. On a very short curve that fit means nothing (see "Ring arcs").

**The fix** (`vectorise.curve_shape`). A curve keeps the circle it was found
on: the centre is converted and the radii divided by the scale, as ring
pieces already were (`ring_arc_shape`).
- The radius carries over only if the mapping is a plain scale. It always is:
  `vectorise` drops any affine from the frame it converts with, and the
  affine that rounds the outer ring is applied to the map before tracing.
- A curve whose two ends run past each other now comes out as a full circle.
  It used to come out as a slightly shorter arc.

**`exact_arcs` could still go wrong.** It averages arcs that are copies of
one another under the symmetry, in the idealised layer only. Valid 20 m ring
pieces 0.8–1.0 degrees long came out with an inner radius of −0.22 m. Now:
- a mirror image is always read the other way round before averaging. The
  old code picked whichever direction came first within 1 m, so short arcs
  could be averaged end to start;
- the mean's radius is never outside the range of its copies' own radii;
- two short arcs side by side in one repeat are no longer taken for copies of
  each other, which merged them into one place;
- arcs that bend opposite ways are not averaged;
- an arc with no copy, or one that goes all the way round, is left as traced.

No arc is dropped or added.

**Results** (`data/benchmark/short-curves-2026-12-23.{csv,md}` against
`short-curves-base-2026-12-23`: 400 runs each, none failed). No run holds a
very short curve: `thin_curves` keeps only curves of 10 m or more. So this
shows what else the fix moved, not the fault being mended; the tests show
that.
- Stage A: no run changed, apart from the pictogram (below).
- Stage B: 65 of 240 runs changed, by arcs only. No shape was lost or gained,
  and no probe changed.
- In 64 of the 65 the arcs moved by 13 mm at most (measured layer: 36 arcs,
  median 2 mm, at most 9 mm). The circle is no longer refitted through
  rounded points, and angles are kept to 0.01 degrees, which is 14 mm at
  80 m.
- The other is star typical/B/3, idealised layer. Four traced arcs of 74–79 m
  radius, in two pairs bending opposite ways, had been averaged into four
  nearly straight arcs of 1,207 m radius. Each pair is now averaged on its
  own, at 74.3 and 79.3 m. The true design has none of these arcs, before or
  after.
- Scores moved both ways, by 0.0003 of overlap at most. Measured overlap
  fell in 7 runs and rose in 2; idealised fell in 10 and rose in 12. The
  star run is among those that fell (0.7683 → 0.7681, invented area
  23.8 → 24.0 m²).

### The pictogram's centre

**The fault.** `vectorise` takes the ring it is given to be centred on its
frame, and looks no further out than 1.04 times the ring's radius. Stage A
passed the largest circle's radii with a frame centred on the design. The
pictogram's largest circle is 20 m to one side, so it was traced around a
point with no circle round it.

**The fix** (`run.stage_a`). The frame and tramlines are now counted from the
largest circle's centre, and the trace is carried back through the same
frame. The tracer is unchanged. Every other design has its largest circle at
its centre, and its stage A scores are identical.

**Results**, pictogram, stage A, measured layer, medians of four seeds:

| | Clean before | Clean after | Typical before | Typical after |
|---|---|---|---|---|
| Overlap | 0.127 | 0.397 | 0.126 | 0.226 |
| Area error, % | −87.1 | −60.3 | −87.1 | −77.4 |
| Missed, m² | 210.5 | 139.1 | 210.5 | 173.8 |
| "first circle" passed | 0 of 4 | 4 of 4 | 0 of 4 | 0 of 4 |
| "bar" passed | 4 of 4 | 0 of 4 | 3 of 4 | 0 of 4 |

What got worse:
- **The bar is no longer traced.** It lies beyond the first circle, outside
  the area the tracer looks at. It was only seen because the frame was in the
  wrong place. Stage B misses it too, in every run before and after.
- Typical stage A probes, measured layer: 196 → 193 of 204, all from the bar.
- On typical photos the first circle is found but split by its own sheen
  (54–62% flattened, so its probe fails), its radius is 1.7–2.0% out, and
  the design reads as 3.0–3.9% out of round.
- An idealised layer now appears in every pictogram run (1 of 8 before),
  because a single disc looks symmetric. It adds rows to the stage A
  idealised totals, so those are not like for like with earlier reports.

The pictogram is still not a supported design. Its stage A scores now show
what the tracer does with it, not where the harness put the frame.

### Tests

- `tests/test_vectorise.py` (`ThinCurves`, `ExactArcs`): seven new tests.
- `tests/test_benchmark_stage_a.py`: three new tests.
- All ten fail on the old code.

### How it was run

Both suites ran side by side on one Linux cloud machine, from `f98621e` and
from the two fixes on top of it. The later "Pair correction with the lens"
work was merged in afterwards, and the suites were not run again.
- macOS's `sips` does not exist there, so stage B used a small stand-in for
  it, the same for both runs. It is not in the repository.
- Compare these two reports only with each other.
- **Real photos** (`repeat.py`, 20 formations traced five times each and two
  second photos), run on the Mac with the ring edges and the tramline finder
  merged in: none failed, and the report is the same, digit for digit, as
  `repeat-field-2026-12-23.md`. Only arcs moved. In the measured layer 41 did,
  on four formations, by 25 mm at most. In the idealised layer the largest
  change is an outer radius of 15.1 m, now 16.1 m, on CC-2020-GB-0005's second
  photo.

### Still open

- Tracing a pictogram whole needs the tracer to look beyond its largest
  circle.
- `exact_arcs` takes the first symmetry map that brings an arc within 1 m of
  its copies, not the nearest one. On some designs the nearest would shift
  idealised arcs by tens of centimetres. That moves long arcs too, so it was
  left for its own change.
- `ring_of` is now in both `run.py` and `map_bench.py`. `map_bench.py` was
  being worked on elsewhere; it can import it from `run.py`.

## The outer ring's edge (2026-12-23)

**What it does** (`src/geometry/ringedge.py`). The correction leans on the
outer ring's marks. On eight saved formations they came from an early
automatic pass and are scattered over the ring, the design inside it and the
crop outside it. The tool now starts from such marks and finds the ring's
outer edge in the photo:
- no colour or brightness is assumed for flattened crop; an edge is where the
  colour changes far more than it does at random in that part of the photo;
- a smooth closed curve says only where to look. The correction uses the
  points where the edge was seen (at most 60), so a ring that is not round
  stays not round, and stretches where nothing shows give no point;
- under 60% seen, it is refused and the marks are used, with the reason;
- the marks are never changed. `result.ring` records how much was seen, how
  far off the marks were, and how much the ring's size depends on the width
  the colour is compared over.

**Two things kept apart.** The first version gave the tramline finder the
points seen as the formation's outline. With gaps in them that outline cut
corners, and marks inside the formation were read as wheel tracks. The record
now has the points seen (for measuring) and the closed curve (only for where
the formation lies).

**Synthetic photos** (`src/benchmark/ring_bench.py`,
`data/benchmark/ring-edge-2026-12-23.{csv,md}`). 6 designs × 2 conditions × 4
seeds, each from careful clicks and from rough marks. The designs share
cameras, so there are only 8 independent cameras. The edge was found in all
96, 0.09 px (typical) and 0.12 px (hard) off the truth, 0.20 px at worst.
Medians, largest in brackets, camera fitted to the marks → to the edge:

| Ring | Condition | Marks | Scale, % | Shape, m | Within 2 stated sd |
|---|---|---|---|---|---|
| round | typical | clicks | 0.19 (0.4) → 0.11 (0.2) | 0.053 (0.09) → 0.001 (0.00) | 20 → 20 of 20 |
| round | typical | rough | 0.46 (1.2) → 0.11 (0.2) | 0.172 (0.48) → 0.001 (0.00) | 6 → 20 of 20 |
| round | hard | clicks | 0.81 (3.6) → 0.79 (2.6) | 0.047 (0.24) → 0.005 (0.21) | 16 → 15 of 20 |
| round | hard | rough | 0.46 (1.7) → 0.81 (2.8) | 0.140 (0.51) → 0.005 (0.10) | 20 → 15 of 20 |
| 3% out of round | typical | clicks | 1.28 (1.6) → 1.38 (1.6) | 0.312 (0.34) → 0.315 (0.32) | 1 → 1 of 4 |
| 3% out of round | typical | rough | 0.62 (1.6) → 1.40 (1.6) | 0.254 (0.33) → 0.316 (0.32) | 1 → 1 of 4 |
| 3% out of round | hard | clicks | 1.72 (2.3) → 2.08 (4.2) | 0.307 (0.49) → 0.306 (0.34) | 2 → 1 of 4 |
| 3% out of round | hard | rough | 1.34 (3.2) → 2.08 (4.2) | 0.266 (0.36) → 0.306 (0.34) | 2 → 1 of 4 |

- Shape is the gain: centimetres to millimetres where the ring is round.
- Size on hard photos does not improve, and from rough marks is a little
  worse. With the ring exact, what is left comes from the tramlines.
- **The stated size uncertainty is too small** on hard photos (15 of 20) and
  where the ring is not round.
- **The camera assumes the ring round.** Where it is not, exact ring points
  impose that more firmly. This is a limit of the correction, not of the edge.

**Real photos** (each of the 20 saved formations, and two second photos,
solved again in scratch; nothing accepted was replaced):
- The edge is found on 20 of 22. It is not on CC-2021-GB-0001 and -0007, and
  their marks are used.
- Where found, the ring is left 0.04–0.16 m off a circle, against up to 1 m
  with the old marks.
- CC-2023-XX-0002 is still not corrected by the camera: no tramline is
  snapped (it is with the next section's finder). CC-2020-GB-0005's second photo now is, but its size is uncertain
  by 24%, so it is not measured.

**Repeatability** (`data/benchmark/repeat-ringedge-2026-12-23.{csv,md}`,
marks nudged as before, against the ring-arc runs). This also covers the
pair and tramline-count changes above, not checked on real photos then.
- 19 of 20 formations trace; three that failed before (a tramline drawn past
  the photo's edge) now do.
- On the 16 formations in both, medians: overlap 0.93 → 0.92, size change
  0.18 → 0.15%, stretch 0.26 → 0.09%, edges 0.21 → 0.22 m. The traces are
  about as steady as before, the stretch steadier.
- **Some sizes still jump** when the marks move by a click: by more than 3%
  on CC-2020-GB-0005 (39%), CC-2022-GB-0012, CC-2021-GB-0014, -0017 and
  -0001. Different tramlines are snapped or kept from try to try.
  In CC-2021-GB-0017 one is snapped half a gauge off its tracks, and a good
  one is then left out, with a stated uncertainty of 0.5%. The next section
  is the fix, and none of these jumps is left.

**Whole pipeline** (stage B, 240 runs, none failed,
`data/benchmark/ringedge-B-2026-12-23.{csv,md}`). Two steps, compared one at a
time:
- *The merged pair and tramline-count changes* (previous section), against the
  ring-arc runs: 36 of 228 measured traces changed, none by more than 0.01 in
  overlap (21 better, 15 worse), and the same number of probes passed.
- *The ring edge*, against that. Medians of the measured layer:

  | Condition | Size error, % | Worst size error, % | Overlap | Better / worse by 0.01 |
  |---|---|---|---|---|
  | clean | 0.16 → 0.06 | 1.54 → 1.59 | 0.979 → 0.979 | 7 / 0 of 80 |
  | typical | 0.34 → 0.08 | 2.38 → 1.49 | 0.969 → 0.973 | 17 / 0 of 80 |
  | hard | 1.01 → 0.86 | 5.12 → 3.15 | 0.884 → 0.893 | 29 / 6 of 80 |

  Probes passed, measured layer: 578 → 581 of 612. The largest loss is 0.026
  (one spoke missing, hard). The idealised layer (the drawing for the site,
  not a measurement) moves both ways, by up to 0.25 on one hard photo, with
  its median overlap 0.002–0.003 lower.

## The tramline finder (2026-12-23)

**What was wrong.** Each tramline was looked for by itself, near a mark or a
rough seed. One real track and some texture beside it can pass for a pair, so
a line could follow its own tracks at one end of the photo and drift half a
gauge off at the other. Which one it took depended on where the mark was.

**What it does now** (`src/geometry/wheeltracks.py`). The whole field is read
at once:
- *Used:* tramlines are parallel on the ground, one machine made them (one
  gauge), and tracks are straight but for the lens. The camera assumes the
  same. Nothing is taken from the design, and not the spacing.
- Marks say only which of the field's directions is meant. Where the tracks
  lie comes from the photo. A mark on no found tramline is reported and not
  used. (Since 1 January 2027 the finder first looks along such a mark by itself:
  `docs/notes/refused-tracks-2027-01.md`.)
- Each pair is followed as one, so a track cannot leave its partner.
- `result.tramline_finder` says which finder was used. The old one still runs
  where numpy is missing, and replays older records.

(Since 30 December 2026 `track_bench.py` also cuts each photo close round the ring, as many real ones are:
`docs/notes/missed-tracks-2026-12.md`.)

**Synthetic photos** (`src/benchmark/track_bench.py`,
`data/benchmark/tracks-2026-12-23.{csv,md}`). No tramline marked, the true ring
given. The finder's settings were chosen on seeds 1–12. Two designs share each
camera, so each row has 6 independent cameras.

| Seeds | Condition | Finder | Found | Wrong ones kept | Size error, % (worst) | Within 2 stated sd |
|---|---|---|---|---|---|---|
| 13–18 | typical | one at a time | 50 of 54 | 0 | 0.08 (0.14) | 12 of 12 |
| 13–18 | typical | whole field | 54 of 54 | 0 | 0.06 (0.10) | 12 of 12 |
| 13–18 | hard | one at a time | 38 of 98 | 16 | 0.67 (1.20) | 10 of 12 |
| 13–18 | hard | whole field | 94 of 98 | 0 | 0.30 (0.70) | 12 of 12 |
| 19–24 | typical | one at a time | 46 of 56 | 0 | 0.07 (0.15) | 12 of 12 |
| 19–24 | typical | whole field | 54 of 56 | 0 | 0.04 (0.09) | 12 of 12 |
| 19–24 | hard | one at a time | 30 of 94 | 18 | 0.80 (1.39) | 10 of 12 |
| 19–24 | hard | whole field | 90 of 94 | 0 | 0.39 (0.63) | 10 of 12 |

- **A fault seeds 13–18 showed, fixed since.** The first version found as many
  tramlines and kept none wrong, but its size error on hard photos was 1.40%,
  twice the old finder's, always too small. Where two tracks are close (a gauge
  of 8 px), each was compared with crop that held the other, and placed up to
  0.4 px too far out. Both are now fitted at once. Seeds 13–18 were therefore
  seen before the final version; seeds 19–24 were not.
- What is left on hard photos still leans small (11 of 12 cameras). (Mended
  since: "Coarse colour", below.)

**Real photos, size** (`repeat.py`, marks nudged by a click as before, against
the ring-edge runs, which used the old finder). The range is the largest
difference in size among a formation's five tries:

| Formation | One at a time, % | Whole field, % |
|---|---|---|
| CC-2020-GB-0005 | 39.30 | 0.02 |
| CC-2022-GB-0012 | 7.97 | 0.25 |
| CC-2021-GB-0014 | 5.61 | 0.08 |
| CC-2021-GB-0017 | 5.26 | 0.89 |
| CC-2021-GB-0001 | 4.99 | 0.40 |
| CC-2020-GB-0023 | 1.65 | 0.11 |
| CC-2021-GB-0015 | 1.26 | 0.16 |
| CC-2022-GB-0004 | 1.01 | 0.09 |
| all 19 that ran before, median | 0.74 | 0.17 |

- All 100 runs work, CC-2023-XX-0002 (never scaled before) among them. No
  range reaches 1%; the largest is 0.93%, on CC-2020-GB-0014, which was 0.62%.
- The traced shapes, medians over the 19 formations in both
  (`data/benchmark/repeat-field-2026-12-23.{csv,md}`): overlap 0.92 → 0.94
  (12 better, 7 worse, none by more than 0.03), edges 0.21 → 0.19 m. The
  stretch in one direction is slightly less steady: 0.11 → 0.13%.
- Two photos of one formation, each traced on its own: the size differs by
  0.6% on CC-2020-GB-0005 (was 2.5%) and 1.1% on CC-2021-GB-0010 (was 1.8%).
  The traced shapes of CC-2020-GB-0005 still differ as much as before
  (flattened area 41% less in one). That is the tracing, not the correction.
- **Steady is not the same as right.** A finder that took the same wrong line
  every time would also be steady. The size itself is only checked on the
  synthetic photos, and by second photos on two formations.

**Whole pipeline** (stage B, 240 runs, none failed,
`data/benchmark/field-B-2026-12-23.{csv,md}`), against the ring-edge runs.
Medians of the measured layer:

| Condition | Size error, % | Worst size error, % | Overlap | Better / worse by 0.01 |
|---|---|---|---|---|
| clean | 0.06 → 0.06 | 1.59 → 1.59 | 0.979 → 0.981 | 1 / 1 of 80 |
| typical | 0.08 → 0.11 | 1.49 → 1.48 | 0.973 → 0.972 | 1 / 12 of 80 |
| hard | 0.86 → 0.58 | 3.15 → 2.22 | 0.893 → 0.894 | 8 / 6 of 80 |

- The gain is size on hard photos. Shapes are about as before, and the same
  581 of 612 measured probes pass.
- The 12 typical losses are one camera (seed 3), which all 20 designs share:
  a short tramline in the photo's corner is no longer found. The largest loss
  is 0.020. The largest on hard photos is 0.050 (thin outer ring, seed 2).
- **A fault this run showed, fixed since: wheel tracks traced as design.** The
  tramlines handed to tracing came from an older check that knows no lens. On
  hard photos it dropped every line the camera had used, so their tracks were
  not taken out: about 18 m² too much flattened crop, and 53 of 80 traces
  worse. The one-at-a-time finder had the same fault, hidden because it found
  fewer lines. Tracing now gets the tramlines the camera was fitted to. Seven
  of the 22 real photos had been short of at least one.

**The camera and ring benchmarks again**
(`data/benchmark/{camera,ring}-field-2026-12-23.{csv,md}`). On hard photos the
size error of the camera across the tracks falls from 0.76 to 0.51%, and with
the ring's edge from about 0.83 to 0.39%. **The stated uncertainty is still too
small** on hard photos: within 2 sd in 31 of 36 camera runs (was 28) and 34 of
48 ring runs (was 32).

**Two photos together** (`data/benchmark/pairs-field-2026-12-23.{csv,md}`).
- **A second fault, fixed.** Before two photos are corrected together, their
  tramlines must land on one another. The check took the smallest gap between
  tramlines, usually one measured badly near the photo's edge, and repeated it
  across the field from there. With 8 or 9 tramlines that put good pairs
  metres out: 15 of 40 were refused (5 before), one at a wrong turn. It now
  counts from the nearest tramline, by the middle gap, and judges only the
  tramlines that cross the ring, where the photos were lined up. All 40 are
  accepted, lined up to 0.03–0.17 px. The two real pairs come out the same.
- Medians, largest in brackets, 4 independent pairs of cameras per condition:

  | Condition | Correction | Size, % | Shape, m | Within 2 stated sd, round designs |
  |---|---|---|---|---|
  | typical | each alone | 0.11 (1.6) | 0.001 (0.32) | 32 of 32 |
  | typical | together | 0.07 (1.5) | 0.002 (0.32) | 32 of 32 |
  | hard | each alone | 0.44 (2.0) | 0.002 (0.31) | 24 of 32 |
  | hard | together | 0.68 (2.1) | 0.004 (0.31) | 8 of 32 |

- **On hard photos, correcting together no longer helps the size, and its
  stated uncertainty is wrong.** Both photos read small, by 0.2–0.9%. Joining
  them averages out what is random and keeps that lean, while the stated
  uncertainty shrinks to 0.2–0.5%. (The lean was found and mended the next
  day: "Coarse colour", below.)

## Coarse colour (2026-12-24)

**What was wrong.** Sizes on hard synthetic photos leaned small, by about
0.45%. The ruler for size is the gap between a tramline's two wheel tracks,
and it was read too wide.

**Why.** Many JPEGs keep colour at half the detail of brightness (4:2:0). The
finder placed the tracks by all three colour channels, so coarse colour moved
them by up to about 0.25 px. Which way depends on how the gauge falls on
colour's coarse pixels: too wide at 9–11 px, slightly too close at about 20 px.
- *Not the cause:* the camera fit (given the true tracks it is out by 0.000%),
  and the cut-off on points far from the first line, suspected first. Widening
  that cut-off changed nothing on 12 whole photos (−0.45 → −0.45 and −0.47%).
- The phase 3 plan (test 5) traced the lean to track placement separately.

**What it does now** (`_place` in `src/geometry/wheeltracks.py`). The finder
reads from the file's own header whether colour is coarse. If it is, tracks are
placed by brightness, which has all its detail. Where brightness shows less than
half of what all the channels show, all the channels are used, as before. Each
tramline records which was used (`placed_by`). Photos with full colour are not
affected.

**Where it was worked out** (one design, seeds 1–12). Mean size error, with the
scatter between cameras in brackets:

| Photos | Before, % | After, % |
|---|---|---|
| hard, 4:2:0 | −0.45 (0.24) | −0.05 (0.07) |
| hard, larger in the frame, 4:2:0 | +0.17 (0.23) | −0.01 (0.12) |
| hard, larger in the frame, full colour | −0.04 (0.08) | the same |
| typical, 4:2:0 | +0.01 (0.13) | −0.05 (0.13) |

**Cameras not used before** (seeds 25–36, one design,
`data/benchmark/tracks-luma-2026-12-24.{csv,md}`):

| Photos | | Mean size error, % | Largest | Reads small | Within 2 stated sd |
|---|---|---|---|---|---|
| hard | before | −0.48 (0.31) | 0.99 | 11 of 12 | 7 of 12 |
| hard | after | +0.07 (0.11) | 0.25 | 2 of 12 | 12 of 12 |
| typical | before | −0.01 (0.10) | 0.15 | 4 of 12 | 12 of 12 |
| typical | after | +0.02 (0.07) | 0.16 | 5 of 12 | 12 of 12 |

- The same tramlines are found either way (94 of 95, and 48 of 48). One wrong
  one is kept on a typical photo, before and after.
- Hard photos may now read very slightly large (10 of 12, by 0.07% on average).
  Seeds 1–12 went the other way, so this is not treated as a lean.

**Two photos together** (`data/benchmark/pairs-luma-2026-12-24.{csv,md}`),
medians, largest in brackets:

| Condition | Correction | Size, % | Within 2 stated sd, round designs |
|---|---|---|---|
| typical | each alone | 0.11 (1.6) → 0.10 (1.5) | 32 → 32 of 32 |
| typical | together | 0.07 (1.5) → 0.08 (1.5) | 32 → 32 of 32 |
| hard | each alone | 0.44 (2.0) → 0.07 (1.6) | 24 → 32 of 32 |
| hard | together | 0.68 (2.1) → 0.11 (1.6) | 8 → 32 of 32 |

- The stated uncertainty of a joint size now holds on these photos. There are
  only 4 independent pairs of cameras per condition.
- The largest errors are still the 3% out-of-round design, which the camera
  assumes to be round.

**Whole pipeline** (stage B, hard, seeds 1–4, 80 runs each way, none failed,
`data/benchmark/luma-B-2026-12-24.{csv,md}` against
`luma-B-base-2026-12-24.{csv,md}`, which is `main` on the same day):

| | Before | After |
|---|---|---|
| Size error, median | 0.58% | 0.11% |
| Size error, mean with its sign | −0.58% | −0.01% |
| Largest, the 18 designs with a round outer ring | 0.99% | 0.28% |
| Largest, all 20 designs | 2.22% | 2.96% |
| Measured layer: overlap, median | 0.894 | 0.894 |
| Measured layer: better / worse by 0.01 | | 7 / 5 of 80 |
| Measured layer: probes passed | 191 of 204 | 191 of 204 |
| Idealised layer: overlap, median (mean) | 0.845 (0.799) | 0.847 (0.795) |
| Idealised layer: better / worse by 0.01 | | 12 / 20 of 72 |
| Idealised layer: invented area, median | 1.9 m² | 3.1 m² |

- Size errors above 0.3% are left only on the two designs the camera cannot
  handle: the pictogram, which has no outer ring (2.0 → 3.0% at worst), and the
  3% out-of-round ring (2.2 → 1.6% at worst).
- **The idealised layer is slightly worse, and that is not explained.** 8 of
  the 20 losses are on one camera (seed 3), and all 20 designs share each
  camera. In most of the cases looked at, the symmetry found is the same and the
  measured layer hardly moves, but curls that are not in the design appear or
  vanish. Such curls are there without this change too. The layer turns small
  changes in the map into whole invented pieces.
- The largest measured loss (0.885 → 0.840) is the out-of-round ring on seed 1,
  with 11 m² invented beside the ring. On the spokes design, seed 3, the centre
  disc comes out ragged where it was whole (0.720 → 0.703).

**Real photos.** All 20 saved formations have full colour, so this fault did
not touch them and this change does not move them: solved again from their
saved marks, all 20 come out identical in tramlines, size and stated
uncertainty. About 27% of the photos in the private cache (12,592 of 46,660)
have coarse colour. A photo saved with coarse colour and later saved again with
full colour would still carry the fault, and its file would not say so.

## The probability map, version 2 (2026-12-23)

Three changes to `src/geometry/cropmap.py`, scored one at a time, and the
two lights scored again on the result. The map is still evidence only: the
trace does not read it.

**The real-photo check found a fault in change 2, put right the next day:** see
"Corrected after the real photos" below. The figures up to there are version
2's, as first scored.

**How it was scored.** Both versions ran on one cloud machine, against
unchanged `main` (`f98621e`, before the pair correction was merged):
- stages A and B, clean, typical and hard, seeds 1–4 (480 runs);
- new shadow scenes: the typical field with part of the design at 60, 40 or
  15% of its brightness (`shadow_60`, `_40`, `_15`; 280 runs, seeds 1–4, the
  whole pipeline at 40% on seeds 1–2 only);
- **a check on seeds 5 and 6**: hard, both stages, and `shadow_60` and `_40`
  overhead (160 runs). Settings were chosen on seeds 1–2, and seeds 3–4
  shaped the last fix, so only 5 and 6 are untouched. Nothing was changed
  after they were seen.

Each photo was corrected and traced once, by `main`, and every version of
the map read those same inputs. Eight runs done directly with the final code
gave the same scores: seven exactly, one within 0.005 points.

Reports in `data/benchmark/`: `maps-base-2026-12-23` (main),
`maps-edges-…` (change 1), `maps-area-…` (1 and 2), `maps-v2-…` (all three),
and for seeds 5–6 `maps-check-base-…` and `maps-check-v2-…`.

### Result

Medians, `main` → version 2. ECE is the calibration error. Better / worse
counts runs by wrong %:

| Stage | Condition | Light | Wrong % | ECE | Area read / true | Better / worse |
|---|---|---|---|---|---|---|
| A | clean | field | 0.24 → 0.23 | 0.0021 → 0.0021 | 1.005 → 1.005 | 4 / 0 |
| A | clean | local | 0.23 → 0.23 | 0.0021 → 0.0020 | 1.006 → 1.006 | 4 / 0 |
| A | typical | field | 0.53 → 0.50 | 0.0044 → 0.0042 | 0.997 → 0.997 | 4 / 0 |
| A | typical | local | 0.33 → 0.33 | 0.0028 → 0.0028 | 1.002 → 1.002 | 4 / 0 |
| A | hard | field | 1.82 → 1.83 | 0.0150 → 0.0150 | 0.969 → 0.973 | 26 / 48 |
| A | hard | local | 1.26 → 1.32 | 0.0106 → 0.0108 | 0.992 → 0.995 | 22 / 50 |
| B | clean | field | 0.28 → 0.19 | 0.0024 → 0.0006 | 1.008 → 0.999 | 80 / 0 |
| B | clean | local | 0.29 → 0.19 | 0.0025 → 0.0006 | 1.010 → 0.999 | 80 / 0 |
| B | typical | field | 0.46 → 0.23 | 0.0039 → 0.0007 | 1.001 → 0.998 | 80 / 0 |
| B | typical | local | 0.34 → 0.23 | 0.0028 → 0.0006 | 1.005 → 0.998 | 80 / 0 |
| B | hard | field | 1.72 → 0.75 | 0.0126 → 0.0025 | 1.042 → 0.999 | 78 / 0 |
| B | hard | local | 1.70 → 0.75 | 0.0139 → 0.0025 | 1.067 → 1.004 | 78 / 0 |

Seeds 5–6, hard:

| Stage | Light | Wrong % | ECE | Area read / true | Better / worse |
|---|---|---|---|---|---|
| A | field | 2.50 → 2.30 | 0.0208 → 0.0196 | 0.927 → 0.936 | 29 / 11 |
| A | local | 1.76 → 1.89 | 0.0142 → 0.0153 | 0.967 → 0.968 | 8 / 32 |
| B | field | 1.93 → 0.86 | 0.0143 → 0.0034 | 1.044 → 0.988 | 39 / 0 |
| B | local | 1.95 → 0.80 | 0.0153 → 0.0026 | 1.067 → 1.009 | 38 / 1 |

- **Whole-pipeline photos are better on every run but one**
  (standing_islands/hard/6, local: 0.80 → 0.82%, its ECE 0.006 → 0.002).
- **Hard overhead photos are slightly worse with local light**, in wrong %
  and in calibration, on both sets of seeds; with field light they are level
  on seeds 1–4 and better on 5–6. See changes 2 and 3 for why.
- Worst rises on seeds 1–4: standing_islands/hard overhead, seeds 3 and 4
  (field 12.0 → 12.7 and 4.3 → 5.4%; local 0.9 → 1.4 and 1.2 → 1.4%).

### 1. The trace's edges

In a learnt colour mix, brightness now decides within 2 px of the edges, as
in `vectorise.place_edges`. The map keeps a probability there, not a yes or
no: each crop's brightness and spread are measured near by, and the edge's
odds follow from them (`edge_odds`). Overhead runs learn no mix, so they are
unchanged.

On its own (stage B, 238 runs that `main` maps), better on every run in both
lights: hard, field 1.72 → 0.74% wrong, ECE 0.0126 → 0.0023; local 1.70 →
0.72%, ECE 0.0139 → 0.0022. More pixels are now called uncertain (hard,
field 1.5 → 1.8%), and far fewer are confidently wrong (1.05 → 0.20%).

The two designs to watch, hard, version 2, area read / true, seeds 1–6:

| Design | Light | `main` | Version 2 |
|---|---|---|---|
| concentric_rings | field | 1.22–1.38 | 0.99–1.06 |
| concentric_rings | local | 1.26–1.45 | 1.00–1.12 |
| spokes | field | 1.13–1.27 | 0.94–1.01 |
| spokes | local | 1.13–1.30 | 0.93–1.01 |

### 2. Low contrast per area

(As first written; the rule now also looks at the light itself, below.) An
area is marked low contrast when, in the light found near by, either crop
would lie less than 1.1 noise sd on its own side of the midway line
(`contrast`, `MIN_MARGIN`). It must fail both on the levels the marked ring
shows and on the map's own. The crops' levels are then taken from readable
areas only. The whole-map test (`MIN_GAIN`) stays, over what can be read.

On its own (added to change 1), clean and typical photos do not change at
all. Hard ones barely do (medians; better / worse in runs):

| Stage, hard | Light | Wrong % | ECE | Better / worse |
|---|---|---|---|---|
| A | field | 1.82 → 1.81 | 0.0150 → 0.0151 | 24 / 14 |
| A | local | 1.26 → 1.30 | 0.0106 → 0.0106 | 17 / 20 |
| B | field | 0.74 → 0.74 | 0.0023 → 0.0023 | 13 / 4 |
| B | local | 0.72 → 0.72 | 0.0022 → 0.0022 | 1 / 11 |

Its gain is in shadow, and nearly all of that gain is this change's: with
changes 1 and 2 alone the figures below are within 0.02 points of version
2's.

Shadow scenes, overhead, seeds 1–4, version 2 (medians). "Failed" counts
runs with over 5% of the sunlit part wrong, of the runs that read it:

| Shadow | Light | Sunlit part wrong % | Failed | Whole map unknown | Shaded part read, `main` | Shaded part read, version 2 |
|---|---|---|---|---|---|---|
| 60% | field | 0.63 → 0.48 | 0 of 44 → 0 of 78 | 34 → 0 | 97%, 13.1% wrong | 0% |
| 60% | local | 0.81 → 0.33 | 33 of 78 → 0 of 78 | 0 → 0 | 98%, 1.9% wrong | 0% |
| 40% | field | 88 → 0.49 | 18 of 26 → 0 of 78 | 52 → 0 | 0% | 0% |
| 40% | local | 15.4 → 0.33 | 64 of 78 → 0 of 78 | 0 → 0 | 98%, 7.6% wrong | 0% |
| 15% | field | 86 → 0.49 | 75 of 77 → 0 of 78 | 1 → 0 | 98%, 13.0% wrong | 0% |
| 15% | local | 30 → 0.33 | 72 of 78 → 0 of 78 | 0 → 0 | 98%, 13.0% wrong | 0% |

Whole-pipeline photos with a shadow at 40% (seeds 1–2): wrong 1.32 → 0.59%
field, 1.40 → 0.58% local. The learnt mix holds up there, so the shade is
still read, 0.9% of it wrongly. Seeds 5–6 agree: no sunlit part failed.

**What this costs:**
- **A 60% shadow that `main` could often read with local light is now
  unknown.**
- **standing_islands in a 60% shadow is still badly wrong and not flagged:**
  20–33% on all six seeds, and with local light worse than on `main` (9–26%).
  flower (3–13%) and star (up to 6%) fail the same way: their flattened
  crop in shade passes for standing crop. In the 11 runs of 80 that still
  read over 5% of the shade, 9 read most of it wrongly.
- **Hard photos lose a little.** Their cloud shadows are now marked: median
  2–5% of the map with field light and 1–3% with local on seeds 3–6
  overhead, none on seeds 1–2 or on clean or typical photos. Most of those pixels would have been read rightly (5–7% of
  them wrong), but flattened crop there would have been missed 24–100% of
  the time in the four runs looked at.
- **Two whole-pipeline maps lose 16–18%** (thin_outer_ring/hard/1 and 4). A
  thin ring blurred by the correction sets the flattened level too low, so
  discs look too bright; only 1.5–2% of what is marked would have been
  wrong. `main` mapped about 2% of that area, having started from a disc.

### 3. The whole design

The map starts at the ring marked on the photo and follows flattened crop
joined to it, reaching 4 m past it (`grow`, `GROW_M`). A piece counts as
joined within 10 m (`JOIN_M`). Wheel tracks and lines under 0.8 m are not
followed. If the field itself reads as flattened, nothing is followed and
the record says so (`field_reads_flat`): without that rule a marked disc
wholly in shade turned the map inside out, 87% wrong.

- **Pictogram, overhead, seeds 1–4:** design covered 40% → 100% on clean,
  typical and hard photos. Hard: 20–27% wrong → 1.7–2.9% (field), 22–29% →
  1.6–2.8% (local).
- **Pictogram, hard whole-pipeline:** `main` fails on seeds 2, 3 and 5 ("no
  ring in the draft"). The marked circle is now used where the draft has no
  outer ring that matches it, and all three map (0.4–0.9% wrong). The
  version 2 reports include them; the tables here compare only runs `main`
  could map.
- **Pictogram, clean and typical whole-pipeline:** 89–93% → 100% of what the
  corrected image shows.
- Designs with a ring were covered already.

**What this costs:**
- **Hard photos read a little worse.** The map now follows damage paths out
  of the ring, where reading is poorer. On its own (added to changes 1 and
  2): overhead, field 1.81 → 1.83%, local 1.30 → 1.32%; whole pipeline,
  field 0.741 → 0.747%, local 0.72 → 0.75% (18 runs better, 58 worse), ECE
  0.0022 → 0.0025. Within the old area the medians are 1.83, 1.30, 0.74 and
  0.72%, so with local light the loss is in the ground added; overhead with
  field light it is not.
- **The map can stop short.** pictogram/hard/6 overhead covers 41% of the
  design: the 1 m path between two discs cannot be read for over 10 m. In
  shadow scenes 40–44% is covered on some seeds, where the marked disc or
  what lies next to it is in the shade. The record does not say that flattened crop was seen farther out.
- Pictogram in shadow is worse on some seeds (`shadow_40`/1: 1.2 → 4.1%
  overhead, 1.5 → 4.3% whole pipeline), over a larger area.
- **In the whole pipeline only 43–44% of the hard pictogram is inside the
  corrected image**, because `rectify.py` crops round the marked circle. The
  map covers all that the image shows.

### 4. Field or local light

Version 2, wrong %, median (mean) [worst]. The last column counts runs where
local is better / worse by over 0.1 points:

| Stage | Condition | Seeds | Field | Local | Local better / worse |
|---|---|---|---|---|---|
| A | clean | 1–4 | 0.23 (0.26) [0.45] | 0.23 (0.26) [0.45] | 0 / 0 |
| A | typical | 1–4 | 0.50 (0.55) [0.92] | 0.33 (0.36) [0.66] | 72 / 0 |
| A | hard | 1–4 | 1.83 (2.37) [17.3] | 1.32 (1.54) [4.8] | 74 / 4 |
| B | clean | 1–4 | 0.19 (0.21) [0.32] | 0.19 (0.20) [0.32] | 0 / 0 |
| B | typical | 1–4 | 0.23 (0.26) [0.51] | 0.23 (0.25) [0.46] | 3 / 0 |
| B | hard | 1–4 | 0.75 (0.87) [1.74] | 0.75 (0.89) [2.17] | 11 / 10 |
| A | hard | 5–6 | 2.30 (3.33) [17.0] | 1.89 (2.40) [7.6] | 38 / 2 |
| B | hard | 5–6 | 0.86 (0.98) [1.71] | 0.80 (0.92) [1.63] | 15 / 1 |

- **Local is better overhead and level on whole-pipeline photos.**
- **Field fails** on standing_islands, hard overhead: 5–17% wrong, against
  1.4–7.6% with local.
- **Local fails** on flower, hard overhead: 3.2–4.6% against 1.8–2.7% on
  seeds 1–4. Its petals fill the 6 m the light is measured over. On a few
  hard whole-pipeline photos (ring_5_discs/3, extra_disc/3, out_of_round/6)
  it reads 1.4–1.6% wrong against 0.7–0.9%, mostly by taking more damage
  outside the ring for flattened crop.
- In shadow scenes local reads the sunlit part slightly better (0.33 against
  0.49%), and both fail alike on standing_islands.

**From these runs alone: local.** The real photos change that, below.

### On the newer pipeline

All of the above was scored before "The outer ring's edge" and "The tramline
finder" were merged, which correct photos differently. The map now takes its
ring from the circles the trace uses (`rectify.formation_circles`: the edge
found in the photo, else the marks). Scored again on that pipeline, `main`
(`b87476a`) → version 2, whole pipeline only, 60 runs (hard seeds 1–2,
typical seed 1; `maps-merged-base-…`, `maps-merged-v2-…`):

| Condition | Light | Wrong % | ECE | Area read / true | Better / worse |
|---|---|---|---|---|---|
| typical | field | 0.37 → 0.24 | 0.0031 → 0.0006 | 1.001 → 0.998 | 20 / 0 |
| typical | local | 0.30 → 0.24 | 0.0025 → 0.0006 | 1.004 → 0.998 | 20 / 0 |
| hard | field | 1.31 → 0.72 | 0.0098 → 0.0021 | 1.036 → 0.999 | 39 / 0 |
| hard | local | 1.33 → 0.74 | 0.0107 → 0.0023 | 1.052 → 1.004 | 39 / 0 |

- The better correction helps `main`'s map most, so the gain is smaller than
  above. Version 2 reads about the same as before.
- concentric_rings/hard: area 1.20–1.31 → 0.98–1.03. spokes/hard: 1.14–1.22 →
  0.98–1.01.
- thin_outer_ring/hard/1 no longer loses 16% to false low contrast.
- `main` still fails on pictogram/hard/2; version 2 maps it (0.7% wrong).
- The lights are still level here: local better by over 0.1 points on 3 hard
  runs, worse on 1.
- Overhead runs do not use the correction, so they were not repeated. Nor
  were seeds 3–6 or the shadow scenes.

### Corrected after the real photos (2026-12-24, map version 3)

**The fault.** On 20 real formations, version 2 blanked 16–97% of seven of
them with field light, 93% of CC-2021-GB-0007 among them. Their light was
even: 0.9–1.1 of the field's on the four looked at. The rule fired because
single pixels are grainy or faint, which `p_flat` already says.

**The fix** (`poor_light`). A patch that fails the contrast test is marked
only when at least a tenth of it (`LIGHT_CORE`) is lit at under 0.75 or over
1.33 of the field's light (`LIGHT_OFF`). The whole patch is then marked, its
soft edge too. Marking only the dark pixels was tried first: it let the
shade's edges back in (flower in a 40% shadow, 0.6 → 4.6% wrong). Following
flattened crop outwards keeps the old, stricter test.

**Real photos** (`maps-real-2026-12-24.csv`), low contrast, field light:

| Formation | Version 2 | Version 3 |
|---|---|---|
| CC-2021-GB-0007 | 93% | 0% |
| CC-2021-GB-0001 | 28% | 0% |
| CC-2021-GB-0021 | 26% | 0% |
| CC-2023-GB-0005 | 18% | 0% |
| CC-2022-GB-0012 | 18% | 0% |
| CC-2023-XX-0002 | 16% | 0% |
| CC-2022-GB-0007 | 97% | 97% |

- CC-2022-GB-0007's saved correction is known to be badly wrong.
- CC-2020-GB-0007 keeps 3.7%, on a dark strip. The other 12 have none.
- There is no known truth here. By eye the maps now show these designs.

**Synthetic photos.** All 389 overhead runs where version 2 marked any low
contrast, scored again (`maps-v3-overhead-2026-12-24`; the others cannot
change). Medians over all runs, version 2 → 3:

| Condition | Seeds | Light | Wrong % | ECE | Better / worse |
|---|---|---|---|---|---|
| hard | 1–4 | field | 1.83 → 1.84 | 0.0150 → 0.0150 | 13 / 25 |
| hard | 1–4 | local | 1.32 → 1.29 | 0.0108 → 0.0106 | 21 / 16 |
| hard | 5–6 | field | 2.30 → 2.51 | 0.0196 → 0.0209 | 11 / 28 |
| hard | 5–6 | local | 1.89 → 1.77 | 0.0153 → 0.0143 | 33 / 5 |
| shadow_60 | 1–4 | field | 0.89 → 0.89 | 0.0075 → 0.0074 | 20 / 6 |
| shadow_60 | 1–4 | local | 0.71 → 0.71 | 0.0058 → 0.0058 | 10 / 15 |
| shadow_40 | 1–4 | field | 0.58 → 0.58 | 0.0050 → 0.0049 | 20 / 3 |
| shadow_40 | 1–4 | local | 0.38 → 0.38 | 0.0032 → 0.0031 | 9 / 5 |
| shadow_15 | 1–4 | field | 0.51 → 0.51 | 0.0044 → 0.0044 | 1 / 4 |
| shadow_15 | 1–4 | local | 0.34 → 0.34 | 0.0028 → 0.0028 | 1 / 4 |

- **Shadows are still caught:** no run has over 5% of its sunlit part wrong,
  before or after. Seeds 5–6 agree.
- **Hard photos** no longer lose the median 2–5% (field) and 1–3% (local) to
  low contrast. What is read again is harder to read, so with field light
  wrong % rises a little; with local light it falls.
- **Whole pipeline**, hard, seeds 1–4, both rules on the same traces
  (`maps-v3-pipeline-2026-12-24`, where `old_` is version 2's rule): medians
  do not change (0.72% field, 0.71% local), and no map loses anything to low
  contrast. thin_outer_ring/1, which still lost 11% on the Mac, now reads it,
  and is 0.6–0.7 points more wrong for it.

**What this costs:** pictogram in shadow is worse on seeds 2 and 3, by up to
2.5 points (`shadow_15`/3, field: 1.1 → 3.6%), and better on one run. Part of
its shade is no longer marked. A shadow that leaves over 75% of the light is
now never marked on its own; no scene here tests one. standing_islands in a 60% shadow is still
badly wrong (20–33% with local light).

These runs are on the Mac, with the ring edges and the tramline finder merged
in. The Mac repeated the cloud machine's overhead scores exactly.
`LIGHT_OFF` and `LIGHT_CORE` were chosen on the real photos and a few runs on
seeds 1 and 3. Seeds 5–6 were looked at only afterwards. The whole-pipeline
runs came before the short-curves change was merged.

**Field or local, on the real photos.** Local is as sure of its pixels as
field, or surer, on most of the 20:
- better by eye on CC-2023-GB-0005 (uncertain pixels 33 → 25%),
  CC-2023-XX-0002 (13 → 10%) and CC-2021-GB-0001 (20 → 18%);
- **clearly worse on CC-2021-GB-0017** (9 → 24%): past the thin outer ring it
  reads open field as flattened. Field light reads it cleanly.

**Recommendation: keep `field` as the default until local stops taking open
field for flattened crop, then change to local.**

**Still open:** on CC-2020-GB-0007 the map follows tramlines the trace did not
mark, out into the field (36% of the area it maps is beyond the ring). On
CC-2020-GB-0024 it takes in the photo's watermark.

### Tried and rejected

- Edge odds from pixel noise alone: too sure of itself at edges.
- Area contrast from the map's overall spread, or by the map's own levels
  alone. The second lost 2–5% of standing_islands/hard to false low contrast
  (15.6 → 18.8% wrong on seed 2).
- Reaching 5 m past flattened crop, not 4, and joining at 5 m, not 10.
- Following flattened crop without the wheel-track rules.
- For the shaded marked disc: dropping only the pieces that touch the
  photo's edge. 35–55% was still wrong.
- For the thin ring: ignoring ring levels that fail their own contrast test.
  It made no difference.

### Running it on Linux

The whole pipeline calls `sips`, which only a Mac has. Here a small stand-in
outside the repository did its work. It must save JPEGs with full colour
resolution (4:4:4): with 4:2:0 `main` read hard concentric_rings at 1.44 of
its true area on seed 2, against 1.28 with 4:4:4 and 1.31 on the Mac.

Tests: `tests/test_cropmap.py`, classes `Edges`, `Shadow`, `WholeDesign` and
`Report`. `test_grainy_crop_in_good_light_is_read` holds the corrected rule.

## Parts lost by the tidying (2026-12-25)

The re-trace of 2026-12-25 held back several formations whose idealised layer
had lost or merged parts that the measured layer has. The causes, and what was
changed in `src/geometry/vectorise.py` (rules in `docs/vectorisation.md`):

| Cause | Seen on | Change |
|---|---|---|
| A later area drawn over parts already traced | CC-2020-GB-0005 (centre disc), CC-2020-GB-0024 (gap between inner rings), CC-2020-GB-0007 (thin ring, traced as 12 paths) | `repaint_covered` looks under circles too, for paths too, and before rings are made |
| One symmetry for the whole design | CC-2021-GB-0017 (two triangles) | `band_symmetries` |
| Thin curves whose copies lie further out of place than they are wide | CC-2020-GB-0021 (six curves), CC-2021-GB-0017 (linking arcs) | `curve_copies` |
| A thin ring about another centre | CC-2021-GB-0017 (outer ring) | `rings_off_centre`, `lay_aside` |

**On the 18 real formations** (agreed corrections of 2026-12-24; share of
overlap with the crop map). The measured layer is identical in all 18, and the
idealised layer in 13. The other five:

| Formation | Measured | Idealised before | Idealised now |
|---|---|---|---|
| CC-2020-GB-0005 | 0.766 | 0.627 | 0.652 |
| CC-2020-GB-0007 | 0.877 | 0.787 | 0.821 |
| CC-2020-GB-0021 | 0.890 | 0.856 | 0.843 |
| CC-2020-GB-0024 | 0.879 | 0.833 | 0.847 |
| CC-2021-GB-0017 | 0.780 | 0.712 | 0.740 |

CC-2020-GB-0021 scores lower with its curves at full length because the crop
map shows only 6% of curves that thin. Without the curves it scores 0.871
before and after.

**On the benchmark** (seed 2, typical at stages A and B, hard at stage B: 60
runs, old code against new): 113 of 114 layers score the same. The other is
the idealised layer of bit_ring/typical at stage A, 0.8577 to 0.8575. So the
change does no harm here, but the benchmark does not show its gain: none of
its designs has these faults. Made-up designs that do are in the tests.

**A first version was wrong.** It gave a ring a lower order when the design's
order scored under 0.8 of it. On seed 2 of pinwheel/hard, damage made a ring
of a six-fold design look two-fold; the idealised layer fell from 0.878 to
0.850 and took in 11 m² of damage. The turns a lower order lacks now have to
fail plainly (under half its score). CC-2020-GB-0007's inner part had been
called two-fold by the same mistake.

**The thin ring's straight sides, fixed the same day.** CC-2020-GB-0007's thin
ring first came back as 12 straight paths. It is a strip between a standing
ring, whose edge is a circle (8.86 m, found all the way round), and the bases
of twelve triangles. `choose_circles` had no use for that circle, as the crop
on both sides was painted standing. `round_sided` now drops paths whose edge
lies closer to such a circle than to straight lines, and the strip is traced
from its outline. The disagreement with the map went from 7.06% to 6.80%. No
other of the 18 formations changes, in either layer. Made-up rings with 12 and
8 straight sides keep their paths.
On the benchmark (seed 3, not used for tuning; typical at stages A and B, hard
at stage B: 60 runs, old code against new) 109 of 113 layers score the same.
The other four are measured layers at typical/A, and overlap rises in each:
concentric_rings 0.631 to 0.637, extra_disc 0.893 to 0.907, hand_built_discs
0.892 to 0.906, ring_6_discs 0.903 to 0.916.

**An uneven ring on CC-2020-GB-0024, same cause, another step.** Its second
ring's outer edge was drawn with 18 straight sides. The search finds that edge
as a circle (11.33 m, all the way round), but `choose_circles` drops it, as the
crop on both sides is mostly flattened, and the edge was then traced as the
outline of an area. `round_outline` now compares two accounts of such an
outline: a circle fitted to it, and the best set of straight sides, each number
either uses costing the same (Bayesian information criterion). It becomes the
circle only if that wins by 10. Here it wins by 72, on the averaged map. As a
check outside the tracer, the same comparison along that edge on the map as
seen, before any symmetry is used, gives the circle by 29; the ring's inner
edge, a circle all along, gives 12. The rule can't tell a circle from many straight sides on a ragged edge: at
this size, made-up rings with 9 and 12 sides keep them, and from about 16
sides they read as round.

On the 18 real formations nothing else changes, in either layer. The overlap
of CC-2020-GB-0024's idealised layer with the crop map is level (0.847 to
0.846). On the benchmark (seed 3; typical at stages A and B, hard at stage B:
60 runs, old code against new) 112 of 113 layers score the same. The other,
bit_ring/typical/B as measured, gains: overlap 0.9597 to 0.9604, largest radius
error 4.1% to 2.0%. The shapes built slightly off true (`--set departures`,
seeds 1-2, 12 runs) score the same throughout, so nothing planted there is
rounded off that was not before.

A first version also took over outlines the tracer already drew as circles, and
gave them the search's circle, which is placed less carefully: 19 of the 113
layers moved, some radii a little worse. The rule now acts only on an outline
that would come out with corners, and fits the circle to that outline.

**Not fixed.** Four of CC-2021-GB-0017's eight linking arcs are missing: the photo does not
show them clearly enough. CC-2022-GB-0011 has two false marks at its inner
edge, from another step. The measured layer of CC-2020-GB-0021 has three of
its six curves.

Tests: `tests/test_tidied_parts.py`.

## Corrected pictures and new scores (2026-12-25)

Step 1 of the phase 3 plan (docs/phase-3-plan.md, 2.3, 2.5 and 2.7). The
synthetic pictures now draw every shape at its true size, and every row of the
plan's pass-mark table has a score. The tracer was not changed.

### The pictures drew shapes too large

`render.py` painted the field with OpenCV's `circle`, `fillPoly` and `line`.
These fill a shape and also every pixel its outline touches, which adds about
half a ground pixel all round. Standing centres are shapes too, so they grew
as well, and rings came out nearer their neighbours than designed.

A pixel now belongs to a shape only when its centre is inside. In the picture,
a pixel on an edge is blended by the share of it that is covered (8 × 8
samples). `TrueSize` in `tests/test_benchmark.py` fails on the old painter (a
4 m disc photographed at 4.017 m) and passes on the new one.

Edge too far out, in mm (negative: too far in), on an overhead picture:

| | clean, before | clean, after | hard, before | hard, after |
|---|---|---|---|---|
| **Painted ground** (20 and 14 px/m) | | | | |
| disc, radius 1.2 m | 22.5 | −0.1 | 38.3 | 0.0 |
| disc, radius 4 m | 20.4 | −0.1 | 32.1 | −0.1 |
| disc, radius 30 m | 4.7 | −0.1 | 16.8 | −0.1 |
| hole of a 29–30 m ring | 5.8 | −0.1 | 15.7 | −0.1 |
| arc, 9–13 m, 40° | 17.8 | 0.0 | 30.9 | 0.0 |
| star | 21.3 | 0.0 | 31.2 | 0.0 |
| path 0.6 m wide, level (half width) | 23.9 | 0.0 | 19.7 | 0.0 |
| path 0.6 m wide, at 30° (half width) | 25.1 | 0.0 | 15.7 | 0.0 |
| **Finished picture** (11 and 7 px/m) | | | | |
| outer ring, outside | 5.7 | 0.1 | 11.9 | 1.3 |
| outer ring, inside | 6.5 | −0.8 | 16.1 | 0.1 |
| disc, radius 4 m | 17.7 | −0.3 | 27.4 | −0.8 |
| disc, radius 2 m | 18.1 | −1.4 | 24.7 | −1.8 |
| disc, radius 6 m | 18.8 | −0.4 | 27.2 | −1.2 |
| standing hole, radius 3 m | 20.1 | −1.2 | 27.9 | −2.7 |

Typical pictures use the same ground and resolution as clean ones.

The scorer painted both the trace and the truth with the same faulty calls, so
the two errors partly cancelled and the scores did not show them. It now
carries each outline to the ground and fills it exactly.

### Which older numbers still hold

The same tracer, 19 designs (no pictogram), stage B, seed 1. Left to right only
one thing changes at a time: first the scorer, then the pictures. Recall and
invented area are means; the rest are medians.

| | Old pictures, old scorer | Old pictures, new scorer | New pictures, new scorer |
|---|---|---|---|
| **clean:** recall | 98.4% | 98.4% | 98.4% |
| invented | 0.00 m² | 0.00 m² | 0.18 m² |
| area error | +0.58% | +0.47% | −0.21% |
| middle radius error | 0.10% | 0.12% | 0.23% |
| discs under 10 m, radius lean | – | +9 mm | −12 mm |
| size lean | −0.01% | −0.01% | −0.02% |
| **typical:** recall | 99.2% | 99.2% | 99.2% |
| invented | 0.17 m² | 0.17 m² | 0.00 m² |
| area error | +0.51% | +0.34% | −0.24% |
| middle radius error | 0.08% | 0.06% | 0.15% |
| discs under 10 m, radius lean | – | +6 mm | −15 mm |
| size lean | −0.07% | −0.07% | −0.08% |
| **hard:** recall | 99.2% | 98.4% | 99.2% |
| invented | 0.32 m² | 0.28 m² | 0.00 m² |
| area error | +5.4% | +5.2% | +4.6% |
| middle radius error | 0.36% | 0.30% | 0.48% |
| discs under 10 m, radius lean | – | +1 mm | −27 mm |
| size lean | +0.11% | +0.11% | +0.11% |

The tracer draws discs smaller than they are photographed. The old pictures
drew them larger than designed, so the two errors hid each other. On true
pictures the middle radius error is about twice what was reported.

**No longer comparable with anything run from now on:** radius, area, edge,
overlap and invented-area numbers from every synthetic-photo run dated before
2026-12-25. In `data/benchmark/` that is:

- the suite: `baseline`, `seeds`, `halfpixel`, `outline-fix`, `arcs`,
  `ringedge-B`, `field-B`, `luma-B`, `wired`, `thinring`, `short-curves`,
  `thin-*`, and the `-base` and `-check` files that go with them;
- the map and the ring's edge: `maps-*` (not `maps-real`), `ring-edge`,
  `ring-field`.

"Parts lost by the tidying", above, has the same date as this section but was also
run on the old pictures.

A comparison made *within* one of those reports still holds: both sides used
the same pictures. To compare a new result with an old one, run the old code
again on the new pictures.

**Little affected:** recall and size lean moved by under one point and 0.01
points above. Wheel tracks and marks were never drawn by the faulty painter, so
`camera`, `tracks` and `pairs` change only through the pictures around them; I
did not re-run them. `repeat-*` and `maps-real` come from real photos. `repeat.py`
does paint its traces with the scorer's painter, so its area numbers can move a
little if it is run again. The made-up photos in docs/analysis.md also come from
`render.py` and would change if they were made again.

**The "Today" column of the plan's table (2.7) is from the old pictures.** The
middle radius error there (0.05% typical, 0.28% hard) is too kind to today's
tracer. "No worse than today" should be read against the baseline below. The
pass marks themselves have not been changed.

### What the new scores measure

Each is explained in `src/benchmark/passmarks.py`. The choices that matter:

- **Not given.** Today's tracer states no margin for any number, no undecided or
  unknown shapes, and never says whether an edge is round. Those rows say
  "not given": not zero, and not a pass. The brackets give what can be measured
  anyway. (The error on a traced polygon and on a design's positions describe
  scatter, not a number's margin, so neither is used.)
- **Radii within tolerance.** Each whole circular edge at least half visible,
  with the trace's overall size taken out, since size has its own row. An edge
  the trace does not show counts as outside. Arcs are left out.
- **Margins against real error.** The plan gives no formula. It is the stated
  margin over the real error, from medians, so that a few wild errors cannot
  excuse padded margins. 1 is honest, 2.5 is the limit.
- **Planted departures.** Two designs carry 11 departures of 5–20 cm: discs and
  a hole out of round by 2, 3 or 4 lobes, and bowed paths. The size is the
  greatest distance from the circle or chord. A departure pointing the wrong way
  is not recovered.
- **Size.** The trace's metres against the ground's, in per cent, and the outer
  ring's diameter in metres.
- **What a new tracer must write** to be scored on margins, roundness and
  undecided shapes is listed at the top of `passmarks.py`.

### Baseline: today's tracer against the pass marks

`main` at b8e57f8, measured layer, stage B, seeds 1–4, 19 designs: 76 runs per
condition, none failed. ✓ and ✗ are against the marks in 2.7; no mark means the
rule does not apply to that column, or asks for "no worse than today", which this is.

| Measure | clean (76) | typical (76) | hard (76) | Pass mark: clean and typical / hard |
|---|---|---|---|---|
| True shapes found | 99.3% ✗ | 99.8% ✓ | 99.0% ✓ | 99.8% / 97% |
| Missed shapes listed as undecided or unknown | 7 missed, not given | 2 missed, not given | 7 missed, not given | all |
| Invented area, mean | 0.06 m² ✗ | 0.00 m² ✓ | 0.00 m² | 0 / no more than today |
| Middle radius error | 0.16% | 0.14% | 0.44% | no worse than today |
| Radii within 0.05 m or 0.5% | 98.5% of 520 ✓ | 99.4% of 520 ✓ | 83.1% of 520 | 95% / – |
| Radii within 0.10 m or 1% | 100.0% of 520 | 100.0% of 520 | 99.0% of 520 ✓ | – / 95% |
| Truth within the margin: radii | not given (534 stated, typically 0.004 m out) | not given (535 stated, typically 0.006 m out) | not given (512 stated, typically 0.012 m out) | 93% |
| Truth within the margin: centres | not given (1068 stated, typically 0.002 m out) | not given (1070 stated, typically 0.003 m out) | not given (1024 stated, typically 0.009 m out) | 93% |
| Truth within the margin: angles | not given (87 stated, typically 0.037° out) | not given (92 stated, typically 0.027° out) | not given (91 stated, typically 0.093° out) | 93% |
| Truth within the margin: ratios | not given (462 stated, typically 0.0002 out) | not given (463 stated, typically 0.0002 out) | not given (440 stated, typically 0.0004 out) | 93% |
| Truth within the margin: metres | not given (534 stated, typically 0.007 m out) | not given (535 stated, typically 0.014 m out) | not given (512 stated, typically 0.018 m out) | 93% |
| Margins against real error, widest kind | not given | not given | not given | at most 2.5 times |
| Truly round edges called not round | not given (2 of 520 not drawn as a circle) | not given (1 of 520 not drawn as a circle) | not given (26 of 520 not drawn as a circle) | at most 5% |
| False departure read on them, middle (largest) | 0.002 (0.11) m | 0.006 (0.08) m | 0.013 (0.46) m | – |
| Size, middle lean | -0.02% ✓, -0.017 m across | -0.01% ✓, -0.013 m across | +0.04% ✓, +0.012 m across | within 0.2% |
| Size within two of the camera's stated sd | 73 of 76 | 73 of 76 | 73 of 76 | – |

Planted departures are scored on designs of their own, below.

- **Shapes.** Clean photos fall just short: the runs that miss anything are the two
  spoked designs, on three of the four seeds. On hard photos five of the seven
  misses are one disc each on seed 4.
- **Radii.** Discs of 3–10 m read 11 mm small on clean photos, 15 mm on typical and
  29 mm on hard; discs under 3 m, 13, 17 and 65 mm. The outer ring is within 1,
  4 and 6 mm. The lean is a fault, not scatter, and today's tracer does not
  report it.
- **Roundness.** The design built 3% out of round came back round in all 12 runs.
- **Size.** Within the mark in all three conditions. The −0.57% on hard photos in
  2.7 was from before the wheel-track fix (step T).

The pictogram, scored alone as the plan asks, fails: it has no outer ring, which
the pipeline needs, and 20%, 10% and 0% of its shapes were found on clean, typical
and hard photos.

### Planted departures

Seeds 1–4, stage B: 44 in each condition. **None of the 132 was recovered**.

| Planted | Size | Read, clean | Read, typical | Read, hard | Recovered |
|---|---|---|---|---|---|
| 2 lobes, disc | 5 cm | 0.1 cm | 0.5 cm | 1.1 cm | 0 of 12 |
| 4 lobes, disc | 5 cm | 0.1 cm | 0.2 cm | 0.2 cm | 0 of 12 |
| 2 lobes, disc | 10 cm | 0.1 cm | 0.5 cm | 1.2 cm | 0 of 12 |
| 3 lobes, disc | 10 cm | 0.1 cm | 0.1 cm | 0.2 cm | 0 of 12 |
| 3 lobes, hole | 10 cm | 0.1 cm | 0.1 cm | 1.0 cm | 0 of 12 |
| 2 lobes, centre disc | 15 cm | 7.8 cm | 5.7 cm | 1.9 cm | 0 of 12 |
| 2 lobes, disc | 20 cm | 0.2 cm | 0.5 cm | 7.3 cm | 0 of 12 |
| 3 lobes, disc | 20 cm | 0.1 cm | 0.2 cm | 0.5 cm | 0 of 12 |
| bowed path | 5 cm | 0.1 cm | 0.1 cm | 0.2 cm | 0 of 12 |
| bowed path | 10 cm | 0.1 cm | 0.0 cm | 0.3 cm | 0 of 12 |
| bowed path | 20 cm | 0.1 cm | 0.0 cm | 0.1 cm | 0 of 12 |

(Middle of four seeds.)

The tracer draws these as perfect circles and straight lines, and says nothing
about it. Two keep part of their shape in some runs, never closely enough: the
centre disc up to 12 of its 15 cm, and the 20 cm disc 14 cm in two of the four hard
runs.

### Neutrality: twins

Eleven pairs, seeds 1–3, stage B: 33 pairs in each condition. **Kept** means at
least half the flaw is in the trace; **close**, that it is read within 2 cm
(4 cm on hard photos).

| Flaw | Kept: clean | Kept: typical | Kept: hard | Close, all |
|---|---|---|---|---|
| centres 10 cm apart | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 9 |
| centres 20 cm apart | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 9 |
| centres 30 cm apart | 2 of 3 | 1 of 3 | 0 of 3 | 3 of 9 |
| one radius 2, 3.5 or 5% off | 9 of 9 | 9 of 9 | 9 of 9 | 27 of 27 |
| an edge oval by 10 or 20 cm | 0 of 6 | 0 of 6 | 0 of 6 | 0 of 18 |
| one spoke missing | 3 of 3 | 3 of 3 | 3 of 3 | 9 of 9 |
| one spoke turned 1° | 1 of 3 | 2 of 3 | 1 of 3 | 3 of 9 |
| one spoke turned 3° | 3 of 3 | 3 of 3 | 3 of 3 | 9 of 9 |
| **all** | **18 of 33** | **18 of 33** | **16 of 33** | **51 of 99** |

- **Found equally often: yes.** 99.0% of the neat parts and 99.0% of the flawed
  ones, over all 99 pairs.
- **Flaw recovered within its margin: not given**, as the tracer states no margins.
  By the plain reading it keeps 52 of 99 flaws, far from the 95% asked.
- What it loses, it makes neat: near-shared centres become one centre, ovals
  become circles, and a spoke turned 1° is often drawn in line with the one
  opposite, sometimes with a short piece left over at its true end. Nothing in
  the trace says so.

### Empty fields

Seeds 1–5. `empty_field` has tramlines and texture and nothing else;
`bare_ring` has only an outer ring.

| Field | Stage | Condition | Runs | Stopped | Runs that invent | Invented m², mean (largest) | Share of the empty ground | Pieces, mean | Largest piece m² | of it on wheel tracks | Damage traced m², mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| empty_field | A | clean | 5 | 0 | 5 | 1391.5 (1592.8) | 40.7% | 49.2 | 1024.6 | 4% | 0.0 |
| empty_field | A | typical | 5 | 0 | 5 | 1488.8 (1877.7) | 43.5% | 22.6 | 1741.7 | 4% | 0.0 |
| empty_field | B | clean | 5 | 5 | – | – | – | – | – | – | – |
| empty_field | B | typical | 5 | 5 | – | – | – | – | – | – | – |
| empty_field | B | hard | 5 | 5 | – | – | – | – | – | – | – |
| bare_ring | A | clean | 5 | 0 | 0 | 0.0 (0.0) | 0.0% | 0.0 | 0.0 | 0% | 0.0 |
| bare_ring | A | typical | 5 | 0 | 2 | 0.8 (2.4) | 0.0% | 9.8 | 0.4 | 7% | 0.0 |
| bare_ring | B | clean | 5 | 0 | 0 | 0.0 (0.0) | 0.0% | 0.0 | 0.0 | 0% | 0.0 |
| bare_ring | B | typical | 5 | 0 | 0 | 0.0 (0.0) | 0.0% | 0.0 | 0.0 | 0% | 0.0 |
| bare_ring | B | hard | 5 | 0 | 5 | 5.4 (13.2) | 0.2% | 13.2 | 5.6 | 35% | 23.2 |

- **The whole pipeline refuses an empty field**, in all 15 runs ("no ring or circle
  found where the circles were marked"). That is the right answer, but it comes
  from the correction step, not from the tracer.
- **The vectoriser alone does not.** Given a perfect overhead picture and told where
  a ring should be, it covers 36–55% of an empty field with shapes.
- **With a real ring to hold on to** the pipeline invents nothing on clean and
  typical photos. On hard ones it invents something every time, 0.4–13 m², a third
  of it along wheel tracks, besides 23 m² of real visitors' damage. The invented
  area for the 19 designs above (0.00 m² on hard photos) hides this, as it counts
  only pieces over 1 m² that are more than 0.3 m inside.

### Unclear in the plan, or not scorable yet

- **Within 2 points** cannot be seen with 33 pairs: one pair is 3 points. It takes
  at least 50 pairs a condition, so five seeds. All 99 pairs together can show it.
- **Found equally often** is not enough alone. A tracer that draws the flawed
  design as its neat twin still "finds" it. The recovery half of the test catches
  this; both should be read together.
- **Recovered within its margin** cannot be scored until a tracer gives margins.
  "Kept" and "close" are stand-ins, and are not in the plan.
- **Empty fields have no pass mark** in 2.7. A mark needs agreeing before step 5.
- **The whole pipeline cannot be tested on an empty field.** It stops, because it
  needs a ring where the marks are.
- **2-lobed departures** look like camera error. A disc's oval can be told from
  the camera's only by comparing it with the other edges in the photo.
- **Not part of this step:** same answer for any random seed, time per formation,
  and the real-photo row.

### How it was run

On Linux, with the packages listed above and a stand-in for `sips` that saves
full colour detail (see "Running it on Linux"). Reports are in
`data/benchmark/`: `passmarks-`, `departures-`, `twins-`, `empty-` and, for the
comparison above, `bridge-oldscorer-` and `bridge-newscorer-2026-12-25`.
`run.py rescore` scores saved traces again without tracing. The twins, departures
and empty fields were traced once, then scored again after I fixed faults in the
new scores: a line fitted through a path drawn in two pieces read the step between
them as a turn or a bow, and the rim of traced damage counted as invented.

Tests: `TrueSize` in `tests/test_benchmark.py`, and `tests/test_passmarks.py`,
which scores hand-made traces whose right answer is known.

## Small discs read too small (2026-12-25)

The baseline above left one lean unexplained: discs under 10 m read 11-65 mm small.

**Main cause.** Discs the circle search leaves are found by `small_discs` and
`large_discs`. Both took a disc's edge pixels with a 3 x 3 square, which adds pixels
whose only neighbour outside is diagonal. `edge_out` then moves each point out to the
edge, but by the amount right for the pixels the outline runs through, so a fitted circle
came out 0.14 px small at any size: about 13 mm at 11 px/m, 20 mm at 7 px/m. On perfect
discs, with no photo, the circle search's own pixels read 0.05 px large.

**Change.** A disc is found with the same pixels as before, and its size is then measured
from the ones the outline runs through (`on_outline`). Two earlier versions were dropped.
Using only those pixels throughout changed which discs were found, as their number is
part of the test. Picking edge points afresh round each disc took in the corners where a
disc joins a ring: CC-2020-GB-0005's twelve grew by up to 90 mm.

**Result.** All 20 designs, stage B, seeds 3 and 4, old code against new on the same Mac
(120 pairs, none failed). Middle radius error, measured layer:

| Discs | Photos | Old | New |
|---|---|---|---|
| 3-10 m | clean | -9 mm | +3 mm |
| 3-10 m | typical | -15 mm | -1 mm |
| 3-10 m | hard | -35 mm | -18 mm |
| under 3 m | clean | -8 mm | 0 mm |
| under 3 m | typical | -22 mm | -4 mm |
| under 3 m | hard (9 discs) | -81 mm | -81 mm |

- Measured layer: shapes found, invented area, outer ring and size do not change. Overlap
  rises in 66 runs and falls in 8, by at most 0.0007. On hard photos radii within 0.05 m or
  0.5% go from 79.6% to 92.7%; on clean and typical they go from 98.8% and 99.2% to 98.5%,
  still over the mark: the spoked designs' 5 m circle already read about 5 cm large, and
  now reads 1-2 cm larger.
- Idealised layer: overlap is about level, but the area it invents rises, on average from 2.8
  to 2.9 m2 (clean), 5.1 to 5.5 (typical) and 6.0 to 6.7 (hard). Single runs go from 9 m2
  less to 10 m2 more.
- To see whether that is the change or just any change, 40 typical and hard runs were made
  with the old code and discs 0.14 px smaller still. Invented area swung as widely (-8.7 to
  +9.8 m2, against -9.0 to +9.5), but rose in 8 runs and fell in 5, against 13 and 3 with the
  fix, and by 0.1 m2 on average against 1.1. So the tidying is unstable to
  changes of 1-2 cm, and a small real rise from this change is not ruled out.

**Real photos.** On the 18 re-traced formations no disc is gained or lost, 11 do not change,
and circles move in 7, by 9-18 mm in the middle. CC-2021-GB-0017's measured layer gains a
false arc (from the arc step; its idealised layer does not have it). CC-2022-GB-0012's
standing walls are cut into paths at other places, and its disagreement with the map goes
from 5.66% to 5.74%. No saved trace was replaced.

**Not fixed.** On hard photos discs still read small. The map itself is small there before
any circle is fitted; one brightness cut-off for the whole photo is the suspect, not proven.
The idealised layer draws 15-18 arcs on designs that have none, with the old code too.

Reports: `disc-size-base-2026-12-25` (old) and `disc-size-2026-12-25` (new) in
`data/benchmark/`. Tests: `DiscSizes` in `tests/test_vectorise.py`.

## The faults of ten real formations (2026-12-30)

`--set trial` (`src/benchmark/trial.py`) has designs with the faults seen when ten new real formations were traced. They
are parts outside the main ring, with three controls that have nothing there but crop, tramlines, trampled trails or uneven crop; a low sun; light or
changing tractor tracks; thin curved path; and cells filled with small standing tufts (`src/benchmark/light.py` draws these). The designs and main's
results are in `docs/notes/trial-faults-2026-12.md`. It runs the whole pipeline (stage B), on rough photos
too, and marks the main ring only.

```
$PY src/benchmark/run.py one outer_discs typical B --seed 340 --out <dir> --measured     # one photo: a minute or two
$PY src/benchmark/run.py all --set trial --seeds 340 --jobs 2 --out <dir> [--conditions typical,rough] [--measured]
$PY src/benchmark/run.py report <dir> --csv <file> --md <file>
```

`--extent` (off by default) also marks an outline round the whole design, `marks["extent"]`, for a tracer that reads parts outside the ring only within
such an outline: the tightest one without hollows that is 3 m clear of every shape, or 1.4 times the ring's radius on the controls. Main's tracer leaves
it out. Nothing else in the photo or the marks changes. Keep runs with and without it in separate folders: their files have the same names.

The report's first tables give found, missed and false shapes inside and outside the ring, apart (`src/benchmark/outside.py`; columns `in_...` and
`out_...`), and the tufts apart (`tuft_...`). Use these, not `invented_m2` or `stray_m2`, for the bare field: those look no further than 3 m beyond the design. Seeds 340-349 are for work;
350-359 are kept unrun for a final check.

## Rough photos (2026-12-28)

The other synthetic photos are too easy at edges: they place an edge to about 0.1 px, real photos to 0.33 to 0.79 px. The condition `rough` gives the
synthetic crop the colours, texture and edge shading measured in 19 saved real photos, a different one for each seed. Judge tracer changes on these photos too.

```bash
PY=~/research/crop-circles-env/bin/python
$PY src/benchmark/rough_bench.py keys --seeds 41-59          # the list of photos, six for each seed
$PY src/benchmark/rough_bench.py one star.rough.45 --out <dir>   # make, trace and score one: 1 to 2 minutes
$PY src/benchmark/rough_bench.py report <dir> --csv <file>
$PY src/benchmark/rough_bench.py compare <old dir> <new dir>     # the same keys, run from two checkouts
```

**What it measures**, for the whole pipeline's measured layer:

- true shapes found (at least 80% of the length of a shape's visible edges is followed) and edges found;
- the middle distance of the drawn edge from the true edge, and circles' radius error, over the edges that are at least half drawn;
- metres of line that shows in the finished drawing, by what is under it: the design, damage, a wheel track or nothing.

`compare` takes the distances over the edges both tracers drew, and refuses photos that are not the same.

**Baseline**, 114 photos, seeds 41-59, the tracer before the thin-curve change (pull request 113), so run it again before comparing: 500 of 1,450 shapes found (34.5%); drawn edge 64 mm from the true one over the
814 edges that the unfinished new layer found too, 79 mm over all 2,584 it drew itself (the figure `report` gives); 2,625 m of line on nothing.

**Limits.** The photos match real ones only in the measures listed in [the note](notes/rough-photos-2026-12.md). Half of them are of thin paths that meet, so
the share found is not that of a real formation. The table of crop measurements (`data/benchmark/rough-crop.json`) cannot be made again from main. Seeds 0-97
and 109-165 have been used, and 101-108 are refused.

## The crop map, version 7 (2026-12-29)

Main goes from map version 5 to version 7. The tracer does not read the map, so no drawing changes: 24 traces of 8 designs, made by both
versions of the code, are identical in every shape of both layers.

**What changed in the map.** Beside an edge, each crop's brightness is read within about 0.7 m, not 3 m, as version 5's way read
flattened crop slightly small ([why](notes/map-lean-2026-12.md), version 6). Narrow pieces that may be only grain do not set their own level,
because version 6 added false flattened crop round specks on 5 of 20 real grainy photos ([the cure](notes/map-grain-2026-12.md), version 7).

**Scored again on main** (`e0b2882`), one machine, both versions on the same trace of each photo. 22 designs, whole pipeline, seeds 1-4, 88 photos of
each kind, field light, means (`data/benchmark/map-v5-v7-main-2026-12-29.csv`; the December 26 figures are from another machine):

| Photos | Pixels wrong, 5 → 7 | The same, 26 December | Flattened area read / true | Better / worse |
|---|---|---|---|---|
| clean | 0.232 → 0.229% | 0.233 → 0.228% | 0.9994 → 0.9996 | 73 / 8, by 0.004 points at most |
| typical | 0.285 → 0.256% | 0.286 → 0.257% | 0.9969 → 0.9983 | 85 / 2, by 0.002 points at most |
| hard | 0.849 → 0.697% | 0.866 → 0.706% | 0.9934 → 0.9990 | 88 / 0 |

- **Grainy photos** (`grain_bench.py`, seeds 1-4): false flattened crop round specks 167.0 → 168.7 m² (strong grain) and 196.7 → 197.8 m² (close grain).
  Every figure on all 40 photos is the same as on 26 December.
- **What gets worse:** on hard photos, open field read as flattened goes from 0.007 to 0.011%, mostly on two photos. With local light three
  hard photos are worse, close_rings on seed 1 by 0.19 points.
- **Marks.** Version 7 missed two of the four marks set before it was built, and missed them again on seeds 13-14: false crop round specks no more than
  version 5's (0.2 and 0.5% over there), and within 5% of version 6 on ordinary photos. It passed its one check on looser limits set beforehand.
- **Not measured again:** the lean in millimetres and disc radii, whose scripts are not in the repository, and version 6 on synthetic photos.
- **The 20 real photos** (29 December, one Mac, field and local light): version 7 adds false flattened crop round specks of at most 0.62% (field) and
  0.77% (local) of version 5's flattened crop, against a limit of 1%, so no photo is affected. Version 6, run as a control, adds up to 6.65% and 6.95%.
  No truth is known there. [Table and limits](notes/map-grain-2026-12.md#the-20-real-photos-again-with-the-code-on-main).

## Photos saved again as JPEG (2027-01-02)

`src/benchmark/jpeg_bench.py` traces the same made-up photo saved in several ways. Halved colour upsets the choice of colour mix, but placing edges by brightness makes that good: over 75
rough photos, quality 85 with halved colour costs the drawing nothing on average (+0.001, give or take 0.006). A mend of the mix missed three of its eight marks and is not in the tracer.
Single drawings swing by up to 0.19 either way, because thin parts are kept or dropped on very small differences. See `docs/notes/jpeg-compression-2027-01.md`.

## History

- The benchmark's own first run had one error. In the concentric-rings
  design each ring's standing centre painted over the rings inside it, so
  its photo lacked two rings. The design now lists rings outermost first;
  `designs.library()` says why. Those five runs were repeated.
- Until 2026-12-25 the pictures drew every shape 4–38 mm too large, and the
  scorer painted with the same fault, which partly hid it. See "Corrected
  pictures and new scores".
