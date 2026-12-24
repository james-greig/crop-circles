| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 4 | 0.89 | 1.00 | 0.0 | 0.0 | 9.3 | 0.05 | 0.08 | 0.00 | 0.0 | 6 of 6 |
| A | clean | idealised | 4 | 1.00 | 0.96 | 0.0 | 1.9 | 13.9 | 0.06 | 0.07 | 0.02 | 0.0 | 4 of 6 |
| A | typical | measured | 4 | 0.89 | 1.00 | 0.0 | 0.0 | 7.8 | 0.05 | 0.03 | 0.05 | -0.0 | 6 of 6 |
| A | typical | idealised | 4 | 1.00 | 0.96 | 0.0 | 1.9 | 7.2 | 0.05 | 0.07 | 0.04 | -0.0 | 4 of 6 |
| B | clean | measured | 4 | 0.85 | 1.00 | 0.0 | 0.0 | 10.1 | 0.05 | 0.04 | 0.01 | -0.1 | 6 of 6 |
| B | clean | idealised | 4 | 1.00 | 0.96 | 0.0 | 1.9 | 10.7 | 0.10 | 0.03 | 0.01 | -0.1 | 4 of 6 |
| B | typical | measured | 4 | 0.93 | 1.00 | 0.0 | 0.0 | 8.9 | 0.03 | 0.06 | 0.01 | -0.1 | 6 of 6 |
| B | typical | idealised | 4 | 1.00 | 0.83 | 0.0 | 5.8 | 21.8 | 0.12 | 0.04 | 0.02 | -0.1 | 4 of 6 |
| B | hard | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 4.5 | 0.07 | 0.23 | 0.05 | -0.4 | 95 of 102 |
| B | hard | idealised | 37 | 1.00 | 0.91 | 0.0 | 0.0 | 0.1 | 0.07 | 0.55 | 0.01 | -0.3 | 53 of 92 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 4 | 0.5 | 0.0 | 0.5 (spokes_one_missing, seed 7) | 0.0 | 64.1 |
| A | clean | idealised | 4 | 37.9 | 1.3 | 19.8 (spokes_one_missing, seed 8) | 0.0 | 0.0 |
| A | typical | measured | 4 | 0.0 | 0.0 | 0 | 0.0 | 76.2 |
| A | typical | idealised | 4 | 35.2 | 1.1 | 17.7 (spokes_one_missing, seed 7) | 0.0 | 0.0 |
| B | clean | measured | 4 | 44.5 | 25.6 | 22.5 (spokes, seed 7) | 0.0 | 66.2 |
| B | clean | idealised | 4 | 37.2 | 1.0 | 17.6 (spokes_one_missing, seed 8) | 0.0 | 0.0 |
| B | typical | measured | 4 | 0.0 | 0.0 | 0 | 0.0 | 25.8 |
| B | typical | idealised | 4 | 249.9 | 20.8 | 128.3 (spokes_one_missing, seed 8) | 0.0 | 1.4 |
| B | hard | measured | 40 | 51.2 | 8.8 | 11.2 (ring_6_discs, seed 8) | 582.0 | 645.9 |
| B | hard | idealised | 37 | 2744.1 | 332.6 | 390.0 (small_disc, seed 8) | 88.5 | 709.2 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| A | clean | 2 | 0.0 to 0.0 | 0.0 to 0.0 | 9.0 to 9.6 | 0.05 to 0.05 | 0.08 to 0.08 | 0.85 to 0.93 | 0.0 to 0.0 |
| A | typical | 2 | -0.0 to -0.0 | 0.3 to 0.3 | 7.5 to 7.8 | 0.05 to 0.05 | 0.03 to 0.03 | 0.85 to 0.93 | 0.0 to 0.0 |
| B | clean | 2 | -0.1 to -0.0 | 0.0 to 0.0 | 7.5 to 12.6 | 0.05 to 0.05 | 0.03 to 0.04 | 0.85 to 0.85 | 0.0 to 0.0 |
| B | typical | 2 | -0.1 to -0.1 | 0.0 to 0.0 | 8.0 to 9.6 | 0.00 to 0.05 | 0.04 to 0.08 | 0.93 to 0.93 | 0.0 to 0.0 |
| B | hard | 2 | -0.6 to -0.2 | 0.5 to 1.0 | 4.7 to 4.9 | 0.00 to 0.07 | 0.16 to 0.30 | 1.00 to 1.00 | 17.0 to 17.6 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_5_discs | disc 0 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_6_discs | centre disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_6_discs | disc 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (4.03 m, centre off 0.27 m) |
| ring_8_discs | centre disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| ring_8_discs | disc 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (3.98 m, centre off 0.22 m) |
| extra_disc | extra disc |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) |
| extra_disc | no copy of it |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| missing_disc | empty place |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) |
| small_disc | small disc |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.94 m, centre off 0.15 m) |
| small_disc | full disc |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| moved_disc | moved disc |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.97 m, centre off 0.99 m) |
| bit_ring | bit 0 = 1 |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (78% flattened) |
| bit_ring | bit 1 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (93% flattened) |
| bit_ring | bit 2 = 1 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| bit_ring | bit 3 = 1 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| bit_ring | bit 4 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (96% flattened) |
| bit_ring | bit 5 = 1 |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (79% flattened) |
| bit_ring | bit 6 = 0 |  |  |  |  | M ✗ 1/2 (48% flattened)<br>I ✗ 0/2 (87% flattened) |
| bit_ring | bit 7 = 0 |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (91% flattened) |
| hand_built_discs | disc 0 (3.46 m) |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| hand_built_discs | disc 1 (3.45 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.46 m) |
| hand_built_discs | disc 2 (3.67 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.22 m) |
| hand_built_discs | disc 3 (3.54 m) |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| hand_built_discs | disc 4 (3.25 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.24 m) |
| hand_built_discs | disc 5 (3.57 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.67 m) |
| hand_built_discs | disc 6 (3.37 m) |  |  |  |  | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.42 m) |
| hand_built_discs | disc 7 (3.49 m) |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| out_of_round | outer ring 3% out of round |  |  |  |  | M ✗ 0/2 (0.01% out of round)<br>I ✗ 0/2 (0.97% out of round) |
| concentric_rings | ring 8 m |  |  |  |  | M ✓ 2/2 |
| concentric_rings | ring 12.9 m |  |  |  |  | M ✓ 2/2 |
| concentric_rings | ring 20.9 m |  |  |  |  | M ✓ 2/2 |
| concentric_rings | centre 3 m |  |  |  |  | M ✓ 2/2 |
| close_rings | inner ring outer edge |  |  |  |  | M ✓ 2/2<br>I ✓ |
| close_rings | outer ring inner edge |  |  |  |  | M ✓ 2/2<br>I ✓ |
| thin_outer_ring | thin ring |  |  |  |  | M ✓ 2/2<br>I ✗ 1/2 (edge 0% seen) |
| spokes | spoke 0 midway | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| spokes | between spokes | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| spokes_one_missing | missing spoke midway | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) |
| pinwheel | arc inner |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| pinwheel | gap inner |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| star | star tip |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| star | between tips |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| star | standing centre |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| standing_islands | island 0 |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| standing_islands | between islands |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| flower | petal tip |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| flower | between petals |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| flower | standing centre |  |  |  |  | M ✓ 2/2<br>I ✓ 2/2 |
| pictogram | first circle |  |  |  |  | M ✗ 0/2 (56% flattened)<br>I ✗ 0/2 (57% flattened) |
| pictogram | bar |  |  |  |  | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

