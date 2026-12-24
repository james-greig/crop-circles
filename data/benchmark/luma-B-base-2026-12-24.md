| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | hard | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | 4.8 | 0.00 | 0.30 | 0.02 | -0.6 | 191 of 204 |
| B | hard | idealised | 72 | 1.00 | 0.88 | 0.0 | 1.9 | 1.1 | 0.07 | 0.53 | 0.02 | -0.6 | 94 of 180 |

Medians over every run (designs and seeds). Probes passed are totals.

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| B | hard | 4 | -1.0 to -0.3 | 0.4 to 0.8 | 2.9 to 6.3 | 0.00 to 0.00 | 0.22 to 0.41 | 1.00 to 1.00 | 14.9 to 19.3 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| ring_5_discs | disc 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.98 m, centre off 0.29 m) |
| ring_6_discs | centre disc |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| ring_6_discs | disc 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 2/4 (3.99 m, centre off 0.21 m) |
| ring_8_discs | centre disc |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| ring_8_discs | disc 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 2/4 (3.99 m, centre off 0.21 m) |
| extra_disc | extra disc |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) |
| extra_disc | no copy of it |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| missing_disc | empty place |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) |
| small_disc | small disc |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.95 m, centre off 0.22 m) |
| small_disc | full disc |  |  |  |  | M ✓ 4/4<br>I ✗ 1/4 (3.95 m, centre off 0.23 m) |
| moved_disc | moved disc |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 1.16 m) |
| bit_ring | bit 0 = 1 |  |  |  |  | M ✓ 4/4<br>I ✗ 3/4 (78% flattened) |
| bit_ring | bit 1 = 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (64% flattened) |
| bit_ring | bit 2 = 1 |  |  |  |  | M ✗ 3/4 (0% flattened)<br>I ✗ 1/4 (66% flattened) |
| bit_ring | bit 3 = 1 |  |  |  |  | M ✓ 4/4<br>I ✗ 2/4 (68% flattened) |
| bit_ring | bit 4 = 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (76% flattened) |
| bit_ring | bit 5 = 1 |  |  |  |  | M ✓ 4/4<br>I ✗ 3/4 (68% flattened) |
| bit_ring | bit 6 = 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (68% flattened) |
| bit_ring | bit 7 = 0 |  |  |  |  | M ✓ 4/4<br>I ✗ 1/4 (60% flattened) |
| hand_built_discs | disc 0 (3.46 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.44 m, centre off 0.23 m) |
| hand_built_discs | disc 1 (3.45 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.23 m) |
| hand_built_discs | disc 2 (3.67 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.39 m) |
| hand_built_discs | disc 3 (3.54 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 1/4 (3.48 m, centre off 0.33 m) |
| hand_built_discs | disc 4 (3.25 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.51 m) |
| hand_built_discs | disc 5 (3.57 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.50 m) |
| hand_built_discs | disc 6 (3.37 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 1/4 (3.47 m, centre off 0.34 m) |
| hand_built_discs | disc 7 (3.49 m) |  |  |  |  | M ✓ 4/4<br>I ✗ 3/4 (3.43 m, centre off 0.27 m) |
| out_of_round | outer ring 3% out of round |  |  |  |  | M ✗ 0/4 (0.05% out of round)<br>I ✗ 0/4 (0.10% out of round) |
| concentric_rings | ring 8 m |  |  |  |  | M ✓ 4/4 |
| concentric_rings | ring 12.9 m |  |  |  |  | M ✓ 4/4 |
| concentric_rings | ring 20.9 m |  |  |  |  | M ✓ 4/4 |
| concentric_rings | centre 3 m |  |  |  |  | M ✓ 4/4 |
| close_rings | inner ring outer edge |  |  |  |  | M ✓ 4/4 |
| close_rings | outer ring inner edge |  |  |  |  | M ✓ 4/4 |
| thin_outer_ring | thin ring |  |  |  |  | M ✓ 4/4<br>I ✗ 2/4 (edge 0% seen) |
| spokes | spoke 0 midway |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| spokes | between spokes |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| spokes_one_missing | missing spoke midway |  |  |  |  | M ✓ 4/4<br>I ✗ 2/4 (100% flattened) |
| pinwheel | arc inner |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| pinwheel | gap inner |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| star | star tip |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| star | between tips |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| star | standing centre |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | island 0 |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | between islands |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| flower | petal tip |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| flower | between petals |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| flower | standing centre |  |  |  |  | M ✓ 4/4<br>I ✓ 4/4 |
| pictogram | first circle |  |  |  |  | M ✗ 0/4 (56% flattened)<br>I ✗ 0/4 (56% flattened) |
| pictogram | bar |  |  |  |  | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

