Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | clean | field | 80 | 0.19 | 0.28 | 0.01 | 0.0006 | 0.9990 | 85.3 | 0.38 (pictogram/1) |
| B | clean | local | 80 | 0.19 | 0.28 | 0.01 | 0.0006 | 0.9990 | 85.3 | 0.38 (pictogram/1) |
| B | typical | field | 80 | 0.23 | 0.46 | 0.02 | 0.0006 | 0.9980 | 100.0 | 0.51 (pictogram/3) |
| B | typical | local | 80 | 0.23 | 0.46 | 0.02 | 0.0006 | 0.9980 | 100.0 | 0.51 (pictogram/3) |
| B | hard | field | 78 | 0.74 | 1.72 | 0.17 | 0.0023 | 0.9952 | 100.0 | 3.52 (thin_outer_ring/4) |
| B | hard | local | 78 | 0.72 | 1.72 | 0.16 | 0.0022 | 0.9993 | 100.0 | 4.22 (thin_outer_ring/4) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| B | clean | field | 0.0 / 0.0 | – | 89.1 (pictogram/3) |
| B | clean | local | 0.0 / 0.0 | – | 89.1 (pictogram/3) |
| B | typical | field | 0.0 / 0.0 | – | 9.6 (thin_outer_ring/3) |
| B | typical | local | 0.0 / 0.0 | – | 9.6 (thin_outer_ring/3) |
| B | hard | field | 0.0 / 0.0 | – | 9.6 (thin_outer_ring/1) |
| B | hard | local | 0.0 / 0.0 | – | 9.6 (thin_outer_ring/1) |

Failed runs: 2
- pictogram/hard/B/2: SystemExit: CC-0000-BM-0002: no ring in the draft
- pictogram/hard/B/3: SystemExit: CC-0000-BM-0003: no ring in the draft

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 0.22 | 0.22 |
| ring_6_discs | 0.23 | 0.23 |
| ring_8_discs | 0.26 | 0.26 |
| extra_disc | 0.21 | 0.21 |
| missing_disc | 0.20 | 0.20 |
| small_disc | 0.21 | 0.21 |
| moved_disc | 0.22 | 0.22 |
| bit_ring | 0.24 | 0.24 |
| hand_built_discs | 0.24 | 0.24 |
| out_of_round | 0.23 | 0.23 |
| concentric_rings | 0.36 | 0.35 |
| close_rings | 0.28 | 0.28 |
| thin_outer_ring | 0.43 | 0.27 |
| spokes | 0.46 | 0.45 |
| spokes_one_missing | 0.43 | 0.43 |
| pinwheel | 0.29 | 0.29 |
| star | 0.20 | 0.19 |
| standing_islands | 0.13 | 0.13 |
| flower | 0.19 | 0.19 |
| pictogram | 0.41 | 0.41 |
