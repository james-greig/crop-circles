# Three map faults that real photos showed (December 2026)

Map version 4 (`src/geometry/cropmap.py`). The map is still evidence only: the
trace does not read it. To be folded into `docs/benchmark.md` later.

**The real-photo check was run on James's Mac on 25 December 2026**, after
merging: see "Real photos". The rest is on synthetic scenes.

**Map version 5 followed the same day** ([map-false-lines-2026-12.md](map-false-lines-2026-12.md)).
Its maps of these 20 photos are the same as version 4's, pixel for pixel, so the map
figures here still hold. Only the lines listed in `field_lines` differ.

| Fault | Found on | Result |
|---|---|---|
| 1. Local light reads open field as flattened | CC-2021-GB-0017 | fixed on the synthetic scenes; on the photo much less, but not gone |
| 2. The map follows unmarked tramlines out of the design | CC-2020-GB-0007 | fixed on the synthetic scenes and on the photo |
| 3. Watermark text is read as crop | CC-2020-GB-0024 | left as it was: it cannot be told apart reliably |

**Recommendation on the light: keep `field` as the default.** The condition for
changing to `local` was that CC-2021-GB-0017 reads cleanly with it, and it does
not. See "Real photos".

## Real photos

The 20 traced formations, versions 3 (`041588e`) and 4 (`398eae9`), both lights,
from the same saved corrections, drafts and corrected photos. Figures:
`data/benchmark/maps-real-2026-12-25.csv`. Version 3 gave exactly the figures in
`maps-real-2026-12-24.csv`. The photos are those from before the re-trace of 25
December, which replaced some of them in the cache during the first try at this
check; that try was thrown away and all 80 maps were made from the backed-up set.

| Formation | Measure | Light | Version 3 | Version 4 | Expected |
|---|---|---|---|---|---|
| CC-2021-GB-0017 | uncertain | local | 24.4% | 13.7% | near field's 8.8%: **only part of the way** |
| CC-2021-GB-0017 | uncertain | field | 8.8% | 8.8% | no change: yes |
| CC-2020-GB-0007 | beyond the ring | field | 36.1% | 10.9% | a sharp fall: yes |
| CC-2020-GB-0007 | beyond the ring | local | 37.8% | 10.7% | a sharp fall: yes |
| CC-2020-GB-0024 | uncertain | field | 17.5% | 17.5% | little change: yes |
| CC-2020-GB-0024 | uncertain | local | 14.4% | 13.8% | little change: yes |

- **CC-2021-GB-0017, local light:** a grainy band is still there past the ring, at
  the top, left and lower left. Just past the ring (1.04-1.13 of its radius) local
  light reads 3.2 points more as flattened than field light does; it was 12.1.
- **CC-2020-GB-0007:** all six wheel tracks are found and none is followed.
- **CC-2020-GB-0024:** the watermark is still read as crop.
- **CC-2022-GB-0007, field light:** 97% low contrast before, 20% now, so the map can
  be read. Its saved correction is poor (the tramlines are far from parallel),
  which is not the map's doing.
- **Field light is otherwise as it was:** besides CC-2020-GB-0007 and
  CC-2022-GB-0007 only CC-2021-GB-0001 moves by more than 0.05 points (beyond the
  ring, 7.4 to 6.9%).

**`field_lines`.** Lines are listed on 8 of the 20 (24 in field light, 23 in local).
By eye, all but one lie along real tramlines. **The false one** is on CC-2020-GB-0005 in field light: it
runs slantwise through the design, along its radial paths. It costs
nothing there, as the map is the same as version 3's, but it is the wrong kind of
line to list. Version 5 no longer lists it. No shape in any saved trace is left outside the map by version 4.

### New faults, both in local light

- **CC-2020-GB-0007 loses part of its outer ring.** At the shaded top, 5.6% of
  the ring's line is low contrast and 3.1% (about 10 degrees) is outside the map;
  version 3 missed 0.2%, helped by its straying over the field there. In field light
  version 4 reads more of the ring than version 3 did (91.5%, from 85.3%). The saved trace does
  not have this ring, so checking against the trace does not show the loss.
- **It reads less of the design on grainy photos.** Share of the traced
  flattened crop read as flattened, local light, version 3 to 4 (field light):
  CC-2021-GB-0007 81.9 to 77.2% (88.0), CC-2021-GB-0001 78.5 to 74.9% (81.5),
  CC-2020-GB-0005 78.5 to 76.7% (79.5). The synthetic `faint` scenes show the same
  lean. The traces are not ground truth, and may favour field light.

### So: keep `field`

Against `local`: the three points above (the grain on CC-2021-GB-0017, the
lost ring and the under-reading). For it: it leaves less uncertain on 18 of
the 20 photos, and reads the standing crop inside CC-2023-GB-0005 with less
grain. But fewer uncertain pixels are not the same as more right ones, and
real photos have no truth to tell by.

## How it was scored

- One cloud machine (Linux, the pinned packages), against unchanged `main`
  (`041588e`), run there first.
- Stages A (overhead) and B (whole pipeline), 20 designs, seeds 1–4: 1,040
  runs. Then 240 on seeds 5–6.
- Each photo was made, corrected and traced once, by `main`; both versions of
  the map read those same inputs. Scoring `main` this way gives exactly the
  scores of a direct run.
- The whole pipeline ran with a stand-in for `sips` that saves JPEGs at 4:4:4.
- Settings were chosen on seeds 1–2. **Seeds 3–4 then showed a defect in fault
  2's fix** ("Found late", below), so they shaped it too. Seeds 5–6 had been
  scored with the earlier version, but those scores were deleted unread. They were
  scored again and looked at only then, and nothing was changed afterwards.
- The watermark scenes ran on seeds 1–2 only, and stage B's shadow on 1–2, as before.

New scenes in `map_bench.py`, all overhead, each the typical field changed:

| Scene | What it is |
|---|---|
| `faint` | the two crops half as far apart, coarser grain, no tramlines, light that changes by 5% over 30 m |
| `pale_tracks` | tramlines nobody marked: each wheel track pale and 0.9 m wide |
| `pale_strips` | the same, each tramline one pale strip 2.6 m wide |
| `watermark` | white lettering, 30 px high and 70% opaque, across the ring's lower edge |

New measures: `open_err_pct` (field more than 3 m from any flattened crop, read
as flattened), `astray_pct` (share of the map led out into the field) and
`text_flat_pct` (share of the lettering read as flattened).

Reports in `data/benchmark/`: `maps-faults-base-2026-12-24` (main) and
`maps-faults-new-…`; for seeds 5–6 `maps-faults-check-base-…` and
`maps-faults-check-new-…`; and `maps-faults-text-…`.

## Result

`main` → version 4. Better / worse counts runs by wrong %.

| Stage | Condition | Light | Runs | Wrong %, median | Wrong %, mean | Wrong %, worst | ECE | Better / worse |
|---|---|---|---|---|---|---|---|---|
| A | clean | local | 80 | 0.23 → 0.23 | 0.26 → 0.26 | 0.5 → 0.5 | 0.0020 → 0.0020 | 47 / 15 |
| A | typical | local | 80 | 0.33 → 0.33 | 0.36 → 0.35 | 0.7 → 0.7 | 0.0028 → 0.0027 | 73 / 2 |
| A | hard | local | 80 | 1.29 → 1.28 | 1.53 → 1.40 | 4.8 → 3.5 | 0.0106 → 0.0102 | 45 / 31 |
| A | shadow_60 | local | 80 | 0.71 → 0.71 | 2.59 → 2.69 | 32.9 → 33.0 | 0.0057 → 0.0058 | 46 / 28 |
| A | shadow_40 | local | 80 | 0.38 → 0.37 | 0.66 → 0.62 | 4.3 → 4.3 | 0.0031 → 0.0030 | 63 / 14 |
| A | shadow_15 | local | 80 | 0.34 → 0.33 | 0.47 → 0.46 | 3.5 → 3.4 | 0.0028 → 0.0027 | 67 / 8 |
| A | faint | local | 80 | 12.73 → 3.25 | 14.05 → 4.04 | 29.4 → 12.7 | 0.1361 → 0.0171 | 76 / 4 |
| A | pale_strips | field | 80 | 9.90 → 9.81 | 9.77 → 9.22 | 19.9 → 11.4 | 0.0978 → 0.0964 | 20 / 3 |
| A | pale_strips | local | 80 | 9.80 → 9.69 | 9.67 → 9.10 | 19.9 → 11.3 | 0.0972 → 0.0957 | 72 / 4 |
| A | pale_tracks | field | 80 | 10.18 → 6.92 | 10.05 → 6.53 | 14.2 → 8.0 | 0.1004 → 0.0674 | 80 / 0 |
| A | pale_tracks | local | 80 | 10.20 → 6.81 | 10.09 → 6.42 | 14.4 → 7.9 | 0.1013 → 0.0671 | 80 / 0 |
| A | watermark | local | 40 | 1.27 → 1.26 | 1.34 → 1.33 | 2.7 → 2.7 | 0.0119 → 0.0118 | 37 / 1 |
| B | clean | local | 80 | 0.18 → 0.18 | 0.20 → 0.20 | 0.3 → 0.3 | 0.0004 → 0.0004 | 4 / 4 |
| B | typical | local | 80 | 0.23 → 0.23 | 0.25 → 0.25 | 0.5 → 0.5 | 0.0007 → 0.0006 | 12 / 9 |
| B | hard | local | 80 | 0.70 → 0.70 | 0.79 → 0.80 | 1.8 → 1.8 | 0.0019 → 0.0019 | 36 / 24 |
| B | shadow_40 | local | 40 | 0.56 → 0.58 | 0.71 → 0.72 | 4.0 → 4.0 | 0.0022 → 0.0028 | 12 / 24 |

Seeds 5–6, the untouched check:

| Stage | Condition | Light | Runs | Wrong %, median | Wrong %, mean | Wrong %, worst | ECE | Better / worse |
|---|---|---|---|---|---|---|---|---|
| A | hard | local | 40 | 1.77 → 1.75 | 2.31 → 2.25 | 7.6 → 7.3 | 0.0143 → 0.0145 | 35 / 5 |
| A | shadow_60 | local | 40 | 0.67 → 0.67 | 2.24 → 2.25 | 24.8 → 25.1 | 0.0058 → 0.0059 | 25 / 13 |
| A | shadow_40 | local | 40 | 0.35 → 0.35 | 0.48 → 0.47 | 2.5 → 2.5 | 0.0029 → 0.0028 | 31 / 7 |
| A | faint | local | 40 | 6.75 → 3.31 | 8.49 → 4.04 | 23.9 → 13.0 | 0.0499 → 0.0181 | 37 / 3 |
| A | pale_tracks | field | 40 | 9.85 → 6.99 | 9.92 → 6.61 | 14.1 → 7.7 | 0.0973 → 0.0677 | 40 / 0 |
| A | pale_tracks | local | 40 | 9.95 → 6.81 | 9.97 → 6.44 | 14.4 → 7.5 | 0.0986 → 0.0670 | 40 / 0 |
| B | hard | local | 40 | 0.71 → 0.69 | 0.82 → 0.82 | 1.7 → 1.7 | 0.0024 → 0.0023 | 24 / 15 |

**Field light on the scenes that were there before reads as on `main`:** no
run moves by more than 0.01 points. On `faint` it is exactly the same, so those
rows are left out.

- **Fault 1, local light on `faint`:** open field wrongly read as flattened
  falls from a mean of 16.0% to 0.7% (worst 39.3 → 1.6%); on seeds 5–6 from
  7.6 to 0.7%.
- **Fault 2:** the share of the map astray in the field falls from a mean of
  32% (`pale_tracks`; worst 73%) and 5% (`pale_strips`; worst 68%) to 0 on
  every run, in both lights, and on seeds 5–6 from 32% to 0.
- **Fault 3:** no change.

### What got worse

- **The map loses part of one design** (pictogram/hard/5, whole pipeline, both
  lights): 100 → 95% covered. The photo is cropped to one disc, and the
  design's own paths leave it on both sides, so they pass for a tramline and
  are followed less far. It is the only run of 1,280 that loses cover. **It
  came up on seeds 5–6, so it was left.** A possible cure, not tried: do not
  count a line that runs into the design's own broad flattened crop.
- standing_islands in a 60% shadow, local light: up to 8.4 points worse
  (22.3 → 30.8% on seed 2; 27.0 → 27.8 on seed 1). Field light is as bad there.
- Whole pipeline, 40% shadow, local light: worse on 24 of 40 runs, better on 12, by at
  most 0.14 points.
- pictogram on `faint`, local light: 0.1–0.5 points worse on all six seeds.
- pictogram on `pale_strips`, both lights: 3.4–7.1 points worse on seeds 2–4, because the map
  now covers all of it, where it had stopped at 40%, and reads the unmarked
  tramlines inside as flattened.
- On `faint`, local light now reads too little: about 0.90 of the true area.

## 1. Local light follows the crop

**Cause.** The suspected one, with a detail. Local light measures each crop's
brightness within about 6 m. Each pixel counted towards a crop by even odds,
so the grain of open field alone passed for a few per cent of flattened crop.
With no real flattened crop near to outweigh it, the flattened level sank to
the grain's, more field passed for flattened, and every round made it worse.

**Fix** (`_em_local`).
- A pixel counts towards a crop's level by how much of that crop is near by,
  not by even odds. The reading itself stays at even odds.
- Where a crop is scarce, its level is the whole field's, scaled to the light
  found near by.
- The first four rounds hold both crops to one light, so that two free levels
  cannot split the grain of one crop between them.
- It starts from the marked ring's levels, not from the overall threshold,
  which in a field with little flattened splits the grain.
- Two last rounds place the levels without pushing thin edges inwards.

`flower` on hard overhead photos has the same fault, and is only partly
better: 4.6 → 3.5% wrong on seed 1, 3.3 → 2.5% on seed 2.

**How sure the scene matches the photo: fairly, no more.** The main sign agrees:
past a thin ring, local light turns open field into grainy flattened crop, and
far more pixels are uncertain than with field light. But the scene is harsher
than the photo. On `main`, thin_outer_ring/`faint` with local light has 44–62%
uncertain pixels (the photo: 24%), and field light, which reads the photo
cleanly, reads it on two seeds of four, with 3–8% of open field wrong, and
calls the other two low contrast. The contrast and grain are guesses, and the
cause has not been confirmed on the photo.

**Tried and rejected**
- Starting from field light's reading: it still ran away.
- Counting by local share alone: robust, but 0.1–0.2 points worse on hard
  photos, and thin features came out 2–3% narrow.
- One light throughout: standing_islands/hard 0.7 → 11% wrong.
- Letting the share-weighted totals evolve with the levels, or capping or
  softening the shares: 18–29% of the faint thin ring still wrong.
- A least distance between the two levels: standing_islands/hard 2.5 → 4.4–7.1%.
- Stronger pull to the field's levels, or leaving edge pixels out: no cure.

## 2. Unmarked tramlines

**Cause.** `unmarked_tracks` takes its directions from the marked tramlines.
With none marked it did nothing, and the map followed the tracks from the
design outwards.

**Fix** (`field_lines`). A tramline crosses the whole field; a design's path
starts at the design and ends. So the map looks, in every direction, for narrow
lines that read as flattened from one edge of the photo to the other, past the
design on both sides, with standing crop beside them. It does not follow
those, and lists them in `info["field_lines"]`. It never uses them to change
what is read inside the design's surroundings.

**Found late.** The first version saw lines that were not there on nearly
every `faint` scene, mostly along the photo's edge, as its allowance for rough
edges joined loose grain up. One design lost 13% of its cover (pictogram,
faint, seed 3, field light). A line's middle must now be solid (`LINE_SOLID`:
grain reached 0.25, pale tracks 0.47 or more) and the field must be in the
photo on both sides of it. No faint scene of seeds 1–4 has a false line now, and
0.45 m wide tracks are still found in a drawn test.

**How sure the scene matches the photo: the cause in the code is certain
when no tramline is marked**, and the real map's record shows none (wheel
tracks 0%). How the real tracks look is assumed: if they are broken, curved or
dark, the map may still follow them.

**Tried and rejected:** asking for 20 m of line past the design's
surroundings (missed the middle tramline); judging lines before grain was
turned into yes or no (false lines through grainy spokes).

**Limits**
- A design whose own paths run out of the photo on both sides can be taken for
  a tramline: shown near the design, not followed beyond. This happened once
  ("What got worse").
- Unmarked tracks inside the design's surroundings are still read as
  flattened. That is most of the 5–11% wrong left in these scenes; the pale
  tracks are also drawn wider than the track the truth leaves out.

## 3. Watermark: left as it is

About 95% of the lettering is read as flattened, before and now. Three signs
were tried on printed lettering of two sizes and four strengths, and on the
same letters laid in the crop (`map_bench.py text`,
`maps-faults-text-2026-12-24.md`):

| Rule | Printed text caught | Same letters in sun-bleached crop marked |
|---|---|---|
| whiter than crop | 1–100% | 66–100% |
| no grain | 0–24% | 0% |
| pieces of one height in a row | 0–100% | 73–87% |
| white and in a row | 0–100% | 64–87% |

The best rule misses faint and solid text and blanks bleached crop, and real
designs do hold rows of small blocks. So nothing is marked. **A better way:**
someone marks the watermark on the photo, as tramlines are marked, and the map
calls it unknown for that reason. That needs the marking tools, outside this change.

**How sure the scene matches the photo:** the lettering is generic, not a copy
of that photographer's.

## Field or local

Version 4, field / local. "37 of 80": field light called the whole map low
contrast on the other 43, so they have no field score; local read them all.

| Seeds | Stage | Condition | Runs | Median wrong % | Mean | Worst | ECE | Local better / worse |
|---|---|---|---|---|---|---|---|---|
| 1–4 | A | clean | 80 | 0.23 / 0.23 | 0.26 / 0.26 | 0.5 / 0.5 | 0.0021 / 0.0020 | 66 / 12 |
| 1–4 | A | typical | 80 | 0.50 / 0.33 | 0.54 / 0.35 | 0.9 / 0.7 | 0.0042 / 0.0027 | 80 / 0 |
| 1–4 | A | hard | 80 | 1.84 / 1.28 | 2.37 / 1.40 | 17.3 / 3.5 | 0.0150 / 0.0102 | 76 / 4 |
| 1–4 | A | shadow_60 | 80 | 0.89 / 0.71 | 2.81 / 2.69 | 32.6 / 33.0 | 0.0074 / 0.0058 | 72 / 8 |
| 1–4 | A | shadow_40 | 80 | 0.58 / 0.37 | 0.81 / 0.62 | 4.2 / 4.3 | 0.0049 / 0.0030 | 76 / 4 |
| 1–4 | A | shadow_15 | 80 | 0.51 / 0.33 | 0.64 / 0.46 | 3.6 / 3.4 | 0.0043 / 0.0027 | 78 / 2 |
| 1–4 | A | faint | 37 of 80 | 6.32 / 3.37 | 8.00 / 4.82 | 20.2 / 12.7 | 0.0426 / 0.0172 | 31 / 6 |
| 1–4 | A | pale_strips | 80 | 9.81 / 9.69 | 9.22 / 9.10 | 11.4 / 11.3 | 0.0964 / 0.0957 | 78 / 2 |
| 1–4 | A | pale_tracks | 80 | 6.92 / 6.81 | 6.53 / 6.42 | 8.0 / 7.9 | 0.0674 / 0.0671 | 76 / 4 |
| 1–4 | A | watermark | 40 | 1.38 / 1.26 | 1.48 / 1.33 | 2.8 / 2.7 | 0.0130 / 0.0118 | 40 / 0 |
| 1–4 | B | clean | 80 | 0.18 / 0.18 | 0.20 / 0.20 | 0.3 / 0.3 | 0.0004 / 0.0004 | 12 / 8 |
| 1–4 | B | typical | 80 | 0.23 / 0.23 | 0.26 / 0.25 | 0.5 / 0.5 | 0.0007 / 0.0006 | 32 / 8 |
| 1–4 | B | hard | 80 | 0.72 / 0.70 | 0.83 / 0.80 | 1.8 / 1.8 | 0.0023 / 0.0019 | 44 / 30 |
| 1–4 | B | shadow_40 | 40 | 0.60 / 0.58 | 0.76 / 0.72 | 3.9 / 4.0 | 0.0037 / 0.0028 | 15 / 23 |
| 5–6 | A | hard | 40 | 2.51 / 1.75 | 3.42 / 2.25 | 17.0 / 7.3 | 0.0209 / 0.0145 | 38 / 2 |
| 5–6 | A | shadow_60 | 40 | 0.81 / 0.67 | 2.32 / 2.25 | 23.5 / 25.1 | 0.0067 / 0.0059 | 38 / 2 |
| 5–6 | A | shadow_40 | 40 | 0.48 / 0.35 | 0.61 / 0.47 | 2.5 / 2.5 | 0.0040 / 0.0028 | 39 / 1 |
| 5–6 | A | faint | 24 of 40 | 3.62 / 3.37 | 5.13 / 4.10 | 20.1 / 13.0 | 0.0192 / 0.0191 | 20 / 4 |
| 5–6 | A | pale_tracks | 40 | 6.99 / 6.81 | 6.61 / 6.44 | 7.7 / 7.5 | 0.0677 / 0.0670 | 40 / 0 |
| 5–6 | B | hard | 40 | 0.83 / 0.69 | 0.97 / 0.82 | 1.7 / 1.7 | 0.0037 / 0.0023 | 35 / 5 |

- Overhead, local light is better in every condition, and most on hard
  photos. Through the whole pipeline the two are close: local is a little
  better on hard photos, and level or better by the median elsewhere.
- Under a 40% shadow through the whole pipeline local is worse on more runs
  (23) than it is better (15), by small amounts.
- The one reason `docs/benchmark.md` gave for keeping `field` was that local
  took open field for flattened crop. On these scenes it no longer does.

**On these scenes alone, `local` would be the better default.** That was to hold
only if CC-2021-GB-0017 read cleanly with it on the Mac. It does not, so `field`
stays ("Real photos"). One caution: in poor contrast field light goes blank, where local still
gives a reading, 3–4% wrong on most `faint` scenes and up to 13%.

## Still open

- Local light on CC-2021-GB-0017 still reads some open field as flattened, so
  there may be a second cause besides the one fixed; not looked into.
- Local light loses the shaded top of CC-2020-GB-0007's outer ring.
- ~~`field_lines` can take a design's radial paths for a line across the field
  (CC-2020-GB-0005, field light).~~ Fixed in version 5, which lists what can still go wrong.
- Local light still fails in very grainy crop far from anything flattened,
  where the two crops are under about 3.5 times the grain apart.
- On a bare ring in faint crop field light calls the whole map low contrast. Local
  reads it, about 3% wrong, and does not warn (one test scene, outside the benchmark).
- standing_islands in a 60% shadow is badly wrong in both lights.

## Tests

`tests/test_cropmap.py`: `LocalLight` (fault 1), and in `WholeDesign`
`test_tramlines_nobody_marked_are_not_followed`, `test_lines_across_the_field`
and `test_loose_grain_is_not_a_line` (fault 2). On `main`'s map the thin-ring
test gives 27.8% of open field wrong against a limit of 1%, and the tramline
test 17.5% astray against 1%. Fault 3 changes nothing in the map, so has no
test. `test_grainy_crop_in_good_light_is_read` still passes.
All 487 tests pass in the venv; with plain `python3` too (182 skipped there,
as they need the packages).
