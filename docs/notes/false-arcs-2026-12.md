# Pull request 95 with today's main, and arcs that are not there (2026-12-25)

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
