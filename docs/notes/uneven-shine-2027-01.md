# Flattened crop that shines unevenly (2 January 2027)

Flattened crop shines by the way it was laid, so one disc can be bright on two sides and dull on the other two. The tracer's level between the crops is read inside the
ring only, and then parts bright flattened crop from dull, calling the dull standing. `light-on-laid-crop-2026-12.md` found this, and a mend for it failed three checks: with the one low
level it used, the blurred edges of bright crop were drawn too wide, thin rings worst.

## The mend

`shine_level` and `shine_map` in `src/geometry/vectorise.py`.

- **Which crop is which** is asked of the low level, set from the field round the ring as in the earlier rule.
- **Where the edge lies** is asked of the crop beside it: within 3 px of an edge, crop is flattened only where it is half way or more from the standing crop to the flattened crop
  within about 1 m, bright or dull. Further in nothing is dropped, so bright strands do not cut up the duller crop between them.

It is used only where the map's own level lies 0.70 or more of the way from the field's crop to the middle of the flattened crop, the low level calls at most 6% of the field flattened, and the low level is itself at most 0.4 of the way.
Otherwise nothing changes. Where it was used is kept in the trace's `info["level_from_shine"]`. It never looks at the design.

## A fault in the test photos

`light_bench.py` made standing crop inside a flattened disc shine too (272 m2 of it in `standing_islands`), and a hair round every edge. Only flattened crop shines now.
The glare figures of the three checks in the earlier note were made with that fault; the other photos are not touched by it.

## How the limits were chosen

On photos of the earlier checks (seeds 440 and 443-448), made again, and on 49 real ones, with the rule let loose at 0.6 of the way and 15% of the field. All the large harm was on `hard` photos where
the low level still called about a tenth of the field flattened; on every photo it clearly helped that was 6% or less. On the real photos it is used on five, none of the 17 accepted (the nearest is at 0.67).
The limit of 0.4 was added last, for one seed of rough photos (443), where the rule did as much harm as good; it also leaves out CC-1995-GB-0017, too poor with the rule or without.

With these limits, on the same photos (so this describes them and proves nothing): glare 0.731 -> 0.913 mean overlap, used on 36 of 48 and better on all 36; used on one of 20 hard photos
(0.524 -> 0.890), one of 12 rough, and none of 20 typical.

## The check: marks set before it is run

Seeds 462-465, never used, once: `light_bench.py keys --lit 462-464 --rough 462-465 --hard 462-463 --typical 462`. Each photo is traced with and without the rule.

1. Mean overlap rises by at least 0.05 on the glare photos, and does not fall on the slant photos.
2. Where the rule is used on those, overlap is better by over 0.01 on at least 80% of photos, worse by over 0.05 on at most 10%, and worse by over 0.1 on none.
3. Shapes found and edges found: no fewer in all, on glare and on slant.
4. Line on nothing falls by at least 25% on the glare photos.
5. On the rough, hard and typical photos: mean overlap falls by no more than 0.001, and shapes and edges found are no fewer, on each of the three.

**If it is missed, the rule is not put in without James's word.**
