# Reference data

Fixed outside data the tests compare formations with. Each file is made
from a download kept in the cache, by the script named, so a test needs
only the repo.

| File | Contents | Made by | Source |
|---|---|---|---|
| `eclipses.csv` | Every solar and lunar eclipse 1901–2100 (909): UTC date and time of greatest eclipse, body, type | `src/analysis/eclipses.py` | NASA eclipse catalogues, downloaded 2026-12-19 |

**Eclipses.** Eclipse predictions by Fred Espenak and Jean Meeus (NASA
GSFC): the Five Millennium Canon of Solar Eclipses (`5MCSEcatalog.txt`) and
the lunar eclipse catalogue (`LE1901-2000.html`, `LE2001-2100.html`), from
https://eclipse.gsfc.nasa.gov. Times are converted from dynamical time with
the catalogue's own Delta T. Every type is kept (solar total, annular,
hybrid, partial; lunar total, partial, penumbral), as settled for T-M3a in
[docs/hypotheses.md](../../docs/hypotheses.md#change-log).
