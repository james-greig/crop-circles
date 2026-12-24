| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 1.2 | 0.00 | 0.24 | 0.00 | 0.0 | 98 of 102 |
| A | clean | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | 0.7 | 0.05 | 0.19 | 0.01 | 0.0 | 58 of 90 |
| A | typical | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.4 | 0.00 | 0.18 | 0.04 | 0.0 | 96 of 102 |
| A | typical | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | -1.5 | 0.05 | 0.56 | 0.05 | -0.0 | 56 of 90 |
| B | clean | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.6 | 0.00 | 0.09 | 0.01 | 0.0 | 98 of 102 |
| B | clean | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | 0.5 | 0.10 | 0.09 | 0.01 | 0.0 | 44 of 90 |
| B | typical | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.4 | 0.00 | 0.06 | 0.01 | 0.1 | 97 of 102 |
| B | typical | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | 0.9 | 0.10 | 0.24 | 0.01 | 0.1 | 44 of 90 |
| B | hard | measured | 120 | 1.00 | 1.00 | 0.0 | 0.0 | 4.3 | 0.00 | 0.28 | 0.02 | 0.0 | 284 of 306 |
| B | hard | idealised | 106 | 1.00 | 0.88 | 0.0 | 2.9 | 2.0 | 0.07 | 0.79 | 0.02 | 0.0 | 143 of 265 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 40 | 0.0 | 0.0 | 0 | 0.0 | 371.2 |
| A | clean | idealised | 36 | 206.5 | 11.3 | 50.2 (missing_disc, seed 1) | 0.0 | 378.2 |
| A | typical | measured | 40 | 0.4 | 0.0 | 0.4 (star, seed 2) | 0.0 | 439.3 |
| A | typical | idealised | 36 | 205.0 | 10.9 | 49.9 (missing_disc, seed 2) | 0.0 | 451.4 |
| B | clean | measured | 40 | 13.2 | 9.1 | 6.6 (spokes_one_missing, seed 1) | 0.0 | 385.0 |
| B | clean | idealised | 36 | 200.9 | 11.0 | 49.6 (missing_disc, seed 2) | 0.0 | 383.1 |
| B | typical | measured | 40 | 0.0 | 0.0 | 0 | 0.0 | 389.6 |
| B | typical | idealised | 36 | 653.5 | 62.1 | 90.2 (ring_5_discs, seed 1) | 0.0 | 409.1 |
| B | hard | measured | 120 | 486.7 | 127.6 | 40.5 (small_disc, seed 9) | 1750.0 | 1690.6 |
| B | hard | idealised | 106 | 3297.6 | 160.0 | 182.1 (spokes_one_missing, seed 10) | 146.2 | 1406.0 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| A | clean | 2 | 0.0 to 0.0 | 0.0 to 0.0 | 1.1 to 1.2 | 0.00 to 0.00 | 0.24 to 0.24 | 1.00 to 1.00 | 0.0 to 0.0 |
| A | typical | 2 | 0.0 to 0.0 | 0.2 to 0.3 | 0.3 to 0.4 | 0.00 to 0.00 | 0.12 to 0.20 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | clean | 2 | -0.0 to 0.0 | 0.0 to 0.0 | 0.6 to 0.7 | 0.00 to 0.00 | 0.09 to 0.11 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | typical | 2 | -0.1 to 0.1 | 0.2 to 0.3 | 0.4 to 0.5 | 0.00 to 0.00 | 0.04 to 0.10 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | hard | 6 | -0.3 to 0.1 | 0.4 to 0.8 | 2.5 to 9.3 | 0.00 to 0.00 | 0.20 to 0.35 | 1.00 to 1.00 | 15.0 to 19.2 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (5.03 m, centre off 0.20 m) | M ✓ 2/2<br>I ✗ 0/2 (5.02 m, centre off 0.21 m) | M ✓ 6/6<br>I ✓ 6/6 |
| ring_5_discs | disc 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 0.23 m) | M ✓ 2/2<br>I ✗ 1/2 (4.01 m, centre off 0.23 m) | M ✓ 6/6<br>I ✗ 4/6 (4.00 m, centre off 0.20 m) |
| ring_6_discs | centre disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (5.04 m, centre off 0.20 m) | M ✓ 2/2<br>I ✗ 0/2 (5.03 m, centre off 0.21 m) | M ✓ 6/6<br>I ✓ 6/6 |
| ring_6_discs | disc 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 0.24 m) | M ✓ 2/2<br>I ✗ 1/2 (3.99 m, centre off 0.22 m) | M ✓ 6/6<br>I ✗ 4/6 (4.00 m, centre off 0.21 m) |
| ring_8_discs | centre disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (5.03 m, centre off 0.20 m) | M ✓ 2/2<br>I ✗ 0/2 (5.02 m, centre off 0.21 m) | M ✓ 6/6<br>I ✓ 6/6 |
| ring_8_discs | disc 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (4.00 m, centre off 0.24 m) | M ✓ 2/2<br>I ✗ 1/2 (4.00 m, centre off 0.23 m) | M ✓ 6/6<br>I ✗ 4/6 (4.00 m, centre off 0.20 m) |
| extra_disc | extra disc | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 6/6<br>I ✗ 0/6 (0% flattened) |
| extra_disc | no copy of it | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| missing_disc | empty place | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 6/6<br>I ✗ 0/6 (100% flattened) |
| small_disc | small disc | M ✓ 2/2<br>I ✗ 0/2 (3.97 m, centre off 0.17 m) | M ✓ 2/2<br>I ✗ 0/2 (3.95 m, centre off 0.17 m) | M ✓ 2/2<br>I ✗ 0/2 (3.94 m, centre off 0.25 m) | M ✓ 2/2<br>I ✗ 0/2 (3.93 m, centre off 0.22 m) | M ✓ 6/6<br>I ✗ 0/6 (3.95 m, centre off 0.24 m) |
| small_disc | full disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (3.95 m, centre off 0.23 m) | M ✓ 2/2<br>I ✗ 1/2 (3.94 m, centre off 0.21 m) | M ✓ 6/6<br>I ✗ 3/6 (3.95 m, centre off 0.24 m) |
| moved_disc | moved disc | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 1.11 m) | M ✓ 2/2<br>I ✗ 0/2 (3.98 m, centre off 1.13 m) | M ✓ 2/2<br>I ✗ 0/2 (4.00 m, centre off 1.08 m) | M ✓ 2/2<br>I ✗ 0/2 (3.99 m, centre off 0.78 m) | M ✓ 6/6<br>I ✗ 0/6 (3.98 m, centre off 1.16 m) |
| bit_ring | bit 0 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✗ 4/6 (66% flattened) |
| bit_ring | bit 1 = 0 | M ✓ 2/2<br>I ✗ 0/2 (99% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (88% flattened) | M ✓ 2/2<br>I ✗ 0/2 (91% flattened) | M ✓ 6/6<br>I ✗ 1/6 (68% flattened) |
| bit_ring | bit 2 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 5/6 (0% flattened)<br>I ✗ 4/6 (71% flattened) |
| bit_ring | bit 3 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✗ 4/6 (72% flattened) |
| bit_ring | bit 4 = 0 | M ✓ 2/2<br>I ✗ 0/2 (99% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (94% flattened) | M ✓ 2/2<br>I ✗ 0/2 (91% flattened) | M ✓ 6/6<br>I ✗ 0/6 (71% flattened) |
| bit_ring | bit 5 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✗ 4/6 (72% flattened) |
| bit_ring | bit 6 = 0 | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (99% flattened) | M ✓ 2/2<br>I ✗ 0/2 (89% flattened) | M ✓ 2/2<br>I ✗ 0/2 (89% flattened) | M ✓ 6/6<br>I ✗ 0/6 (71% flattened) |
| bit_ring | bit 7 = 0 | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (98% flattened) | M ✓ 2/2<br>I ✗ 0/2 (87% flattened) | M ✓ 2/2<br>I ✗ 0/2 (89% flattened) | M ✓ 6/6<br>I ✗ 1/6 (69% flattened) |
| hand_built_discs | disc 0 (3.46 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (3.45 m, centre off 0.26 m) | M ✓ 6/6<br>I ✗ 4/6 (3.44 m, centre off 0.24 m) |
| hand_built_discs | disc 1 (3.45 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.43 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.43 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.48 m) | M ✓ 2/2<br>I ✗ 0/2 (3.44 m, centre off 0.46 m) | M ✗ 5/6 (3.30 m, centre off 0.06 m)<br>I ✗ 0/6 (3.48 m, centre off 0.22 m) |
| hand_built_discs | disc 2 (3.67 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.34 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.34 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.40 m) | M ✓ 2/2<br>I ✗ 0/2 (3.45 m, centre off 0.05 m) | M ✓ 6/6<br>I ✗ 0/6 (3.48 m, centre off 0.39 m) |
| hand_built_discs | disc 3 (3.54 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (3.44 m, centre off 0.30 m) | M ✓ 6/6<br>I ✗ 3/6 (3.48 m, centre off 0.32 m) |
| hand_built_discs | disc 4 (3.25 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.34 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.32 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.37 m) | M ✓ 2/2<br>I ✗ 0/2 (3.45 m, centre off 0.35 m) | M ✓ 6/6<br>I ✗ 0/6 (3.48 m, centre off 0.50 m) |
| hand_built_discs | disc 5 (3.57 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.67 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.68 m) | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.61 m) | M ✓ 2/2<br>I ✗ 0/2 (3.44 m, centre off 0.89 m) | M ✓ 6/6<br>I ✗ 0/6 (3.47 m, centre off 0.52 m) |
| hand_built_discs | disc 6 (3.37 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.36 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.38 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.40 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✗ 1/6 (3.48 m, centre off 0.34 m) |
| hand_built_discs | disc 7 (3.49 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (3.44 m, centre off 0.30 m) | M ✓ 6/6<br>I ✗ 5/6 (3.43 m, centre off 0.27 m) |
| out_of_round | outer ring 3% out of round | M ✗ 0/2 (0.01% out of round)<br>I ✗ 0/2 (1.02% out of round) | M ✗ 0/2 (0.01% out of round)<br>I ✗ 0/2 (0.98% out of round) | M ✗ 0/2 (0.02% out of round)<br>I ✗ 0/2 (1.07% out of round) | M ✗ 0/2 (0.03% out of round)<br>I ✗ 0/2 (0.05% out of round) | M ✗ 0/6 (0.06% out of round)<br>I ✗ 0/6 (0.18% out of round) |
| concentric_rings | ring 8 m | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 6/6 |
| concentric_rings | ring 12.9 m | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 6/6 |
| concentric_rings | ring 20.9 m | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 6/6 |
| concentric_rings | centre 3 m | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 6/6 |
| close_rings | inner ring outer edge | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 6/6 |
| close_rings | outer ring inner edge | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 6/6 |
| thin_outer_ring | thin ring | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| spokes | spoke 0 midway | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| spokes | between spokes | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| spokes_one_missing | missing spoke midway | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 6/6<br>I ✗ 0/6 (100% flattened) |
| pinwheel | arc inner | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 5/6 (0% flattened)<br>I ✓ 6/6 |
| pinwheel | gap inner | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| star | star tip | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| star | between tips | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| star | standing centre | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 6/6 |
| standing_islands | island 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 5/5 |
| standing_islands | between islands | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 5/6 (0% flattened)<br>I ✓ 5/5 |
| flower | petal tip | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 5/5 |
| flower | between petals | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 5/5 |
| flower | standing centre | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 6/6<br>I ✓ 5/5 |
| pictogram | first circle | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 0/2 (58% flattened)<br>I ✗ 0/2 (59% flattened) | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 1/2 (59% flattened)<br>I ✗ 1/2 (59% flattened) | M ✗ 0/6 (57% flattened)<br>I ✗ 0/6 (57% flattened) |
| pictogram | bar | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/6 (0% flattened)<br>I ✗ 0/6 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

