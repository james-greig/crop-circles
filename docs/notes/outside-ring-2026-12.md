# Parts outside the main ring

30 December 2026. In a trial of ten new formations, four lost whole parts of their
design: the vectoriser read nothing beyond 1.04 times the main ring's radius.

## The change

The marks can now hold an `extent`: an outline a person draws round the whole design.
The vectoriser reads the crop everywhere inside it, as it does inside the ring. The
outline only says where to look; nothing about what is there is taken from it.

- The levels of flattened and standing crop, the rounding and the correction still
  come from the main ring, which is what they were built on.
- The symmetry is asked of the whole design, not of the ring's inside alone.
- With no extent nothing changes: nine of the trial's drafts traced again without one
  came out the same in every shape, both layers (the tenth, CC-2020-GB-0016, takes its
  size by hand and was not run).
- `work.vectorise.beyond_ring` records how far the design reaches and how much
  flattened crop lies outside the ring.

It is asked for, not automatic, because the field beyond a ring holds things that are
not design: photo credits, trampled trails, tracks nobody marked. An outline that cuts
through a part loses it, and one that takes in a photo credit draws it: both happened
in the first try. The rectify page has no tool for drawing it yet.

## Marks for the check on synthetic photos (written before it was run)

Designs with parts outside the ring, and bare controls, from the `trial` benchmark
set, seeds 250-257, clean, typical, hard and rough photos, each traced with and
without an extent 3 m clear of the design (controls: 1.4 times the ring's radius):

1. Shapes outside the ring found: at least 90% on clean and typical photos. On hard
   and rough ones, no lower than the share found inside the ring on the same photos,
   less 10 points.
2. Shapes inside the ring found: no more than 2 points fewer than without an extent.
3. False flattened crop drawn outside the ring on the bare controls: none on clean
   and typical photos; on hard and rough ones no more, for its area, than is falsely
   drawn on standing crop inside the ring.

Changed after a practice run on seed 258 (typical and rough photos) and before the
check:

- Mark 3 counts false pieces drawn on standing crop or on a wheel track. Pieces drawn
  on visitors' trampled trails and patches are reported apart, not counted: that crop
  is flattened, the tracer draws it inside the ring too, and nothing in the change
  could tell it from design. The practice run drew 1 to 6 such pieces on the controls.
- Seeds 250-252 in place of 250-257, as four jobs share the Mac: 108 photos with an
  extent, and the 72 of them that are not controls again without one. Marks are read
  on the measured layer.

## Result (30 December 2026, run once)

180 photos, none failed. **Not all marks are met.** Shapes found, measured layer:

| Photos | Outside, with an extent | Outside, without | Inside, with | Inside, without |
|---|---|---|---|---|
| clean | 143 of 150 (95%) | 1 of 150 | 60 of 60 | 60 of 60 |
| typical | 146 of 150 (97%) | 0 of 150 | 59 of 60 | 58 of 60 |
| hard | 142 of 150 (95%) | 2 of 150 | 59 of 60 | 58 of 60 |
| rough | 108 of 150 (72%) | 2 of 150 | 56 of 60 | 52 of 60 |

1. Shapes outside: met on clean, typical and hard photos; **missed on rough ones**
   (72%, where the mark was 83%). All but one of the 42 missed parts are thin curved
   petals (34 of 66 found) or small rings across the main ring (9 of 18), mostly
   drawn with gaps. Discs, points and the crossing ring were all found.
2. Shapes inside: met on every kind of photo.
3. Nothing false on the bare controls: met on clean and typical photos; **missed on
   hard and rough ones**. Hard: 2 pieces, 16.4 m2 outside and none inside. Rough: 6
   pieces, 16.8 m2 outside and 4.7 m2 inside, over areas of 1,231 and 960 m2 a photo.
   That is about 0.15% of the bare field looked at (9 photos each). All but one
   (13.6 m2) lie within about 2 m of the main ring.

On visitors' trampled crop, which the marks do not count, the controls drew 62 m2
(clean), 64 (typical), 204 (hard) and 97 (rough) outside the ring.

So an extent brings in parts that were lost before and costs nothing inside the ring,
but a person has to look at what it drew in the field, and thin paths on rough photos
still come out with gaps.

The 17 accepted formations, traced from their saved corrections by main (10bbc09) and
by this branch, no extent marked: all 17 identical but for the time stamp.
