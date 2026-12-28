# False pieces in CC-2020-GB-0023: a round ring stretched, and paths averaged away (2026-12-27)

The saved tidied layer of CC-2020-GB-0023 has pieces outside the ring, false lines inside it, and a disc where the photo shows a
pentagon. Traced again with `main` (`f51f3b9`) the pieces outside mostly go, but false dark hairlines come in along the ring.

## Cause

1. **The design was stretched by 3.4% before it was traced.** `round_up` makes the outer ring round, going by the outline of the flattened
   crop near its usual distance from the centre. This ring is broken, so that outline runs in through the breaks and along the ring's inner
   edge. The ellipse was fitted mostly to the tips of the standing triangles, and the true outer edge was left out.
2. **A stretched design only matches itself at a half turn**, so it was read as two-fold. Averaging two copies turned the pentagon into a disc
   and drew the outer edge as two circles, 3.7 m apart, with the hairlines between them.
3. **Without the stretch it is read as ten-fold** (score 0.437, the least taken is 0.4). Shade hides the paths that run one way, so most paths
   are seen in fewer than half the turns and the average drops them: 89 paths to 1, with a ring that is not in the photo.

## What the tracer does now (`src/geometry/vectorise.py`)

| Check | Rule | This design | The other saved designs |
|---|---|---|---|
| `rounding_helps` | Rounding is undone if one circle then holds 0.1 less of the outermost edge than before (within 0.25 m) | 0.80 to 0.51 | at most 0.04 less (16 designs) |
| `thin_kept` | No tidied layer if averaging keeps under half of the crop narrower than 1.5 m | 0.44 kept | 0.83 or more kept (13 tidied designs) |

Either way the trace's record says so (`rounding_undone`, `not_tidied`). Both checks only turn a step down; neither draws anything.

The limits were set after seeing these figures, but not at a value read from them: a half is the point where more is lost than kept, and a
tenth of the way round is well over what the outline's grain moves the figure.

## Real photos

17 saved designs traced in the cloud on their saved corrections, `main` against this: 16 are the same in every shape, both layers.
CC-2020-GB-0023 changes, and has no tidied layer. Overlap with the crop map:

| CC-2020-GB-0023 | Overlap | Flattened crop drawn outside the ring | Width |
|---|---|---|---|
| Saved, tidied (on the site) | 0.714 | 50 m² | 67.7 m |
| Saved, measured | 0.795 | 33 m² | 66.7 m |
| `main`, tidied | 0.732 | 32 m² | 66.0 m |
| `main`, measured | 0.815 | 31 m² | 66.5 m |
| **New, measured** | **0.807** | **24 m²** | **65.7 m** |

So the gain is over the tidied layer and in the shape of the ring. Against `main`'s measured layer the overlap is slightly lower.

## Benchmark

Default suite and harder set, seeds 1 and 2, stage B, 204 runs. Neither check acted on any of them, so their traces are untouched by this change.

- Rounding was judged on 126 runs. The most it cost the outline was 0.01 in roundness; it takes 0.1 to be turned down.
- The thin-crop check was made on 163 runs. The least kept was 0.73 (`loose_curves`, hard, harder set, seed 2); under 0.5 is needed to drop
  the tidied layer.

So the benchmark shows that the checks do no harm there, not that they help: no synthetic design in it has the fault. The evidence that they help
is one real photo and the tests.

## Limits

- An outer edge that falls short smoothly on one side, as shade of one depth makes it, looks just like an oval. Such a ring is still made
  round, wrongly: on a synthetic 25 m ring, 1.2 m of shade gives 2.1%.
- `round_up` still reads inner edges as outline on other broken rings, where it does too little harm to be turned down. Reading only the outermost
  edge would be better, but would change most saved traces slightly, so it is left for the new fitted layer, which has no `round_up`.
- Still wrong on the new trace of CC-2020-GB-0023: two of the ten small pentagons are drawn as discs, some shaded paths at the top are missing or
  broken, and there are a few short slits in the ring.
