# Measured edges (phase 3, step 2; December 2026)

Code: `src/geometry/boundaries.py`, tests `tests/test_boundaries.py`, benchmark
`src/benchmark/edge_bench.py`. Nothing in `data/geometry` was changed, no real
record was written (`evidence.PAUSED` is untouched), and step 4 was not started.
Built on `main` at `7557b6b`, before map version 5.

@@HEAD@@

## What it does

1. **Finds** each edge with the probability map, at its 50% line. The line is cut
   wherever the map is unknown (wheel tracks, low contrast, outside the photo).
   Nothing is joined across a cut.
2. **Places** it in the photo as taken, at a point every 3 px. The brightness of
   each crop is read 2–5 px its own side of the edge, near that spot. The edge
   is where the photo passes halfway between the two. It is looked for no more
   than 4 px from the map's edge, nor past the middle of the crop on either side.
3. **Keeps both positions**, in photo pixels, each with its stated error. A point the
   photo cannot place keeps only the map's position, and says why.

No point is moved towards a circle, a line, a centre or its neighbours. Neighbours
are used only to read how bright each crop is, and which way the edge runs. Two
kinds of small thing are left out, and counted: closed specks under 12 px round,
and cut-off pieces under 3 px long.

## Synthetic photos

How they were scored:

- The whole correction runs, then the map, then the edges. Edges are held against the
  design's true outline, through the true camera.
- 20 library designs on seeds 1 and 2, and the two designs with planted departures on
  seeds 1–4, each clean, typical and hard: @@N@@ photos. Seeds 101–108 were not run.
- Settings were chosen on seeds 1 and 2 of the departures and the first designs of seed 1,
  before the other photos were made. They were fixed before any real photo was read.
- The vectoriser itself is skipped to save time; the line tracer's ring and tramlines are
  used instead. One photo done both ways gave the same middle error within 0.2 mm.

Full tables: `data/benchmark/edges-2026-12-25.md`; per photo: `edges-2026-12-25.csv`.

@@SYNTH@@

## Real photos

This cloud machine cannot reach the photos' site, so the 20 exploration formations
were read on James's Mac by another session, with this code (`c044d8d`, `81a51d3`,
`7d10919`). Its write-up is `docs/notes/real-photo-checks-2026-12-25.md` on branch
`geometry/real-checks-2026-12-25`. **I have its figures, not the photos, and have not checked them
myself.** Later commits change how things are counted and one reason's
wording, not where any edge is placed.

"Over two" is the share of points whose two positions are over two stated errors apart.

@@REAL@@

### Many real edges cannot be placed at all

@@PLACED@@

### Colour does not rescue them

The map tells the two crops apart by a mix of colours, so I tried placing edges by
that mix (`edge_bench.py colour`, and `real --colour`). On made pictures whose crops differ only in
colour it looked good: brightness placed nearly nothing; colour placed 27–100% of a
disc's points, with a middle error of 0.2–0.6 px. On the 20 real photos it hardly helped:

- it placed points brightness could not for 0.6% of points in the middle photo, and 6.3% at most
  (CC-2021-GB-0001);
- on 19 of 20 photos it placed fewer points than brightness did;
- where both placed a point they mostly agreed, but 16.8% were over two stated errors apart on
  CC-2021-GB-0004, and 7.6% on CC-2020-GB-0024.

**The made pictures were kinder than real photos.** Colour is not used in any record;
the option stays only so that the trial can be repeated.

## The stop rule

The plan: stop before step 4 if real edges are so ragged that map and photo differ
by more than their stated errors on most exploration photos. It does not say how to
count, so I had to choose. The first count was fixed before any real photo was read.
**The other two were chosen after seeing the results.** A photo differs when over 5% of its points do.

| How it is counted | Real photos over 5% | Stop rule |
|---|---|---|
| Fixed in advance: placed points only | 8 of 20 | not met |
| Only points with room to show a disagreement; no step in the photo counts as one | 13 of 20 | met |
| Every point; no step counts as disagreement | 20 of 20 | met |

- The first is too lenient. In narrow crop the search stops at half the crop's width,
  often less than two stated errors, so those points can hardly ever disagree, yet
  they fill the total.
- The third is too strict: it counts points that could not have shown a step.
- The second is the fairest of the three, but it was suggested by the results themselves.

@@STOPSYNTH@@

**So the rule is not settled by a figure alone. It is for James to decide, and step 4 should wait.**

@@REC@@

## Faults

@@FAULTS@@

## What the file format cannot hold

`evidence.py`'s format was followed as it is. It has no place for:

- a link between the two ends of an edge cut by a wheel track, or how long the gap is. Hidden
  edge shows only as two marked ends, and an edge hidden all along leaves nothing;
- how many specks were left out, and how long they were;
- how alike neighbouring points' errors are. A fit that treats points as independent will claim too
  small a margin;
- the room a point had to move, which the fairer count needs.

Real files are larger than the plan's 35–70 KB: 76–305 KB, 116 KB in the middle.

## Unsettled

- How the stop rule is to be counted, and so whether step 4 starts.
- Why real edges have so little contrast in brightness, and whether the map alone is good enough there.
- The size of the map's error on real photos: there is no truth to hold it against.
- Whether map version 5 changes any figure here. The Mac check of version 5 found its maps
  identical on the 20 real photos; the synthetic figures here were not run again.

## To run it again on the Mac

```bash
git fetch origin claude/lucid-heisenberg-o049m1 && git switch --detach origin/claude/lucid-heisenberg-o049m1
```

```bash
~/research/crop-circles-env/bin/python src/benchmark/edge_bench.py real --csv data/benchmark/edges-real-final.csv --md data/benchmark/edges-real-final.md
```

It takes the photos from the cache; `python3 src/benchmark/fetch_photos.py` fetches any that are missing.
Its report gives all three counts for each formation.
