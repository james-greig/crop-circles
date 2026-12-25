# The joint fit, with the shapes given (phase 3, step 4)

Code: `src/geometry/fit.py`, tests `tests/test_fit.py`, scorer `src/benchmark/fit_bench.py`.

## The marks, written before any result was seen

Committed on 2026-12-26 before the fit had been run on any photo.

**How each photo is scored.** A synthetic photo goes through today's whole pipeline. Today's trace and the new fit are read
on that same photo, on this machine. Both are carried to the ground through the true camera, and each true edge is read
from them in the same way: the circle or line nearest to what was drawn along the part of the edge that can be seen.

**Two starts, reported apart:**

1. *Nudged truth.* The true edges, each number moved at random: centre and radius by 5 cm (one standard deviation, each), a line's ends
   by 5 cm across it, ends along the edge by 30 cm. The proposers' own middle distance is 1.4 cm, and 95% are within 8 cm.
2. *Proposals.* For each true edge, a proposal that `propose_bench.py` counts as close: once the nearest, once the furthest.

| Mark in 2.7 | How it is judged here | Clean and typical | Hard |
|---|---|---|---|
| Middle radius error | middle of the errors of the true circles and arcs, against today's | no worse than today | no worse than today |
| Radii within tolerance | share of whole circles | 95% within 0.05 m or 0.5% | 95% within 0.10 m or 1% |
| Planted departures of 5–20 cm | the wave or bow the fit reports, direction included | 95% within 2 cm | 95% within 4 cm |
| Round edges called not round | "called" when any 2- to 6-fold wave is over 3.03 of its own plain error, which chance does to 5% of round edges | at most 5% | at most 5% |
| Neutrality: found | twins' differing part fitted, neat against flawed | within 2 points | within 2 points |
| Neutrality: recovered | the flaw within two of its plain errors | 95% | 95% |
| Same answer | the fit draws no random numbers, so: three different nudges. 95% of numbers agree within a tenth of their plain error | yes | yes |
| Time | the fit alone, one core. The plan's 10 minutes is for a whole formation; I allow the fit 60 seconds | yes | yes |

**A harder neutrality test of my own:** the flawed photo is started from the *neat* twin's shapes. If the fit leans towards
what it is given, the flaw comes back too small.

**Reported, not judged:** how often the truth lies within two plain errors (radii, centres, angles, widths, ratios, metres), because
the full margins are step 6. **Not scored:** shapes found, invented area and missed shapes, which belong to step 5;
size in metres, which the camera fixes and the fit cannot change.

**Seeds.** 1–4 for tuning. 7 and 8 are kept for one check at the end. 101–108 are not run.


## Settings, frozen before the check

Written on 2026-12-26 after 43 tuning photos (seeds 1 to 4, typical and hard) and before any photo of seeds 7 and 8 was scored.
**No setting of `fit.py` was changed by the tuning:** the first values passed. Four were looked at and left:

- *Neighbouring points err together over 15 px, and a whole edge may lean by 0.05 px* (both from the plan, 2.3). On these photos the
  true figures are nearer 3 px and 0.02 px, so the stated errors are too wide here. Drawn photos cannot show that real ones are as kind.
- *An edge placed by the map alone may lean by half the map's error.* With every photo position removed, the truth still lies within
  two errors for at least 95% of numbers of each kind.
- *A free curve can bend every 1 m.* Bends every 0.35 to 0.7 m gave the same errors.
- *Waves are given for any circle seen for 60% of its length.* One round disc with a 65 degree gap was called not round, by waves that
  lie mostly in the gap. Refusing waves across such a gap would also drop a planted wave that is read correctly, so the rule stands.

## One mark already fails on the tuning photos

Found on the 12 clean tuning photos (seeds 1 to 4), before the check. The middle radius error as a share of the radius is 0.029%
against today's 0.016%, so **that mark fails on clean photos**. In millimetres the fit is ahead (1.3 against 2.5).

The cause is one design, `pinwheel`. It has two sets of six short arcs, each about 40 degrees long. The fit reads each arc by itself and
misses its radius by about 5 cm, within its stated error of 10 to 25 cm. Today's tracer draws one whole ring through all
six arcs, so they share a centre and a radius, and it misses by 1 to 4 mm. The design happens to be built that way. The fit may not
assume it. Both drawings lie equally close to the true edges (about 2 mm).

I changed neither the fit nor the mark. A line for whole circles alone was added to the reports afterwards. It is not a mark.
