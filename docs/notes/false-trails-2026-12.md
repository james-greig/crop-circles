# Trodden trails drawn as straight paths (December 2026)

Visitors trample trails across a formation. The tracer drew short straight pieces of them as clean paths. This is what keeps them, what tells them from
true paths and what does not, the mend, and its check.

A **false path** here is a straight path of which under 35% of the edges lie by the design's. Everything is judged on synthetic photos, where the design
is known. Hard photos have three trails each, rough ones one, typical ones none.

## The cause, on used seeds

150 used photos (116 hard, 28 rough, 6 typical), traced by main's tracer (`e0b2882`; `vectorise.py` is the same file in `74d4121`). It draws 392 false
paths, 1,940 m, on the hard photos, 33 (157 m) on the rough and none on the typical.

- **What keeps them.** `thin_paths` finds a run straight for 2 m or more; `extend_ends` then keeps it if one end comes within 2 m of a ring or another
  path. No test of straightness follows: that of pull request 115 (`_stray`) is only for paths that meet nothing.
- **What they touch.** Of 368 on the hard photos, 169 touch a ring at one end and nothing at the other, 53 another path, 34 a ring and something else;
  112 have both ends just short of touching.
- **What they are like**, middle value and the middle 90%:

| | false, hard | true, hard | false, rough | true, rough | 20 real formations (412 paths, truth not known) |
|---|---|---|---|---|---|
| Length, m | 4.4 (2.7-9.4) | 25.2 (4.7-25.6) | 4.5 (2.3-7.8) | 9.9 (2.7-25.2) | 4.9 (2.7-14.4) |
| Straying of the crop's middle, m rms | 0.18 (0.10-0.30) | 0.05 (0.03-0.14) | 0.17 (0.12-0.24) | 0.14 (0.09-0.21) | 0.16 (0.08-0.30) |
| Width, m | 0.58 | 0.59 | 0.52 | 0.63 | |
| Contrast | 22 | 23 | 14 | 20 | |

**What does not tell them apart.**

- Straying with one limit for all photos: 0.17 m on every path would take out 46% of the paths on the real formations, and over a third on eight of
  the eleven that have any.
- Straying read over 0.5, 0.8 or 1.2 m, or against its own jitter: trails and true paths in rough crop overlap as much.
- Crop that carries on crookedly past the path's end: 27% of the trails, but also 20% of the paths on real formations.
- Width, contrast, and how much of the path is flattened.

**What does, on sharp photos only.** Straying against how rough the photo's own crop edges are. The edge along the circles found strays 0 to 0.25 m on
hard photos, 0.26 to 0.32 m on rough ones and 0.14 to 0.37 m on the 20 real formations. Where that is small, a path that strays is a trail. Where it is
large, nothing found here tells the two apart.

## The mend

`leave_trails` in `src/geometry/vectorise.py`, measured layer only. A path is left out if it is under 15 m long (no false one was longer) and the middle of
its crop strays more than 0.17 m, the limit already there, **and** more than twice as far as the crop's edge strays from the circles found
(`edge_rough`). With no circle to say how rough the crop is, nothing is left out.

Its crop is not hidden: it goes to the areas and comes out as a ragged outline, which is what damage looks like. The ends of each path left out are kept in
the trace's `info["trails"]`. The search for thin curves still treats that crop as spoken for: in a first version it drew a 26 m false curve there.

The tidied layer does not use the rule. Averaging smooths the ring's edge, so it reads as sharp whatever the crop: on three real formations the rule would
have taken 10 paths from the tidied layer.

On the used photos (the limits were chosen on them, so this is no check):

| 116 hard photos | before | after |
|---|---|---|
| False straight paths | 392, 1,940 m | 184, 829 m |
| Other straight paths, m | 7,097 | 7,081 |
| Shapes found, of 1,004 | 793 | 793 |
| Edges found | 1,351 | 1,351 |
| Line on nothing, m | 1,013 | 969 |
| Line on damage, m | 5,756 | 6,006 |
| Small discs with a line along half their edge, of 8 | 6 | 5 |

The 28 rough and 6 typical photos are traced exactly as before.

## The check: marks set before it was run

Once, on seeds never used, 166-184: 152 photos. Old tracer and new on the same photo, on one machine, by
`lone_paths_bench.py` of the branch `geometry/missed-shapes`.

- hard (96): the 20 designs of the suite, seeds 166-168; `bare_ring`, seeds 169-184; the five `meeting_*` designs, 169-172
- rough (36): `rough_bench.py keys --seeds 173-178`
- typical (20): the suite, seed 179

Marks:

1. Metres of false straight path on the hard photos fall by at least 40%.
2. Shapes found: no fewer on the hard, rough or typical photos, and on no design.
3. Edges found: no fewer on any of the three.
4. Metres of the other straight paths on the hard photos fall by no more than 1%.
5. Line on nothing: no more on any of the three.
6. Small discs (radius under 3 m, under 6 m of edge to see) with a line along half their edge: no fewer. (On the used photos one was lost.)
7. False path on the rough photos: no more.

## The check: result

Run once, 29 December 2026, code as of `3b5c6a7`. **Six marks are met and one, mark 4, is missed.** Per photo: `data/benchmark/false-trails-2026-12-29.csv`.

| Mark | | before | after | |
|---|---|---|---|---|
| 1 | False straight path, hard, m | 1,492 (327) | 658 (152) | met: 56% less |
| 2 | Shapes found: hard, of 845 / rough, of 455 / typical, of 163 | 628 / 230 / 141 | 628 / 230 / 141 | met; no design down |
| 3 | Edges found: hard / rough / typical | 1,061 / 417 / 219 | 1,061 / 417 / 219 | met |
| 4 | Other straight paths, hard, m | 3,712 | 3,654 | **missed: 1.6% less, 1% allowed** |
| 5 | Line on nothing: hard / rough / typical, m | 405 / 440 / 23 | 397 / 440 / 23 | met |
| 6 | Small discs with a line: hard, of 20 / rough, of 18 | 18 / 8 | 18 / 8 | met |
| 7 | False path, rough, m | 192 | 192 | met |

All 36 rough and 20 typical photos are traced exactly as before, so marks 5 to 7 are met there because nothing changes. Line on damage on the hard photos
rises from 4,939 to 5,229 m: the trails' crop is now drawn as ragged outlines. So the mend does not remove the trails from the drawing; it stops calling
them straight paths.

**The miss.** Nine paths that do not count as false are left out, 58 m in all, on 8 of the 96 hard photos:

- Five, 42 m, follow the design: a 13.2 m piece (70% of its edges by the design's) on `spokes` seed 168, and pieces of 6.0 to 10.2 m (99 or 100%) on
  `spokes` and `spokes_one_missing` seed 167, `flower` seed 166 and `meeting_bend_3` seed 172. These are real losses: true paths no longer drawn
  as paths. No shape or edge is lost by the scorer's count, as their crop is still drawn, as an outline.
- Four, 16 m, have 35 to 44% of their edges by the design's and most of the rest on damage: just over the line that defines a false path.

The mend was not changed after this. The used photos had shown a loss of 0.2%, and give nothing to choose a better limit by; choosing one from these nine
paths would be tuning on the check. So the reserve seeds, 185-203, are not used.

## The ordinary benchmark, old against new

`run.py all`, stage B, seed 1, sets suite, thin, harder, departures and empty: 123 photos, both tracers on one machine. Per layer:
`data/benchmark/false-trails-ordinary-2026-12-29.csv`.

- **Tidied layer**: the same in every photo.
- **Measured layer, clean and typical**: the same but for `thin_curves` on one photo of each. There straight pieces drawn along a thin curve go (9 to 7 and
  7 to 4 paths) and the overlap rises by 0.009 and 0.010.
- **Measured layer, hard**: 37 of 40 change. Overlap with the design is better on 22 and worse on 14, by 0.008 at most either way; the mean moves
  by under 0.001. **The distance of the worst tenth of the edges is worse on 17 and better on 8** (mean on the suite 1.42 to 1.46 m, on the harder set 0.49
  to 0.63 m), and more trampled crop is drawn on 23, less on 12: ragged outlines again.
- **One probe is lost**: on `ragged_gap`, hard, 2.5 m² in two pieces is drawn as flattened inside the ragged ring where the crop stands (before: none).
- The empty fields fail as before: no circle is found where one was marked.

## Real formations

The 20 saved formations, traced old against new from the same corrected photos and maps: **every shape in both layers is the same on all 20**, and
no path is left out. So the mend changes no saved trace, and helps none of them either.

## Limits

- It helps only on photos with crop sharper than on nearly all the real ones held. That it helps at all is seen on synthetic photos only.
- The trails' wobble is the generator's own: a real trail may stray more or less than these do.
- On hard photos 152 false paths of 327 stay: those that stray little, or in photos with no clear circle or a rough one.
- Some true paths are lost (mark 4). James decides whether that is worth it.
- A trail left out is drawn as a ragged outline, not removed.

**Seeds.** Chosen on: 150 photos with seeds from 0-97 and 109-165. Check: 166-184, once, now used. 185-203 not touched. 98-100 and 101-108 not used.

## Tests

On this branch: 921 tests run, none fails, 2 skipped. Main has since taken the work on the held-back drawings, which changes `vectorise.py` too. In a trial
merge with that main (`3c40772`): no conflict; 939 tests run, none fails; the 20 real formations come out as that main draws them, in both layers; on 19 of the
check's hard photos the measured layer is the one this branch draws.
