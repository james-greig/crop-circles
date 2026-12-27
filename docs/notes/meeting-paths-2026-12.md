# Paths that meet, nearly in line (December 2026)

The joint fit missed a neutrality mark on seeds 17 and 18 because it was given one line running through two spokes, one of them turned by
1 degree. The chooser (`src/geometry/choose.py`) made no such mistake, but those spokes stop 5 m short of the centre, and it ends a line only
where it sees 1 m of standing crop with no edge (`SPLIT_M`), or 5 m that cannot be seen (`HIDDEN_M`). James asked for paths that meet to be tested
before phase 3 goes on.

## What was fixed before any photo was made

**The designs** (`src/benchmark/meeting.py`, `run.py all --set meeting`). Five, alike but for one thing: in each pair of 0.8 m paths, each 12 m long, the second lies in line with
the first, is turned by 1 or 3 degrees about the place they meet, or is set over by 10 or 20 cm. Every design has the same six pairs side by side:

| Pair | What parts the two paths |
|---|---|
| touch | nothing |
| crossed | nothing, but a 1.5 m path crosses there |
| gap of 0.6 m | 0.6 m of standing crop |
| small disc | 2 m of flattened crop |
| middle disc | 4.4 m of flattened crop |
| large disc | 7 m of flattened crop, more than the chooser's 5 m |

**The runs.** Clean, typical and hard photos, seeds 1 and 2: 30 photos, 60 pairs on each kind, each pair read on its two sides. The seeds have been used before, but not these designs. Fresh seeds
are kept for a check of a mended chooser, should it need mending. The code and settings of `fit.py` and `choose.py` are those scored on seeds 17 and 18
(`867102c` has the same ones), map version 7 and its stated error included. Seeds 101 to 108 stay unrun.

**How a side is read.** An accepted shape follows a side if it runs within 0.45 m of at least half of it, facing its way. If one straight line follows both paths, it says
that the second is not turned or set over at all. If each has a line of its own, the turn or the step between them is worked out, with the error the two lines
state. An arc in place of a line counts as not read.

**The marks**, on each kind of photo. They are the plan's neutrality marks (2.7), put to these designs:

1. **Of the flawed pairs found, at least 95% are read within two stated errors.** One line through both is a miss.
2. **Of the neat pairs found, at least 95% say nothing is wrong:** one line, or two whose turn and step are both within two of their errors of none.
3. **Neat and flawed are found alike,** within 2 points.

A missed mark stays a miss. As these are neutrality marks, a miss counts under the plan's stop rule, for James to decide on. Today's tracer is read on the same photos, for comparison.
It states no errors, so it is shown only for how often it draws one line.

## Results (2026-12-28)

Everything above this line was committed before any photo was made (`7059671`) and has not been changed.

**The chooser fails this test.** Mark 1 is missed on every kind of photo, and mark 3 on hard ones. 30 photos were made and scored once; 29 gave a result. On one
(`meeting_bend_3`, hard, seed 1) the chooser stopped with an error, described below.

| Mark | Clean | Typical | Hard |
|---|---|---|---|
| flaw read within two of its errors | 68 of 95 ✗ | 74 of 96 ✗ | 45 of 80 ✗ |
| nothing read where all is in line | 24 of 24 ✓ | 24 of 24 ✓ | 24 of 24 ✓ |
| neat and flawed found alike | 100.0%, 99.0% ✓ | 100.0%, 100.0% ✓ | 100.0%, 95.2% ✗ |

How each side of a flawed pair came out:

| | clean | typical | hard | today's tracer, all |
|---|---|---|---|---|
| two lines | 68 | 74 | 45 | 162 |
| one line | 7 | 3 | 6 | 58 |
| one arc | 18 | 18 | 29 | 16 |
| with an arc | 2 | 1 | 0 | 15 |
| not found | 1 | 0 | 4 | 25 |

Read rightly, of those found (one line through both in brackets), all photos:

| Where they meet | none 0 | bend 1 | bend 3 | step 0.1 | step 0.2 |
|---|---|---|---|---|---|
| touch | 12 of 12 (12) | 0 of 12 (0) | 8 of 10 (0) | 3 of 11 (7) | 8 of 12 (3) |
| large disc | 12 of 12 (0) | 11 of 12 (0) | 10 of 10 (0) | 12 of 12 (0) | 12 of 12 (0) |
| crossed | 12 of 12 (12) | 1 of 12 (0) | 10 of 10 (0) | 10 of 12 (1) | 12 of 12 (0) |
| gap of 0.6 m | 12 of 12 (12) | 1 of 12 (0) | 9 of 9 (0) | 4 of 12 (5) | 11 of 11 (0) |
| middle disc | 12 of 12 (12) | 0 of 12 (0) | 10 of 10 (0) | 10 of 11 (0) | 11 of 11 (0) |
| small disc | 12 of 12 (12) | 2 of 12 (0) | 8 of 10 (0) | 12 of 12 (0) | 12 of 12 (0) |

By flaw, of the sides found: turned by 1 degree 15 of 72 read rightly, by 3 degrees 55 of 59, set over by 10 cm 51 of 70, by 20 cm 66 of 70.

**Nothing is invented:** every neat pair is read as in line. **Where more than 5 m is hidden** the two paths are kept apart, and 45 of 46 flawed sides are right. The trouble is where
the chooser may carry a line across.

### Why: two causes

**1. A step drawn straight: the right reading was never on offer.** 16 sides come out as one straight line, three of them with a step of 20 cm, on clean photos too. Nothing in what the chooser says
warns of it: the line's bow is close to none, because a step is not a bow. A suggested line is cut only where the crop shows a gap or hides 5 m. Two paths that touch
show no gap, so if the proposers suggest only the long line, no two shorter ones are ever weighed. The true lines were added to the proposals on seven of these photos. On the three clean and typical ones with a step
(`step_10cm` clean 1 and typical 2, `step_20cm` clean 1) all 12 sides then came out right; on `step_10cm` hard 2 seven of 12, where it was five. On the clean ones two lines
are better by 17 to 27 numbers: no close call.

**2. A turn of 1 degree drawn as one gentle arc: the price.** Offering the true lines changes only two sides of 36. An arc needs 5 numbers and two lines 8. The arc
(radius about 720 to 1,100 m) lies 3 to 7 mm from the true edge in the middle and 25 mm at most. In 26 of the 29 cases weighed it is 0.8 to 2.7 numbers cheaper. So the photo can hardly tell the two
apart. The bend is not hidden, but it is said to be a curve. The chooser lists another reading only within 0.75 numbers, so it does not mention the two lines.

### A fault: the chooser can stop with an error

`choose()` looks for a better list up to four times (`ROUNDS`). If the fourth look still finds one, it goes on with the new list but the old margins, and stops with a
`KeyError`. One photo in 30. Not mended here.

### What this means

- The neutrality marks passed on seeds 17 and 18 do not carry over to paths that meet. **Under the plan, a missed neutrality mark may be mended once; if it then fails, the work stops.** One
  attempt has already gone on another neutrality miss (the oval, version 6). Whether this fault may have its own is for James to decide.
- A mend, not built: (a) whenever a line or arc is weighed, also weigh it cut in two where its own points break best, so that two shapes compete on price; (b) where one arc and two lines come
  within about 3 numbers, say both; (c) work the margins out again after the last look. None gives credit for neatness, or for a flaw.
- With (b) the 1 degree pairs would still not be read within two errors as mark 1 asks, only said to be open. Whether that is enough must be settled before the mend is checked.
- The mend needs a check on seeds not used here, and the checks of step 5 run again, since (a) changes what every photo offers.

**Limits.** Synthetic photos, one width of path (0.8 m), one length (12 m), one direction. The two sides of a pair are not separate events. The causes were weighed on 7 of the 30 photos.
Today's tracer draws 58 of these flawed sides as one line, so it is no better; it states no errors.

**Tests.** All 924 pass (62 files, Python 3.11, 2026-12-28).

Files: `data/benchmark/meeting-paths-2026-12-28.csv` (every side of every pair, the chooser's and today's).
