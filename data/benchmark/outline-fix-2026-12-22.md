| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | -3.6 | 0.00 | 0.76 | 0.01 | 0.0 | 196 of 204 |
| A | clean | idealised | 68 | 1.00 | 1.00 | 0.0 | 0.0 | -3.0 | 0.05 | 0.55 | 0.01 | 0.0 | 112 of 172 |
| A | typical | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | -4.0 | 0.00 | 0.80 | 0.05 | 0.0 | 195 of 204 |
| A | typical | idealised | 70 | 1.00 | 1.00 | 0.0 | 0.0 | -3.4 | 0.07 | 1.18 | 0.05 | -0.0 | 112 of 178 |
| B | clean | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | -3.2 | 0.00 | 0.66 | 0.01 | -0.0 | 195 of 204 |
| B | clean | idealised | 71 | 1.00 | 1.00 | 0.0 | 0.0 | -2.6 | 0.10 | 0.57 | 0.01 | -0.0 | 86 of 178 |
| B | typical | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | -3.6 | 0.00 | 0.61 | 0.02 | -0.3 | 194 of 204 |
| B | typical | idealised | 72 | 1.00 | 0.93 | 0.0 | 0.0 | -1.2 | 0.10 | 0.64 | 0.01 | -0.3 | 88 of 180 |
| B | hard | measured | 80 | 1.00 | 1.00 | 0.0 | 0.0 | 3.1 | 0.07 | 0.68 | 0.03 | -0.6 | 184 of 204 |
| B | hard | idealised | 72 | 1.00 | 0.88 | 0.0 | 0.6 | -0.9 | 0.07 | 1.03 | 0.02 | -0.6 | 83 of 180 |

Medians over every run (designs and seeds). Probes passed are totals.

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| A | clean | 4 | 0.0 to 0.0 | 0.0 to 0.0 | -3.6 to -3.5 | 0.00 to 0.00 | 0.71 to 0.82 | 1.00 to 1.00 | 0.0 to 0.0 |
| A | typical | 4 | 0.0 to 0.0 | 0.2 to 3.4 | -4.3 to 5.2 | 0.00 to 0.05 | 0.74 to 0.86 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | clean | 4 | -0.2 to 0.2 | 0.0 to 0.2 | -3.4 to -3.0 | 0.00 to 0.00 | 0.55 to 0.79 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | typical | 4 | -0.5 to -0.0 | 0.2 to 0.6 | -4.2 to -2.6 | 0.00 to 0.00 | 0.33 to 0.77 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | hard | 4 | -1.0 to 1.2 | 0.6 to 0.8 | 2.4 to 4.7 | 0.07 to 0.07 | 0.54 to 1.13 | 1.00 to 1.00 | 16.9 to 19.4 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 1/4 (4.99 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 1/4 (4.96 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_5_discs | disc 0 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (3.96 m, centre off 0.44 m) | M ✓ 4/4<br>I ✗ 0/4 (3.97 m, centre off 0.20 m) | M ✓ 4/4<br>I ✗ 3/4 (4.00 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 1/4 (3.98 m, centre off 0.25 m) |
| ring_6_discs | centre disc | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 1/4 (5.00 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 1/4 (4.95 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_6_discs | disc 0 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (4.00 m, centre off 0.45 m) | M ✓ 4/4<br>I ✗ 0/4 (3.96 m, centre off 0.20 m) | M ✓ 4/4<br>I ✗ 3/4 (4.00 m, centre off 0.28 m) | M ✓ 4/4<br>I ✗ 2/4 (3.93 m, centre off 0.25 m) |
| ring_8_discs | centre disc | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 0/4 (5.00 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 0/4 (4.97 m, centre off 0.21 m) | M ✓ 4/4<br>I ✓ 4/4 |
| ring_8_discs | disc 0 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 0.25 m) | M ✓ 4/4<br>I ✗ 2/4 (3.96 m, centre off 0.23 m) | M ✗ 3/4 (3.90 m, centre off 0.03 m)<br>I ✗ 1/4 (3.95 m, centre off 0.24 m) |
| extra_disc | extra disc | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) | M ✓ 4/4<br>I ✗ 0/4 (0% flattened) |
| extra_disc | no copy of it | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| missing_disc | empty place | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) |
| small_disc | small disc | M ✓ 4/4<br>I ✗ 0/4 (3.94 m, centre off 0.17 m) | M ✓ 4/4<br>I ✗ 0/4 (3.92 m, centre off 0.17 m) | M ✓ 4/4<br>I ✗ 0/4 (3.92 m, centre off 0.20 m) | M ✓ 4/4<br>I ✗ 0/4 (3.93 m, centre off 0.17 m) | M ✓ 4/4<br>I ✗ 0/4 (3.92 m, centre off 0.26 m) |
| small_disc | full disc | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (3.90 m, centre off 0.21 m) | M ✓ 4/4<br>I ✗ 1/4 (3.92 m, centre off 0.23 m) | M ✓ 4/4<br>I ✗ 3/4 (3.97 m, centre off 0.33 m) | M ✓ 4/4<br>I ✗ 1/4 (3.92 m, centre off 0.24 m) |
| moved_disc | moved disc | M ✓ 4/4<br>I ✗ 0/4 (3.99 m, centre off 1.11 m) | M ✓ 4/4<br>I ✗ 0/4 (3.95 m, centre off 1.14 m) | M ✓ 4/4<br>I ✗ 0/4 (3.98 m, centre off 0.94 m) | M ✓ 4/4<br>I ✗ 0/4 (3.99 m, centre off 0.78 m) | M ✗ 3/4 (3.90 m, centre off 0.01 m)<br>I ✗ 0/4 (3.94 m, centre off 1.12 m) |
| bit_ring | bit 0 = 1 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (3% flattened) | M ✓ 4/4<br>I ✗ 3/4 (16% flattened) | M ✓ 4/4<br>I ✗ 2/4 (67% flattened) |
| bit_ring | bit 1 = 0 | M ✓ 4/4<br>I ✗ 0/4 (97% flattened) | M ✓ 4/4<br>I ✗ 0/4 (99% flattened) | M ✓ 4/4<br>I ✗ 1/4 (83% flattened) | M ✓ 4/4<br>I ✗ 0/4 (89% flattened) | M ✓ 4/4<br>I ✗ 0/4 (69% flattened) |
| bit_ring | bit 2 = 1 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (79% flattened) | M ✓ 4/4<br>I ✗ 2/4 (71% flattened) |
| bit_ring | bit 3 = 1 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (76% flattened) | M ✓ 4/4<br>I ✗ 2/4 (69% flattened) |
| bit_ring | bit 4 = 0 | M ✓ 4/4<br>I ✗ 0/4 (97% flattened) | M ✓ 4/4<br>I ✗ 0/4 (98% flattened) | M ✓ 4/4<br>I ✗ 0/4 (89% flattened) | M ✓ 4/4<br>I ✗ 0/4 (94% flattened) | M ✗ 2/4 (27% flattened)<br>I ✗ 0/4 (70% flattened) |
| bit_ring | bit 5 = 1 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (8% flattened) | M ✓ 4/4<br>I ✗ 3/4 (75% flattened) | M ✓ 4/4<br>I ✗ 2/4 (66% flattened) |
| bit_ring | bit 6 = 0 | M ✓ 4/4<br>I ✗ 0/4 (97% flattened) | M ✓ 4/4<br>I ✗ 0/4 (97% flattened) | M ✓ 4/4<br>I ✗ 0/4 (83% flattened) | M ✓ 4/4<br>I ✗ 0/4 (91% flattened) | M ✓ 4/4<br>I ✗ 1/4 (22% flattened) |
| bit_ring | bit 7 = 0 | M ✓ 4/4<br>I ✗ 0/4 (97% flattened) | M ✓ 4/4<br>I ✗ 0/4 (95% flattened) | M ✓ 4/4<br>I ✗ 0/4 (81% flattened) | M ✓ 4/4<br>I ✗ 0/4 (89% flattened) | M ✓ 4/4<br>I ✗ 0/4 (68% flattened) |
| hand_built_discs | disc 0 (3.46 m) | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 2/4 (3.42 m, centre off 0.27 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.23 m) |
| hand_built_discs | disc 1 (3.45 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.44 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.42 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.47 m) | M ✓ 4/4<br>I ✗ 0/4 (3.49 m, centre off 0.49 m) | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.24 m) |
| hand_built_discs | disc 2 (3.67 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.33 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.34 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.41 m) | M ✓ 4/4<br>I ✗ 0/4 (3.44 m, centre off 0.17 m) | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.42 m) |
| hand_built_discs | disc 3 (3.54 m) | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (3.43 m, centre off 0.13 m) | M ✓ 4/4<br>I ✗ 1/4 (3.44 m, centre off 0.13 m) | M ✓ 4/4<br>I ✗ 0/4 (3.51 m, centre off 0.33 m) | M ✓ 4/4<br>I ✗ 1/4 (3.48 m, centre off 0.30 m) |
| hand_built_discs | disc 4 (3.25 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.35 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.33 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.35 m) | M ✓ 4/4<br>I ✗ 0/4 (3.48 m, centre off 0.41 m) | M ✓ 4/4<br>I ✗ 0/4 (3.47 m, centre off 0.49 m) |
| hand_built_discs | disc 5 (3.57 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.66 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.68 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.64 m) | M ✓ 4/4<br>I ✗ 0/4 (3.55 m, centre off 0.51 m) | M ✗ 3/4 (3.65 m, centre off 0.23 m)<br>I ✗ 0/4 (3.46 m, centre off 0.53 m) |
| hand_built_discs | disc 6 (3.37 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.37 m) | M ✓ 4/4<br>I ✗ 0/4 (3.46 m, centre off 0.38 m) | M ✓ 4/4<br>I ✗ 1/4 (3.46 m, centre off 0.41 m) | M ✓ 4/4<br>I ✗ 2/4 (3.49 m, centre off 0.22 m) | M ✗ 3/4 (3.26 m, centre off 0.10 m)<br>I ✗ 1/4 (3.46 m, centre off 0.35 m) |
| hand_built_discs | disc 7 (3.49 m) | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 3/4 (3.44 m, centre off 0.30 m) | M ✓ 4/4<br>I ✗ 1/4 (3.42 m, centre off 0.37 m) | M ✗ 3/4 (3.30 m, centre off 0.33 m)<br>I ✗ 2/4 (3.48 m, centre off 0.29 m) |
| out_of_round | outer ring 3% out of round | M ✗ 0/4 (0.01% out of round)<br>I ✗ 0/4 (1.04% out of round) | M ✗ 1/4 (0.02% out of round)<br>I ✗ 0/4 (0.88% out of round) | M ✗ 0/4 (0.01% out of round)<br>I ✗ 0/4 (0.09% out of round) | M ✗ 0/4 (0.01% out of round)<br>I ✗ 0/4 (0.49% out of round) | M ✗ 0/4 (0.06% out of round)<br>I ✗ 0/4 (0.91% out of round) |
| concentric_rings | ring 8 m | M ✓ 4/4 | M ✗ 3/4 (8.13 m, centre off 0.06 m)<br>I ✓ | M ✓ 4/4 | M ✓ 4/4 | M ✗ 3/4 (8.13 m, centre off 0.09 m) |
| concentric_rings | ring 12.9 m | M ✓ 4/4 | M ✓ 4/4<br>I ✓ | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | ring 20.9 m | M ✓ 4/4 | M ✓ 4/4<br>I ✓ | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| concentric_rings | centre 3 m | M ✓ 4/4 | M ✓ 4/4<br>I ✓ | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| close_rings | inner ring outer edge | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| close_rings | outer ring inner edge | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 | M ✓ 4/4 |
| thin_outer_ring | thin ring | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✗ 1/4 (edge 0% seen) |
| spokes | spoke 0 midway | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| spokes | between spokes | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| spokes_one_missing | missing spoke midway | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) | M ✓ 4/4<br>I ✗ 0/4 (100% flattened) |
| pinwheel | arc inner | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| pinwheel | gap inner | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | star tip | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | between tips | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| star | standing centre | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | island 0 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| standing_islands | between islands | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | petal tip | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | between petals | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✗ 3/4 (62% flattened)<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| flower | standing centre | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 | M ✓ 4/4<br>I ✓ 4/4 |
| pictogram | first circle | M ✗ 0/4 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/1 (0% flattened) | M ✓ 4/4<br>I ✓ 3/3 | M ✗ 2/4 (62% flattened)<br>I ✗ 2/4 (64% flattened) | M ✗ 0/4 (59% flattened)<br>I ✗ 0/4 (62% flattened) |
| pictogram | bar | M ✓ 4/4 | M ✗ 3/4 (0% flattened)<br>I ✗ 0/1 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/3 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) | M ✗ 0/4 (0% flattened)<br>I ✗ 0/4 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

