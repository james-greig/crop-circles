Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | typical | field | 20 | 0.24 | 0.36 | 0.02 | 0.0006 | 0.9979 | 100.0 | 0.45 (spokes/1) |
| B | typical | local | 20 | 0.24 | 0.36 | 0.02 | 0.0006 | 0.9980 | 100.0 | 0.45 (spokes/1) |
| B | hard | field | 40 | 0.72 | 1.32 | 0.17 | 0.0022 | 0.9995 | 99.5 | 1.64 (thin_outer_ring/1) |
| B | hard | local | 40 | 0.73 | 1.33 | 0.20 | 0.0023 | 1.0040 | 99.5 | 1.64 (spokes/1) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| B | typical | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | typical | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | hard | field | 0.0 / 1.7 | 0.0 | 100.0 (bit_ring/1) |
| B | hard | local | 0.0 / 3.5 | 0.6 | 100.0 (bit_ring/1) |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.63 | 0.66 |
| ring_6_discs | 0.67 | 0.71 |
| ring_8_discs | 0.73 | 0.75 |
| extra_disc | 0.60 | 0.62 |
| missing_disc | 0.59 | 0.61 |
| small_disc | 0.62 | 0.66 |
| moved_disc | 0.63 | 0.67 |
| bit_ring | 0.73 | 0.76 |
| hand_built_discs | 0.66 | 0.68 |
| out_of_round | 0.67 | 0.70 |
| concentric_rings | 1.19 | 1.16 |
| close_rings | 0.68 | 0.74 |
| thin_outer_ring | 1.08 | 1.01 |
| spokes | 1.58 | 1.60 |
| spokes_one_missing | 1.45 | 1.45 |
| pinwheel | 0.73 | 0.75 |
| star | 0.58 | 0.47 |
| standing_islands | 0.30 | 0.31 |
| flower | 0.54 | 0.57 |
| pictogram | 0.52 | 0.52 |
