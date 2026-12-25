# Reference data

Fixed outside data the tests compare formations with. Each file is made
from a download kept in the cache, by the script named, so a test needs
only the repo.

| File | Contents | Made by | Source |
|---|---|---|---|
| `eclipses.csv` | Every solar and lunar eclipse 1901–2100 (909): UTC date and time of greatest eclipse, body, type | `src/analysis/eclipses.py` | NASA eclipse catalogues, downloaded 2026-12-19 |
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

**Not enough to fit the model yet.** No counting build has its flattened area
or edge length measured. `geometry_kind`, `geometry_scale` and `geometry_urls`
say what each could be measured from: all ten other builds have a plan, an
aerial photo or both, with a reported size. The competition's plan is
published without dimensions, so its 11 builds have no scale. The rules sheet
would give it.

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
