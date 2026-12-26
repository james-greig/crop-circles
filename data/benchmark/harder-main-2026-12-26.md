Pass marks, stage B, measured layer (runs in brackets):

| Measure | clean (14) | typical (14) | hard (14) | Pass: clean and typical / hard |
|---|---|---|---|---|
| True shapes found | 100.0% ✓ | 99.5% ✗ | 98.6% ✓ | 99.8% / 97% |
| Missed shapes listed as undecided or unknown | 0 missed, not given | 1 missed, not given | 2 missed, not given | all |
| Invented area, mean | 0.00 m² ✓ | 0.00 m² ✓ | 0.00 m² | 0 / no more than today |
| Middle radius error | 0.03% | 0.04% | 0.34% | no worse than today |
| Radii within 0.05 m or 0.5% | 100.0% of 110 ✓ | 100.0% of 110 ✓ | 95.5% of 110 | 95% / – |
| Radii within 0.10 m or 1% | 100.0% of 110 | 100.0% of 110 | 98.2% of 110 ✓ | – / 95% |
| Truth within the margin: radii | not given (131 stated, typically 0.003 m out) | not given (131 stated, typically 0.003 m out) | not given (131 stated, typically 0.014 m out) | 93% |
| Truth within the margin: centres | not given (262 stated, typically 0.002 m out) | not given (262 stated, typically 0.003 m out) | not given (262 stated, typically 0.011 m out) | 93% |
| Truth within the margin: angles | not given (22 stated, typically 6.374° out) | not given (22 stated, typically 6.368° out) | not given (22 stated, typically 5.928° out) | 93% |
| Truth within the margin: ratios | not given (117 stated, typically 0.0001 out) | not given (117 stated, typically 0.0001 out) | not given (117 stated, typically 0.0005 out) | 93% |
| Truth within the margin: metres | not given (131 stated, typically 0.004 m out) | not given (131 stated, typically 0.010 m out) | not given (131 stated, typically 0.021 m out) | 93% |
| Margins against real error, widest kind | not given | not given | not given | at most 2.5 times |
| Planted departures recovered | – | – | – | within 2 cm / 4 cm |
| Truly round edges called not round | not given (1 of 110 not drawn as a circle) | not given (1 of 110 not drawn as a circle) | not given (3 of 110 not drawn as a circle) | at most 5% |
| False departure read on them, middle (largest) | 0.002 (0.17) m | 0.006 (0.12) m | 0.021 (0.18) m | – |
| Size, middle lean | -0.02% ✓, -0.019 m across | -0.08% ✓, -0.038 m across | +0.11% ✓, +0.050 m across | within 0.2% |
| Size within two of the camera's stated sd | 14 of 14 | 14 of 14 | 14 of 14 | – |

| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 14 | 1.00 | 1.00 | 0.0 | 0.0 | 0.1 | 0.00 | 0.03 | 0.00 | -0.0 | 70 of 73 |
| B | clean | idealised | 11 | 1.00 | 1.00 | 0.0 | 0.0 | 0.1 | 0.10 | 0.08 | 0.01 | -0.0 | 48 of 58 |
| B | typical | measured | 14 | 1.00 | 1.00 | 0.0 | 0.0 | 0.1 | 0.00 | 0.04 | 0.00 | -0.1 | 70 of 73 |
| B | typical | idealised | 11 | 1.00 | 0.90 | 0.0 | 3.1 | 3.2 | 0.11 | 0.25 | 0.01 | -0.1 | 34 of 58 |
| B | hard | measured | 14 | 1.00 | 1.00 | 0.0 | 0.0 | 2.5 | 0.00 | 0.34 | 0.02 | 0.1 | 68 of 73 |
| B | hard | idealised | 11 | 1.00 | 0.61 | 0.0 | 10.3 | 11.3 | 0.07 | 0.22 | 0.02 | 0.1 | 38 of 58 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 14 | 1.2 | 0.1 | 0.8 (ragged_and_9_sides, seed 1) | 0.0 | 8.7 |
| B | clean | idealised | 11 | 55.3 | 0.6 | 43.2 (two_in_six, seed 1) | 0.0 | 21.7 |
| B | typical | measured | 14 | 0.8 | 0.1 | 0.8 (ragged_and_9_sides, seed 1) | 0.0 | 2.5 |
| B | typical | idealised | 11 | 437.8 | 48.3 | 134.1 (three_in_six, seed 1) | 0.0 | 38.7 |
| B | hard | measured | 14 | 8.1 | 0.0 | 1.6 (ragged_gap, seed 1) | 205.7 | 24.5 |
| B | hard | idealised | 11 | 587.2 | 70.6 | 115.5 (two_in_six, seed 1) | 18.4 | 41.8 |

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| covered_disc | centre disc |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| covered_disc | standing gap round it |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| covered_disc | centre disc's edge |  |  | M ✓<br>I ✗ 0/1 (3.29 m, centre off 0.20 m) | M ✓<br>I ✗ 0/1 (3.29 m, centre off 0.21 m) | M ✓<br>I ✓ |
| covered_disc | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (15.1 m² in 1 pieces) | M ✓<br>I ✗ 0/1 (70.0 m² in 7 pieces) |
| gapped_rings | centre disc |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| gapped_rings | gap round the centre disc |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| gapped_rings | inner ring |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| gapped_rings | gap between the inner rings |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| gapped_rings | second ring |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| gapped_rings | gap beyond the second ring |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| gapped_rings | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (47.8 m² in 7 pieces) | M ✓<br>I ✓ |
| two_in_six | triangle 0 |  |  | M ✓<br>I ✗ 0/1 (100% flattened) | M ✓<br>I ✗ 0/1 (100% flattened) | M ✓<br>I ✗ 0/1 (100% flattened) |
| two_in_six | triangle 1 |  |  | M ✓<br>I ✗ 0/1 (100% flattened) | M ✓<br>I ✗ 0/1 (100% flattened) | M ✓<br>I ✗ 0/1 (100% flattened) |
| two_in_six | no triangle at 60 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| two_in_six | no triangle at 240 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| two_in_six | nothing traced on standing crop |  |  | M ✓<br>I ✗ 0/1 (43.2 m² in 2 pieces) | M ✓<br>I ✗ 0/1 (117.2 m² in 10 pieces) | M ✓<br>I ✗ 0/1 (115.5 m² in 11 pieces) |
| three_in_six | triangle 0 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| three_in_six | triangle 1 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| three_in_six | triangle 2 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| three_in_six | no triangle at 90 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (22% flattened) | M ✓<br>I ✗ 0/1 (35% flattened) |
| three_in_six | no triangle at 210 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (37% flattened) | M ✓<br>I ✗ 0/1 (36% flattened) |
| three_in_six | no triangle at 330 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (36% flattened) |
| three_in_six | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (133.6 m² in 17 pieces) | M ✓<br>I ✗ 0/1 (103.0 m² in 8 pieces) |
| two_in_eight | triangle 0 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| two_in_eight | triangle 1 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| two_in_eight | no triangle at 90 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| two_in_eight | no triangle at 270 degrees |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| two_in_eight | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (68.3 m² in 9 pieces) |
| loose_curves | curve 0 |  |  | M ✓<br>I ✗ 0/1 (7% of its length shown) | M ✓<br>I ✗ 0/1 (43% of its length shown) | M ✓<br>I ✗ 0/1 (37% of its length shown) |
| loose_curves | curve 1 |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (60% of its length shown) | M ✓<br>I ✓ |
| loose_curves | curve 2 |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (61% of its length shown) | M ✓<br>I ✓ |
| loose_curves | curve 3 |  |  | M ✓<br>I ✗ 0/1 (22% of its length shown) | M ✓<br>I ✗ 0/1 (43% of its length shown) | M ✓<br>I ✗ 0/1 (52% of its length shown) |
| loose_curves | curve 4 |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (38% of its length shown) | M ✓<br>I ✗ 0/1 (52% of its length shown) |
| loose_curves | curve 5 |  |  | M ✓<br>I ✗ 0/1 (52% of its length shown) | M ✓<br>I ✗ 0/1 (57% of its length shown) | M ✗ 0/1 (72% of its length shown)<br>I ✓ |
| loose_curves | nothing traced on standing crop |  |  | M ✓<br>I ✗ 0/1 (11.3 m² in 2 pieces) | M ✓<br>I ✗ 0/1 (1.3 m² in 1 pieces) | M ✓<br>I ✗ 0/1 (2.9 m² in 2 pieces) |
| ring_aside | the ring |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| ring_aside | its outer edge |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| ring_aside | its inner edge |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| ring_aside | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (51.7 m² in 4 pieces) | M ✓<br>I ✗ 0/1 (29.8 m² in 4 pieces) |
| strip_ring | the thin ring |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| strip_ring | the round standing edge |  |  | M ✓<br>I ✗ 0/1 (10.59 m, centre off 0.20 m) | M ✓<br>I ✗ 0/1 (10.59 m, centre off 0.21 m) | M ✓<br>I ✓ |
| strip_ring | that edge has no corners |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| strip_ring | triangle 0 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| strip_ring | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (89.3 m² in 11 pieces) |
| ragged_and_9_sides | ragged ring |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_9_sides | ragged edge's radius |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_9_sides | ragged edge has no corners |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_9_sides | the 9 sides |  |  | M ✗ 0/1 (corners -0% of their size) | M ✗ 0/1 (corners 0% of their size) | M ✗ 0/1 (corners 0% of their size) |
| ragged_and_9_sides | nothing traced on standing crop |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_12_sides | ragged ring |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_12_sides | ragged edge's radius |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_12_sides | ragged edge has no corners |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_12_sides | the 12 sides |  |  | M ✗ 0/1 (corners 1% of their size) | M ✗ 0/1 (corners 2% of their size) | M ✗ 0/1 (corners -0% of their size) |
| ragged_and_12_sides | nothing traced on standing crop |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_16_sides | ragged ring |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_16_sides | ragged edge's radius |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_16_sides | ragged edge has no corners |  |  | M ✓ | M ✓ | M ✓ |
| ragged_and_16_sides | the 16 sides |  |  | M ✗ 0/1 (corners -1% of their size) | M ✗ 0/1 (corners 1% of their size) | M ✗ 0/1 (corners -0% of their size) |
| ragged_and_16_sides | nothing traced on standing crop |  |  | M ✓ | M ✓ | M ✓ |
| ragged_gap | ragged ring |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| ragged_gap | ragged edge's radius |  |  | M ✓<br>I ✗ 0/1 (11.99 m, centre off 0.20 m) | M ✓<br>I ✗ 0/1 (12.05 m, centre off 0.17 m) | M ✓<br>I ✗ 0/1 (11.89 m, centre off 0.19 m) |
| ragged_gap | ragged edge has no corners |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (41% of it on straight sides) | M ✗ 0/1 (45% of it on straight sides)<br>I ✗ 0/1 (47% of it on straight sides) |
| ragged_gap | star tip 0 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| ragged_gap | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (1.2 m² in 1 pieces) | M ✓<br>I ✓ |
| linking_arcs | arc 0 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (78% of its length shown) |
| linking_arcs | arc 1 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| linking_arcs | arc 2 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| linking_arcs | arc 3 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| linking_arcs | arc 4 |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (67% of its length shown) | M ✓<br>I ✓ |
| linking_arcs | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (35.1 m² in 3 pieces) | M ✓<br>I ✗ 0/1 (60.9 m² in 6 pieces) |
| no_linking_arcs | disc 0 |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| no_linking_arcs | centre disc |  |  | M ✓<br>I ✓ | M ✓<br>I ✓ | M ✓<br>I ✓ |
| no_linking_arcs | nothing traced on standing crop |  |  | M ✓<br>I ✓ | M ✓<br>I ✗ 0/1 (30.8 m² in 2 pieces) | M ✓<br>I ✗ 0/1 (38.9 m² in 3 pieces) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

