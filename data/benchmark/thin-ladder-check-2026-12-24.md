| Stage | Condition | Layer | Runs | Recall | Precision | Missed m² | Invented m² | Area err % | Edge median m | Radius err median % | Roundness % | Scale err % | Probes passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 6 | 1.00 | 1.00 | 0.0 | 0.0 | 4.9 | 0.00 | 0.08 | 0.03 | 0.0 | 0 of 0 |
| A | clean | idealised | 4 | 0.54 | 1.00 | 0.0 | 0.0 | -3.7 | 0.07 | 0.07 | 0.02 | 0.0 | 0 of 0 |
| A | typical | measured | 6 | 1.00 | 1.00 | 0.7 | 0.0 | 3.7 | 0.00 | 0.03 | 0.04 | -0.0 | 0 of 0 |
| A | typical | idealised | 4 | 0.46 | 1.00 | 0.0 | 0.0 | -5.6 | 0.06 | 0.06 | 0.04 | -0.0 | 0 of 0 |
| B | clean | measured | 6 | 0.96 | 1.00 | 0.0 | 0.0 | 2.9 | 0.00 | 0.02 | 0.01 | -0.1 | 0 of 0 |
| B | clean | idealised | 4 | 0.32 | 1.00 | 0.0 | 0.0 | 2.0 | 0.10 | 0.04 | 0.01 | -0.1 | 0 of 0 |
| B | typical | measured | 6 | 1.00 | 1.00 | 0.0 | 0.0 | 4.0 | 0.00 | 0.06 | 0.01 | -0.2 | 0 of 0 |
| B | typical | idealised | 4 | 0.32 | 1.00 | 0.0 | 0.0 | -3.6 | 0.10 | 0.06 | 0.01 | -0.2 | 0 of 0 |
| B | hard | measured | 6 | 1.00 | 1.00 | 0.0 | 0.0 | 12.0 | 0.00 | 0.06 | 0.02 | -0.5 | 0 of 0 |
| B | hard | idealised | 4 | 0.68 | 1.00 | 0.0 | 0.0 | 5.4 | 0.07 | 0.09 | 0.01 | -0.5 | 0 of 0 |

Medians over every run (designs and seeds). Probes passed are totals.

Totals, thin pieces included (`stray` in run.py; precision and invented m² above cannot see a line narrower than 0.6 m). Stray: traced where no crop is flattened. Lost: design with nothing traced near it. Damage: visitors' damage traced as design.

| Stage | Condition | Layer | Runs | Stray m² | of it on wheel tracks | Worst run's stray | Damage m² | Lost m² |
|---|---|---|---|---|---|---|---|---|
| A | clean | measured | 6 | 0.7 | 0.0 | 0.7 (thin_curves, seed 6) | 0.0 | 15.3 |
| A | clean | idealised | 4 | 7.4 | 0.2 | 4.3 (thin_curves, seed 6) | 0.0 | 15.8 |
| A | typical | measured | 6 | 0.3 | 0.0 | 0.3 (thin_curves, seed 5) | 0.0 | 21.2 |
| A | typical | idealised | 4 | 4.5 | 0.0 | 2.3 (thin_curves, seed 5) | 0.0 | 29.0 |
| B | clean | measured | 6 | 0.6 | 0.0 | 0.6 (thin_curves, seed 6) | 0.0 | 25.7 |
| B | clean | idealised | 4 | 17.0 | 0.9 | 9.8 (thin_curves, seed 5) | 0.0 | 24.5 |
| B | typical | measured | 6 | 0.7 | 0.0 | 0.4 (thin_curves, seed 5) | 0.0 | 3.4 |
| B | typical | idealised | 4 | 10.2 | 0.2 | 5.3 (thin_curves, seed 6) | 0.0 | 35.8 |
| B | hard | measured | 6 | 10.7 | 4.5 | 3.5 (thin_rings, seed 5) | 80.2 | 8.1 |
| B | hard | idealised | 4 | 128.6 | 7.3 | 97.0 (thin_paths, seed 5) | 5.8 | 17.5 |

**thin_curves**: found is shown along 80% of itself or more; shown is the mean over the features; width error is the median of those whose width the trace says it knows, and unknown how many say they don't.

| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |
|---|---|---|---|---|---|---|---|---|
| A | clean | 0.8 | 9.5 to 9.5 | 4 of 4 | 96% | 2.2 | +0.02 | 0 of 4 |
| A | clean | 0.6 | 7.3 to 7.3 | 3 of 4 | 94% | 7.5 | -0.01 | 0 of 4 |
| A | clean | 0.5 | 6.2 to 6.2 | 4 of 4 | 100% | 0.0 | +0.00 | 0 of 4 |
| A | clean | 0.4 | 5.0 to 5.0 | 4 of 4 | 98% | 2.8 | +0.01 | 0 of 4 |
| A | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.01 | 0 of 4 |
| A | clean | 0.2 | 2.8 to 2.8 | 4 of 4 | 100% | 0.0 | +0.01 | 0 of 4 |
| A | typical | 0.8 | 9.5 to 9.5 | 4 of 4 | 97% | 1.0 | +0.01 | 0 of 4 |
| A | typical | 0.6 | 7.3 to 7.3 | 3 of 4 | 93% | 7.8 | -0.01 | 0 of 4 |
| A | typical | 0.5 | 6.2 to 6.2 | 4 of 4 | 100% | 0.0 | +0.00 | 0 of 4 |
| A | typical | 0.4 | 5.0 to 5.0 | 4 of 4 | 97% | 3.5 | +0.01 | 0 of 4 |
| A | typical | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.00 | 0 of 4 |
| A | typical | 0.2 | 2.8 to 2.8 | 4 of 4 | 100% | 0.2 | +0.01 | 0 of 4 |
| B | clean | 0.8 | 9.5 to 9.5 | 4 of 4 | 95% | 1.8 | +0.02 | 0 of 4 |
| B | clean | 0.6 | 7.3 to 7.3 | 4 of 4 | 100% | 0.0 | -0.01 | 0 of 4 |
| B | clean | 0.5 | 6.2 to 6.2 | 4 of 4 | 100% | 0.2 | +0.00 | 0 of 4 |
| B | clean | 0.4 | 5.0 to 5.0 | 2 of 4 | 83% | 11.0 | +0.01 | 0 of 4 |
| B | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.01 | 0 of 4 |
| B | clean | 0.2 | 2.8 to 2.8 | 4 of 4 | 100% | 0.0 | +0.01 | 0 of 4 |
| B | typical | 0.8 | 8.3 to 9.9 | 4 of 4 | 96% | 1.8 | +0.01 | 0 of 4 |
| B | typical | 0.6 | 7.0 to 7.7 | 4 of 4 | 100% | 0.2 | -0.01 | 0 of 4 |
| B | typical | 0.5 | 5.4 to 6.2 | 4 of 4 | 100% | 0.0 | +0.00 | 0 of 4 |
| B | typical | 0.4 | 4.4 to 5.1 | 4 of 4 | 96% | 4.2 | +0.01 | 0 of 4 |
| B | typical | 0.3 | 3.6 to 4.2 | 4 of 4 | 100% | 0.0 | +0.00 | 0 of 4 |
| B | typical | 0.2 | 2.5 to 2.9 | 4 of 4 | 100% | 0.2 | +0.01 | 0 of 4 |
| B | hard | 0.8 | 4.9 to 6.5 | 4 of 4 | 96% | 1.2 | -0.01 | 0 of 4 |
| B | hard | 0.6 | 3.7 to 5.0 | 4 of 4 | 97% | 3.2 | -0.00 | 0 of 4 |
| B | hard | 0.5 | 3.3 to 4.1 | 4 of 4 | 99% | 0.8 | -0.01 | 0 of 4 |
| B | hard | 0.4 | 2.8 to 3.4 | 3 of 4 | 91% | 5.5 | +0.00 | 0 of 4 |
| B | hard | 0.3 | 2.1 to 2.8 | 4 of 4 | 100% | 0.0 | +0.00 | 0 of 4 |
| B | hard | 0.2 | 1.5 to 2.0 | 4 of 4 | 98% | 1.0 | – | 4 of 4 |

**thin_paths**: found is shown along 80% of itself or more; shown is the mean over the features; width error is the median of those whose width the trace says it knows, and unknown how many say they don't.

| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |
|---|---|---|---|---|---|---|---|---|
| A | clean | 0.8 | 9.4 to 9.4 | 4 of 4 | 100% | 0.0 | +0.01 | 0 of 4 |
| A | clean | 0.6 | 7.1 to 7.1 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| A | clean | 0.5 | 5.9 to 5.9 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| A | clean | 0.4 | 4.7 to 5.0 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| A | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| A | clean | 0.2 | 2.6 to 2.6 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| A | typical | 0.8 | 9.4 to 9.4 | 4 of 4 | 100% | 0.0 | +0.02 | 0 of 4 |
| A | typical | 0.6 | 7.1 to 7.1 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| A | typical | 0.5 | 5.9 to 5.9 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| A | typical | 0.4 | 4.7 to 5.0 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| A | typical | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| A | typical | 0.2 | 2.6 to 2.6 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | clean | 0.8 | 9.4 to 9.4 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| B | clean | 0.6 | 7.1 to 7.1 | 3 of 4 | 86% | 9.5 | +0.03 | 0 of 4 |
| B | clean | 0.5 | 5.9 to 5.9 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | clean | 0.4 | 4.7 to 5.0 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | clean | 0.3 | 3.9 to 3.9 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| B | clean | 0.2 | 2.6 to 2.6 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | typical | 0.8 | 9.0 to 9.9 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| B | typical | 0.6 | 6.7 to 7.1 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| B | typical | 0.5 | 5.6 to 6.2 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | typical | 0.4 | 4.4 to 4.9 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | typical | 0.3 | 3.8 to 4.0 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| B | typical | 0.2 | 2.4 to 2.6 | 4 of 4 | 100% | 0.2 | +0.04 | 0 of 4 |
| B | hard | 0.8 | 5.3 to 6.5 | 4 of 4 | 100% | 0.0 | +0.01 | 0 of 4 |
| B | hard | 0.6 | 4.1 to 4.9 | 4 of 4 | 100% | 0.0 | +0.04 | 0 of 4 |
| B | hard | 0.5 | 3.6 to 4.1 | 4 of 4 | 100% | 0.0 | +0.03 | 0 of 4 |
| B | hard | 0.4 | 3.0 to 3.5 | 4 of 4 | 100% | 0.2 | +0.02 | 0 of 4 |
| B | hard | 0.3 | 2.2 to 2.7 | 4 of 4 | 99% | 0.5 | +0.02 | 2 of 4 |
| B | hard | 0.2 | 1.6 to 1.8 | 4 of 4 | 98% | 0.5 | – | 4 of 4 |

**thin_rings**: found is shown along 80% of itself or more; shown is the mean over the features; width error is the median of those whose width the trace says it knows, and unknown how many say they don't.

| Stage | Condition | Width m | In the photo px | Found | Shown | Longest gap m | Width error m | Width unknown |
|---|---|---|---|---|---|---|---|---|
| A | clean | 0.8 | 8.8 to 8.8 | 2 of 2 | 100% | 0.0 | +0.04 | 0 of 2 |
| A | clean | 0.6 | 6.6 to 6.6 | 2 of 2 | 100% | 0.5 | +0.04 | 0 of 2 |
| A | clean | 0.5 | 5.5 to 5.5 | 2 of 2 | 98% | 1.5 | +0.06 | 0 of 2 |
| A | clean | 0.4 | 4.4 to 4.4 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| A | clean | 0.3 | 3.3 to 3.3 | 2 of 2 | 98% | 3.2 | +0.02 | 0 of 2 |
| A | clean | 0.2 | 2.2 to 2.2 | 2 of 2 | 100% | 0.0 | +0.02 | 0 of 2 |
| A | typical | 0.8 | 8.8 to 8.8 | 2 of 2 | 100% | 0.0 | +0.04 | 0 of 2 |
| A | typical | 0.6 | 6.6 to 6.6 | 2 of 2 | 100% | 0.0 | +0.03 | 0 of 2 |
| A | typical | 0.5 | 5.5 to 5.5 | 2 of 2 | 97% | 2.5 | +0.02 | 0 of 2 |
| A | typical | 0.4 | 4.4 to 4.4 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| A | typical | 0.3 | 3.3 to 3.3 | 2 of 2 | 97% | 4.5 | +0.00 | 0 of 2 |
| A | typical | 0.2 | 2.2 to 2.2 | 2 of 2 | 100% | 0.0 | +0.02 | 0 of 2 |
| B | clean | 0.8 | 8.8 to 8.8 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | clean | 0.6 | 6.6 to 6.6 | 2 of 2 | 100% | 0.8 | +0.00 | 0 of 2 |
| B | clean | 0.5 | 5.5 to 5.5 | 2 of 2 | 100% | 0.0 | -0.00 | 0 of 2 |
| B | clean | 0.4 | 4.4 to 4.4 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | clean | 0.3 | 3.3 to 3.3 | 2 of 2 | 98% | 3.2 | +0.02 | 0 of 2 |
| B | clean | 0.2 | 2.2 to 2.2 | 2 of 2 | 100% | 0.0 | +0.03 | 0 of 2 |
| B | typical | 0.8 | 8.1 to 8.9 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | typical | 0.6 | 5.9 to 6.8 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | typical | 0.5 | 5.2 to 5.6 | 2 of 2 | 100% | 0.0 | -0.00 | 0 of 2 |
| B | typical | 0.4 | 3.8 to 4.6 | 2 of 2 | 100% | 0.0 | +0.00 | 0 of 2 |
| B | typical | 0.3 | 2.9 to 3.3 | 2 of 2 | 98% | 3.8 | +0.01 | 0 of 2 |
| B | typical | 0.2 | 2.0 to 2.3 | 2 of 2 | 100% | 0.0 | +0.03 | 0 of 2 |
| B | hard | 0.8 | 4.6 to 5.6 | 2 of 2 | 99% | 1.5 | -0.00 | 0 of 2 |
| B | hard | 0.6 | 3.3 to 4.2 | 2 of 2 | 99% | 0.5 | -0.02 | 0 of 2 |
| B | hard | 0.5 | 2.9 to 3.5 | 2 of 2 | 93% | 6.8 | -0.01 | 0 of 2 |
| B | hard | 0.4 | 2.1 to 2.9 | 2 of 2 | 99% | 0.8 | -0.01 | 0 of 2 |
| B | hard | 0.3 | 1.7 to 2.1 | 2 of 2 | 96% | 3.5 | – | 2 of 2 |
| B | hard | 0.2 | 1.1 to 1.4 | 2 of 2 | 98% | 1.5 | – | 2 of 2 |

Spread over seeds, measured layer: each seed's median over the designs, lowest to highest. A seed draws a new camera position, tramlines, noise and damage.

| Stage | Condition | Seeds | Scale err % | Anisotropy % | Area err % | Edge median m | Radius err median % | Recall | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| A | clean | 2 | 0.0 to 0.0 | 0.0 to 0.0 | 4.5 to 5.3 | 0.00 to 0.00 | 0.07 to 0.08 | 1.00 to 1.00 | 0.0 to 0.0 |
| A | typical | 2 | -0.0 to -0.0 | 0.3 to 0.4 | 3.6 to 3.8 | 0.00 to 0.00 | 0.03 to 0.03 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | clean | 2 | -0.1 to -0.1 | 0.0 to 0.0 | 2.6 to 3.1 | 0.00 to 0.00 | 0.02 to 0.02 | 0.93 to 1.00 | 0.0 to 0.0 |
| B | typical | 2 | -0.4 to -0.1 | 0.0 to 0.2 | 3.9 to 4.1 | 0.00 to 0.00 | 0.04 to 0.06 | 1.00 to 1.00 | 0.0 to 0.0 |
| B | hard | 2 | -0.8 to -0.2 | 0.0 to 0.7 | 10.7 to 13.1 | 0.00 to 0.00 | 0.04 to 0.07 | 1.00 to 1.00 | 15.4 to 16.3 |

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

