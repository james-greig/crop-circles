| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | 0.5 | 0.00 | 0.10 | 0.01 | 0.1 | 196 of 204 |
| B | clean | idealised | 72 | 1.00 | 1.00 | 0.0 | 0.0 | 0.4 | 0.10 | 0.07 | 0.01 | 0.1 | 83 of 180 |
| B | typical | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | 0.4 | 0.00 | 0.05 | 0.01 | -0.1 | 194 of 204 |
| B | typical | idealised | 72 | 1.00 | 1.00 | 0.0 | 0.0 | 1.1 | 0.10 | 0.29 | 0.02 | -0.1 | 85 of 180 |
| B | hard | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | 4.7 | 0.00 | 0.30 | 0.02 | -0.8 | 191 of 204 |
| B | hard | idealised | 72 | 1.00 | 0.83 | 0.0 | 3.3 | 1.0 | 0.07 | 0.59 | 0.02 | -0.8 | 88 of 180 |

Medians over every run (designs and seeds). Probes passed are totals.

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| B | clean | 4 | -0.1 to 0.1 | 0.0 to 0.0 | -0.0 to 0.6 | 0.00 to 0.00 | 0.09 to 0.17 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | typical | 4 | -0.2 to 0.1 | 0.2 to 0.4 | 0.4 to 0.4 | 0.00 to 0.00 | 0.03 to 0.08 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | hard | 4 | -1.5 to 0.7 | 0.4 to 0.7 | 3.1 to 6.2 | 0.00 to 0.00 | 0.22 to 0.40 | 1.00 to 1.00 | 15.2 to 17.9 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (5.04 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 0/4 (5.02 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_5_discs | disc 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (4.01 m, centre off 0.24 m) | M ✓ 4/4<br>I ✗ 2/4 (4.00 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 2/4 (3.98 m, centre off 0.23 m) |
| ring_6_discs | centre disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (5.04 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 0/4 (5.02 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_6_discs | disc 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (4.00 m, centre off 0.24 m) | M ✓ 4/4<br>I ✗ 2/4 (3.99 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 1/4 (3.98 m, centre off 0.26 m) |
| ring_8_discs | centre disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (5.04 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 0/4 (5.02 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_8_discs | disc 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (4.00 m, centre off 0.24 m) | M ✓ 4/4<br>I ✗ 2/4 (4.00 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 2/4 (3.98 m, centre off 0.25 m) |
| extra_disc | extra disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) |
| extra_disc | no copy of it |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| missing_disc | empty place |  |  | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) |
| small_disc | small disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.94 m, centre off 0.26 m) | M ✓ 4/4<br>I ✗ 0/4 (3.93 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 0/4 (3.95 m, centre off 0.27 m) |
| small_disc | full disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.94 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 2/4 (3.93 m, centre off 0.22 m) | M ✓ 4/4<br>I ✗ 1/4 (3.96 m, centre off 0.24 m) |
| moved_disc | moved disc |  |  | M ✓ 4/4<br>I ✗ 0/4 (4.00 m, centre off 1.08 m) | M ✓ 4/4<br>I ✗ 0/4 (3.99 m, centre off 0.77 m) | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 1.22 m) |
| bit_ring | bit 0 = 1 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 2/4 (59% flattened) |
| bit_ring | bit 1 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (88% flattened) | M ✓ 4/4<br>I ✗ 0/4 (89% flattened) | M ✓ 4/4<br>I ✗ 0/4 (64% flattened) |
| bit_ring | bit 2 = 1 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✗ 3/4 (0% flattened)<br>I ✗ 2/4 (69% flattened) |
| bit_ring | bit 3 = 1 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (65% flattened) |
| bit_ring | bit 4 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (91% flattened) | M ✓ 4/4<br>I ✗ 0/4 (91% flattened) | M ✓ 4/4<br>I ✗ 0/4 (67% flattened) |
| bit_ring | bit 5 = 1 |  |  | M ✓ 4/4<br>I ✗ 3/4 (4% flattened) | M ✓ 4/4<br>I ✗ 3/4 (5% flattened) | M ✓ 4/4<br>I ✗ 3/4 (68% flattened) |
| bit_ring | bit 6 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (88% flattened) | M ✓ 4/4<br>I ✗ 0/4 (89% flattened) | M ✓ 4/4<br>I ✗ 0/4 (66% flattened) |
| bit_ring | bit 7 = 0 |  |  | M ✓ 4/4<br>I ✗ 0/4 (86% flattened) | M ✓ 4/4<br>I ✗ 0/4 (88% flattened) | M ✓ 4/4<br>I ✗ 0/4 (59% flattened) |
| hand_built_discs | disc 0 (3.46 m) |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.48 m, centre off 0.31 m) | M ✓ 4/4<br>I ✗ 1/4 (3.45 m, centre off 0.25 m) | M ✓ 4/4<br>I ✗ 2/4 (3.47 m, centre off 0.22 m) |
| hand_built_discs | disc 1 (3.45 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.48 m) | M ✓ 4/4<br>I ✗ 1/4 (3.45 m, centre off 0.47 m) | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.24 m) |
| hand_built_discs | disc 2 (3.67 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.41 m) | M ✓ 4/4<br>I ✗ 0/4 (3.45 m, centre off 0.04 m) | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.42 m) |
| hand_built_discs | disc 3 (3.54 m) |  |  | M ✓ 4/4<br>I ✗ 2/4 (3.48 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 0/4 (3.45 m, centre off 0.31 m) | M ✓ 4/4<br>I ✗ 1/4 (3.48 m, centre off 0.31 m) |
| hand_built_discs | disc 4 (3.25 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.37 m) | M ✓ 4/4<br>I ✗ 0/4 (3.45 m, centre off 0.37 m) | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.50 m) |
| hand_built_discs | disc 5 (3.57 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.62 m) | M ✓ 4/4<br>I ✗ 0/4 (3.45 m, centre off 0.88 m) | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.52 m) |
| hand_built_discs | disc 6 (3.37 m) |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.40 m) | M ✓ 4/4<br>I ✗ 3/4 (3.51 m, centre off 0.31 m) | M ✓ 4/4<br>I ✗ 1/4 (3.47 m, centre off 0.36 m) |
| hand_built_discs | disc 7 (3.49 m) |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.48 m, centre off 0.39 m) | M ✓ 4/4<br>I ✗ 0/4 (3.45 m, centre off 0.30 m) | M ✓ 4/4<br>I ✗ 3/4 (3.43 m, centre off 0.26 m) |
| out_of_round | outer ring 3% out of round |  |  | M ✗ 0/4 (0.01% out of round)<br>I ✗ 0/4 (1.04% out of round) | M ✗ 0/4 (0.02% out of round)<br>I ✗ 0/4 (0.03% out of round) | M ✗ 0/4 (0.04% out of round)<br>I ✗ 0/4 (0.02% out of round) |
| concentric_rings | ring 8 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | ring 12.9 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | ring 20.9 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | centre 3 m |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| close_rings | inner ring outer edge |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| close_rings | outer ring inner edge |  |  | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| thin_outer_ring | thin ring |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 1/4 (edge 0% seen) |
| spokes | spoke 0 midway |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| spokes | between spokes |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (30% flattened) |
| spokes_one_missing | missing spoke midway |  |  | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 1/4 (100% flattened) |
| pinwheel | arc inner |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| pinwheel | gap inner |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | star tip |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | between tips |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | standing centre |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | island 0 |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | between islands |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | petal tip |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | between petals |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (74% flattened) | M ✓ 4/4<br>I ✓ 4/4 |
| flower | standing centre |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| pictogram | first circle |  |  | M ✓ 4/4<br>I ✓ 4/4 | M ✗ 2/4 (58% flattened)<br>I ✗ 2/4 (59% flattened) | M ✗ 0/4 (56% flattened)<br>I ✗ 0/4 (56% flattened) |
| pictogram | bar |  |  | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

