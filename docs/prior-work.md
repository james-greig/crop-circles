# Prior work

What others have already found about where, when and how crop formations
appear, and what each finding means for our tests. First search
2026-12-20.

Physical-evidence research (BLT, Levengood, Haselhoff and their critics) is
listed in [sources.md](sources.md#physical-evidence-research); this page
adds only what bears on a test. Archives are in [sources.md](sources.md).

## What the search found

- **Very little systematic work.** One spatial study (Northcote 2006),
  one geometry study (Hawkins, 1992–1996), the plant studies already in
  `sources.md`, and a handful of claims with no published data. No study
  of dates (solstices, moon phases, eclipses) was found: H0001–H0004 appear
  to be the first.
- **No prior study used a chance baseline** of the kind our tests use
  (random points on the same farmland, random dates from the same season).
  Northcote compared against uniform spread over crop area; Hawkins
  reported no baseline in any source we could read.
- **Several widely repeated figures have no primary source**: an "AI
  analysis" of about 12,000 formations (sometimes credited to DeepMind)
  finding a jump in complexity around 1990; "up to 2,000 shapes" per
  design; average complexity "tripled" 1980–2010. None is used here.

## How to use this page

1. **An idea taken from here is a new test.** It is registered with
   `confirm.py register` before it touches the holdout, with the prior
   study named in `--idea`. Nothing here changes the frozen settings in
   [hypotheses.md](hypotheses.md).
2. **Prior studies used our data.** Northcote's 2002–03 formations came
   from Paul Vigay's database, which is in our index (424 formations dated
   2002–03, all countries, explore and holdout alike); Hawkins fitted his ratios on
   1978–1988 formations; Wilson's figures come from ICCRA, also in our
   index. A published finding already describes some holdout formations.
   So a test of a published claim reports its result twice: on all years,
   and on years the original study did not use. Only the second is a fresh
   check.
3. **Claims go in the claims layer.** Statements about who made a named
   formation (Bower and Chorley, the Julia Set crew) are `claims` rows with
   the claimant's stake. Statements about all formations (Andrews' 80%)
   are not about one formation: they are recorded as the source's stance
   in `sources.csv`, as `sources.md` already does.

## Summary

| Claim | Who, when | Data and baseline | Bears on | Status |
|---|---|---|---|---|
| Formations cluster near Avebury, near towns and along trunk roads | Northcote 2006 | 96 English formations (2002), checked on 80 (2003); uniform-over-crop-area baseline; zones chosen after seeing the data | T-A3, T-A5, T-M2a | Read in full. [Candidate test P1](#candidate-tests) |
| Formations cluster around hills (lee-side vortices) | CERES (Meaden), c. 1990 | Unpublished; Meaden himself called it unconvincing | Hypothesis C | Not tested by anyone. [P2](#candidate-tests) |
| 98% on low ground, near water and near power lines; 85% with a transformer on the nearest pole | Jeffrey Wilson, ICCRA, 2026 (news interview) | About 1,000 North American cases; denominator, years and baseline not given | Hypothesis C | No paper or data. [P3](#candidate-tests) |
| Radius and area ratios hit diatonic ratios; designs show four new theorems and a fifth general one | Gerald Hawkins, 1992–1996 | 25 formations, 1978–1988; no baseline reported | T-M1a, T-M1d | Secondary sources only. [P4](#candidate-tests) |
| Circles were rare or absent before 1980 | Wessex Skeptics, 1991 | Several hundred pre-1980 aerial archaeology photos of two sites; none found; preliminary | Hypothesis C ("found before modern media") | Never done properly. [P5](#candidate-tests) |
| Designs grew more complex over time | Widely stated; Meaden conceded it in 1991; Taylor 2011 | Descriptive only | T-A4 | Our test is the first measured one |
| About 80% are man-made | Colin Andrews, Aug 2000 | Study begun 1999 with Rockefeller funding; full report never found; critics note he gave the same split before the study | Source stance | Already in `sources.md` |
| Makers known for 70% of German formations | Jan Schwochow | ~330 German formations 1991–2004 | Source stance | Already in `sources.md` |
| Build rates: about one circle a minute; complex designs in one night by three people | Circlemakers (BBC film 1998); the 1992 competition; Julia Set claimants | Mostly claimed rates, few timed builds | T-A1 | [Build times](#how-makers-build-times-and-crews). Not yet enough for T-A1 |
| Node lengthening falls off as 1/r² from a point source above the centre | Haselhoff 2001 | Plant samples from one Dutch formation; disputed by CICAP 2005 | T-D2 | Prediction is testable where node data exist |
| Chilbolton 2001 is an altered Arecibo message; Barbury Castle 2008 encodes π to 10 digits | Enthusiasts (2001); Mike Reed (2008) | Readings of single formations | T-M1c, T-D1 | First two `encoded_content` candidates |

## Where: Northcote 2006

Jeremy Northcote (Edith Cowan University), "Spatial distribution of
England's crop circles: Using GIS to investigate a geo-spatial mystery",
*Geography Online* 6(2), 2006
([PDF](https://www.siue.edu/GEOGRAPHY/ONLINE/Northcote06.pdf);
[Murdoch repository](https://researchrepository.murdoch.edu.au/id/eprint/4764/)).
The only spatial analysis of crop formations we found. Read in full.

**Data.** Vigay's International Crop Circle Database, 2002: just over 100
records, less 2 judged to be tyre marks and 3 in Scotland, leaving 96 in
England. Most records name only the nearest town, so locations were placed
by hand with an estimated error of ±3–4 km. Overlays: 1996 MAFF crop areas,
the Highways Agency trunk road map, population density.

**Findings (2002).**
- 46% in Wiltshire, 10% in Hampshire; 84 of 96 in southern counties.
- Not where the most crops are grown: density per 1,000 km² of crop area
  was highest in the South West (14.9) and South East (5.8), lowest in
  East Anglia (1.0). Variance-to-mean ratio across 8 regions 6.71 (2.52
  without the Avebury cluster).
- 42 of 96 within 15 km of Avebury. Counts fall by about half per 50 km
  ring outwards from Avebury.
- The Avebury cluster lies in low population density, 40–50 km from a
  major town and away from motorways: access does not explain it. He
  proposes the stone circles and Wiltshire's tradition of landscape art
  (white horses) instead.
- Outside the Avebury cluster, 59.3% lie within 10 km of medium-high
  population density areas, which hold 26.5% of crop area (location
  quotient 2.2). 20 lie within 15 km of the crop land around London.
- 32.3% lie within 3 km of a trunk road; 57% when the Avebury cluster is
  left out. Correlation between trunk-road density and formations per grid
  cell: 0.41. Many sit along the A1 and the A27/M27.
- Zones of 15 km around Avebury, 7 km around Stonehenge and Uffington, 3 km
  either side of trunk roads, 16 km around medium-high population areas and
  15 km around the London crop land cover about two thirds of England's
  crop area and hold all 96 formations.

**Check on 2003.** Using the same zones, 78 of 80 formations in 2003 fall
inside; almost half within 15 km of Avebury; six of nine northern ones
within 30 km of the A1.

**Weaknesses he names.** The zone sizes were chosen after looking at the
2002 data, so the 2002 probability he quotes is not a fair test; he calls
for testing on other years. Reporting bias (circles near roads are seen
more) is dismissed by argument, not measured.

**Weaknesses he does not name.** The baseline is uniform spread over crop
area, with no allowance for which fields are arable near roads; the
clustering statistic uses 8 regions; locations are town-level.

**What it means for us.**
- T-A3 and T-A5 are stronger versions of his road analysis: exact road
  distances against random arable points. His 2002 numbers are a check on
  what we should see.
- The Avebury cluster is dense, remote from roads and full of monuments.
  T-M2a(ii) counts alignments of formations with monuments; random points
  placed "the same number per region and decade" will not reproduce a
  cluster tighter than a region, so dense clusters near monuments could
  inflate the real count by themselves. Worth checking, in exploration,
  how much of any T-M2a(ii) excess comes from within 15 km of Avebury.
- His 2003 check was the right idea. His zones are fixed in print, so they
  can be tested on every other year without any choice made by us
  ([P1](#candidate-tests)).

## Where: terrain and weather

- **Meaden and CERES.** Terence Meaden proposed from 1980 that circles are
  made by stationary whirlwinds in the lee of hills, later by an
  electrically charged "plasma vortex" (*Journal of Meteorology*, UK, from
  1988; *Circles from the Sky*, 1991). Predictions: lee-side of hills,
  May–September, simple circles and rings, and circles from before the
  media took interest. A CERES analysis claiming that circles cluster
  around hills was publicised but not published; a Wessex Skeptics review
  in 1991 found it unconvincing and noted that the support for the theory
  was mostly in Meaden's own journal. Meaden later told them he thought
  all but some simpler patterns were man-made.
  ([Hempstead, *The Skeptic* 5(6), 1991](https://www.skeptic.org.uk/?p=51295);
  [Science Frontiers](https://science-frontiers.com/sf060/sf060p16.htm)).
  Hypothesis C's "links to weather, terrain and time of night" has a test
  for weather (T-C1) but none for terrain.
- **Wilson, ICCRA (2026).** In a news interview, ICCRA's director said
  about 98% of the cases his group examined were on lower hillsides or low
  points in fields, near water and close to power lines, and 85% had a
  transformer on the nearest pole. No count, years or comparison group
  were given, and he said the patterns do not establish a cause
  ([High Plains Journal, 30 Oct 2026](https://hpj.com/2026/10/30/crop-circles-remain-a-mystery-for-researchers-and-farmers/)).
  Most farmland is near power lines and many fields have low ground, so
  the figures mean nothing without a baseline. ICCRA's 556 records are in
  our index, mostly with county-level locations.
- **Capron (1880).** John Rand Capron's letter "Storm effects", *Nature*
  22:290–291, 1880, describes circular flattened patches in wheat near
  Guildford and suggests "cyclonic wind action". The earliest
  contemporary report found; a later *Journal of Meteorology* article (Van
  Boorn, 2000) argued it was natural
  ([Nature](https://www.nature.com/articles/022290d0)). Not in our index.

## When

No prior study of dates was found. The nearest is anecdote: an Italian
formation linked in the press to a solar eclipse turned out not to have
appeared on the eclipse day
([NBC](https://www.nbcnews.com/news/amp/wbna47803018)), and makers are
said to prefer new moon for darkness. H0001–H0004 are, as far as we can
tell, the first tests of astronomical dates against a seasonal baseline.

Yearly counts quoted in the literature, for cross-checking our index (all
secondary): 75 (1987), 110 (1988), 305 (1989) attributed to Meaden; about
2,000 over 1980–1991 from CCCS, questioned at the time; about 400 in 1990.

## What: geometry and decoded content

- **Hawkins.** Gerald Hawkins (Boston University) reported that the ratios
  of diameters and areas in early formations fall on diatonic ratios (the
  white keys of a piano), and that four designs illustrate theorems not
  found in Euclid, all special cases of a fifth that he did not publish
  but challenged readers to find. A later formation was said to show the
  fifth theorem (1995 or 1996; sources disagree). Reported by Ivars
  Peterson, "Euclid's crop circles", *Science News* 141(5):76–77, 1992;
  Taylor (2011) cites Hawkins in *Science News* 150:239, 1996, on 25
  formations from 1978–1988. The 1996 and 2003 *Science News* pages refuse
  automated fetches, so we have read only secondary accounts. No source
  mentions a chance baseline. T-M1a and T-M1d test both claims with one.
  - **His publication is itself a copying route**: makers could read
    Hawkins from 1992 on. Diatonic hits after 1992 are expected under
    copying; formations before 1992 are the cleaner test
    ([P4](#candidate-tests)).
- **Taylor (2011).** Richard Taylor (University of Oregon), "Coming soon to
  a field near you", *Physics World*, 4 Aug 2011
  ([link](https://physicsworld.com/a/coming-soon-to-a-field-near-you/)): a
  review. Straight lines first appear in 1991, fractal motifs (Mandelbrot,
  Julia, Koch) from 1991; he suggests makers may use GPS, lasers and
  magnetrons, and reports a BLT claim to reproduce node changes with a
  microwave-oven magnetron (unpublished). No data of his own.
- **Glassner (2004)**, "Crop Art", *IEEE Computer Graphics and
  Applications*: how makers lay out designs. Already in `sources.md`.
- **Decoded content.** `encoded_content` is empty; two well-known readings
  are the first candidates:
  - Chilbolton, August 2001 (`CC-2001-GB-0091`, `-0092`, `-0147`): a
    block of cells in the format of the 1974 Arecibo message, read as a
    reply with changes to the planets, the figure and the DNA panel. The
    Arecibo message was published in 1974, so the content is not new
    knowledge (T-D1). It is a grid of cells, so a T-M1c candidate.
  - Barbury Castle, 1 June 2008 (`CC-2008-GB-0006`, `-0083`, `-0122`,
    `-0214`): read by Mike Reed, a retired astrophysicist, as π to 10
    digits, one tenth of a turn per unit
    ([Discover](https://discovermagazine.com/the-sciences/crop-circle-plants-pi-in-a-barley-field)).
    This is a reading by turns of a spiral, not one of T-M1c's fixed
    decoders, and π is not on its list of meaningful numbers: record it
    raw in `encoded_content`, with Reed as `decoded_by`, and treat it as
    exploratory.
  - The index holds Chilbolton 2001 three times and Barbury Castle 2008
    four times; they look like duplicates the de-duplication pass left
    apart.

## How: makers, build times and crews

T-A1 needs at least 10 filmed or timed builds by known teams, with crew
size, and does not accept claimed rates in their place. What the search
found:

| Build | Crew | Time | Kind of evidence |
|---|---|---|---|
| 1992 competition, West Wycombe, night of 11–12 July: a set pictogram with rings and set flattening directions, on equal plots | 12 teams; winners 3 (Westland Helicopters engineers); Jim Schnabel alone, second | Field open 10 pm to 3 am (5 hours); no per-team times | Organiser's account ([Sheldrake](https://rupertsheldrake.substack.com/p/the-crop-circle-making-competition); [Science Frontiers 83](https://science-frontiers.com/sf083/sf083g13.htm)). Design size not given |
| Circlemakers "roulette" pattern, about 100 circles, filmed by the BBC, 1998 | Team (size not given) | About one circle a minute; about 5 hours with set-up | Film; rate as reported by Taylor 2011 and others |
| Julia Set, Stonehenge, 7 July 1996, 151 circles | 3 (claimed) | Under 3 hours (claimed) | Claim by one of the crew; a pilot's account says it appeared within 45 minutes in daylight. Both unverified |
| Triple Julia, Windmill Hill, 1996, 194 circles over 115 m | 3 men seen nearby | One night | Anecdote; a single-Julia rehearsal reportedly took 11 surveyors 5 hours to measure out |
| "Woman", Milk Hill, 2009 | — | Three nights | Reported by Taylor 2011 |
| Doug Bower and Dave Chorley, 1978–1991 | 2 | About 250 formations claimed | Confession to *Today*, 9 Sept 1991 |

None of these yet gives a timed build with a measured area. Leads for
T-A1's work model: the 1992 judges' report (in *The Cerealogist*), the BBC
1998 film, the *Is It Real?* (National Geographic) episode with a 5-hour
build, and Irving and Lundberg, *The Field Guide: The Art, History and
Philosophy of Crop Circle Making* (Strange Attractor Press, 2006), the
makers' own account.

The 1992 competition also bears on the claims layer: the Wessex Skeptics'
own 1990 hoax fooled Meaden, Busty Taylor and others (Hempstead 1991), and
Pat Delgado judged a Bower and Chorley formation genuine before they
revealed it. Researchers' judgements of authenticity are unreliable, which
is why `hypotheses.md` halves the weight of items from sources with a
stake.

## History and culture

- **The Mowing-Devil (1678)**, a Hertfordshire pamphlet: usually read by
  historians as a moral tale about a farmer and a mower; the woodcut shows
  the oats cut, not bent (Schnabel)
  ([Wikipedia](https://en.wikipedia.org/wiki/Mowing-Devil);
  [Public Domain Review](https://publicdomainreview.org/collection/the-mowing-devil/)).
  Not a formation record.
- **Robert Plot**, *Natural History of Staffordshire* (1686), cited by
  Taylor (2011) as an early account. Not checked.
- **Sociology.** Northcote, *The Paranormal and the Politics of Truth*
  (Imprint Academic, 2007): how paranormal claims are contested, not about
  crop circles in particular. Paul Kingsbury (Simon Fraser University):
  fieldwork with enthusiasts in Wiltshire, about how they work and share
  knowledge
  ([The Conversation](https://theconversation.com/crop-circles-blur-science-paranormal-in-x-files-culture-86606)).
  Irving and Lundberg (2006) read the turn to stranger theories through
  Festinger's cognitive dissonance. None gives a test.

## Candidate tests

Ideas from this survey. None is registered; each would go through
`confirm.py log` in exploration and `confirm.py register` before the
holdout, and none changes a frozen test.

| ID | Idea | From | Notes |
|---|---|---|---|
| P1 | Share of English formations inside Northcote's published zones, against the share of arable land they cover | Northcote 2006 | Zones fixed in print, so no choice of ours. Report years other than 2002–03 apart. Needs locations to about 3 km, which most UK records have |
| P2 | Formations sit on the lee side of hills more than random arable points do | Meaden, CERES | Needs a terrain model (OS Terrain 50) and wind direction on the night (ERA5, as T-C1); locations to 500 m |
| P3 | Formations are lower in the field, nearer water and nearer power lines than random arable points | Wilson, ICCRA | Needs a terrain model, rivers and power lines (OS Open Rivers, OpenStreetMap). The same random points as T-A3 |
| P4 | T-M1a split at 1992: diatonic hits before Hawkins' first publication and after | Hawkins | An exploratory variant of T-M1a unless registered |
| P5 | Search pre-1980 aerial photographs for circles in later hot spots | Wessex Skeptics 1991 | Data collection, not a test: archives such as Historic England's aerial collections and Cambridge's aerial photographs would need checking for access and terms first |

## Not yet searched

This survey used web search and the sources it led to. Not yet done:
- a Google Scholar sweep for "crop circle", "crop formation" and
  "Kornkreis";
- the *Journal of Scientific Exploration* index beyond the papers in
  `sources.md`;
- the *Journal of Meteorology* (TORRO) back issues for Meaden's papers and
  any data;
- *Skeptical Inquirer* and *The Skeptic* archives;
- German and Dutch literature (Andreas Müller; Haselhoff's *The Deepening
  Complexity of Crop Circles*, 2001);
- the books: Delgado and Andrews, *Circular Evidence* (1989); Schnabel,
  *Round in Circles* (1993); Meaden (1990, 1991); Irving and Lundberg
  (2006);
- *The Cerealogist*'s report of the 1992 competition.
