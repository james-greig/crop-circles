# Why saving a photo again as an ordinary JPEG can wreck its trace (2 January 2027)

**In short.** An ordinary JPEG keeps colour at half detail. That upsets the tracer's first step, the choice of colour mix, and a mend for that step works. But the gain is
gone by the time the drawing is made, and the mend **missed three of its eight marks**, so the tracer is left as it was. What changes a drawing a lot is its last step:
on rough photos thin rings and narrow paths are kept or dropped whole on very small differences, and saving again is one of many things that can tip them. Over 75 fresh rough
photos, saving at quality 85 with halved colour did not make the drawings worse on average. The two real failures, 0.60 and 0.64, were not reproduced in full and
must be looked into on the Mac (last section).

## What was tried

The same made-up photo, the same to the last pixel, is saved in several ways and traced (`src/benchmark/jpeg_bench.py`). "Map" is how well the tracer's map of flattened
crop overlaps what really was flattened, just after the colour mix is chosen. 24 photos of rough crop, seeds 1-3 and 41-43, whole pipeline:

| Saved as | Map, against no loss | Drawing's overlap | Shapes found of 228 | Line on nothing |
|---|---|---|---|---|
| without loss | | 0.874 | 109 | 122 m |
| quality 85, full colour (blocks alone) | -0.004, worst -0.02 | 0.876 | 115 | 121 m |
| quality 99, halved colour | -0.016, worst -0.09 | 0.879 | 116 | 148 m |
| quality 85, halved colour | **-0.051, worst -0.24** | 0.863 | 118 | **294 m** |

- **Blocks** do next to nothing.
- **Halved colour** does the harm to the map, more so with strong compression.
- **The second save**, of the corrected image (quality 90, full colour), adds nothing that could be noticed: left out, the map is the same to 0.002 on the photo tried.
- Clean, typical and hard photos of the older benchmark hardly change.

**The first step that goes wrong is the colour mix** (`trace.colour_map`). It weighs red, green and blue by how well each tells flattened from standing crop, judged pixel by
pixel. Halving colour's detail averages its speckle away but leaves brightness all of its own. Colour then looks surer than it is, and the mix nearly leaves brightness
out. Shown by swapping: the compressed picture with the uncompressed photo's mix gives a good map (0.87 against 0.88), the uncompressed picture with the compressed photo's mix a
bad one (0.63).

**The mend tried** chooses the mix from the crop smoothed as the tracer smooths it before reading it. Acting on any photo with halved colour it did harm at quality 99, so it
was held to quality 90 and under. It is not in the tracer; it stands at commit `ca3ffc1`, in `trace.colour_map` and `rectify.texture_hidden`.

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

## Result: marks 1, 3 and 5 missed

Run once, seeds 500-514, 120 photos by each version (`main` 1c9e8c1, and `ca3ffc1`). No mark was moved.

| Mark | Before | With the mend | |
|---|---|---|---|
| 1. Compressed: overlap better by 0.005 or more | 0.8381 | 0.8391 | **missed** |
| 2. Compressed: more shapes found, of 893 | 432 | 435 | met |
| 3. Compressed: more edges found, of 1,721 | 793 | 782 | **missed** |
| 4. Compressed: less line on nothing | 1,255 m | 939 m | met |
| 5. Compressed: at most 1 in 20 loses over 0.05 | | 7 of 75 (and 8 gain over 0.05) | **missed** |
| 6. Ordinary: no worse | 0.946; 187 shapes of 256 | 0.951; 187 | met |
| 7. Light: the very same drawings | | 15 of 15 | met |
| 8. No new failures | | 0 | met |

So the change does not go in. The second check (seeds 515-529) was not used: it was only for a new JPEG cause that could be mended, and none was found.

## Why the gain is lost, and what really moves a drawing

After the check, the 75 rough photos were also traced without loss by the unchanged tracer, to measure what saving costs. This tries nothing on the marks. Means over the 75:

| | Without loss | Quality 85, halved colour | The same, with the mend |
|---|---|---|---|
| Map after the colour mix | 0.781 | 0.769 | 0.785 |
| after edges are placed by brightness | 0.761 | 0.763 | 0.767 |
| after wheel tracks are removed | 0.760 | 0.764 | 0.765 |
| after cleaning | 0.775 | 0.781 | 0.779 |
| The drawing | 0.837 | 0.838 | 0.839 |
| Shapes found, of 893 | 426 | 432 | 435 |
| Edges found, of 1,721 | 788 | 793 | 782 |
| Line on nothing | 1,003 m | 1,255 m | 939 m |

- The harm to the first map is real but smaller on these photos than on those explored, and the next step already makes it good: edges are placed by brightness, which a JPEG keeps
  at full detail.
- **On average saving again costs the drawing nothing** (+0.001, give or take 0.006), apart from about a quarter more line on nothing, which the mend takes away. Single
  drawings swing both ways: 7 of 75 lose over 0.05 (worst -0.17) and 5 gain as much (best +0.19).
- **The swings come from the last step.** On 52 of the 75 photos the map with and without the mend is alike to within 0.01, yet 8 of those drawings move by over 0.05. In each,
  whole thin rings or narrow paths pass from found to missed or back. For `concentric_rings` at seed 500, maps of 0.603 and 0.598 give drawings of 0.760 and 0.660.

The overlaps of 0.60 and 0.64 on the two real photos were measured against their own saved drawings, not against the truth. They say that the drawing changed a great deal, not that it got worse by
so much. Rough made-up photos with the crop of CC-2021-GB-0017 show no such loss.

## What it is worth

Little today. Of the 193 smaller overhead photos the middle one is at quality 99, one is at 85 or under and seven have halved colour. The mend would have acted on very few of them. A tracer whose last
step did not tip so easily would help every rough photo, compressed or not. That is the better next job, and the 8 photos above are good cases to start from.

## Not shown

- How the two real photos behave, step by step. Real crop may be harmed in ways the made-up crop is not.
- Photos halved in colour once and later saved again at full colour: a file tells only its last save.
- Other qualities than 85 in the check, and photos made smaller before they are saved.
- Together with the uneven-shine rule (merged to `main` as f4d96b4 while this ran). The tracer is unchanged here, so nothing of it is touched, but the figures above are of the tracer before that rule.

## Tests

All 1,029 tests were run on the final code, 14 of them new (`tests/test_jpeg.py`): none fails, none is skipped. Nothing in `src/geometry` or `data/geometry` differs from `main` 1c9e8c1.
The branch also merges cleanly with `main` f4d96b4 (a trial, not pushed); there only `test_jpeg.py` and `test_shine_level.py` were run, and both pass.

## Seeds

Explored: 1-3 and 41-43, with each seed's own crop, and seeds 1-3 also with the crop of CC-2021-GB-0017. Checked: 500-514, once; the same photos traced without loss afterwards. Unused:
515-529. Every figure is in `data/benchmark/jpeg-2027-01-02.csv`.

## To be done on the Mac

1. How the photos in use were saved (writes nothing):

```bash
python3 src/benchmark/jpeg_bench.py detail
```

2. The first real photo, saved again in five ways. Each trace is laid over that of the original file. Nothing in `data/` is written.

```bash
python3 src/benchmark/jpeg_bench.py real CC-2021-GB-0017 --saves q99-444,q95-444,q85-444,q99-420,q85-420 --out ~/research/crop-circles-cache/jpeg_2027-01/main
```

3. The same for CC-2020-GB-0009, with `--records` and the private trial folder that holds its correction: it is not in the repository.

4. Read the overlaps so:
   - **q99-444 or q95-444 is low too:** the last step is tipping, and compression is only what set it off. Start the job on the last step.
   - **only q99-420 and q85-420 are low:** halved colour it is. Run step 2 again from a checkout of `ca3ffc1`, into another folder. If that mends both photos, the mend is worth another look, with new
     marks and seeds 515-529.
   - **q85-444 is as low as q85-420, and q99-444 is not:** the blocks do it, which the made-up photos do not show.

5. Whether `sips`, which saves the corrected image on the Mac, halves its colour. Here OpenCV saves it in full colour. `False` is the good answer; give it any corrected image from the cache:

```bash
python3 -c "import sys; sys.path.insert(0, 'src'); from geometry import wheeltracks; print(wheeltracks.coarse_colour(sys.argv[1]))" PATH_TO_A_CORRECTED_IMAGE
```

If it says `True`, every photo traced on the Mac passes through halved colour, and that is worth a job of its own.
