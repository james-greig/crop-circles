| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | 0.6 | 0.00 | 0.10 | 0.01 | -0.0 | 49 of 51 |
| B | typical | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | 0.5 | 0.00 | 0.08 | 0.02 | -0.1 | 48 of 51 |
| B | hard | measured | 20 | 1.00 | 1.00 | 0.0 | 0.0 | 5.4 | 0.00 | 0.36 | 0.02 | 0.1 | 48 of 51 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| B | clean | measured | 20 | 28.6 | 21.1 | 15.0 (spokes, seed 1) | 0.0 | 214.0 |
| B | typical | measured | 20 | 5.5 | 0.4 | 5.5 (flower, seed 1) | 0.0 | 218.4 |
| B | hard | measured | 20 | 30.2 | 7.7 | 16.4 (close_rings, seed 1) | 317.8 | 227.8 |

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  | M ✓ | M ✓ | M ✓ |
| ring_5_discs | disc 0 |  |  | M ✓ | M ✓ | M ✓ |
| ring_6_discs | centre disc |  |  | M ✓ | M ✓ | M ✓ |
| ring_6_discs | disc 0 |  |  | M ✓ | M ✓ | M ✓ |
| ring_8_discs | centre disc |  |  | M ✓ | M ✓ | M ✓ |
| ring_8_discs | disc 0 |  |  | M ✓ | M ✓ | M ✓ |
| extra_disc | extra disc |  |  | M ✓ | M ✓ | M ✓ |
| extra_disc | no copy of it |  |  | M ✓ | M ✓ | M ✓ |
| missing_disc | empty place |  |  | M ✓ | M ✓ | M ✓ |
| small_disc | small disc |  |  | M ✓ | M ✓ | M ✓ |
| small_disc | full disc |  |  | M ✓ | M ✓ | M ✓ |
| moved_disc | moved disc |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 0 = 1 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 1 = 0 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 2 = 1 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 3 = 1 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 4 = 0 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 5 = 1 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 6 = 0 |  |  | M ✓ | M ✓ | M ✓ |
| bit_ring | bit 7 = 0 |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 0 (3.46 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 1 (3.45 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 2 (3.67 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 3 (3.54 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 4 (3.25 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 5 (3.57 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 6 (3.37 m) |  |  | M ✓ | M ✓ | M ✓ |
| hand_built_discs | disc 7 (3.49 m) |  |  | M ✓ | M ✓ | M ✓ |
| out_of_round | outer ring 3% out of round |  |  | M ✗ 0/1 (0.02% out of round) | M ✗ 0/1 (0.01% out of round) | M ✗ 0/1 (0.06% out of round) |
| concentric_rings | ring 8 m |  |  | M ✓ | M ✓ | M ✓ |
| concentric_rings | ring 12.9 m |  |  | M ✓ | M ✓ | M ✓ |
| concentric_rings | ring 20.9 m |  |  | M ✓ | M ✓ | M ✓ |
| concentric_rings | centre 3 m |  |  | M ✓ | M ✓ | M ✓ |
| close_rings | inner ring outer edge |  |  | M ✓ | M ✓ | M ✓ |
| close_rings | outer ring inner edge |  |  | M ✓ | M ✓ | M ✓ |
| thin_outer_ring | thin ring |  |  | M ✓ | M ✓ | M ✓ |
| spokes | spoke 0 midway |  |  | M ✓ | M ✓ | M ✓ |
| spokes | between spokes |  |  | M ✓ | M ✓ | M ✓ |
| spokes_one_missing | missing spoke midway |  |  | M ✓ | M ✓ | M ✓ |
| pinwheel | arc inner |  |  | M ✓ | M ✓ | M ✓ |
| pinwheel | gap inner |  |  | M ✓ | M ✓ | M ✓ |
| star | star tip |  |  | M ✓ | M ✓ | M ✓ |
| star | between tips |  |  | M ✓ | M ✓ | M ✓ |
| star | standing centre |  |  | M ✓ | M ✓ | M ✓ |
| standing_islands | island 0 |  |  | M ✓ | M ✓ | M ✓ |
| standing_islands | between islands |  |  | M ✓ | M ✓ | M ✓ |
| flower | petal tip |  |  | M ✓ | M ✓ | M ✓ |
| flower | between petals |  |  | M ✓ | M ✓ | M ✓ |
| flower | standing centre |  |  | M ✓ | M ✓ | M ✓ |
| pictogram | first circle |  |  | M ✓ | M ✗ 0/1 (57% flattened) | M ✗ 0/1 (55% flattened) |
| pictogram | bar |  |  | M ✗ 0/1 (0% flattened) | M ✗ 0/1 (0% flattened) | M ✗ 0/1 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

