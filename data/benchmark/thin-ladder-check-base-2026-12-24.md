| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 6 | 0.86 | 1.00 | 0.0 | 0.0 | 12.3 | 0.05 | 0.07 | 0.03 | 0.0 | 0 of 0 |
| A | clean | idealised | 4 | 0.96 | 1.00 | 0.0 | 0.0 | 14.7 | 0.09 | 0.06 | 0.02 | 0.0 | 0 of 0 |
| A | typical | measured | 6 | 0.86 | 1.00 | 0.7 | 0.0 | 12.1 | 0.05 | 0.08 | 0.04 | -0.0 | 0 of 0 |
| A | typical | idealised | 4 | 0.93 | 1.00 | 0.0 | 0.0 | 11.5 | 0.09 | 0.02 | 0.04 | -0.0 | 0 of 0 |
| B | clean | measured | 6 | 0.71 | 1.00 | 0.0 | 0.0 | 5.9 | 0.03 | 0.05 | 0.01 | -0.1 | 0 of 0 |
| B | clean | idealised | 4 | 0.57 | 1.00 | 0.0 | 0.0 | 4.4 | 0.11 | 0.03 | 0.01 | -0.1 | 0 of 0 |
| B | typical | measured | 6 | 0.82 | 1.00 | 0.0 | 0.0 | 11.2 | 0.05 | 0.08 | 0.01 | -0.2 | 0 of 0 |
| B | typical | idealised | 4 | 0.79 | 1.00 | 0.0 | 0.0 | 3.6 | 0.11 | 0.07 | 0.01 | -0.2 | 0 of 0 |
| B | hard | measured | 6 | 0.68 | 1.00 | 0.0 | 0.0 | 24.4 | 0.07 | 0.12 | 0.02 | -0.5 | 0 of 0 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 6 | 6.3 | 0.3 | 3.3 (thin_curves, seed 5) | 0.0 | 51.6 |
| A | clean | idealised | 4 | 20.4 | 0.9 | 10.2 (thin_curves, seed 5) | 0.0 | 12.0 |
| A | typical | measured | 6 | 9.1 | 0.2 | 4.0 (thin_curves, seed 6) | 0.0 | 79.1 |
| A | typical | idealised | 4 | 18.1 | 0.8 | 8.7 (thin_curves, seed 6) | 0.0 | 17.9 |
| B | clean | measured | 6 | 3.5 | 0.2 | 2.0 (thin_curves, seed 5) | 0.0 | 129.0 |
| B | clean | idealised | 4 | 21.8 | 1.6 | 10.0 (thin_curves, seed 6) | 0.0 | 30.8 |
| B | typical | measured | 6 | 4.8 | 0.1 | 2.0 (thin_curves, seed 6) | 0.0 | 98.7 |
| B | typical | idealised | 4 | 29.0 | 1.3 | 13.3 (thin_curves, seed 6) | 0.0 | 29.1 |
| B | hard | measured | 6 | 38.8 | 8.1 | 12.8 (thin_curves, seed 6) | 90.5 | 164.9 |

**thin_curves**: found is shown along 80% of itself or more; shown is the mean over the features; width error is the median of those whose width the trace says it knows, and unknown how many say they don't.

| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |
|---|---|---|---|---|---|---|---|---|
| A | clean | 0.8 | 9.5 to 9.5 | 4 of 4 | 94% | 1.2 | +0.17 | 0 of 4 |
| A | clean | 0.6 | 7.3 to 7.3 | 3 of 4 | 94% | 7.0 | +0.17 | 0 of 4 |
| A | clean | 0.5 | 6.2 to 6.2 | 4 of 4 | 98% | 1.2 | +0.16 | 0 of 4 |
| A | clean | 0.4 | 5.0 to 5.0 | 3 of 4 | 88% | 11.8 | +0.19 | 0 of 4 |
| A | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 93% | 3.0 | +0.16 | 0 of 4 |
| A | clean | 0.2 | 2.8 to 2.8 | 2 of 4 | 82% | 12.8 | +0.10 | 0 of 4 |
| A | typical | 0.8 | 9.5 to 9.5 | 4 of 4 | 98% | 1.0 | +0.16 | 0 of 4 |
| A | typical | 0.6 | 7.3 to 7.3 | 3 of 4 | 89% | 8.5 | +0.20 | 0 of 4 |
| A | typical | 0.5 | 6.2 to 6.2 | 4 of 4 | 98% | 1.8 | +0.12 | 0 of 4 |
| A | typical | 0.4 | 5.0 to 5.0 | 2 of 4 | 82% | 13.0 | +0.20 | 0 of 4 |
| A | typical | 0.3 | 3.9 to 3.9 | 2 of 4 | 79% | 13.8 | +0.14 | 0 of 4 |
| A | typical | 0.2 | 2.8 to 2.8 | 3 of 4 | 87% | 12.2 | +0.17 | 0 of 4 |
| B | clean | 0.8 | 9.5 to 9.5 | 4 of 4 | 99% | 0.5 | +0.16 | 0 of 4 |
| B | clean | 0.6 | 7.3 to 7.3 | 3 of 4 | 93% | 4.0 | +0.11 | 0 of 4 |
| B | clean | 0.5 | 6.2 to 6.2 | 4 of 4 | 96% | 3.2 | +0.12 | 0 of 4 |
| B | clean | 0.4 | 5.0 to 5.0 | 2 of 4 | 78% | 13.5 | +0.13 | 0 of 4 |
| B | clean | 0.3 | 3.9 to 3.9 | 3 of 4 | 88% | 6.5 | +0.12 | 0 of 4 |
| B | clean | 0.2 | 2.8 to 2.8 | 4 of 4 | 95% | 5.8 | +0.15 | 0 of 4 |
| B | typical | 0.8 | 8.3 to 9.9 | 4 of 4 | 95% | 1.2 | +0.08 | 0 of 4 |
| B | typical | 0.6 | 7.0 to 7.7 | 4 of 4 | 96% | 2.0 | +0.12 | 0 of 4 |
| B | typical | 0.5 | 5.4 to 6.2 | 4 of 4 | 98% | 0.8 | +0.13 | 0 of 4 |
| B | typical | 0.4 | 4.4 to 5.1 | 2 of 4 | 87% | 4.5 | +0.14 | 0 of 4 |
| B | typical | 0.3 | 3.6 to 4.2 | 2 of 4 | 78% | 10.2 | +0.13 | 0 of 4 |
| B | typical | 0.2 | 2.5 to 2.9 | 3 of 4 | 89% | 13.2 | +0.14 | 0 of 4 |
| B | hard | 0.8 | 4.9 to 6.5 | 4 of 4 | 93% | 1.8 | +0.15 | 0 of 4 |
| B | hard | 0.6 | 3.7 to 5.0 | 2 of 4 | 80% | 9.8 | +0.24 | 0 of 4 |
| B | hard | 0.5 | 3.3 to 4.1 | 3 of 4 | 83% | 9.0 | +0.20 | 0 of 4 |
| B | hard | 0.4 | 2.8 to 3.4 | 3 of 4 | 78% | 7.2 | +0.31 | 0 of 4 |
| B | hard | 0.3 | 2.1 to 2.8 | 4 of 4 | 96% | 2.8 | +0.29 | 0 of 4 |
| B | hard | 0.2 | 1.5 to 2.0 | 2 of 4 | 78% | 13.2 | +0.37 | 0 of 4 |

**thin_paths**: found is shown along 80% of itself or more; shown is the mean over the features; width error is the median of those whose width the trace says it knows, and unknown how many say they don't.

| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |
|---|---|---|---|---|---|---|---|---|
| A | clean | 0.8 | 9.4 to 9.4 | 4 of 4 | 100% | 0.0 | +0.19 | 0 of 4 |
| A | clean | 0.6 | 7.1 to 7.1 | 4 of 4 | 100% | 0.0 | +0.12 | 0 of 4 |
| A | clean | 0.5 | 5.9 to 5.9 | 4 of 4 | 100% | 0.0 | +0.18 | 0 of 4 |
| A | clean | 0.4 | 4.7 to 5.0 | 4 of 4 | 100% | 0.0 | +0.23 | 0 of 4 |
| A | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.13 | 0 of 4 |
| A | clean | 0.2 | 2.6 to 2.6 | 0 of 4 | 20% | 24.0 | +0.15 | 0 of 2 |
| A | typical | 0.8 | 9.4 to 9.4 | 4 of 4 | 100% | 0.0 | +0.18 | 0 of 4 |
| A | typical | 0.6 | 7.1 to 7.1 | 4 of 4 | 100% | 0.0 | +0.13 | 0 of 4 |
| A | typical | 0.5 | 5.9 to 5.9 | 4 of 4 | 100% | 0.0 | +0.18 | 0 of 4 |
| A | typical | 0.4 | 4.7 to 5.0 | 4 of 4 | 100% | 0.0 | +0.23 | 0 of 4 |
| A | typical | 0.3 | 3.9 to 3.9 | 3 of 4 | 75% | 24.0 | +0.13 | 0 of 3 |
| A | typical | 0.2 | 2.6 to 2.6 | 0 of 4 | 19% | 24.0 | +0.12 | 0 of 1 |
| B | clean | 0.8 | 9.4 to 9.4 | 4 of 4 | 100% | 0.0 | +0.17 | 0 of 4 |
| B | clean | 0.6 | 7.1 to 7.1 | 3 of 4 | 86% | 9.5 | +0.17 | 0 of 4 |
| B | clean | 0.5 | 5.9 to 5.9 | 4 of 4 | 100% | 0.0 | +0.11 | 0 of 4 |
| B | clean | 0.4 | 4.7 to 5.0 | 3 of 4 | 81% | 9.2 | +0.08 | 0 of 4 |
| B | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.13 | 0 of 4 |
| B | clean | 0.2 | 2.6 to 2.6 | 0 of 4 | 33% | 24.0 | +0.14 | 0 of 3 |
| B | typical | 0.8 | 9.0 to 9.9 | 4 of 4 | 100% | 0.0 | +0.18 | 0 of 4 |
| B | typical | 0.6 | 6.7 to 7.1 | 4 of 4 | 100% | 0.0 | +0.12 | 0 of 4 |
| B | typical | 0.5 | 5.6 to 6.2 | 4 of 4 | 100% | 0.0 | +0.13 | 0 of 4 |
| B | typical | 0.4 | 4.4 to 4.9 | 4 of 4 | 96% | 3.8 | +0.13 | 0 of 4 |
| B | typical | 0.3 | 3.8 to 4.0 | 3 of 4 | 89% | 10.8 | +0.17 | 0 of 4 |
| B | typical | 0.2 | 2.4 to 2.6 | 2 of 4 | 66% | 24.0 | +0.20 | 0 of 3 |
| B | hard | 0.8 | 5.3 to 6.5 | 4 of 4 | 100% | 0.0 | +0.18 | 0 of 4 |
| B | hard | 0.6 | 4.1 to 4.9 | 4 of 4 | 100% | 0.0 | +0.30 | 0 of 4 |
| B | hard | 0.5 | 3.6 to 4.1 | 2 of 4 | 64% | 24.0 | +0.27 | 0 of 3 |
| B | hard | 0.4 | 3.0 to 3.5 | 1 of 4 | 55% | 24.0 | +0.22 | 0 of 3 |
| B | hard | 0.3 | 2.2 to 2.7 | 0 of 4 | 33% | 24.0 | -0.02 | 0 of 3 |
| B | hard | 0.2 | 1.6 to 1.8 | 0 of 4 | 2% | 24.0 | +0.46 | 0 of 1 |

**thin_rings**: found is shown along 80% of itself or more; shown is the mean over the features; width error is the median of those whose width the trace says it knows, and unknown how many say they don't.

| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |
|---|---|---|---|---|---|---|---|---|
| A | clean | 0.8 | 8.8 to 8.8 | 2 of 2 | 100% | 0.0 | +0.04 | 0 of 2 |
| A | clean | 0.6 | 6.6 to 6.6 | 2 of 2 | 98% | 3.5 | +0.04 | 0 of 2 |
| A | clean | 0.5 | 5.5 to 5.5 | 2 of 2 | 98% | 2.2 | +0.06 | 0 of 2 |
| A | clean | 0.4 | 4.4 to 4.4 | 2 of 2 | 100% | 0.0 | +0.04 | 0 of 2 |
| A | clean | 0.3 | 3.3 to 3.3 | 2 of 2 | 90% | 6.5 | +0.07 | 0 of 2 |
| A | clean | 0.2 | 2.2 to 2.2 | 2 of 2 | 95% | 5.2 | +0.14 | 0 of 2 |
| A | typical | 0.8 | 8.8 to 8.8 | 2 of 2 | 100% | 0.0 | +0.04 | 0 of 2 |
| A | typical | 0.6 | 6.6 to 6.6 | 2 of 2 | 100% | 0.0 | +0.02 | 0 of 2 |
| A | typical | 0.5 | 5.5 to 5.5 | 2 of 2 | 97% | 2.5 | +0.05 | 0 of 2 |
| A | typical | 0.4 | 4.4 to 4.4 | 2 of 2 | 95% | 7.0 | +0.07 | 0 of 2 |
| A | typical | 0.3 | 3.3 to 3.3 | 2 of 2 | 89% | 8.5 | +0.08 | 0 of 2 |
| A | typical | 0.2 | 2.2 to 2.2 | 2 of 2 | 91% | 18.8 | +0.14 | 0 of 2 |
| B | clean | 0.8 | 8.8 to 8.8 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | clean | 0.6 | 6.6 to 6.6 | 2 of 2 | 98% | 3.8 | +0.00 | 0 of 2 |
| B | clean | 0.5 | 5.5 to 5.5 | 2 of 2 | 100% | 0.0 | -0.00 | 0 of 2 |
| B | clean | 0.4 | 4.4 to 4.4 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | clean | 0.3 | 3.3 to 3.3 | 0 of 2 | 75% | 9.5 | +0.02 | 0 of 2 |
| B | clean | 0.2 | 2.2 to 2.2 | 0 of 2 | 0% | 136.8 | – | 0 of 0 |
| B | typical | 0.8 | 8.1 to 8.9 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | typical | 0.6 | 5.9 to 6.8 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | typical | 0.5 | 5.2 to 5.6 | 2 of 2 | 100% | 0.0 | -0.00 | 0 of 2 |
| B | typical | 0.4 | 3.8 to 4.6 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | typical | 0.3 | 2.9 to 3.3 | 1 of 2 | 78% | 9.0 | +0.02 | 0 of 2 |
| B | typical | 0.2 | 2.0 to 2.3 | 0 of 2 | 0% | 136.8 | – | 0 of 0 |
| B | hard | 0.8 | 4.6 to 5.6 | 2 of 2 | 92% | 9.2 | +0.01 | 0 of 2 |
| B | hard | 0.6 | 3.3 to 4.2 | 2 of 2 | 96% | 6.8 | +0.08 | 0 of 2 |
| B | hard | 0.5 | 2.9 to 3.5 | 1 of 2 | 84% | 11.0 | +0.04 | 0 of 2 |
| B | hard | 0.4 | 2.1 to 2.9 | 1 of 2 | 76% | 20.2 | +0.20 | 0 of 2 |
| B | hard | 0.3 | 1.7 to 2.1 | 1 of 2 | 85% | 7.8 | +0.30 | 0 of 2 |
| B | hard | 0.2 | 1.1 to 1.4 | 1 of 2 | 86% | 14.2 | +0.37 | 0 of 2 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| A | clean | 2 | 0.0 to 0.0 | 0.0 to 0.0 | 11.3 to 13.4 | 0.05 to 0.05 | 0.06 to 0.09 | 0.86 to 0.86 | 0.0 to 0.0 |
| A | typical | 2 | -0.0 to -0.0 | 0.3 to 0.4 | 10.8 to 13.1 | 0.05 to 0.05 | 0.08 to 0.08 | 0.86 to 0.86 | 0.0 to 0.0 |
| B | clean | 2 | -0.1 to -0.1 | 0.0 to 0.0 | 0.9 to 10.9 | 0.00 to 0.05 | 0.04 to 0.06 | 0.71 to 0.71 | 0.0 to 0.0 |
| B | typical | 2 | -0.4 to -0.1 | 0.0 to 0.2 | 10.0 to 12.5 | 0.05 to 0.05 | 0.05 to 0.10 | 0.79 to 0.86 | 0.0 to 0.0 |
| B | hard | 2 | -0.8 to -0.2 | 0.0 to 0.7 | 24.0 to 24.7 | 0.00 to 0.07 | 0.10 to 0.15 | 0.57 to 0.79 | 14.9 to 18.8 |

The pictogram (no outer ring, not supported) is left out of the spread.

| Case | Probe | A clean | A typical | B clean | B typical | B hard |
|---|---|---|---|---|---|---|
| ring_5_discs | centre disc |  |  |  |  |  |
| ring_5_discs | disc 0 |  |  |  |  |  |
| ring_6_discs | centre disc |  |  |  |  |  |
| ring_6_discs | disc 0 |  |  |  |  |  |
| ring_8_discs | centre disc |  |  |  |  |  |
| ring_8_discs | disc 0 |  |  |  |  |  |
| extra_disc | extra disc |  |  |  |  |  |
| extra_disc | no copy of it |  |  |  |  |  |
| missing_disc | empty place |  |  |  |  |  |
| small_disc | small disc |  |  |  |  |  |
| small_disc | full disc |  |  |  |  |  |
| moved_disc | moved disc |  |  |  |  |  |
| bit_ring | bit 0 = 1 |  |  |  |  |  |
| bit_ring | bit 1 = 0 |  |  |  |  |  |
| bit_ring | bit 2 = 1 |  |  |  |  |  |
| bit_ring | bit 3 = 1 |  |  |  |  |  |
| bit_ring | bit 4 = 0 |  |  |  |  |  |
| bit_ring | bit 5 = 1 |  |  |  |  |  |
| bit_ring | bit 6 = 0 |  |  |  |  |  |
| bit_ring | bit 7 = 0 |  |  |  |  |  |
| hand_built_discs | disc 0 (3.46 m) |  |  |  |  |  |
| hand_built_discs | disc 1 (3.45 m) |  |  |  |  |  |
| hand_built_discs | disc 2 (3.67 m) |  |  |  |  |  |
| hand_built_discs | disc 3 (3.54 m) |  |  |  |  |  |
| hand_built_discs | disc 4 (3.25 m) |  |  |  |  |  |
| hand_built_discs | disc 5 (3.57 m) |  |  |  |  |  |
| hand_built_discs | disc 6 (3.37 m) |  |  |  |  |  |
| hand_built_discs | disc 7 (3.49 m) |  |  |  |  |  |
| out_of_round | outer ring 3% out of round |  |  |  |  |  |
| concentric_rings | ring 8 m |  |  |  |  |  |
| concentric_rings | ring 12.9 m |  |  |  |  |  |
| concentric_rings | ring 20.9 m |  |  |  |  |  |
| concentric_rings | centre 3 m |  |  |  |  |  |
| close_rings | inner ring outer edge |  |  |  |  |  |
| close_rings | outer ring inner edge |  |  |  |  |  |
| thin_outer_ring | thin ring |  |  |  |  |  |
| spokes | spoke 0 midway |  |  |  |  |  |
| spokes | between spokes |  |  |  |  |  |
| spokes_one_missing | missing spoke midway |  |  |  |  |  |
| pinwheel | arc inner |  |  |  |  |  |
| pinwheel | gap inner |  |  |  |  |  |
| star | star tip |  |  |  |  |  |
| star | between tips |  |  |  |  |  |
| star | standing centre |  |  |  |  |  |
| standing_islands | island 0 |  |  |  |  |  |
| standing_islands | between islands |  |  |  |  |  |
| flower | petal tip |  |  |  |  |  |
| flower | between petals |  |  |  |  |  |
| flower | standing centre |  |  |  |  |  |
| pictogram | first circle |  |  |  |  |  |
| pictogram | bar |  |  |  |  |  |

M: measured trace; I: idealised trace (only where the vectoriser idealised). n/m: passed in n of m runs; in brackets, one failing run's measurement.

