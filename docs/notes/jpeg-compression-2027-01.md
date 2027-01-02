# Why saving a photo again as an ordinary JPEG can wreck its trace (2 January 2027)

## The marks, set before the check

Written and committed before any photo of seeds 500 to 514 was made. The change is in `trace.colour_map` and `rectify.texture_hidden`.
It acts only on a photo whose file keeps colour at half detail and was saved at quality 90 or under.

Both versions of the tracer trace the same 120 synthetic photos (`jpeg_bench.groups`), whole pipeline, measured layer:

- *compressed*: 75 photos of rough crop, quality 85, colour halved;
- *ordinary*: 30 of the older benchmark's typical and hard photos, saved the same way;
- *light*: 15 photos of rough crop saved without loss, at quality 99 in full colour, or at quality 99 with colour halved.

1. Compressed: mean overlap better by 0.005 or more.
2. Compressed: more shapes found.
3. Compressed: more edges found.
4. Compressed: less line drawn on nothing.
5. Compressed: at most 1 photo in 20 loses over 0.05 of overlap.
6. Ordinary: mean overlap no more than 0.002 down, shapes found no more than 1% fewer.
7. Light: every drawing the same to the last digit.
8. No photo fails that did not before.

The change goes in only if all eight are met. **Marks 2 and 3 are expected to be close or missed**: on the 24 photos it was worked out on, shapes
found went from 118 to 111 of 228 and edges from 198 to 185 of 372. They are kept as they are because the job asks for better on those counts.

The command, run once from each of two checkouts, this commit and the same with `src/geometry` of `main` 1c9e8c1:

```bash
python3 src/benchmark/jpeg_bench.py check --seeds 500-514 --out DIR --jobs 4
```

and then

```bash
python3 src/benchmark/jpeg_bench.py marks OLD NEW --seeds 500-514
```
