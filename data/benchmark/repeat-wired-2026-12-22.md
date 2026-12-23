| Formation | Tries | IoU | Area change % | Pieces gone / new | Edge p90 m | Radius change max % | Scale change % | Anisotropy % | Symmetry order | Try 0 outer diameter vs accepted trace % |
|---|---|---|---|---|---|---|---|---|---|---|
| CC-2020-GB-0005 | 4 | 0.725 to 0.806 | -9.4 to -3.9 | 1 / 0 | 0.29 to 0.53 | 5.95 to 11.19 | -0.27 to 42.89 | 0.45 to 1.65 | 1, 12 | -0.3 |
| CC-2020-GB-0007 | 4 | 0.862 to 0.888 | 3.1 to 5.6 | 0 / 2 | 0.29 to 0.53 | 0.14 to 1.05 | -0.26 to 0.09 | 0.16 to 4.11 | 3, 12 | outer ring not traced as a circle (largest 33.2 m against 7.8 m) |
| CC-2020-GB-0014 | 4 | 0.942 to 0.947 | -0.3 to 0.8 | 0 / 1 | 0.14 to 0.18 | 0.01 to 0.07 | -0.07 to 0.62 | 0.05 to 0.07 | 5 | -0.7 |
| CC-2020-GB-0021 | 4 | 0.922 to 0.956 | -2.7 to 0.5 | 0 / 0 | 0.14 to 0.25 | 0.22 to 0.93 | -0.49 to 1.03 | 0.15 to 0.48 | 6 | +0.2 |
| CC-2020-GB-0023 | 4 | 0.773 to 0.832 | -2.9 to 4.3 | 1 / 4 | 0.33 to 0.67 | – | -14.24 to -0.41 | 1.59 to 4.76 | 1, 2, 10 | – |
| CC-2020-GB-0024 | 4 | 0.467 to 0.840 | 12.6 to 111.9 | 0 / 1 | 0.59 to 2.29 | 3.37 to 4.26 | -0.19 to 3.26 | 0.23 to 1.26 | 1 | no accepted trace |
| CC-2021-GB-0001 | 0 of 4 | failed: ValueError: point outside the photo ||||||| no accepted trace |
| CC-2021-GB-0004 | 4 | 0.924 to 0.951 | -0.2 to 1.4 | 2 / 2 | 0.10 to 0.19 | 0.05 to 0.42 | -0.67 to 0.07 | 0.14 to 0.55 | 7 | +3.3 |
| CC-2021-GB-0007 | 4 | 0.945 to 0.969 | -1.2 to 2.9 | 0 / 1 | 0.10 to 0.39 | 1.91 to 3.01 | -0.49 to -0.12 | 0.13 to 0.38 | 1 | +0.5 |
| CC-2021-GB-0010 | 3 | 0.927 to 0.950 | 0.2 to 1.4 | 0 / 0 | 0.18 to 0.24 | 0.04 to 0.45 | -0.53 to 0.22 | 0.03 to 0.10 | 5 | +0.8 |
| CC-2021-GB-0014 | 0 of 4 | failed: ValueError: point outside the photo ||||||| – |
| CC-2021-GB-0015 | 0 of 4 | failed: ValueError: point outside the photo ||||||| – |
| CC-2021-GB-0017 | 4 | 0.922 to 0.955 | -0.8 to 0.8 | 0 / 1 | 0.16 to 0.39 | 0.06 to 0.39 | 0.02 to 0.28 | 0.07 to 0.72 | 4 | +0.8 |
| CC-2021-GB-0021 | 4 | 0.976 to 0.980 | -0.4 to 0.5 | 0 / 0 | 0.10 to 0.12 | 0.00 to 0.04 | -0.36 to 0.11 | 0.12 to 0.30 | 16 | +1.0 |
| CC-2022-GB-0004 | 4 | 0.958 to 0.973 | 0.2 to 1.6 | 0 / 1 | 0.14 to 0.18 | 0.01 to 0.03 | -0.13 to 0.06 | 0.09 to 0.36 | 10 | -2.0 |
| CC-2022-GB-0007 | 4 | 0.750 to 0.777 | -1.9 to 1.4 | 1 / 0 | 0.28 to 0.29 | 0.68 to 2.47 | -0.06 to 0.11 | 0.01 to 0.03 | 1 | no accepted trace |
| CC-2022-GB-0011 | 4 | 0.949 to 0.957 | 0.1 to 0.7 | 1 / 2 | 0.20 to 0.29 | 3.11 to 9.22 | -0.02 to 1.48 | 0.03 to 0.10 | 6 | -0.3 |
| CC-2022-GB-0012 | 4 | 0.898 to 0.913 | -0.7 to 0.9 | 0 / 1 | 0.18 to 0.25 | 5.82 to 11.91 | -0.14 to 0.82 | 0.00 to 0.60 | 1 | -2.2 |
| CC-2023-GB-0005 | 4 | 0.835 to 0.852 | -6.2 to 3.8 | 6 / 9 | 0.53 to 0.67 | 33.13 to 49.11 | -0.11 to 0.03 | 0.70 to 0.97 | 1 | no accepted trace |
| CC-2023-XX-0002 | 0 of 4 | failed: ValueError: no ring or circle found where the circles were marked ||||||| no accepted trace |

Measured layer; each try against the trace from the saved marks, lowest to highest over the tries. Pieces: the most pieces of 1 m² or more (beyond 0.3 m of an edge) that one try lost or added.

| Formation | Registration misfit median / p90 px | IoU | Area change % | Pieces gone / new | Edge p90 m | Radius change max % | Scale change % | Anisotropy % | Outer diameter change % | Symmetry order |
|---|---|---|---|---|---|---|---|---|---|---|
| CC-2020-GB-0005 | 1.16 / 4.08 | 0.577 | 2.6 | 5 / 3 | 0.621 | 13.57 | 47.17 | 4.96 | outer ring not traced as a circle in one | 12, 1 |
| CC-2021-GB-0010 | 5.53 / 7.73 | 0.881 | 0.0 | 0 / 0 | 0.342 | 0.04 | -0.68 | 1.71 | 0.52 | 5, 5 |

Measured layer: the second photo's own trace against the first photo's own trace, carried through the pair's photo-to-photo map. The outer diameter and symmetry order are each trace's own.

