# Shapes missed on rough photos (28 December 2026)

James asked why the tracer misses shapes on rough photos, and for the biggest cause to be mended.

## Mostly they are not missed: they are drawn in pieces

114 rough synthetic photos, seeds 41-59. A shape counts as found when one drawn edge follows each of its edges, at least 80% of it within 0.3 m.
Today's tracer finds 34.5% of the shapes. But 89.7% of the true edge has some drawn line within 0.3 m. The rest of the gap is lines that are broken or
wobble.

**The biggest cause**: a thin straight path was kept as a path only if one end came within 2 m of a ring or another path. One that stands alone was
handed to the areas, and came out as a ragged outline with gaps. Of the 1,368 edges of 0.8 m paths that show well enough to judge, 926 were drawn mostly by outlines, and 5% of those
were found; of the 496 drawn by paths, 50%.

## The mend

`thin_paths` now also keeps a path that meets nothing (`ALONE_*`) if it is at least 5 m long, the map has flattened crop along at least 80% of it, its
centre line bows no more than 0.15 m off straight, and it does not run from one wide area to another. That crop is mostly drawn either way,
as one path or as a ragged outline, but not always: see the fields with only a ring, below.

The last two limits came from a real photo. Without them, on CC-2020-GB-0007, nine pieces of a ring between the spokes became straight
paths. They are arcs, and bow 0.3 m. The synthetic score had not shown it.

Tried and dropped: judging how even a path's width is by thirds of its length (135 shapes against 133 on 19 photos: not worth a rule).

## On photos already seen (seeds 41-59)

| | before | after |
|---|---|---|
| Shapes found, of 1,450 | 500 (34.5%) | 773 (53.3%) |
| Edges of thin straight paths found, of 1,706 | 365 | 894 |
| All other edges found, of 1,050 | 520 | 520 |
| True edge followed by some line | 89.7% | 89.3% |
| Line on nothing, m | 2,206 | 1,826 |

No photo has fewer shapes found. **All but one of the 273 gained are on the three designs made of free-standing straight paths** (`meeting_*`), which are half the photos.
The other eight designs hardly change, so the size of the gain says as much about the test's designs as about the tracer.

## On the 17 saved formations (first version)

The measured and the shown layer are the same on 16. On CC-2020-GB-0023 one path 7.5 m long, drawn in two broken pieces before, is one path; the
outline beside it is cut differently at the junction. Nothing saved has been replaced.

## The first check (seeds 109-127): one mark missed

Marks, set before it was run:

Seeds 109-127, never used, once: `rough_bench.py keys --seeds 109-127` (114 photos). Old tracer (`f56507a`) and new on the same photo, by
`src/benchmark/lone_paths_bench.py`.

1. Shapes found rise by at least 10 points.
2. Edges that are not of thin straight paths: no fewer found, less 1% of those found before.
3. Line on nothing is no more than before, and true edge followed by some line falls by no more than 1 point.
4. No design has fewer shapes found.

Result: shapes found 491 to 748 of 1,450 (33.9% to 51.6%); other edges 497 and 497; line on nothing 2,210 to 1,816 m; no design with fewer. **True edge
followed fell from 89.6% to 88.3%, over the 1 point allowed: a miss, and it stays one.**

Looking into it, on those photos:

- The measure leaves out a line of which less than half runs along the edge. A path 24 m long whose two halves are two true edges, drawn as one path
  within 0.1 m of both, counts for neither. With no line left out, the share rises from 92.6% to 94.0%.
- **But one loss was real.** A disc 2 m across on a 0.8 m path (`small disc` in meeting.py) is found as a disc by neither tracer, but the old ragged
  outline went round it on 28 of 57 photos. The one straight path did on 4: it hid something that is there.

## The second version

A path that stands alone is now left as it was if, clear of its ends and of other paths, the flattened crop reaches 0.35 m or more past both its
edges at once (`ALONE_SWELL_M`). On the used photos (seeds 41-59) that holds back 21 of the 25 such paths with a disc and 12 of 295 without.

| Seeds 41-59 | before | first version | second |
|---|---|---|---|
| Shapes found, of 1,450 | 500 | 773 | 757 |
| True edge with any line along it | 92.4% | 94.0% | 93.9% |
| Small discs with a line along half their edge, of 57 | 37 | 14 | 32 |
| Line on nothing, m | 2,206 | 1,826 | 1,872 |

## The second check: marks set before it was run

Seeds 128-146, never used, once, in the same way (114 photos).

1. Shapes found rise by at least 10 points.
2. Edges that are not of thin straight paths: no fewer found, less 1% of those found before.
3. Line on nothing is no more than before, and true edge with any line along it does not fall. (The share by the first check's measure is reported too.)
4. No design has fewer shapes found.
5. Small discs on a path with a line along half their edge: at least 80% as many as before.

Result, one mark missed again:

| Seeds 128-146 | before | after | mark |
|---|---|---|---|
| Shapes found, of 1,450 | 485 (33.4%) | 735 (50.7%) | 1: pass |
| Edges not of thin straight paths found, of 1,050 | 502 | 502 | 2: pass |
| Line on nothing, m | 2,195 | 1,884 | 3: pass |
| True edge with any line along it | 92.5% | 93.8% | 3: pass |
| Designs, and photos, with fewer shapes found | | none | 4: pass |
| Small discs with a line along half their edge, of 57 | 31 | 20 | **5: miss** (65%, 80% needed) |

By the first check's measure the true edge followed went from 89.6% to 90.0%.

**Why the discs were lost** (looked at afterwards, so these photos are used):

- 7 of the 11 sit where two paths found apart end. `_swell` leaves out the last 1.5 m of each path, where it may run into something, so it cannot see them.
- 4 lie along one path, but the crop reaches only 0.23 to 0.30 m past its edges, under the 0.35 m limit.

Not mended here. A next version would have to look at the ends too, be tried on used photos, and be checked on seeds from 147 up. Neither tracer
finds any of these discs as a disc.

The numbers for each photo are in `data/benchmark/missed-shapes-2026-12-29-first.csv` and `-second.csv`. The scorer, `lone_paths_bench.py`, is on the branch
`geometry/missed-shapes`: it needs `choose_bench.py`, which is not on main.

## Fields with only a ring: it can invent a path

The ordinary benchmark's `empty` set, stage B. On `empty_field` neither tracer gives a trace. On `bare_ring`, seeds 1-8, everything traced off the ring is invented:

| 8 photos each | before | after |
|---|---|---|
| Typical: invented, m² in all | 0 | 0 |
| Hard: invented, m² in all | 77.2 | 77.9 |
| Hard: invented pieces in all | 119 | 125 |

On 2 of the 8 hard photos a false straight path appears, 5.8 m and 6.2 m long and 0.6 m wide, mostly over visitors' damage; the second takes the place of
a false outline. The area is small, but a clean straight path looks more like a design than a rag does.

## The rest of the ordinary benchmark (stage B, seeds 1-2, typical and hard)

| Set | Runs | Measured layer |
|---|---|---|
| suite | 80 | the same on 78; on 2 hard photos a false path, 10.6 m and 12.8 m long, partly over visitors' damage |
| thin | 12 | the same on 10; on 2, a true path more (22.3 m, 14.0 m). Shapes found on hard photos 92.9% to 94.1% |
| harder | 56 | the same on all; the tidied layer differs on one |
| departures | 8 | the same scores on all |

The two false paths cost overlap: `out_of_round` hard seed 2, 0.918 to 0.907; `thin_outer_ring` hard seed 2, 0.938 to 0.932.

## Where the second version left it

A large gain on free-standing straight paths in rough crop, almost none on the formations saved so far, and two faults: it still hides some small discs, and
now and then it draws trampled ground as a clean straight path. Not merged. To mend first: look for a disc at a path's ends too, and tell a trampled trail
from a path.

## The third version: both faults mended

James's word on 29 December: "Mend them first". Worked out on photos already used (seeds 109-146, and 61 hard photos of the ordinary designs, seeds 1-4
and 1-8 for `bare_ring`).

**Discs.** A disc where two paths end could not be seen, because the other path's own strip had been cut out of the crop looked at. Paths on the same
line are now left in, the crop is looked at to 1 m past each end, and how far it reaches past both edges is averaged over 1.2 m; 0.26 m is the limit. An
end that runs into a wide area is still left out. Of 71 paths with a disc on them this catches 87% while holding back 5% of the 512 without; the old
rule caught 49% at the same cost.

**Trodden trails.** Length, width and contrast do not tell a trail from a path. Its crookedness does: the middle of the crop strays 0.18-0.35 m (rms) from the
straight line on 6 of 8 false paths, and 0.17 m or less on 95% of true ones, in crop this rough. That is the limit (`ALONE_STRAY_M`), and the least
length goes from 5 m to 6 m. A stretch of trail that is straight for 6 m still passes.

| Seeds 128-146, the 66 photos where such a path is found | before | second version | third |
|---|---|---|---|
| Shapes found, of 1,074 | 295 | 545 | 520 |
| Small discs with a line round them, of 57 | 31 | 20 | 29 |

**Today's tracer already does the second thing far more.** On the 61 hard photos it draws 222 false straight paths, 1,132 m in all, nearly all of them trails that
touch a ring; the second version drew 228, the third 224.

On the 17 saved formations both layers are the same as main's in every shape, so no saved trace gains from this. Running them caught a mistake: a new function had the
name of an older one and replaced it, which changed eleven tidied layers. `tests/test_names_once.py` now fails if a name is defined twice.

## The third check: marks set before it was run

Once, on seeds never used: rough photos, seeds 147-165 (114), marks 1 to 5 as in the second check; and hard photos of the 20 designs of the ordinary
suite, seeds 147-148, with `bare_ring`, seeds 147-150 (44 photos):

6. False straight paths (under 35% of the edge by the design's): no more than 2% more metres of them than today's tracer draws.
7. Shapes found on the hard photos: no fewer.

Result: all seven marks met, two of them narrowly (5 and 6).

| Seeds 147-165, 114 rough photos | before | after | mark |
|---|---|---|---|
| Shapes found, of 1,450 | 498 (34.3%) | 706 (48.7%) | 1: pass |
| Edges not of thin straight paths found, of 1,050 | 500 | 500 | 2: pass |
| Line on nothing, m | 2,173 | 1,915 | 3: pass |
| True edge with any line along it | 92.2% | 93.3% | 3: pass |
| Designs, and photos, with fewer shapes found | | none | 4: pass |
| Small discs with a line along half their edge, of 57 | 32 | 26 | 5: pass (81%, 80% needed) |
| **44 hard photos** | | | |
| False straight paths, m | 670 | 681 | 6: pass (1.6% more, 2% allowed) |
| Shapes found, of 330 | 254 | 254 | 7: pass |

The faults are smaller, not gone: six fewer discs have a line round them, and one false path, 11.7 m long, is new on one hard photo of a bare ring.
206 of the 208 shapes gained are on the three `meeting_*` designs. By the first check's measure the true edge followed went from 89.2% to 89.0%.
The check ran on the branch with the scorer, whose crop map is a later version than main's; the tracer does not read that map, and `vectorise.py` is the same file.
Each photo's numbers are in `data/benchmark/missed-shapes-2026-12-29-third.csv`.

## The ordinary benchmark and the tests, third version

Stage B, typical and hard. The sets' measured scores are the same as main's on all 80 suite photos, 56 `harder`, 8 `departures` and 16 `bare_ring` (seeds
1-8): the four false paths of the second version are gone. On `thin`, 2 of 12 have one true path more, as before. All 915 tests: none failed, 2 skipped.

## Where this leaves it

A large gain on free-standing straight paths in rough crop, none on the formations saved so far. A disc on a path can still be hidden, and a trail
straight for 6 m can still be drawn as a path; today's tracer draws many of those already. Whether to merge is James's decision.
