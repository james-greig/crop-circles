# Light on flattened crop (31 December 2026)

The second batch of new drawings (`second-batch-2026-12.md`) left eight traces too poor to show. By eye the cause was light: flattened crop read as
standing, or standing as flattened. This tests that, and mends part of it.

## What it really is

The tracer parts the crop inside the main ring into two, by Otsu's level, and calls the lower part standing. The crop round the ring, which is standing crop
whatever the design does, was not asked. On 49 real photos (the 17 accepted, the drafts and the eight) that field shows three things:

- **The level parts light flattened crop from dark** where nearly all is flattened, or its brightness varies widely. The level then lies 0.75 or more of the
  way from the field's crop to the flattened crop: CC-1995-GB-0017, CC-1996-GB-0001, CC-1996-GB-0003, CC-2020-GB-0037, and three drafts already shown.
- **The light changes across the field**: over a third of the field itself reads as flattened. CC-2026-GB-0012 and CC-2026-GB-0020.
- **Neither.** On CC-2015-GB-0032 (blocks of colour left by JPEG) and CC-2019-GB-0020 (crops too alike) the cause is something else, not mended here.

## The mend

`field_level` in `src/geometry/vectorise.py`. The field from 1.08 to 1.35 ring radii gives the standing crop's middle, its spread, and a plane of light across it.
The light is evened out, and the level put where the two crops, each with its own spread, are equally likely. It is used **only where the field shows
the map to be wrong**: over 20% of the field called flattened, and at most a third of that left afterwards; or the level 0.7 or more of the way to the flattened crop.
Otherwise nothing changes. Where it was used is kept in the trace's `info["level_from_field"]`. It never looks at the design.

It is used on 9 of the 49 real photos, and on none of the 17 accepted ones. The limits were chosen on these photos, so that is no proof.

## The synthetic photos

`src/benchmark/light_bench.py`. A first try, with light that brightens every colour alike, did not show the fault: the tracer's colour mix cancels it. So the
light is changed along the colour that parts the crops, by amounts measured on the failed photos: **glare** (flattened crop shines by the way it was laid) and
**slant** (light changing across crops that look alike).

On photos used to choose the limits (seeds 1-3, 24 of each; rough photos of seeds 41-43): glare 0.776 -> 0.903 mean overlap with the true design,
slant 0.775 -> 0.869 (before the limit on what is left was loosened from 5% of the field to a third, which mends five more, 0.709 -> 0.905); not used on any of the 18 rough photos.

## The check: marks set before it is run

Seeds 440-442, never used, once: `light_bench.py keys --lit 440-442 --rough 440-442 --hard 440 --typical 440`. Each photo is traced with and without the rule.

1. Mean overlap rises by at least 0.05 on the glare photos, and on the slant photos.
2. Where the rule is used on those, overlap is better by over 0.01 on at least 80% of photos, and worse by over 0.05 on none.
3. Shapes found and edges found: no fewer in all, on glare and on slant.
4. Line on nothing falls by at least 25%, glare and slant together.
5. On the rough, hard and typical photos: mean overlap falls by no more than 0.001, and shapes and edges found are no fewer, on each of the three.
