# New scores for the tracer (phase 3, step 1)

25 December 2026. Step 1 of `docs/phase-3-plan.md`, section 2.9. The tracer, the site's
drawings and the plan's pass marks are unchanged. Full tables:
`data/benchmark/new-scores-2026-12-25.md`.

## In short

- **The test pictures are now true to size.** They drew shapes 7–30 mm too large. Edges
  now lie within about 1 mm of where they should, in the middle case.
- **Today's tracer tidies away small flaws.** A hole 10 or 20 cm off centre was drawn
  exactly centred in all 24 runs. No oval edge or planted departure from round (5–20 cm)
  was recovered.
- **It does measure some flaws well.** Rings 10–30 cm off centre were recovered every
  time, and radii 2–5% off in 47 of 48 runs.
- **It gives no margin of error for any number.** That fails the plan's mark, as expected.
- **It reads small discs too small**, by 12–33 mm in the middle case. The oversized
  pictures had been hiding this.

## The pictures: before and after

The old painter filled every pixel an outline touched, so each shape grew by about half a
pixel. The scorer painted traces the same way, so the error cancelled there and went
unseen. Pictures and scorer now test each point exactly, and edge pixels are shaded by how
much of them is flattened.

How far edges in the finished photos lie outside the true edge, in mm (middle value;
two designs, seed 1):

| Edge | Clean: before → after | Typical | Hard |
|---|---|---|---|
| Discs, radius 3–5 m | 19.3 → −0.8 | 19.9 → −0.4 | 30.2 → 0.2 |
| Outer edges, 8–21 m | 16.9 → 0.1 | 16.4 → 0.4 | 26.9 → 0.9 |
| Outer edge, 30 m | 6.6 → 0.1 | 6.9 → 0.5 | 8.3 → 0.7 |
| Holes of rings | 8.6 → 0.1 | 9.4 → 0.4 | 25.2 → 0.1 |

On hard photos a single disc edge can still be up to 5 mm out either way.

Wheel tracks and visitors' damage are still painted the old way. They are not scored as
shapes.

**What this does to the ordinary suite.** Same tracer and seeds, old pictures against new
(clean and typical: seeds 1–2; hard: seeds 1–4; pictogram left out):

| Measure | Clean | Typical | Hard |
|---|---|---|---|
| True shapes found | 99.2% → 99.2% | 99.6% → 99.6% | 99.0% → 98.7% |
| Middle radius error | 0.10% → 0.14% | 0.06% → 0.10% | 0.26% → 0.45% |
| Invented area, mean a run | 0 → 0 m² | 0 → 0 m² | 0.18 → 0.11 m² |

The radius error rose because two errors had been cancelling. Giving the vectoriser both
versions of one design moved its disc radii down by roughly 20 mm. On the new pictures,
edges under 6 m in radius read too small by 12 mm (clean), 15 mm (typical) and 33 mm
(hard) in the middle case; edges over 15 m are within 8 mm. I have not traced the cause. The
tracer paints its own candidate shapes with the same kind of fill, which is the first
place to look.

Old reports are kept, but are not directly comparable with new ones. The plan's "today"
figures were made on the old pictures too. For "no worse than today", use the new
baseline.

## What is scored

- **Twins** (`designs.twins`): three neat designs, and 17 copies with one flaw each. The
  flaws are those the plan lists.
- **Planted departures** (`designs.planted`): 20 wavy discs, with 2 to 6 waves of 5, 10, 15
  or 20 cm, among truly round ones.
- **Truly round edges** called not round. A trace may say so itself; today's does not, so an
  edge drawn as a free outline counts.
- **Margins of error**, for radii, centres, angles, ratios and metres, each on its own. A
  tracer states them as `"sd"` on a shape (`score.py` gives the format). Today's reads
  "none given".
- **Empty fields**: one with nothing in it, marked by mistake, and one with only a ring.

Before comparing, the trace is laid over the truth by one turn, one shift and one overall
size. Any stretch left by the camera therefore counts as error. Feeding in the truth itself
gives zero error on every new design.

## Today's tracer

| Measure | Clean | Typical | Hard |
|---|---|---|---|
| Hole 10–30 cm off centre, recovered | 3 of 12 | 3 of 12 | 3 of 12 |
| Ring 10–30 cm off centre, recovered | 12 of 12 | 12 of 12 | 12 of 12 |
| One radius 2–5% off, recovered | 16 of 16 | 15 of 16 | 16 of 16 |
| One edge oval by 5–20 cm, recovered | 0 of 12 | 0 of 12 | 0 of 12 |
| One spoke missing, place left empty | 4 of 4 | 4 of 4 | 3 of 4 |
| One spoke turned 0.5–2°, recovered | 4 of 12 | 4 of 12 | 6 of 12 |
| Planted departures of 5–20 cm, recovered | 0 of 80 | 0 of 80 | 0 of 80 |
| Truly round edges called not round | 4 of 1,056 | 0 of 1,056 | 39 of 1,055 |

Recovered means read within 2 cm, or 4 cm on hard photos.

- **"Found equally often" is not enough on its own.** The neat and flawed twins are found
  equally often for every flaw but one: on hard photos, one of four missing spokes was partly
  drawn in. A flawed shape still counts as found when its flaw has been tidied away. The plan's second
  test, the flaw recovered within its margin, is the one that catches this.
- **Holes** go all or nothing: 10 and 20 cm read 0, and 30 cm usually reads 30.
- **Empty field.** The whole pipeline refused all 12 runs, which is right. The vectoriser
  alone does not: given bare crop, it drew shapes in all 8 runs, up to 1,600 m² in one.
  Only the earlier step, which finds no ring where one was marked, prevents this.
- **Only a ring**, hard photos: something was invented in 3 of 4 runs, 24.6 m² in all.

## Limits

- Four seeds give 4 to 16 pairs for each flaw. "Within 2 points" then means exactly
  equal, so one run decides it. The final score has eight seeds.
- The mark "missed shapes listed as undecided" is not scored. Today's tracer has no such
  list.
- A wave is read only where the traced part of an edge can hold it down. Otherwise the fit
  swings by metres across the gap.
- Other tools that use the painter will give slightly different figures when next run:
  `repeat.py`, `map_bench.py`, and the made-up pictures in `src/analysis/embed_checks.py` and
  `drawing_checks.py`.
- `src/benchmark/run.py` also changed, to run the new designs and keep the new readings.

## How it was run

Tracer: `src/geometry` as at main 0843f66. Pictures: 1527969. Scores: 667c31c, which fixed
two faults in the new scorer after the runs. The stored traces were read again rather than
traced again; three complete re-runs gave identical results. Tuning seeds 1–4 only; the
reports refuse the reserved seeds 101–108. Commands are in `docs/benchmark.md`.
