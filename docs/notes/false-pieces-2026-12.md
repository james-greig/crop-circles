# Three false pieces in the tidied layer (2026-12-26)

Tracing the saved designs again with the mended centre (`tidied-centre-2026-12.md`) brought false
pieces into three tidied layers. This says what caused them, what the tracer does now, and how far
that has been checked.

## In short

- **All three are mended**, in the tidied layer only. The measured layer does not change.
- **No harm found on synthetic photos:** in 680 benchmark runs and 56 runs of designs made for this, no
  true circle or strip was lost.
- **The good it does is seen on real photos only.** The synthetic designs never showed the faults.
- **Two limits were read from real photos.** The synthetic runs bear them out as safe; they could not have
  set them.
- No saved trace has been changed.

## The faults and the rules

| Design | Fault | Cause | Rule now (`src/geometry/vectorise.py`) |
|---|---|---|---|
| CC-2021-GB-0004 | Two standing strokes across flattened crop beside the centre | Standing triangles that touch only at their corners were joined into one long strip | A strip is broken where the crop is flattened right across it for 0.8 m or more (`WALL_GAP_M`, `split_walls`) |
| CC-2021-GB-0017 | An arc drawn twice, about 1 m apart | One line was read twice: once where it was seen, once as a copy of another repeat | A copy gives way to a curve seen on the same line. Of two side by side, the weaker goes if the other repeats show only one (`once_each`) |
| CC-2023-XX-0002 | Hairlines inside the ring | A circle was fitted through the middle of the standing pieces, where there is no edge | A circle is kept only if the crop changes across it along 0.33 of the way round (`CIRCLE_SEEN`, `seen_circles`) |

A true double line stays double where the other repeats show two as well. A strip with a break shorter
than 0.8 m stays whole.

## Real photos

- **17 accepted designs, cloud, from the saved corrections** (branch at `3055bde` against `main` at `b9aac8c`): the
  measured layer is the same on all 17. The tidied layer changes on CC-2021-GB-0004 only.
- **The other two faults did not show in that run.** They come and go with tiny changes to the picture, so
  they were tried on copies with slight noise, or colour stored another way. The old code drew the arc twice in 2 of
  8 copies of CC-2021-GB-0017, and the hairlines in 2 fresh traces of CC-2023-XX-0002. The new code did neither.
- **18 designs on James's Mac, run by another session** (`8286957`, not repeated here): only the three designs differ
  from `main`, in the tidied layer only, with the false pieces gone.

An earlier rule for the strips cut the thin end off a true one on CC-2021-GB-0015. It was dropped, and that
design now comes out as before.

## The two limits

The limits lie between the false pieces and the nearest true ones on the real photos:

| Limit | False piece | Nearest true piece | Set at |
|---|---|---|---|
| Share of the circle seen | 0.25 | 0.38 (CC-2020-GB-0023) | 0.33 |
| Flattened crop across a strip | 1.2 to 1.3 m | 0.4 m | 0.8 m |

Real photos should not choose a setting, so both were checked on synthetic ones, default and harder sets:

| | Seeds 1-4 (476 runs) | Seeds 11-12 (204 runs, once, limits already fixed) |
|---|---|---|
| True circles read, and lost | 1,830, none | 811, none |
| Least of any true circle seen | 0.56 | 0.51 |
| True strips read, and lost | 63, none | 28, none |
| Longest break in a true strip | none | none |
| Runs in which any new rule acted | 0 | 0 |

Seed 1 has the tracer alone and the whole pipeline; the others the whole pipeline only. "Read" counts each circle
or strip the tracer proposed in the tidied layer; one it never proposed is not counted. Any circle limit from 0.2 to
0.5 would have given the same drawings.

As no rule acted, the drawings should be the same as `main`'s. That was checked by running `main` (`c70c81c`) itself on 16
of the seed 11-12 runs (`gapped_rings`, `linking_arcs`, `loose_curves` and `ragged_gap`, typical and hard photos): shapes
and scores are identical in all 16. Every run's readings: `data/benchmark/false-pieces-2026-12-26.csv`.

**Designs made for the limits** (14 designs; tracer alone on a clean picture, and the whole pipeline on clean, typical and
hard photos; seed 1):

- **Circles with 30 to 80% of the edge hidden:** none removed. From 60% hidden the tracer proposes no circle, and
  draws the edge as part of the larger outline.
- **Strips with breaks of 0, 0.4 or 0.6 m:** none cut. With a true break of 1 m the rule acted in three of four runs, and the
  scores were the same with it off.
- **Triangles touching at their corners, and standing diamonds in a ring:** no false strip or circle to remove.

## Not settled

- **No synthetic design shows these faults**, so the benchmark cannot warn if they come back. The five new tests can
  (`tests/test_tidied_parts.py`, `tests/test_vectorise.py`).
- **A true circle seen along less than a third** of its edge would now be drawn as an outline. None was met.
- **Where the arcs of CC-2021-GB-0017 lie.** Each has a light strip and a dark line side by side in the photo. The tracer draws
  the light strip; the dark line's middle is 0.3 to 0.4 m away, always on the same side in the picture, so it
  looks like shade. If both are the path, the arc is too narrow and about 0.2 m to one side. The measured layer and
  the older tracer do the same, so this does not come from these rules (checked on the Mac by another session).
- **CC-2021-GB-0017's linking arcs:** only some of the eight are drawn. The missing ones are too faint to tell from chance.
