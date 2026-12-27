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
