# Synthetic photos as rough as the real ones (28 December 2026)

James said "Build them": synthetic photos whose edges are as uncertain as the real ones', then the new layer (choose.py, version 3)
and today's tracer scored side by side on them. The reason is in [which-photos-2026-12.md](which-photos-2026-12.md): real photos place
an edge 0.33 to 0.79 px surely, the benchmark's own photos about 0.1 px.

## How they are made

`src/benchmark/rough.py`; the condition is called `rough`, with the camera of a typical photo. Each seed takes one of 19 saved real photos in turn
(CC-2022-GB-0007 is left out: its correction puts part of the crop at 1.4 photo px a metre) and gives the synthetic crop:

- the colours and the texture measured in it, in six bands of size;
- the light and shade measured along its edges, by the way each edge faces;
- one patch of damage.

`data/benchmark/rough-crop.json` holds these numbers, and no photo.

Three numbers were **set by hand** until the edges measured like the real ones, on seeds 0-18, all used before: edges wander by 1.8 px over
3 px, and the texture is half as strong again within about 5 px of an edge. They were judged only by the measures below, never by how
well anything traced the photos. The settings tried on the way (wander 0, 0.6, 1.0, 1.5 and 1.8 px; extra texture 0, 0.3 and 0.6) are in the private cache.

## How well they match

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
`bare_ring` (one ring under 1.2 m wide and nothing else), **the map finds no edge at all**, so there is nothing to compare. Two of the four were
looked at: today's tracer finds the ring on both, the new layer nothing.

Not matched: in 14 of the 20 real photos the open field raises the chooser's price for a shape (3.5 to 14.4 against the least, 3.0). In the six rough photos
looked at it never did. That is a kindness to the chooser. Real designs may also be laid less exactly than ours, which no photo can tell us.

## The comparison: what is run, fixed before any of it

Seeds 41 to 59, none used before, one for each real photo's crop; 114 photos, six for each seed (`rough_bench.py keys --seeds 41-59`): three of
paths that meet (in line, a 3 degree bend, a 20 cm step) and three of step 5's designs in turn. Run once. Code as committed with this note. Both
tracers get the same photo and the same correction.

The new layer is **worth having on photos like the real ones** only if all four hold, over all 114 photos:

1. It finds at least as large a share of the true shapes as today's tracer.
2. Over the edges both find, its middle distance from the true edge is no greater than today's.
3. It draws no more metres where nothing changes in the crop than today's.
4. It is honest: at least 90% of its places, sizes and angles lie within two of its own stated errors.

Reported, and not marks: steps and 3 degree turns read, pairs in line read so, circles' radius error, each real crop by itself, and how many photos
`choose.kind_of` lets in (expected: none, as with the real ones). A miss stays a miss; nothing is tuned on these seeds afterwards.

A trial of six photos on used seeds, at an earlier setting (wander 0.6 px, no extra texture), was seen before these marks were set: the chooser found
40 of 82 shapes and today's tracer 46, so mark 1 was then missed; 2, 3 and 4 were then met (27 against 31 mm; 26 against 268 m; 91.5%).
