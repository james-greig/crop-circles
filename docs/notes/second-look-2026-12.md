# The new layer as a second look at today's traces (28 December 2026)

After [rough-photos-2026-12.md](rough-photos-2026-12.md) the new layer (choose.py) does not replace today's tracer. The question here: can it point out
false pieces in a trace? James's go-ahead, "Yes, run it", came through the session "Tracing project roadmap". It covers this test only.

## The method

`src/geometry/second_look.py`. Each stretch of a drawn line of 1 m or more gets one state, from what the new layer has within 0.45 m of it:

- **supported**: a shape it accepts, its flattened crop on the same side;
- **undecided**: a shape it could not decide on, or a measured edge that no accepted shape explains;
- **unreadable**: the crop cannot be read there;
- **nothing**: the crop can be read, and no edge was measured there.

The last three are kept apart as flags. Flagged stretches of one kind within 1.5 m of each other are one place to look at. **It only lists: nothing in a trace
is removed, moved or added.** "Supported" is not proof: both layers read one photo through one correction, and the true edges here are known only
because the photos are synthetic.

"False" is a line of today's that follows no true edge: damage, a wheel track, or no change in the crop at all. The new layer cannot be expected to
tell damage from design: damage is flattened crop.

## The trial: the 114 rough photos of seeds 41-59, already seen

Today's tracer draws 79,138 m of true line there and 5,970 m of false.

| Flag | False line caught | True line flagged by mistake | Of what is flagged, false | Places a photo (middle) |
|---|---|---|---|---|
| any of the three | 88.1% | 31.2% | 17.6% | 17 |
| undecided | 58.7% | 25.2% | 14.9% | 11 |
| unreadable | 10.7% | 5.3% | 13.2% | 1 |
| nothing | 18.8% | 0.6% | 68.7% | 2 |

1.3% of the supported line is false (708 m): both tracers draw it.

Tried and dropped: distances of 0.3 and 0.6 m; stretches of 2 and 4 m; an unexplained edge apart from an undecided shape; flagging whole lines by the share of them
supported. None brought the true line flagged by "any" under 16% without losing half of the false line. A fault was mended on the way (a line shorter than 1 m kept its
raw states), and the distance was then moved from 0.3 to 0.45 m: fewer true lines flagged, less false line caught.

So **listing everything that is not supported is already seen not to be useful**. What may be is the "nothing" flag alone.

## The check, fixed before it is run

Seeds 60 to 78, none used before, each of the 19 real crops once, the same six designs for each place in the list (`rough_bench.py keys --seeds 60-78`), 114 photos, run once.
Code and settings as committed with this note.

The **"nothing" flag** is worth having if all four hold:

1. At least half of the line it flags is false.
2. It flags at most 2% of the true line.
3. It gives at most 5 places a photo, in the middle.
4. It catches at least 15% of the false line. (Low on purpose, and to be said plainly: it misses most.)

**Supported** line can be called better founded if:

5. At most 3% of it is false.

The **whole list** (any flag) is worth having if it catches at least 80% of the false line while flagging at most 10% of the true:

6. This was missed on the trial (31%) and is expected to be missed again.

A miss stays a miss. Reported besides: each flag by itself, how much false line both draw, and which kinds of false line are caught.

## What came out (seeds 60-78, run once, 114 photos)

Today's tracer draws 80,606 m of true line there and 6,254 m of false.

| Mark | Result | |
|---|---|---|
| 1. At least half of the "nothing" flag's line is false | 69.7% | met |
| 2. It flags at most 2% of the true line | 0.7% | met |
| 3. At most 5 places a photo, in the middle | 3 (16 at most; none on 16 photos) | met |
| 4. It catches at least 15% of the false line | 19.6% | met |
| 5. At most 3% of the supported line is false | 1.3% | met |
| 6. The whole list: 80% caught, at most 10% of the true line flagged | 88.6%, but 31.4% | **missed**, as expected |

| Flag | False line caught | True line flagged by mistake | Of what is flagged, false | Places a photo (middle) |
|---|---|---|---|---|
| any of the three | 88.6% | 31.4% | 18.0% | 18.5 |
| undecided | 59.4% | 26.6% | 14.8% | 11.5 |
| unreadable | 9.6% | 4.1% | 15.2% | 1 |
| nothing | 19.6% | 0.7% | 69.7% | 3 |

So the "nothing" flag meets its marks, and the whole list does not. Limits, found after the marks were read:

- **The catches are lumped.** 468 m of the 1,229 m caught are on one crop, CC-2023-GB-0005, and 208 m on another, CC-2022-GB-0011. Without the first the flag catches
  14.1%, under mark 4, and 60% of what it flags is false. On 10 of the 19 crops most of the line it flags is true.
- **By places it is weaker than by metres:** 210 of its 435 places are mostly false, about one in two.
- **What it catches:** 977 of 3,875 m drawn where the crop does not change (25%), 237 of 848 m along wheel tracks (28%), 14 of 1,530 m along damage (1%).
- **Both layers draw the same false line** in 711 m, 11% of all the false line. No flag shows it.

Not tried: any real trace. There the truth is not known, so it can only be judged by looking.

Each photo's figures: `data/benchmark/second-look-check-2026-12-28.csv` (the trial's: `second-look-trial-2026-12-28.csv`). Photos and pictures: the private cache,
`benchmark/second-look-2026-12-28`.

Later (28 December 2026): the false line here counts line painted over by a later piece; 4,896 of the 6,254 m shows. See [false-lines-2026-12.md](false-lines-2026-12.md).
