# A second batch of new drawings (31 December 2026)

65 exploration formations had an overhead photo of 600 px or more on the shorter side and no drawing. All 65 photos were looked at.
The 27 whose main ring is whole in the photo were chosen before any was corrected or traced, as the correction needs that ring.
The other 38 have no main ring, are cut off by the photo's edge, or are not a crop design at all. Tracer and corrections: main b90a487.

| Outcome | Formations |
|---|---|
| Usable, now drafts on the site | 14 |
| Traced, but not usable | 8 |
| Size not to be trusted, not traced | 4 |
| The correction crashed | 1 |

"Usable" is judged by eye beside the photo. The faults of each are in its draft's `note`. CC-2016-GB-0038 has none that was seen;
CC-1995-GB-0130, CC-2015-GB-0021 and CC-2018-GB-0007 are close to their photos.

## What went wrong in the rest

**Traced, not usable.** Causes as read by eye from the pictures, not tested. In each the tracer takes light, shadow or crop texture for the design:

- light falling along the laid crop reads as standing crop: CC-2020-GB-0037, a plain disc, gets large false holes; CC-1995-GB-0017
  loses half its ring;
- low sun, uneven crop or crop of nearly one colour gives false patches over open field: CC-2015-GB-0032, CC-2019-GB-0020,
  CC-2026-GB-0012, CC-2026-GB-0020;
- young or flowering crop with soft edges: CC-1996-GB-0001, CC-1996-GB-0003.

**Size not to be trusted.** CC-2016-GB-0009, CC-2016-GB-0013, CC-2020-GB-0033 and CC-2023-GB-0024 have tractor tracks that a person sees plainly.
The finder took wrong ones. Marked by hand, most were refused ("no pair of wheel tracks found at this mark"), and the sizes that came out are
uncertain by 18 to 398%. Hand marks did mend two others, CC-2015-GB-0013 and CC-2020-GB-0037.

**Crash.** CC-2018-GB-0012 stops with a division by zero in `camera.metres_per_unit` (the fitted wheel gauge is 0), with the tracks found or
marked by hand. CC-2020-GB-0037 did the same until its tracks were marked. Not mended.

## What follows

- The largest single cause of loss is the light: the tracer needs to tell the direction of the lay from standing crop.
- Next to it, tractor tracks that are pale, or run through laid crop, are not found even where they are marked.

## Four more, from a circle inside the design

The same day the 15 undrawn formations with photos of 800 px or more were looked at again. The correction needs a whole circle, not an outer one: any clear
round part will do, with an extent marked round the rest (`outside-ring-2026-12.md`). Five had one, chosen before any was corrected. Tracer and corrections: main 2af5f10.

| Formation | Corrected from | Outcome |
|---|---|---|
| CC-2022-GB-0013 | the larger ringed circle | draft, close to its photo |
| CC-2022-GB-0014 | the middle disc | draft, as measured only |
| CC-2020-GB-0035 | one of the four large rings, partly hidden | draft |
| CC-2025-XX-0001 | the middle disc | draft, with serious faults |
| CC-2021-GB-0003 | the upper ring | not usable: laid and standing crop are nearly one green |

- **The frame.** The corrected image is cut 0.75 of the marked circle's size beyond it, which cuts off a design much larger than its circle. `rectify.MARGIN` was set
  to 8 for three of them, in the script only. The frame should follow the extent; not built.
- **CC-2022-GB-0014** has one arm out of line. Evening out over five turns moved that arm by about a third of its disc, so the draft was made
  without it, traced from the start. (`vectorise.py --measured` on the finished draft gave a worse drawing: it starts from that draft's ring, not the first trace's.) The
  tracer did not notice by itself.
- **CC-2020-GB-0035** was traced twice: its first outline took in crop laid by the wind.
- How far a small circle's correction holds at the far ends of a design has not been measured.

Of the other ten, CC-2020-GB-0033 and CC-2020-GB-0037 were tried above. CC-2023-GB-0011, CC-2023-XX-0001 have no whole circle; CC-2020-GB-0002 and CC-2022-GB-0003
only very small ones; CC-2013-GB-0033 and CC-2013-GB-0035 are cut off; CC-2020-GB-0034 is a laid patch and CC-2025-GB-0006 a chalk figure.

## Five more, from the photos of 600 to 799 px

On 1 January 2027 the 25 passed-over formations with photos of 600 to 799 px on the shorter side were looked at again in the same way. Fifteen had a whole, or mostly whole,
circle to correct from, chosen before any was corrected. Tracer and corrections: main 828187c; `rectify.MARGIN` 8 in the script for all.

| Outcome | Formations |
|---|---|
| Draft, close to its photo or good overall | CC-2026-GB-0008, CC-2018-GB-0030, CC-2024-GB-0008 |
| Draft, with serious faults | CC-2023-GB-0017, CC-2024-GB-0004 |
| Traced, not usable | CC-1998-GB-0051, CC-2015-GB-0014, CC-2015-GB-0028, CC-2017-GB-0019, CC-2023-GB-0014, CC-2024-XX-0001 |
| No size to be trusted, not traced | CC-1995-GB-0013, CC-2013-GB-0026, CC-2017-GB-0033, CC-2026-GB-0001 |

- **CC-2024-GB-0008** is shown as measured: evening out over two turns straightened its curved arms. It was traced twice, as its first outline took in scraps of tractor track.
- **Why six are not usable,** by eye, not tested: laid and standing crop of nearly one colour or brightness (CC-1998-GB-0051, CC-2015-GB-0014, CC-2024-XX-0001), and many thin
  lines or small rings in a small photo (CC-2015-GB-0028, CC-2017-GB-0019, CC-2023-GB-0014).
- **Why four have no size:** the finder took no tractor tracks, or one pair. Marking tracks by hand on three of them (CC-1995-GB-0013, CC-2013-GB-0026, CC-2017-GB-0033) changed
  nothing; CC-2026-GB-0001 was not marked, as it is steeply oblique.
- The marked circle's edge was found in the photo on two of the five drafts only (CC-2024-GB-0004, CC-2024-GB-0008). The others rest on the circle as marked by eye, with the tractor tracks.

Of the other ten, CC-1996-GB-0059, CC-1997-GB-0065 and CC-2026-GB-0016 have no whole circle; CC-2012-GB-0043, CC-2017-GB-0028, CC-2017-XX-0002 and CC-2018-GB-0014 only small or
part-hidden ones; CC-2016-GB-0010 and CC-2018-GB-0026 are cut off; CC-1997-US-0003 shows no readable design.
