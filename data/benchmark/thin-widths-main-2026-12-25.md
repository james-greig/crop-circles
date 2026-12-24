| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | hard | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 5.8 | 0.00 | 0.27 | 0.02 | -0.2 | 93 of 102 |
| B | hard | idealised | 34 | 1.00 | 0.87 | 0.0 | 2.9 | 0.3 | 0.07 | 1.23 | 0.01 | -0.2 | 50 of 85 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| B | hard | measured | 40 | 439.2 | 123.9 | 44.9 (small_disc, seed 9) | 626.2 | 908.6 |
| B | hard | idealised | 34 | 994.0 | 60.8 | 169.2 (spokes, seed 10) | 55.6 | 702.6 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| B | hard | 2 | -0.2 to 0.0 | 0.4 to 0.6 | 5.2 to 9.3 | 0.00 to 0.00 | 0.22 to 0.29 | 1.00 to 1.00 | 17.7 to 18.1 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_5_discs | disc 0 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_6_discs | centre disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_6_discs | disc 0 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_8_discs | centre disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_8_discs | disc 0 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| extra_disc | extra disc |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) |
| extra_disc | no copy of it |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| missing_disc | empty place |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) |
| small_disc | small disc |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.93 m, centre off 0.17 m) |
| small_disc | full disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| moved_disc | moved disc |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (4.05 m, centre off 0.97 m) |
| bit_ring | bit 0 = 1 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| bit_ring | bit 1 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (90% flattened) |
| bit_ring | bit 2 = 1 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| bit_ring | bit 3 = 1 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| bit_ring | bit 4 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (91% flattened) |
| bit_ring | bit 5 = 1 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| bit_ring | bit 6 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (80% flattened) |
| bit_ring | bit 7 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (89% flattened) |
| hand_built_discs | disc 0 (3.46 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (3.44 m, centre off 0.22 m) |
| hand_built_discs | disc 1 (3.45 m) |  |  |  |  | M ✗ 1/2 (3.30 m, centre off 0.06 m)<br>I ✗ 0/2 (3.47 m, centre off 0.30 m) |
| hand_built_discs | disc 2 (3.67 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.47 m, centre off 0.38 m) |
| hand_built_discs | disc 3 (3.54 m) |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| hand_built_discs | disc 4 (3.25 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.46 m, centre off 0.39 m) |
| hand_built_discs | disc 5 (3.57 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.46 m, centre off 0.63 m) |
| hand_built_discs | disc 6 (3.37 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.47 m, centre off 0.43 m) |
| hand_built_discs | disc 7 (3.49 m) |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| out_of_round | outer ring 3% out of round |  |  |  |  | M ✗ 0/2 (0.02% out of round)<br>I ✗ 0/2 (0.05% out of round) |
| concentric_rings | ring 8 m |  |  |  |  | M ✓ 2/2 |
| concentric_rings | ring 12.9 m |  |  |  |  | M ✓ 2/2 |
| concentric_rings | ring 20.9 m |  |  |  |  | M ✓ 2/2 |
| concentric_rings | centre 3 m |  |  |  |  | M ✓ 2/2 |
| close_rings | inner ring outer edge |  |  |  |  | M ✓ 2/2 |
| close_rings | outer ring inner edge |  |  |  |  | M ✓ 2/2 |
| thin_outer_ring | thin ring |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (edge 0% seen) |
| spokes | spoke 0 midway |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| spokes | between spokes |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| spokes_one_missing | missing spoke midway |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (64% flattened) |
| pinwheel | arc inner |  |  |  |  | M ✗ 1/2 (0% flattened)<br>I ✓ 2/2 |
| pinwheel | gap inner |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| star | star tip |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| star | between tips |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| star | standing centre |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| standing_islands | island 0 |  |  |  |  | M ✓ 2/2<br>I ✓ |
| standing_islands | between islands |  |  |  |  | M ✗ 1/2 (0% flattened)<br>I ✓ |
| flower | petal tip |  |  |  |  | M ✓ 2/2<br>I ✓ |
| flower | between petals |  |  |  |  | M ✓ 2/2<br>I ✓ |
| flower | standing centre |  |  |  |  | M ✓ 2/2<br>I ✓ |
| pictogram | first circle |  |  |  |  | M ✗ 0/2 (57% flattened)<br>I ✗ 0/2 (57% flattened) |
| pictogram | bar |  |  |  |  | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

