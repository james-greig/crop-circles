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
