Inside and outside the main ring, apart (outside.py). A shape crossing the ring is a part on each side.

| Stage | Condition | Layer | Runs | Side | Found | Missed | False shapes | ... on nothing / wheel tracks / trampled | False m² | Ragged or wide edges m² | Overlap, middle |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 60 | inside | 573 of 596 (96%) | 23 | 8 | 4 / 4 / 0 | 26.8 | 5.3 | 0.978 |
| B | clean | measured | 60 | outside | 3 of 200 (2%) | 197 | 0 | 0 / 0 / 0 | 0.0 | 1.4 | 0.072 |
| B | clean | idealised | 24 | inside | 236 of 252 (94%) | 16 | 6 | 4 / 2 / 0 | 31.2 | 1.6 | 0.987 |
| B | clean | idealised | 24 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 0.0 | – |
| B | typical | measured | 64 | inside | 603 of 628 (96%) | 25 | 32 | 0 / 32 / 0 | 124.3 | 1.3 | 0.971 |
| B | typical | measured | 64 | outside | 2 of 200 (1%) | 198 | 3 | 0 / 3 / 0 | 1.0 | 5.6 | 0.074 |
| B | typical | idealised | 28 | inside | 264 of 284 (93%) | 20 | 14 | 5 / 9 / 0 | 63.9 | 1.7 | 0.974 |
| B | typical | idealised | 28 | outside | – | 0 | 2 | 0 / 2 / 0 | 0.8 | 5.1 | – |
| B | hard | measured | 62 | inside | 580 of 612 (95%) | 32 | 95 | 8 / 3 / 84 | 279.0 | 9.0 | 0.925 |
| B | hard | measured | 62 | outside | 3 of 200 (2%) | 197 | 0 | 0 / 0 / 0 | 0.0 | 13.6 | 0.063 |
| B | hard | idealised | 32 | inside | 253 of 280 (90%) | 27 | 6 | 5 / 0 / 1 | 30.2 | 1.5 | 0.936 |
| B | hard | idealised | 32 | outside | 0 of 85 (0%) | 85 | 4 | 4 / 0 / 0 | 21.6 | 11.5 | 0.004 |
| B | rough | measured | 63 | inside | 508 of 620 (82%) | 112 | 34 | 33 / 1 / 0 | 40.2 | 45.2 | 0.877 |
| B | rough | measured | 63 | outside | 1 of 200 (0%) | 199 | 3 | 1 / 0 / 2 | 2.8 | 23.2 | 0.043 |
| B | rough | idealised | 25 | inside | 208 of 245 (85%) | 37 | 0 | 0 / 0 / 0 | 0.0 | 5.1 | 0.912 |
| B | rough | idealised | 25 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 0.0 | – |

By design, measured layer, all conditions:

| Design | Runs | Side | Found | Missed | False shapes | ... on nothing / wheel tracks / trampled | False m² | Ragged or wide edges m² | Overlap, middle |
|---|---|---|---|---|---|---|---|---|---|
| changing_tracks | 13 | inside | 104 of 104 (100%) | 0 | 13 | 3 / 7 / 3 | 45.0 | 0.0 | 0.961 |
| changing_tracks | 13 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 0.0 | – |
| crossing_ring | 16 | inside | 64 of 64 (100%) | 0 | 10 | 2 / 0 / 8 | 31.6 | 3.2 | 0.944 |
| crossing_ring | 16 | outside | 0 of 32 (0%) | 32 | 0 | 0 / 0 / 0 | 0.0 | 0.0 | 0.153 |
| curved_petals | 16 | inside | 269 of 336 (80%) | 67 | 9 | 2 / 0 / 7 | 19.7 | 10.9 | 0.895 |
| curved_petals | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 2.5 | – |
| diamonds | 16 | inside | 350 of 352 (99%) | 2 | 6 | 2 / 1 / 3 | 11.3 | 3.2 | 0.968 |
| diamonds | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 3.3 | – |
| diamonds_shadow | 16 | inside | 314 of 352 (89%) | 38 | 11 | 9 / 0 / 2 | 14.0 | 11.4 | 0.754 |
| diamonds_shadow | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 0.9 | – |
| diamonds_tufts | 16 | inside | 345 of 352 (98%) | 7 | 6 | 3 / 0 / 3 | 10.1 | 3.4 | 0.938 |
| diamonds_tufts | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 3.3 | – |
| disc_chain | 16 | inside | 31 of 32 (97%) | 1 | 4 | 2 / 0 / 2 | 20.3 | 0.8 | 0.964 |
| disc_chain | 16 | outside | 0 of 80 (0%) | 80 | 0 | 0 / 0 / 0 | 0.0 | 1.0 | 0.000 |
| light_tracks | 12 | inside | 96 of 96 (100%) | 0 | 37 | 1 / 30 / 6 | 138.2 | 0.0 | 0.918 |
| light_tracks | 12 | outside | – | 0 | 3 | 0 / 3 / 0 | 1.0 | 4.8 | – |
| nothing_outside | 16 | inside | 128 of 128 (100%) | 0 | 7 | 1 / 0 / 6 | 18.1 | 6.0 | 0.976 |
| nothing_outside | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 2.0 | – |
| nothing_outside_patchy | 16 | inside | 128 of 128 (100%) | 0 | 6 | 0 / 0 / 6 | 16.1 | 1.7 | 0.972 |
| nothing_outside_patchy | 16 | outside | – | 0 | 1 | 0 / 0 / 1 | 1.4 | 1.3 | – |
| nothing_outside_trails | 16 | inside | 128 of 128 (100%) | 0 | 7 | 1 / 0 / 6 | 25.2 | 0.5 | 0.969 |
| nothing_outside_trails | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 8.0 | – |
| outer_discs | 16 | inside | 48 of 48 (100%) | 0 | 8 | 0 / 1 / 7 | 20.0 | 2.1 | 0.956 |
| outer_discs | 16 | outside | 0 of 96 (0%) | 96 | 1 | 1 / 0 / 0 | 0.8 | 3.4 | 0.000 |
| outer_petals | 16 | inside | 32 of 32 (100%) | 0 | 4 | 0 / 0 / 4 | 11.0 | 0.8 | 0.982 |
| outer_petals | 16 | outside | 0 of 352 (0%) | 352 | 0 | 0 / 0 / 0 | 0.0 | 0.0 | 0.001 |
| outer_points | 16 | inside | 32 of 32 (100%) | 0 | 18 | 10 / 0 / 8 | 45.7 | 9.4 | 0.914 |
| outer_points | 16 | outside | 0 of 144 (0%) | 144 | 1 | 0 / 0 / 1 | 0.6 | 9.2 | 0.251 |
| spiral_arms | 16 | inside | 100 of 160 (62%) | 60 | 15 | 7 / 1 / 7 | 24.0 | 6.4 | 0.842 |
| spiral_arms | 16 | outside | – | 0 | 0 | 0 / 0 / 0 | 0.0 | 2.1 | – |
| straddling_rings | 16 | inside | 95 of 112 (85%) | 17 | 8 | 2 / 0 / 6 | 20.0 | 1.0 | 0.961 |
| straddling_rings | 16 | outside | 9 of 96 (9%) | 87 | 0 | 0 / 0 / 0 | 0.0 | 2.0 | 0.155 |

Cells filled with small standing tufts. Shown: the trace is standing at the tuft's middle, so a cell left standing whole shows all of its tufts: read it with the last column, the flattened crop round them that is left standing.

| Design | Stage | Condition | Layer | Runs | Tufts shown | Crop round them left standing, middle (worst) |
|---|---|---|---|---|---|---|
| diamonds_tufts | B | clean | measured | 4 | 0 of 700 | 0% (0%) |
| diamonds_tufts | B | typical | measured | 4 | 0 of 700 | 0% (0%) |
| diamonds_tufts | B | hard | measured | 4 | 13 of 700 | 2% (3%) |
| diamonds_tufts | B | rough | measured | 4 | 77 of 700 | 12% (26%) |

Pass marks, stage B, measured layer (runs in brackets):

| Measure | clean (60) | typical (64) | hard (62) | Pass: clean and typical / hard |
|---|---|---|---|---|
| True shapes found | 71.2% ✗ | 72.8% ✗ | 72.0% ✗ | 99.8% / 97% |
| Missed shapes listed as undecided or unknown | 223 missed, not given | 226 missed, not given | 226 missed, not given | all |
| Invented area, mean | 0.00 m² ✓ | 0.00 m² ✓ | 0.14 m² | 0 / no more than today |
| Middle radius error | 0.04% | 0.05% | 0.21% | no worse than today |
| Radii within 0.05 m or 0.5% | 82.7% of 336 ✗ | 82.8% of 372 ✗ | 82.8% of 354 | 95% / – |
| Radii within 0.10 m or 1% | 85.1% of 336 | 85.8% of 372 | 83.9% of 354 ✗ | – / 95% |
| Truth within the margin: radii | not given (448 stated, typically 0.005 m out) | not given (475 stated, typically 0.004 m out) | not given (447 stated, typically 0.016 m out) | 93% |
| Truth within the margin: centres | not given (896 stated, typically 0.003 m out) | not given (950 stated, typically 0.004 m out) | not given (894 stated, typically 0.013 m out) | 93% |
| Truth within the margin: angles | not given (164 stated, typically 5.500° out) | not given (151 stated, typically 5.737° out) | not given (135 stated, typically 7.251° out) | 93% |
| Truth within the margin: ratios | not given (388 stated, typically 0.0003 out) | not given (411 stated, typically 0.0005 out) | not given (385 stated, typically 0.0011 out) | 93% |
| Truth within the margin: metres | not given (448 stated, typically 0.011 m out) | not given (475 stated, typically 0.023 m out) | not given (447 stated, typically 0.023 m out) | 93% |
| Margins against real error, widest kind | not given | not given | not given | at most 2.5 times |
| Planted departures recovered | – | – | – | within 2 cm / 4 cm |
| Truly round edges called not round | not given (58 of 336 not drawn as a circle) | not given (56 of 372 not drawn as a circle) | not given (65 of 354 not drawn as a circle) | at most 5% |
| False departure read on them, middle (largest) | 0.003 (0.51) m | 0.022 (0.54) m | 0.032 (0.52) m | – |
| Size, middle lean | +0.02% ✓, +0.025 m across | -0.04% ✓, +0.018 m across | -0.01% ✓, -0.012 m across | within 0.2% |
| Size within two of the camera's stated sd | 57 of 60 | 60 of 64 | 59 of 62 | – |

| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 60 (+4 failed) | 0.83 | 1.00 | 0.0 | 0.0 | -3.3 | 0.00 | 0.04 | 0.01 | 0.0 | 0 of 0 |
| B | clean | idealised | 24 | 1.00 | 1.00 | 0.0 | 0.0 | 0.3 | 0.00 | 0.06 | 0.01 | -0.0 | 0 of 0 |
| B | typical | measured | 64 | 0.93 | 1.00 | 0.0 | 0.0 | -0.7 | 0.00 | 0.05 | 0.03 | -0.0 | 0 of 0 |
| B | typical | idealised | 28 | 1.00 | 1.00 | 0.0 | 0.0 | 0.1 | 0.00 | 0.16 | 0.02 | 0.0 | 0 of 0 |
| B | hard | measured | 62 (+2 failed) | 0.91 | 1.00 | 0.0 | 0.0 | -1.2 | 0.00 | 0.21 | 0.03 | -0.0 | 0 of 0 |
| B | hard | idealised | 32 | 1.00 | 1.00 | 0.0 | 0.0 | -1.3 | 0.00 | 0.23 | 0.03 | -0.0 | 0 of 0 |
| B | rough | measured | 63 (+1 failed) | 0.80 | 1.00 | 0.0 | 0.0 | -11.2 | 0.05 | 0.51 | 0.03 | -0.4 | 0 of 0 |
| B | rough | idealised | 25 | 1.00 | 1.00 | 0.0 | 0.0 | -6.4 | 0.05 | 1.70 | 0.01 | -0.6 | 0 of 0 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 60 | 32.1 | 14.6 | 10.3 (changing_tracks, seed 343) | 1.3 | 2305.1 |
| B | clean | idealised | 24 | 32.8 | 13.0 | 20.9 (changing_tracks, seed 341) | 0.0 | 45.1 |
| B | typical | measured | 64 | 130.1 | 123.7 | 42.0 (light_tracks, seed 341) | 1.8 | 2306.7 |
| B | typical | idealised | 28 | 71.4 | 46.8 | 41.5 (light_tracks, seed 341) | 0.0 | 39.1 |
| B | hard | measured | 62 | 60.9 | 13.1 | 12.0 (disc_chain, seed 343) | 203.6 | 2355.3 |
| B | hard | idealised | 32 | 59.2 | 3.3 | 31.5 (outer_points, seed 343) | 4.0 | 700.5 |
| B | rough | measured | 63 | 99.5 | 1.8 | 30.6 (outer_points, seed 343) | 9.0 | 2775.6 |
| B | rough | idealised | 25 | 5.1 | 0.1 | 1.9 (curved_petals, seed 343) | 0.0 | 115.2 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| B | clean | 4 | -0.1 to 0.1 | 0.0 to 0.0 | -3.9 to -2.9 | 0.00 to 0.00 | 0.03 to 0.04 | 0.80 to 0.95 | 0.0 to 0.0 |
| B | typical | 4 | -0.2 to 0.1 | 0.3 to 0.4 | -1.1 to -0.2 | 0.00 to 0.00 | 0.04 to 0.07 | 0.83 to 0.98 | 0.0 to 0.0 |
| B | hard | 4 | -0.1 to 0.0 | 0.6 to 1.0 | -2.1 to 0.0 | 0.00 to 0.00 | 0.15 to 0.26 | 0.80 to 0.95 | 2.3 to 6.5 |
| B | rough | 4 | -2.1 to 0.3 | 0.5 to 1.1 | -20.5 to -1.3 | 0.05 to 0.08 | 0.40 to 0.74 | 0.67 to 0.88 | 0.0 to 0.9 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard | B rough |
|---|---|---|---|---|---|---|---|

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

| Failed run | Error |
|---|---|
| changing_tracks hard B seed 340 | SystemExit: CC-0000-BM-0340: no tramline to scale from; pass --diameter |
| changing_tracks hard B seed 342 | TypeError: unsupported operand type(s) for +: 'NoneType' and 'NoneType' |
| changing_tracks rough B seed 343 | ZeroDivisionError: float division by zero |
| light_tracks clean B seed 340 | SystemExit: CC-0000-BM-0340: no tramline to scale from; pass --diameter |
| light_tracks clean B seed 341 | SystemExit: CC-0000-BM-0341: no tramline to scale from; pass --diameter |
| light_tracks clean B seed 342 | SystemExit: CC-0000-BM-0342: no tramline to scale from; pass --diameter |
| light_tracks clean B seed 343 | SystemExit: CC-0000-BM-0343: no tramline to scale from; pass --diameter |
