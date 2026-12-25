# The ordinary suite on the corrected pictures

Run 25 December 2026, whole pipeline (stage B) and, for the two empty fields only, the vectoriser alone (stage A).
Tracer: `src/geometry` as at main 0843f66 (`vectorise.py` last changed in e5bae28). Pictures and scores: `src/benchmark`
at 1527969. Tuning seeds 1-4; the reserved seeds 101-108 were not run. Not directly comparable with reports made on the older pictures,
whose shapes were 7-30 mm too large.

| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | -0.1 | 0.00 | 0.17 | 0.00 | -0.0 | 196 of 204 |
| B | clean | idealised | 72 | 1.00 | 1.00 | 0.0 | 0.0 | -0.2 | 0.10 | 0.38 | 0.01 | -0.0 | 85 of 180 |
| B | typical | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | -0.2 | 0.00 | 0.20 | 0.01 | 0.0 | 194 of 204 |
| B | typical | idealised | 72 | 1.00 | 1.00 | 0.0 | 0.0 | 0.1 | 0.10 | 0.53 | 0.01 | 0.0 | 78 of 180 |
| B | hard | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | 3.1 | 0.00 | 0.53 | 0.02 | 0.0 | 191 of 204 |
| B | hard | idealised | 72 | 1.00 | 0.88 | 0.0 | 2.8 | 2.1 | 0.07 | 0.84 | 0.02 | 0.0 | 89 of 180 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 80 | 51.1 | 29.8 | 17.5 (spokes_one_missing, seed 1) | 0.0 | 739.6 |
| B | clean | idealised | 72 | 366.4 | 26.3 | 48.5 (missing_disc, seed 3) | 0.0 | 756.9 |
| B | typical | measured | 80 | 0.0 | 0.0 | 0 | 0.0 | 754.3 |
| B | typical | idealised | 72 | 1482.4 | 149.7 | 180.4 (missing_disc, seed 4) | 0.0 | 828.6 |
| B | hard | measured | 80 | 77.3 | 15.3 | 16.5 (ring_5_discs, seed 3) | 1084.0 | 948.6 |
| B | hard | idealised | 72 | 2687.3 | 148.1 | 191.1 (spokes, seed 2) | 133.4 | 938.9 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| B | clean | 4 | -0.1 to 0.0 | 0.0 to 0.0 | -0.2 to 0.0 | 0.00 to 0.00 | 0.11 to 0.23 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | typical | 4 | -0.1 to 0.1 | 0.2 to 0.4 | -0.3 to -0.1 | 0.00 to 0.00 | 0.10 to 0.20 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | hard | 4 | -0.3 to 0.1 | 0.4 to 0.7 | 2.0 to 4.4 | 0.00 to 0.00 | 0.22 to 0.63 | 1.00 to 1.00 | 13.3 to 17.1 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (5.00 m, centre off 0.20 m) | M ✓ 4/4<br>I ✗ 0/4 (4.99 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_5_discs | disc 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 0.24 m) | M ✓ 4/4<br>I ✗ 2/4 (3.98 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 1/4 (3.96 m, centre off 0.21 m) |
| ring_6_discs | centre disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (5.00 m, centre off 0.20 m) | M ✓ 4/4<br>I ✗ 0/4 (4.99 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_6_discs | disc 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 0.24 m) | M ✓ 4/4<br>I ✗ 2/4 (3.97 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 2/4 (3.96 m, centre off 0.21 m) |
| ring_8_discs | centre disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (5.00 m, centre off 0.20 m) | M ✓ 4/4<br>I ✗ 0/4 (4.99 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_8_discs | disc 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 0.24 m) | M ✓ 4/4<br>I ✗ 2/4 (3.97 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 3/4 (3.97 m, centre off 0.21 m) |
| extra_disc | extra disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) |
| extra_disc | no copy of it |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (32% flattened) | M ✓ 4/4<br>I ✓ 4/4 |
| missing_disc | empty place |  |  | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) |
| small_disc | small disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.92 m, centre off 0.25 m) | M ✓ 4/4<br>I ✗ 0/4 (3.91 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 0/4 (3.93 m, centre off 0.23 m) |
| small_disc | full disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.92 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 1/4 (3.91 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 1/4 (3.93 m, centre off 0.23 m) |
| moved_disc | moved disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.97 m, centre off 1.08 m) | M ✓ 4/4<br>I ✗ 0/4 (3.97 m, centre off 0.77 m) | M ✓ 4/4<br>I ✗ 0/4 (3.96 m, centre off 1.17 m) |
| bit_ring | bit 0 = 1 |  |  | M ✓ 4/4<br>I ✗ 3/4 (78% flattened) | M ✓ 4/4<br>I ✗ 3/4 (3% flattened) | M ✓ 4/4<br>I ✗ 2/4 (0% flattened) |
| bit_ring | bit 1 = 0 |  |  | M ✓ 4/4<br>I ✗ 1/4 (81% flattened) | M ✓ 4/4<br>I ✗ 0/4 (86% flattened) | M ✓ 4/4<br>I ✗ 1/4 (84% flattened) |
| bit_ring | bit 2 = 1 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 2/4 (6% flattened) | M ✗ 3/4 (0% flattened)<br>I ✗ 0/4 (57% flattened) |
| bit_ring | bit 3 = 1 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 1/4 (79% flattened) | M ✓ 4/4<br>I ✗ 1/4 (0% flattened) |
| bit_ring | bit 4 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (86% flattened) | M ✓ 4/4<br>I ✗ 1/4 (86% flattened) | M ✓ 4/4<br>I ✗ 1/4 (85% flattened) |
| bit_ring | bit 5 = 1 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (80% flattened) | M ✓ 4/4<br>I ✗ 1/4 (0% flattened) |
| bit_ring | bit 6 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (82% flattened) | M ✓ 4/4<br>I ✗ 0/4 (85% flattened) | M ✓ 4/4<br>I ✗ 2/4 (80% flattened) |
| bit_ring | bit 7 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (79% flattened) | M ✓ 4/4<br>I ✗ 0/4 (85% flattened) | M ✓ 4/4<br>I ✗ 1/4 (84% flattened) |
| hand_built_discs | disc 0 (3.46 m) |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.46 m, centre off 0.31 m) | M ✓ 4/4<br>I ✗ 1/4 (3.43 m, centre off 0.26 m) | M ✓ 4/4<br>I ✗ 2/4 (3.43 m, centre off 0.23 m) |
| hand_built_discs | disc 1 (3.45 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.47 m) | M ✓ 4/4<br>I ✗ 1/4 (3.41 m, centre off 0.47 m) | M ✓ 4/4<br>I ✗ 0/4 (3.44 m, centre off 0.21 m) |
| hand_built_discs | disc 2 (3.67 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.41 m) | M ✓ 4/4<br>I ✗ 0/4 (3.41 m, centre off 0.03 m) | M ✓ 4/4<br>I ✗ 0/4 (3.44 m, centre off 0.40 m) |
| hand_built_discs | disc 3 (3.54 m) |  |  | M ✓ 4/4<br>I ✗ 2/4 (3.45 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 0/4 (3.41 m, centre off 0.31 m) | M ✓ 4/4<br>I ✗ 0/4 (3.44 m, centre off 0.32 m) |
| hand_built_discs | disc 4 (3.25 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.36 m) | M ✓ 4/4<br>I ✗ 0/4 (3.41 m, centre off 0.36 m) | M ✓ 4/4<br>I ✗ 0/4 (3.44 m, centre off 0.50 m) |
| hand_built_discs | disc 5 (3.57 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.62 m) | M ✓ 4/4<br>I ✗ 0/4 (3.41 m, centre off 0.87 m) | M ✓ 4/4<br>I ✗ 0/4 (3.44 m, centre off 0.52 m) |
| hand_built_discs | disc 6 (3.37 m) |  |  | M ✓ 4/4<br>I ✗ 1/4 (3.46 m, centre off 0.40 m) | M ✓ 4/4<br>I ✗ 3/4 (3.49 m, centre off 0.30 m) | M ✓ 4/4<br>I ✗ 1/4 (3.44 m, centre off 0.33 m) |
| hand_built_discs | disc 7 (3.49 m) |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.46 m, centre off 0.39 m) | M ✓ 4/4<br>I ✗ 0/4 (3.41 m, centre off 0.30 m) | M ✓ 4/4<br>I ✗ 3/4 (3.41 m, centre off 0.27 m) |
| out_of_round | outer ring 3% out of round |  |  | M ✗ 0/4 (0.00% out of round)<br>I ✗ 0/4 (0.92% out of round) | M ✗ 0/4 (0.01% out of round)<br>I ✗ 0/4 (0.00% out of round) | M ✗ 0/4 (0.02% out of round)<br>I ✗ 0/4 (0.02% out of round) |
| concentric_rings | ring 8 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | ring 12.9 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | ring 20.9 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | centre 3 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| close_rings | inner ring outer edge |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| close_rings | outer ring inner edge |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| thin_outer_ring | thin ring |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| spokes | spoke 0 midway |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (69% flattened) | M ✓ 4/4<br>I ✓ 4/4 |
| spokes | between spokes |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (26% flattened) |
| spokes_one_missing | missing spoke midway |  |  | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (93% flattened) |
| pinwheel | arc inner |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| pinwheel | gap inner |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | star tip |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | between tips |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | standing centre |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | island 0 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | between islands |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | petal tip |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | between petals |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | standing centre |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| pictogram | first circle |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✗ 2/4 (59% flattened)<br>I ✗ 2/4 (59% flattened) | M ✗ 0/4 (56% flattened)<br>I ✗ 0/4 (55% flattened) |
| pictogram | bar |  |  | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

