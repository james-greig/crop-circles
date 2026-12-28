# Synthetic photos as rough as the real ones (28 December 2026)

The benchmark's own photos are too easy at edges: they place an edge to about 0.1 px, real photos to 0.33 to 0.79 px. So a set of synthetic photos was made
whose edges are as uncertain as the real ones'. How to run them on today's tracer: [benchmark.md](../benchmark.md), "Rough photos".

**What is on main and what is not.** On main: the photos (`src/benchmark/rough.py`, condition `rough`), the designs of paths that meet
(`src/benchmark/meeting.py`) and a scorer for today's tracer (`src/benchmark/rough_bench.py`). Not on main, only on the local branch `geometry/false-lines`:
the code that measured the real photos and that checked the match below (it needs `boundaries.py` and `fit.py`), and the unfinished new tracing layer that these
photos were first made to test (`choose.py`). So the two tables of measurements below cannot be made again from main. This note leaves out
the new layer's own results; they are in the longer note of the same name on that branch.

## How they are made

The camera is that of a typical photo. Each seed takes one of 19 saved real photos in turn
(CC-2022-GB-0007 is left out: its correction puts part of the crop at 1.4 photo px a metre) and gives the synthetic crop:

- the colours and the texture measured in it, in six bands of size;
- the light and shade measured along its edges, by the way each edge faces;
- one patch of damage.

`data/benchmark/rough-crop.json` holds these numbers, and no photo.

Three numbers were **set by hand** until the edges measured like the real ones, on seeds 0-18: edges wander by 1.8 px over
3 px, and the texture is half as strong again within about 5 px of an edge. They were judged only by the measures below, never by how
well anything traced the photos.

## How well they match (measured on the branch)

Seeds 0-18, one photo for each real crop (designs spokes, bare_ring and flower in turn), against the real photo each was made from:

| Middle of the photos | Real | Rough synthetic | Middle ratio |
|---|---|---|---|
| Difference in brightness between the crops | 66 | 69 | 1.04 |
| Share of the edge placed by the photo | 0.62 | 0.82 | 1.02 |
| Its error there, px | 0.61 | 0.62 | 1.03 |
| The map's error, px | 1.61 | 1.51 | 0.99 |
| Error of an edge, mm | 68 | 64 | 1.03 |
| How far edges stray, px | 0.77 | 0.79 | 1.07 |
| Blur, px | 1.10 | 1.12 | 1.00 |

They match in the middle; single photos differ from their own real one by up to 1.7 times in the error in mm. The share placed by the photo is still higher
than the real one in the middle of the photos, though not in the middle of the ratios. Fifteen photos are behind each figure: on the other four, all
`bare_ring` (one ring under 1.2 m wide and nothing else), the branch's crop map found no edge at all. The map there was a later version than main's.

## Today's tracer on them

Seeds 41 to 59, one for each real photo's crop; 114 photos, six for each seed (`rough_bench.py keys --seeds 41-59`): three of
paths that meet (in line, a 3 degree bend, a 20 cm step) and three other designs in turn. Run once, on the branch, with the tracer as it was
before the thin-curve change (`CURVE_CLEAR_M`, pull request 113). Four of the 114, made again with main as it was just before that change (42bca03), gave the same photo and the same trace.

| | Today's tracer |
|---|---|
| True shapes found | 500 of 1,450 (34.5%) |
| Edges found | 885 of 2,756 (32.1%) |
| Drawn edge from true edge, middle, over all 2,584 edges it drew at least half of | 79 mm |
| ... over the 814 of them that the new layer found too | 64 mm |
| Circles' radius error, middle, over all 612 circles it drew | 41 mm |
| ... over those the new layer found too | 34 mm |
| Line that shows, on nothing | 2,625 m |
| Line that shows, on damage, wheel tracks or nothing | 4,682 m |

- **It does badly.** A shape counts as found only when at least 80% of its visible edge is followed, on both
  sides of a path, so many that are drawn in part count as missed. Over half of the edges are those of 0.8 m paths.
- **Use 79 mm and 41 mm, not 64 and 34, beside what `rough_bench.py report` prints.** The smaller figures are over the easier edges that two tracers both found.
- **Most "nothing" is not lines from nowhere.** 87% of it is in stretches under 3 m, on lines that elsewhere follow a real edge: an outline that
  wobbles off by more than 0.35 m and comes back.
- Only line that shows in the finished drawing counts. An earlier count of 3,758 m on nothing took in edges painted over by later pieces.
- **Line round damage is not false**: that crop really is flattened.

## Limits

The photos match real ones in the measures above and in nothing else that was checked. The share found depends on the designs chosen, and
half of these photos are of the thin paths that meet. It is not the share of a real formation's shapes that is found. Real designs may also be laid less exactly than ours.

**Seeds already used**: 0-97, and 109-146 (`missed-shapes-2026-12.md`). A check of a change needs seeds that no one has looked at; 101-108 are kept for the final score and refused.
