# Reference data

Fixed outside data the tests compare formations with. Each file is made
from a download kept in the cache, by the script named, so a test needs
only the repo.

| File | Contents | Made by | Source |
|---|---|---|---|
| `eclipses.csv` | Every solar and lunar eclipse 1901–2100 (909): UTC date and time of greatest eclipse, body, type | `src/analysis/eclipses.py` | NASA eclipse catalogues, downloaded 2026-12-19 |
| `timed_builds.csv` | Crop circles made by known teams with a stated crew and build time, and whether each counts toward T-A1's work model | by hand, 2026-12-20 | Organisers', makers', broadcasters' and news accounts (one or more URLs per row) |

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

As of 2026-12-20, **9 builds count**, so T-A1 is not run until a 10th is
found. Thirteen more were found and left out: most are the makers' own
accounts with no outside witness (HTV 2001, The Sun at Cherhill, Weetabix,
Shredded Wheat, Big Brother, Greenpeace in Mexico); the others lack a
duration or crew size, or were made in grass. Two of the nine are upper
bounds (the 1992 competition's 22:00–03:00 window) and one is a 4-hour
slot (MIT, 2002). Durations are as reported; sizes are as reported, and
each build still needs vector geometry before a model can be fitted.

Sources: circlemakers.org (the makers' pages for each commission),
Rupert Sheldrake's account of the 1992 competition he organised, MIT News
(2002) and a review of the Discovery programme, and ICCRA's reports in the
cache. An NBC News article was not read: its robots.txt excludes Claude.
