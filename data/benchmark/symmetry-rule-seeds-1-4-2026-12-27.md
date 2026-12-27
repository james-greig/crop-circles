287 runs of 288 gave a trace.

| Mark | Kept | Figures |
|---|---|---|
| no right order lost | yes | [] |
| fewer wrong orders | yes | {'main': 36, 'rule': 12} |
| at least two new designs mended | NO | ['three_in_twelve_rays'] |
| no tidied layer clearly worse | NO | ["strip_ring hard 3 {'iou': 0.0188, 'stray_m2': 3.41, 'lost_shapes': 0}"] |

| Design | Laid out | Exact | Runs | Orders, main | Orders, rule | Right, main | Right, rule |
|---|---|---|---|---|---|---|---|
| five_one_large | 5 | 1 | 12 | 5 x12 | 5 x12 | 12 | 12 |
| five_paths | 5 | 5 | 12 | 5 x12 | 5 x12 | 12 | 12 |
| five_round_a_bar | 1 | 1 | 12 | none x11, 5 x1 | none x11, 5 x1 | 11 | 11 |
| four_in_twelve | 12 | 4 | 12 | 4 x12 | 4 x12 | 12 | 12 |
| four_one_missing | 4 | 1 | 11 | 4 x11 | 4 x11 | 11 | 11 |
| four_sails | 4 | 4 | 12 | 4 x12 | 4 x12 | 12 | 12 |
| leaning_fan | 1 | 1 | 12 | none x12 | none x12 | 12 | 12 |
| six_hooks | 6 | 6 | 12 | 6 x12 | 6 x12 | 12 | 12 |
| six_one_square | 6 | 1 | 12 | 6 x12 | 6 x12 | 12 | 12 |
| strewn_polygons | 1 | 1 | 12 | none x12 | none x12 | 12 | 12 |
| strip_ring | 10 | 10 | 12 | 5 x1, 10 x11 | 2 x1, 10 x11 | 11 | 11 |
| three_and_four | 1 | 1 | 12 | none x2, 4 x10 | none x2, 4 x10 | 2 | 2 |
| three_in_six_wide | 6 | 3 | 12 | 3 x12 | 3 x12 | 12 | 12 |
| three_in_twelve | 12 | 3 | 12 | 3 x12 | 3 x12 | 12 | 12 |
| three_in_twelve_rays | 12 | 3 | 12 | 4 x12 | 3 x12 | 0 | 12 |
| three_leaves | 3 | 3 | 12 | 3 x12 | 3 x12 | 12 | 12 |
| three_one_turned | 3 | 1 | 12 | 3 x12 | 3 x12 | 12 | 12 |
| twelve_one_long | 12 | 1 | 12 | 12 x12 | 12 x12 | 12 | 12 |
| twelve_rays | 12 | 12 | 12 | 12 x12 | 12 x12 | 12 | 12 |
| two_horns | 2 | 2 | 12 | 2 x12 | 2 x12 | 12 | 12 |
| two_in_six | 6 | 2 | 12 | 3 x12 | 2 x12 | 0 | 12 |
| two_in_six_arcs | 6 | 2 | 12 | 2 x12 | 2 x12 | 12 | 12 |
| two_in_ten | 10 | 2 | 12 | 2 x12 | 2 x12 | 12 | 12 |
| two_in_twelve | 12 | 2 | 12 | 2 x12 | 2 x12 | 12 | 12 |

Every run whose order changes. Overlap, invented area (m2) and lost shapes of the drawing.

| Design | Photos | Seed | Order | Verdict | Overlap measured | main | rule | Invented main | rule | Lost main | rule | Clearly worse |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| strip_ring | hard | 3 | 5 to 2 | too low to too low | 0.952 | 0.923 | 0.942 | 0.0 | 3.41 | 0 | 0 | YES |
| three_in_twelve_rays | clean | 1 | 4 to 3 | untrue to right | 0.995 | 0.758 | 0.924 | 184.01 | 22.12 | 0 | 0 | no |
| three_in_twelve_rays | clean | 2 | 4 to 3 | untrue to right | 0.995 | 0.758 | 0.924 | 183.13 | 21.52 | 0 | 0 | no |
| three_in_twelve_rays | clean | 3 | 4 to 3 | untrue to right | 0.987 | 0.758 | 0.924 | 183.0 | 21.85 | 0 | 0 | no |
| three_in_twelve_rays | clean | 4 | 4 to 3 | untrue to right | 0.995 | 0.759 | 0.926 | 183.85 | 21.03 | 0 | 0 | no |
| three_in_twelve_rays | hard | 1 | 4 to 3 | untrue to right | 0.925 | 0.740 | 0.923 | 194.09 | 20.34 | 0 | 0 | no |
| three_in_twelve_rays | hard | 2 | 4 to 3 | untrue to right | 0.932 | 0.739 | 0.898 | 180.99 | 22.52 | 0 | 0 | no |
| three_in_twelve_rays | hard | 3 | 4 to 3 | untrue to right | 0.933 | 0.738 | 0.902 | 180.7 | 20.2 | 0 | 0 | no |
| three_in_twelve_rays | hard | 4 | 4 to 3 | untrue to right | 0.939 | 0.762 | 0.931 | 172.76 | 21.26 | 0 | 0 | no |
| three_in_twelve_rays | typical | 1 | 4 to 3 | untrue to right | 0.982 | 0.754 | 0.922 | 183.61 | 20.82 | 0 | 0 | no |
| three_in_twelve_rays | typical | 2 | 4 to 3 | untrue to right | 0.983 | 0.755 | 0.922 | 183.67 | 21.94 | 0 | 0 | no |
| three_in_twelve_rays | typical | 3 | 4 to 3 | untrue to right | 0.974 | 0.747 | 0.909 | 183.97 | 22.53 | 0 | 0 | no |
| three_in_twelve_rays | typical | 4 | 4 to 3 | untrue to right | 0.984 | 0.757 | 0.921 | 183.2 | 21.14 | 0 | 0 | no |
| two_in_six | clean | 1 | 3 to 2 | untrue to right | 0.998 | 0.914 | 0.971 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | clean | 2 | 3 to 2 | untrue to right | 0.998 | 0.912 | 0.970 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | clean | 3 | 3 to 2 | untrue to right | 0.993 | 0.914 | 0.971 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | clean | 4 | 3 to 2 | untrue to right | 0.998 | 0.914 | 0.971 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | hard | 1 | 3 to 2 | untrue to right | 0.948 | 0.910 | 0.969 | 43.02 | 0.0 | 2 | 0 | no |
| two_in_six | hard | 2 | 3 to 2 | untrue to right | 0.944 | 0.900 | 0.957 | 43.04 | 0.0 | 2 | 0 | no |
| two_in_six | hard | 3 | 3 to 2 | untrue to right | 0.946 | 0.905 | 0.962 | 43.04 | 0.0 | 2 | 0 | no |
| two_in_six | hard | 4 | 3 to 2 | untrue to right | 0.952 | 0.908 | 0.976 | 44.72 | 0.0 | 2 | 0 | no |
| two_in_six | typical | 1 | 3 to 2 | untrue to right | 0.989 | 0.911 | 0.968 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | typical | 2 | 3 to 2 | untrue to right | 0.988 | 0.911 | 0.969 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | typical | 3 | 3 to 2 | untrue to right | 0.983 | 0.907 | 0.964 | 43.18 | 0.0 | 2 | 0 | no |
| two_in_six | typical | 4 | 3 to 2 | untrue to right | 0.988 | 0.911 | 0.969 | 43.18 | 0.0 | 2 | 0 | no |
| failed: four_one_missing hard 1 | TypeError: '>' not supported between instances of 'float' and 'NoneType' |
