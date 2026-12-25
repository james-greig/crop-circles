# Reference data

Fixed outside data the tests compare formations with. Each file is made
from a download kept in the cache, by the script named, so a test needs
only the repo.

| File | Contents | Made by | Source |
|---|---|---|---|
| `eclipses.csv` | Every solar and lunar eclipse 1901–2100 (909): UTC date and time of greatest eclipse, body, type | `src/analysis/eclipses.py` | NASA eclipse catalogues, downloaded 2026-12-19 |
| `build_sizes.csv` | Flattened area and edge length, with ranges, of the ten counting builds that have a size | `src/geometry/build_sizes.py`, in the tracing environment | The plans and photos in each build's `geometry_urls`, kept in the private cache |
| `timed_builds.csv` | Crop circles made by known teams with a stated crew and build time, and whether each counts toward T-A1's work model | by hand, 2026-12-20; extended 2026-12-25 | Organisers', makers', broadcasters' and news accounts (one or more URLs per row) |

**Eclipses.** Eclipse predictions by Fred Espenak and Jean Meeus (NASA
GSFC): the Five Millennium Canon of Solar Eclipses (`5MCSEcatalog.txt`) and
the lunar eclipse catalogue (`LE1901-2000.html`, `LE2001-2100.html`), from
https://eclipse.gsfc.nasa.gov. Times are converted from dynamical time with
the catalogue's own Delta T. Every type is kept (solar total, annular,
hybrid, partial; lunar total, partial, penumbral), as settled for T-M3a in
[docs/hypotheses.md](../../docs/hypotheses.md#change-log).

**Timed builds.** For T-A1's work model (person-minutes per m² flattened
and per metre of edge), which the frozen plan fits only on filmed or timed
builds by known teams, and runs only with at least 10 of them. The rule for
what counts is in the change log of [docs/hypotheses.md](../../docs/hypotheses.md#change-log)
(2026-12-20): a field crop, a named team, a stated crew and duration, and
someone other than the makers filming or watching the build. Each row says
in our own words what the sources report, whether it counts and why.

As of 2026-12-25, **21 of 49 builds count**, so the minimum of 10 is met.
How far that can be leaned on:

- **11 of the 21 are one night.** They are the teams that finished the set
  design at the 1992 competition. Counted as one event, they leave 11
  separate events: that night and ten other builds.
- **Ulsnis (TB34) is the weakest.** The television crew filmed only the
  first hour or so. Without it there are 20 builds, or 10 events.
- **Nine of the ten other builds are by one team**, the Circlemakers. Six of
  the ten were made in daylight.
- **The 11 competition times are upper bounds** (the 5.5-hour window), not
  build times. The other ten are as reported, mostly by the makers.

**Ten of the 21 have measured sizes** (next section). The other 11 are the
competition teams: their plan is published without dimensions, so they have no
scale until the rules sheet is found.

Changed on 2026-12-25: Winton (TB22) and Balerno (TB19) now count, because
other pages state their times. Careytown (TB07) no longer counts: its 4-hour
slot was the students' own, and the rule needs a bound set by someone else.
The competition window is 5.5 hours (22:00 to 03:30), as printed in 1992, not
the 5 in Sheldrake's 2025 account. Where accounts of a time differ (Milk Hill
1998, Avebury 1999), the row gives both.

The 28 that do not count mostly lack an outside witness, a duration or a crew
size. The disqualified 1992 team does not count because it left early and made
its own shape.

Sources: circlemakers.org (live and archived), *The Cerealogist* No. 7 (1992),
Rupert Sheldrake's account of the competition he organised, the Crop Circle
Connector's archive, the *Daily Record* (2002, as copied by Patrick Gross),
kornkreise.info, *Skepter* (1999), MIT News (2002), a review of the Discovery
programme, and ICCRA's reports. Not read, because robots.txt excludes Claude:
an NBC News article, *Scientific American* and BLT Research. Not reachable:
the French VECA report on a 1990 build watched by a bailiff.

**Build sizes.** Measured 2026-12-25 from the makers' plans and aerial photos.
*Area* is crop left flattened. *Edge* is the whole line between flattened and
standing crop, so a path has two edges. Tramlines are left out of both. The
range is the widest given by the reported sizes and the outlines the source
allows: a judged range, not a confidence interval.

| Build | Where | Area, m² (range) | Edge, m (range) | Quality |
|---|---|---|---|---|
| TB03 | below Milk Hill, 1998 | 1,850 (1,040–1,960) | 1,290 (967–1,360) | poor |
| TB04 | East Field, 1998 | 2,170 (1,790–2,300) | 911 (797–939) | fair |
| TB05 | Beckhampton, 2002 | 1,070 (973–1,130) | 484 (286–493) | good |
| TB06 | Poynings, 2002 | 1,680 (1,570–1,810) | 704 (679–755) | fair |
| TB08 | opposite Silbury Hill, 2004 | 1,940 (1,750–2,130) | 1,650 (1,570–1,730) | fair |
| TB09 | Campigneulles-les-Grandes, 2005 | 2,340 (2,200–2,480) | 895 (854–932) | fair |
| TB19 | Balerno, 2002 | 4,050 (3,730–4,380) | 2,200 (1,040–2,370) | fair |
| TB22 | near Winton, 1998 | 1,890 (1,770–2,140) | 861 (787–1,220) | fair |
| TB33 | Waden Hill, 1999 | 5,360 (5,080–5,650) | 1,610 (1,470–1,780) | good |
| TB34 | Ulsnis, 2003 | 452 (362–578) | 571 (544–599) | poor |

- **The sizes all rest on reported spans or marked plans.** Nothing was
  surveyed on the ground. An error in a reported span goes straight into the
  edge, and doubled into the area.
- **Milk Hill (TB03) is poor on scale.** Accounts of its span run from 150 to
  200 ft. The best value uses the makers' 200 ft.
- **Ulsnis (TB34) is poor on area.** Its paths are about 1.5 pixels wide on
  the plan, and the plan may differ from what was made.
- **Balerno (TB19) is unsure on edge.** The plan's rows are about a foot
  apart; if some were run together in the field, the edge is about half.
- **Three were corrected by taking a circle as round** (TB03, TB09, TB22) and
  one by taking a square as square (TB08; its outer circle then came out
  round). That is good enough for a size but makes these unusable for any
  test of geometry. They are not traces and are not in `data/geometry`.
- **"Edge" follows the change log** of
  [docs/hypotheses.md](../../docs/hypotheses.md#change-log) (2026-12-25).
  T-A1's own formations must be measured the same way.
