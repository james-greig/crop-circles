Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | hard | field | 80 | 0.72 | 1.45 | 0.17 | 0.0025 | 0.9960 | 86.0 | 1.80 (spokes/4) |
| B | hard | local | 80 | 0.71 | 1.46 | 0.15 | 0.0020 | 1.0003 | 85.8 | 1.79 (spokes/4) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| B | hard | field | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |
| B | hard | local | 0.0 / 0.0 | – | 100.0 (bit_ring/1) |

Failed runs: 0

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.69 | 0.72 |
| ring_6_discs | 0.72 | 0.70 |
| ring_8_discs | 0.77 | 0.79 |
| extra_disc | 0.66 | 0.68 |
| missing_disc | 0.59 | 0.58 |
| small_disc | 0.68 | 0.64 |
| moved_disc | 0.68 | 0.65 |
| bit_ring | 0.73 | 0.72 |
| hand_built_discs | 0.72 | 0.71 |
| out_of_round | 0.70 | 0.67 |
| concentric_rings | 1.28 | 1.19 |
| close_rings | 0.69 | 0.71 |
| thin_outer_ring | 1.56 | 1.21 |
| spokes | 1.68 | 1.66 |
| spokes_one_missing | 1.58 | 1.56 |
| pinwheel | 0.71 | 0.69 |
| star | 0.78 | 0.46 |
| standing_islands | 0.30 | 0.31 |
| flower | 0.57 | 0.56 |
| pictogram | 0.55 | 0.55 |
