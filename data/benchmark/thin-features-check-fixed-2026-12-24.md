| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.7 | 0.00 | 0.24 | 0.01 | 0.0 | 98 of 102 |
| A | clean | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | 0.2 | 0.05 | 0.20 | 0.01 | 0.0 | 57 of 90 |
| A | typical | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.2 | 0.00 | 0.21 | 0.05 | 0.0 | 97 of 102 |
| A | typical | idealised | 37 | 1.00 | 1.00 | 0.0 | 0.0 | -0.9 | 0.05 | 0.40 | 0.04 | 0.0 | 58 of 94 |
| B | clean | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.3 | 0.00 | 0.10 | 0.01 | -0.1 | 98 of 102 |
| B | clean | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | 0.2 | 0.10 | 0.08 | 0.01 | -0.1 | 44 of 90 |
| B | typical | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 0.4 | 0.00 | 0.06 | 0.01 | -0.2 | 98 of 102 |
| B | typical | idealised | 36 | 1.00 | 1.00 | 0.0 | 0.0 | 1.0 | 0.11 | 0.10 | 0.01 | -0.2 | 37 of 90 |
| B | hard | measured | 40 | 1.00 | 1.00 | 0.0 | 0.0 | 3.8 | 0.07 | 0.30 | 0.03 | -0.7 | 93 of 102 |
| B | hard | idealised | 35 | 1.00 | 1.00 | 0.0 | 0.0 | 0.0 | 0.07 | 0.73 | 0.02 | -0.7 | 50 of 88 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 40 | 0.0 | 0.0 | 0 | 0.0 | 391.6 |
| A | clean | idealised | 36 | 204.6 | 3.6 | 50.1 (missing_disc, seed 6) | 0.0 | 378.9 |
| A | typical | measured | 40 | 17.8 | 1.0 | 5.2 (ring_6_discs, seed 5) | 0.0 | 523.4 |
| A | typical | idealised | 37 | 420.0 | 13.0 | 50.1 (missing_disc, seed 6) | 0.0 | 626.1 |
| B | clean | measured | 40 | 0.8 | 0.0 | 0.8 (flower, seed 6) | 0.0 | 380.5 |
| B | clean | idealised | 36 | 197.5 | 3.4 | 49.4 (missing_disc, seed 5) | 0.0 | 382.4 |
| B | typical | measured | 40 | 1.4 | 0.0 | 1.1 (flower, seed 6) | 0.0 | 350.4 |
| B | typical | idealised | 36 | 321.7 | 28.7 | 52.6 (missing_disc, seed 5) | 0.0 | 382.7 |
| B | hard | measured | 40 | 45.3 | 6.5 | 10.2 (flower, seed 5) | 568.7 | 638.8 |
| B | hard | idealised | 35 | 472.5 | 27.3 | 73.6 (missing_disc, seed 6) | 47.1 | 266.1 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| A | clean | 2 | 0.0 to 0.0 | 0.0 to 0.0 | 0.3 to 1.0 | 0.00 to 0.00 | 0.19 to 0.24 | 1.00 to 1.00 | 0.0 to 0.0 |
| A | typical | 2 | 0.0 to 0.0 | 0.3 to 3.5 | 0.2 to 2.6 | 0.00 to 0.05 | 0.15 to 0.23 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | clean | 2 | -0.1 to -0.1 | 0.0 to 0.0 | -0.1 to 0.6 | 0.00 to 0.00 | 0.10 to 0.10 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | typical | 2 | -0.4 to -0.1 | 0.0 to 0.2 | 0.4 to 0.5 | 0.00 to 0.00 | 0.04 to 0.08 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | hard | 2 | -0.8 to -0.2 | 1.1 to 1.2 | 3.6 to 4.3 | 0.07 to 0.07 | 0.28 to 0.29 | 1.00 to 1.00 | 16.2 to 16.2 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (5.02 m, centre off 0.21 m) | M ✓ 2/2<br>I ✗ 0/2 (5.03 m, centre off 0.21 m) | M ✓ 2/2<br>I ✓ 2/2 |
| ring_5_discs | disc 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (4.00 m, centre off 0.39 m) | M ✓ 2/2<br>I ✗ 1/2 (4.00 m, centre off 0.25 m) | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 0.22 m) | M ✗ 1/2 (edge 44% seen)<br>I ✓ 2/2 |
| ring_6_discs | centre disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (5.02 m, centre off 0.21 m) | M ✓ 2/2<br>I ✗ 0/2 (5.02 m, centre off 0.21 m) | M ✓ 2/2<br>I ✓ 2/2 |
| ring_6_discs | disc 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (4.03 m, centre off 0.44 m) | M ✓ 2/2<br>I ✗ 1/2 (4.00 m, centre off 0.25 m) | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 0.22 m) | M ✓ 2/2<br>I ✗ 1/2 (3.98 m, centre off 0.20 m) |
| ring_8_discs | centre disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (5.02 m, centre off 0.21 m) | M ✓ 2/2<br>I ✗ 0/2 (5.03 m, centre off 0.21 m) | M ✓ 2/2<br>I ✓ 2/2 |
| ring_8_discs | disc 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (4.00 m, centre off 0.24 m) | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 0.22 m) | M ✗ 1/2 (edge 49% seen)<br>I ✓ 2/2 |
| extra_disc | extra disc | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) | M ✓ 2/2<br>I ✗ 0/2 (0% flattened) |
| extra_disc | no copy of it | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| missing_disc | empty place | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) |
| small_disc | small disc | M ✓ 2/2<br>I ✗ 0/2 (3.96 m, centre off 0.17 m) | M ✓ 2/2<br>I ✗ 0/2 (3.94 m, centre off 0.45 m) | M ✓ 2/2<br>I ✗ 0/2 (3.94 m, centre off 0.25 m) | M ✓ 2/2<br>I ✗ 0/2 (3.94 m, centre off 0.28 m) | M ✓ 2/2<br>I ✗ 0/2 (3.93 m, centre off 0.03 m) |
| small_disc | full disc | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (3.95 m, centre off 0.24 m) | M ✓ 2/2<br>I ✗ 0/2 (3.94 m, centre off 0.27 m) | M ✓ 2/2<br>I ✓ 2/2 |
| moved_disc | moved disc | M ✓ 2/2<br>I ✗ 0/2 (4.00 m, centre off 1.11 m) | M ✓ 2/2<br>I ✗ 0/2 (4.01 m, centre off 1.38 m) | M ✓ 2/2<br>I ✗ 0/2 (4.00 m, centre off 1.07 m) | M ✓ 2/2<br>I ✗ 0/2 (4.02 m, centre off 0.93 m) | M ✓ 2/2<br>I ✗ 0/2 (3.95 m, centre off 0.85 m) |
| bit_ring | bit 0 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 1/2 (51% flattened)<br>I ✗ 1/2 (71% flattened) |
| bit_ring | bit 1 = 0 | M ✓ 2/2<br>I ✗ 0/2 (99% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (90% flattened) | M ✓ 2/2<br>I ✗ 0/2 (87% flattened) | M ✓ 2/2<br>I ✗ 1/2 (73% flattened) |
| bit_ring | bit 2 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (70% flattened) |
| bit_ring | bit 3 = 1 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (67% flattened) |
| bit_ring | bit 4 = 0 | M ✓ 2/2<br>I ✗ 0/2 (80% flattened) | M ✓ 2/2<br>I ✗ 0/2 (82% flattened) | M ✓ 2/2<br>I ✗ 1/2 (89% flattened) | M ✓ 2/2<br>I ✗ 0/2 (85% flattened) | M ✓ 2/2<br>I ✗ 0/2 (61% flattened) |
| bit_ring | bit 5 = 1 | M ✓ 2/2<br>I ✗ 1/2 (79% flattened) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (4% flattened) | M ✓ 2/2<br>I ✗ 1/2 (5% flattened) | M ✓ 2/2<br>I ✗ 1/2 (68% flattened) |
| bit_ring | bit 6 = 0 | M ✓ 2/2<br>I ✗ 0/2 (99% flattened) | M ✓ 2/2<br>I ✗ 0/2 (88% flattened) | M ✓ 2/2<br>I ✗ 0/2 (88% flattened) | M ✓ 2/2<br>I ✗ 0/2 (89% flattened) | M ✓ 2/2<br>I ✗ 0/2 (72% flattened) |
| bit_ring | bit 7 = 0 | M ✓ 2/2<br>I ✗ 0/2 (84% flattened) | M ✓ 2/2<br>I ✗ 0/2 (96% flattened) | M ✓ 2/2<br>I ✗ 0/2 (83% flattened) | M ✓ 2/2<br>I ✗ 0/2 (89% flattened) | M ✓ 2/2<br>I ✗ 0/2 (71% flattened) |
| hand_built_discs | disc 0 (3.46 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.26 m) | M ✓ 2/2<br>I ✗ 1/2 (3.44 m, centre off 0.32 m) |
| hand_built_discs | disc 1 (3.45 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.43 m) | M ✓ 2/2<br>I ✗ 0/2 (3.66 m, centre off 0.49 m) | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.32 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.22 m) | M ✗ 1/2 (edge 38% seen)<br>I ✗ 0/2 (3.43 m, centre off 0.33 m) |
| hand_built_discs | disc 2 (3.67 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.34 m) | M ✓ 2/2<br>I ✗ 0/2 (3.51 m, centre off 0.13 m) | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.41 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.41 m) | M ✓ 2/2<br>I ✗ 0/2 (3.43 m, centre off 0.30 m) |
| hand_built_discs | disc 3 (3.54 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 1/2 (3.49 m, centre off 0.29 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.43 m) | M ✓ 2/2<br>I ✗ 1/2 (3.43 m, centre off 0.44 m) |
| hand_built_discs | disc 4 (3.25 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.34 m) | M ✓ 2/2<br>I ✗ 0/2 (3.51 m, centre off 0.33 m) | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.56 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.60 m) | M ✓ 2/2<br>I ✗ 0/2 (3.43 m, centre off 0.57 m) |
| hand_built_discs | disc 5 (3.57 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.67 m) | M ✓ 2/2<br>I ✗ 0/2 (3.66 m, centre off 0.60 m) | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.41 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.48 m) | M ✓ 2/2<br>I ✗ 0/2 (3.43 m, centre off 0.74 m) |
| hand_built_discs | disc 6 (3.37 m) | M ✓ 2/2<br>I ✗ 0/2 (3.48 m, centre off 0.36 m) | M ✓ 2/2<br>I ✗ 0/2 (3.52 m, centre off 0.51 m) | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.41 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.24 m) | M ✓ 2/2<br>I ✗ 1/2 (3.44 m, centre off 0.42 m) |
| hand_built_discs | disc 7 (3.49 m) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✗ 0/2 (3.49 m, centre off 0.21 m) | M ✓ 2/2<br>I ✗ 0/2 (3.50 m, centre off 0.28 m) | M ✓ 2/2<br>I ✗ 1/2 (3.44 m, centre off 0.30 m) |
| out_of_round | outer ring 3% out of round | M ✗ 0/2 (0.02% out of round)<br>I ✗ 0/2 (0.99% out of round) | M ✗ 1/2 (0.01% out of round)<br>I ✗ 0/2 (1.64% out of round) | M ✗ 0/2 (0.03% out of round)<br>I ✗ 0/2 (0.92% out of round) | M ✗ 0/2 (0.02% out of round)<br>I ✗ 0/2 (1.51% out of round) | M ✗ 1/2 (0.01% out of round)<br>I ✗ 0/2 (1.60% out of round) |
| concentric_rings | ring 8 m | M ✓ 2/2 | M ✓ 2/2<br>I ✓ | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 |
| concentric_rings | ring 12.9 m | M ✓ 2/2 | M ✓ 2/2<br>I ✓ | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 |
| concentric_rings | ring 20.9 m | M ✓ 2/2 | M ✓ 2/2<br>I ✓ | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 |
| concentric_rings | centre 3 m | M ✓ 2/2 | M ✓ 2/2<br>I ✓ | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 |
| close_rings | inner ring outer edge | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 |
| close_rings | outer ring inner edge | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 | M ✓ 2/2 |
| thin_outer_ring | thin ring | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| spokes | spoke 0 midway | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| spokes | between spokes | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| spokes_one_missing | missing spoke midway | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) | M ✓ 2/2<br>I ✗ 0/2 (100% flattened) |
| pinwheel | arc inner | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| pinwheel | gap inner | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| star | star tip | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| star | between tips | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| star | standing centre | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| standing_islands | island 0 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| standing_islands | between islands | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 1/2 (68% flattened)<br>I ✓ 2/2 |
| flower | petal tip | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| flower | between petals | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| flower | standing centre | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 |
| pictogram | first circle | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 0/2 (57% flattened)<br>I ✗ 0/2 (52% flattened) | M ✓ 2/2<br>I ✓ 2/2 | M ✓ 2/2<br>I ✓ 2/2 | M ✗ 1/2 (54% flattened)<br>I ✗ 0/1 (55% flattened) |
| pictogram | bar | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/2 (0% flattened) | M ✗ 0/2 (0% flattened)<br>I ✗ 0/1 (0% flattened) |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

