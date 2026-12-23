Medians over runs (designs x seeds); err and threshold err on the same pixels. Worst: the run with the largest err.

| Stage | Condition | Light | Runs | Err % | Threshold err % | Confident wrong % | ECE | Area ratio | Tracks covered % | Worst err % (run) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | typical | field | 20 | 0.37 | 0.37 | 0.28 | 0.0031 | 1.0012 | 100.0 | 0.75 (pictogram/1) |
| B | typical | local | 20 | 0.30 | 0.37 | 0.23 | 0.0025 | 1.0038 | 100.0 | 0.74 (pictogram/1) |
| B | hard | field | 39 | 1.31 | 1.32 | 0.82 | 0.0098 | 1.0359 | 99.5 | 4.98 (thin_outer_ring/2) |
| B | hard | local | 39 | 1.32 | 1.32 | 0.84 | 0.0107 | 1.0518 | 99.5 | 5.29 (thin_outer_ring/2) |

What the map leaves out: median and worst share of the map called low contrast; how much of what was called low contrast would have been read wrongly; and the least of a design covered (flattened crop in the image, damage included).

| Stage | Condition | Light | Low contrast %, median / worst | Of it wrong % | Least covered % (run) |
|---|---|---|---|---|---|
| B | typical | field | 0.0 / 0.0 | – | – |
| B | typical | local | 0.0 / 0.0 | – | – |
| B | hard | field | 0.0 / 0.0 | – | – |
| B | hard | local | 0.0 / 0.0 | – | – |

Failed runs: 1
- pictogram/hard/B/2: SystemExit: CC-0000-BM-0002: no ring in the draft

Local light against field, per design (median err %, all stages and conditions):

| Design | Field | Local |
|---|---|---|
| ring_5_discs | 1.18 | 1.25 |
| ring_6_discs | 1.19 | 1.26 |
| ring_8_discs | 1.25 | 1.27 |
| extra_disc | 1.15 | 1.17 |
| missing_disc | 1.08 | 1.12 |
| small_disc | 1.12 | 1.20 |
| moved_disc | 1.13 | 1.20 |
| bit_ring | 1.26 | 1.41 |
| hand_built_discs | 1.19 | 1.18 |
| out_of_round | 1.23 | 1.20 |
| concentric_rings | 2.69 | 2.94 |
| close_rings | 1.41 | 1.59 |
| thin_outer_ring | 4.78 | 4.90 |
| spokes | 2.58 | 2.67 |
| spokes_one_missing | 2.48 | 2.61 |
| pinwheel | 1.66 | 1.46 |
| star | 1.16 | 0.99 |
| standing_islands | 0.62 | 0.56 |
| flower | 1.11 | 1.14 |
| pictogram | 1.36 | 1.36 |
