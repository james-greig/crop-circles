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
