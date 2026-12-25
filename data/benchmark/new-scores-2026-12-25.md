# Today's tracer on phase 3's new scores

Run 25 December 2026, whole pipeline (stage B) and, for the two empty fields only, the vectoriser alone (stage A).
Tracer: `src/geometry` as at main 0843f66 (`vectorise.py` last changed in e5bae28). Pictures and scores: `src/benchmark`
at 1527969 (pictures) and 667c31c (scores). Tuning seeds 1-4; the reserved seeds 101-108 were not run. Read with docs/notes/new-scores-2026-12.md.

568 runs, seeds 1 to 4; measured layer.

## Against the pass marks

| Measure (plan, 2.7) | clean | typical | hard |
|---|---|---|---|
| True shapes found (suite) | 99.4% ✗ | 99.8% ✓ | 98.7% ✓ |
| Invented area, mean a run (suite) | 0.00 m² ✓ | 0.00 m² ✓ | 0.11 m² |
| Middle radius error (suite) | 0.16% | 0.10% | 0.45% |
| Radii within tolerance | 1034 of 1056 (98%) ✓ | 1039 of 1056 (98%) ✓ | 1043 of 1055 (99%) ✓ |
| Truth within the two-sigma margin | none given ✗ | none given ✗ | none given ✗ |
| Margins not padded | none given ✗ | none given ✗ | none given ✗ |
| Planted departures of 5–20 cm recovered | 0 of 80 (0%) ✗ | 0 of 80 (0%) ✗ | 0 of 80 (0%) ✗ |
| Truly round edges called not round | 4 of 1056 (0%) ✓ | 0 of 1056 (0%) ✓ | 39 of 1055 (4%) ✓ |
| Size in metres, middle lean (suite) | -0.01% ✓ | -0.01% ✓ | +0.04% ✓ |
| Neutral: twins found equally often | 6 of 6 flaws ✓ | 6 of 6 flaws ✓ | 5 of 6 flaws ✗ |
| Neutral: flaw within its margin | none given ✗ | none given ✗ | none given ✗ |

✓ and ✗: the mark of section 2.7 met or not; none where the plan compares with today's own score, which this is.

## Neutrality: neat and flawed twins

| Photos | Flaw | Pairs | Neat found | Flawed found | All shapes, neat / flawed | Within 2 points | Flaw recovered | Middle error | Read in the neat twin | Within its margin |
|---|---|---|---|---|---|---|---|---|---|---|
| clean | hole off centre | 12 | 12 | 12 | 100.0% / 100.0% | yes | 3 of 12 (25%) | 10.0 cm | 0.0 cm | none given |
| clean | ring off centre | 12 | 12 | 12 | 100.0% / 100.0% | yes | 12 of 12 (100%) | 0.3 cm | 0.1 cm | none given |
| clean | one radius off | 16 | 16 | 16 | 100.0% / 100.0% | yes | 16 of 16 (100%) | 0.8 cm | 0.8 cm | none given |
| clean | one edge oval | 12 | 12 | 12 | 100.0% / 100.0% | yes | 0 of 12 (0%) | 10.0 cm | 0.0 cm | none given |
| clean | one spoke missing | 4 | 4 | 4 | 94.6% / 94.2% | yes | 4 of 4 (100%) | – | – | none given |
| clean | one spoke turned | 12 | 12 | 12 | 94.6% / 94.6% | yes | 4 of 12 (33%) | 2.2 cm | 0.9 cm | none given |
| typical | hole off centre | 12 | 12 | 12 | 100.0% / 100.0% | yes | 3 of 12 (25%) | 10.0 cm | 0.0 cm | none given |
| typical | ring off centre | 12 | 12 | 12 | 100.0% / 100.0% | yes | 12 of 12 (100%) | 0.3 cm | 0.1 cm | none given |
| typical | one radius off | 16 | 16 | 16 | 100.0% / 100.0% | yes | 15 of 16 (94%) | 0.9 cm | 0.1 cm | none given |
| typical | one edge oval | 12 | 12 | 12 | 100.0% / 100.0% | yes | 0 of 12 (0%) | 10.0 cm | 0.0 cm | none given |
| typical | one spoke missing | 4 | 4 | 4 | 98.2% / 98.1% | yes | 4 of 4 (100%) | – | – | none given |
| typical | one spoke turned | 12 | 12 | 12 | 98.2% / 98.2% | yes | 4 of 12 (33%) | 3.2 cm | 2.1 cm | none given |
| hard | hole off centre | 12 | 12 | 12 | 100.0% / 100.0% | yes | 3 of 12 (25%) | 10.0 cm | 0.0 cm | none given |
| hard | ring off centre | 12 | 12 | 12 | 100.0% / 100.0% | yes | 12 of 12 (100%) | 1.0 cm | 0.6 cm | none given |
| hard | one radius off | 16 | 16 | 16 | 100.0% / 100.0% | yes | 16 of 16 (100%) | 2.5 cm | 2.2 cm | none given |
| hard | one edge oval | 12 | 12 | 12 | 100.0% / 100.0% | yes | 0 of 12 (0%) | 10.0 cm | 0.0 cm | none given |
| hard | one spoke missing | 4 | 4 | 3 | 96.4% / 98.1% | no | 3 of 4 (75%) | – | – | none given |
| hard | one spoke turned | 12 | 12 | 12 | 96.4% / 98.2% | yes | 6 of 12 (50%) | 4.1 cm | 5.3 cm | none given |

Found: the shape that carries the flaw is traced over 80% of itself or more (for a missing spoke, its place is left standing). All shapes: every shape of the two designs. Within 2 points: on both. Flaw recovered: read within 2 cm (hard: 4 cm) of the truth, in size and direction, whatever margin is stated; a run that did not read it counts against.

## Each size of flaw, as read

| Flaw | Planted | clean: read | typical: read | hard: read |
|---|---|---|---|---|
| hole off centre | +10.0 | -0.0 (-0.0 to +0.0) | +0.0 (-0.0 to +0.0) | -0.0 (-0.0 to +0.0) |
| hole off centre | +20.0 | +0.0 (-0.0 to +0.0) | -0.0 (-0.0 to +0.0) | +0.0 (-0.0 to +0.0) |
| hole off centre | +30.0 | +30.0 (-0.0 to +30.3) | +30.2 (+30.0 to +31.9) | +30.6 (-0.0 to +31.4) |
| ring off centre | +10.0 | +10.1 (+9.9 to +10.5) | +10.0 (+9.8 to +10.2) | +10.5 (+9.7 to +11.3) |
| ring off centre | +20.0 | +20.0 (+19.8 to +20.1) | +19.8 (+19.6 to +20.4) | +20.3 (+19.5 to +21.4) |
| ring off centre | +30.0 | +30.0 (+29.7 to +30.3) | +29.9 (+29.8 to +30.6) | +30.1 (+29.6 to +30.1) |
| one radius off | -20.0 | -20.0 (-20.2 to -19.8) | -20.1 (-20.2 to -19.8) | -22.1 (-22.7 to -20.0) |
| one radius off | -8.0 | -8.0 (-8.2 to -7.8) | -7.9 (-8.2 to -7.8) | -9.4 (-10.6 to -7.5) |
| one radius off | +8.0 | +9.7 (+9.4 to +9.8) | +9.7 (+9.5 to +10.1) | +10.1 (+8.5 to +11.6) |
| one radius off | +20.0 | +21.8 (+21.7 to +21.9) | +21.6 (+21.5 to +21.7) | +22.9 (+20.6 to +23.5) |
| one edge oval | +5.0 | +0.0 (+0.0 to +0.0) | -0.0 (-0.0 to +0.0) | +0.0 (+0.0 to +0.0) |
| one edge oval | +10.0 | -0.0 (-0.0 to +0.0) | +0.0 (-0.0 to +0.0) | +0.0 (-0.0 to +0.0) |
| one edge oval | +20.0 | +0.0 (-0.0 to +0.0) | +0.0 (-0.0 to +10.0) | +0.0 (-0.0 to +0.0) |
| one spoke turned | +14.8 | +14.4 (+13.5 to +16.1) | +16.5 (+12.8 to +19.1) | +10.1 (+4.3 to +18.4) |
| one spoke turned | +29.7 | +15.7 (+11.7 to +31.8) | +23.3 (+18.6 to +28.8) | +31.0 (+24.6 to +34.3) |
| one spoke turned | +59.4 | +55.7 (+53.8 to +61.4) | +60.7 (+52.4 to +62.7) | +59.6 (+22.1 to +61.6) |

Centimetres, middle value and range over the seeds. A turned spoke: how far its middle moved.

## Planted departures from round

| Photos | Departure built | Edges | Seen | Recovered | Middle error | Called not round |
|---|---|---|---|---|---|---|
| clean | 5 cm | 20 | 20 | 0 of 20 (0%) | 5.0 cm | 0 |
| clean | 10 cm | 20 | 20 | 0 of 20 (0%) | 10.0 cm | 0 |
| clean | 15 cm | 20 | 20 | 0 of 20 (0%) | 15.0 cm | 0 |
| clean | 20 cm | 20 | 20 | 0 of 20 (0%) | 20.0 cm | 0 |
| typical | 5 cm | 20 | 20 | 0 of 20 (0%) | 5.0 cm | 0 |
| typical | 10 cm | 20 | 20 | 0 of 20 (0%) | 10.0 cm | 0 |
| typical | 15 cm | 20 | 20 | 0 of 20 (0%) | 15.0 cm | 0 |
| typical | 20 cm | 20 | 20 | 0 of 20 (0%) | 20.0 cm | 0 |
| hard | 5 cm | 20 | 20 | 0 of 20 (0%) | 5.0 cm | 0 |
| hard | 10 cm | 20 | 19 | 0 of 20 (0%) | 10.0 cm | 1 |
| hard | 15 cm | 20 | 19 | 0 of 20 (0%) | 15.0 cm | 1 |
| hard | 20 cm | 20 | 20 | 0 of 20 (0%) | 20.0 cm | 0 |

Recovered: the wave read lies within 2 cm (hard: 4 cm) of the wave built, in size and direction.

## Truly round edges

| Photos | Truly round edges | Seen | Called not round | Departure read: middle | 95% under | largest |
|---|---|---|---|---|---|---|
| clean | 1064 | 1056 | 4 of 1056 (0%) | 0.0 cm | 0.0 cm | 8.3 cm |
| typical | 1064 | 1056 | 0 of 1056 (0%) | 0.0 cm | 0.0 cm | 1.7 cm |
| hard | 1064 | 1055 | 39 of 1055 (4%) | 0.0 cm | 1.8 cm | 33.1 cm |

Called not round: the trace says so (a shape's "round"), or, as today's says nothing, draws the edge as a free outline and not as a circle, ring or arc. Departure read: the largest of the 2 to 6 waves that the traced part of the edge can hold down.

## Margins of error

| Photos | Number | Read | Margins stated | Truth within 2 sd | Margin over real error | Real error: middle | 95% under |
|---|---|---|---|---|---|---|---|
| clean | radius | 1056 | none given | none given | none given | 0.44 cm | 1.71 cm |
| clean | centre | 2112 | none given | none given | none given | 0.17 cm | 0.76 cm |
| clean | angle | 314 | none given | none given | none given | 0.03 ° | 0.09 ° |
| clean | ratio | 880 | none given | none given | none given | 0.03 % | 0.06 % |
| clean | metres | 1056 | none given | none given | none given | 0.72 cm | 1.89 cm |
| typical | radius | 1056 | none given | none given | none given | 0.60 cm | 2.36 cm |
| typical | centre | 2112 | none given | none given | none given | 0.54 cm | 3.08 cm |
| typical | angle | 328 | none given | none given | none given | 0.05 ° | 0.15 ° |
| typical | ratio | 880 | none given | none given | none given | 0.02 % | 0.08 % |
| typical | metres | 1056 | none given | none given | none given | 1.69 cm | 2.69 cm |
| hard | radius | 1055 | none given | none given | none given | 1.48 cm | 6.12 cm |
| hard | centre | 2110 | none given | none given | none given | 1.40 cm | 6.76 cm |
| hard | angle | 321 | none given | none given | none given | 0.12 ° | 0.34 ° |
| hard | ratio | 879 | none given | none given | none given | 0.07 % | 0.21 % |
| hard | metres | 1055 | none given | none given | none given | 2.39 cm | 8.89 cm |

Radius, centre: the overall size taken out. Ratio: to the outer ring's radius. Metres: the radius in the trace's own metres. Angle: straight paths.

## Empty fields

| Field | Stage | Photos | Runs | Refused | Something invented | Shapes | m² | Worst m² | Damage traced m² |
|---|---|---|---|---|---|---|---|---|---|
| empty_field | A | clean | 4 | 0 | 4 | 699 | 5498.2 | 1596.2 | 0.0 |
| empty_field | A | typical | 4 | 0 | 4 | 414 | 5498.7 | 1563.5 | 0.0 |
| empty_field | B | clean | 4 | 4 | 0 | 0 | 0.0 | 0.0 | 0.0 |
| empty_field | B | typical | 4 | 4 | 0 | 0 | 0.0 | 0.0 | 0.0 |
| empty_field | B | hard | 4 | 4 | 0 | 0 | 0.0 | 0.0 | 0.0 |
| only_a_ring | A | clean | 4 | 0 | 0 | 0 | 0.0 | 0.0 | 0.0 |
| only_a_ring | A | typical | 4 | 0 | 1 | 0 | 0.3 | 0.3 | 0.0 |
| only_a_ring | B | clean | 4 | 0 | 0 | 0 | 0.0 | 0.0 | 0.0 |
| only_a_ring | B | typical | 4 | 0 | 0 | 0 | 0.0 | 0.0 | 0.0 |
| only_a_ring | B | hard | 4 | 0 | 3 | 12 | 24.6 | 20.6 | 71.8 |

Refused: no trace was made, which in an empty field is right. Shapes: those mostly on standing crop. m²: trace more than 0.3 m from any flattened crop.
Refused with: `ValueError: no ring or circle found where the circles were marked`

