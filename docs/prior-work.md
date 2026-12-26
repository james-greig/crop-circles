# Prior work

What others have already found about where, when and how crop formations
appear, and what each finding means for our tests. Searched 2026-12-20,
in two passes:

1. web search and the sources it led to;
2. a sweep of OpenAlex (titles in English, German, Dutch and Italian),
   the *Journal of Scientific Exploration*, *Skeptical Inquirer* and *The
   Skeptic* archives, the main books (through previews, reviews and the
   authors' own articles), research in German, Dutch, Italian, French,
   Czech, Spanish, Japanese, Russian and Polish, and documented builds by
   known makers. Two scanned primary sources were read in full by OCR:
   *The Cerealogist* No. 7 (1992) and BUFORA's *Mystery of the Circles*
   (1986).

Physical-evidence research by BLT, Levengood and Haselhoff is listed in
[sources.md](sources.md#physical-evidence-research); this page adds what
bears on a test. Archives are in [sources.md](sources.md).

## What the search found

- **Very little systematic work.** One spatial study (Northcote 2006),
  one geometry programme (Hawkins, 1992–1997), the plant studies, one
  farmer survey (Fuller 1987), and many claims with no published data. No
  study of dates (solstices, moon phases, eclipses) was found: H0001–H0004
  appear to be the first.
- **No prior study used a chance baseline** of the kind our tests use
  (random points on the same farmland, random dates from the same season).
  Northcote compared against uniform spread over crop area; Hawkins, Meaden,
  ICCRA and Hicks reported none.
- **One measurement of under-reporting.** Fuller's 1987 survey of farmers
  found that only 2 of 19 formations had ever been publicised. If that
  holds, the archives record perhaps one formation in ten, and mostly the
  ones people happened to see.
- **Makers have repeatedly reproduced the signs used to call a formation
  genuine**, in Germany, the Netherlands, Italy, France and England, and
  researchers have repeatedly judged man-made formations genuine. One
  controlled Dutch comparison points the other way and has not been
  repeated.
- **Some makers were also the reporters.** One maker on Rügen made 22 of
  about 60 German formations in 2003 and reported them himself.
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
   2002–03, all countries, explore and holdout alike); Hawkins fitted his
   ratios on 1978–1988 formations; Wilson's figures come from ICCRA, also
   in our index. A published finding already describes some holdout
   formations. So a test of a published claim reports its result twice: on
   all years, and on years the original study did not use. Only the second
   is a fresh check.
3. **Claims go in the claims layer.** Statements about who made a named
   formation (Bower and Chorley, the Julia Set crew, the Rügen maker) are
   `claims` rows with the claimant's stake. Statements about all
   formations (Andrews' 80%, Schwochow's 70%) are recorded as the source's
   stance in `sources.csv`, as `sources.md` already does.
4. **Reports are not independent of makers.** Where a maker also reported
   formations, the reports are the maker's claims, with a stake. Radford
   (2019) makes the same point about using archive field reports as data.

## Summary

| Claim | Who, when | Data and baseline | Bears on | Status |
|---|---|---|---|---|
| Only about 1 formation in 10 is ever reported | Fuller 1987 (BUFORA/TORRO survey) | 90 farmers in Hampshire and Wiltshire; 19 formations, 2 publicised | Every location test | Read. [Reporting](#reporting-and-coverage) |
| Formations cluster near Avebury, near towns and along trunk roads | Northcote 2006 | 96 English formations (2002), checked on 80 (2003); uniform-over-crop-area baseline; zones chosen after seeing the data | T-A3, T-A5, T-M2a | Read in full. [P1](#candidate-tests) |
| Formations appear more after media reports; concentrated in southern England until coverage spread | Nickell & Fischer 1992 | "Years of data"; no counts or baseline in any summary | T-B1, claim timing | Text not read |
| Formations cluster around hills, on the lee side | Meaden (CERES), 1980s | Unpublished analysis; five Cley Hill formations, all on the east side; Meaden himself later doubted it | Hypothesis C | [P2](#candidate-tests) |
| Formations favour chalk and limestone (carbonate aquifers) | Hicks 2026 (preprint); Silva (interviews) | 1990–2020 formations; no baseline | Hypothesis C | Abstract only. [P6](#candidate-tests) |
| 98% on low ground, near water and power lines; 85% with a transformer on the nearest pole | Jeffrey Wilson, ICCRA, 2026 (news interview) | About 1,000 North American cases; denominator and baseline not given | Hypothesis C | No paper or data. [P3](#candidate-tests) |
| Formations sit where they can be seen from natural vantage points | BUFORA 1986 | 5 of the 6 sets of 1985 | Hypothesis A | Read. [P7](#candidate-tests) |
| Formations appear at weekends | BUFORA 1986 | 5 of 6 sets in 1985 over weekends; 1984 sets on Thursday/Friday nights | T-A2 (exploratory only) | Read |
| Radius and area ratios hit diatonic ratios; designs show theorems not in Euclid | Hawkins 1992–1997 | 25 formations 1978–1988 ("hundreds" by 1997); no baseline | T-M1a, T-M1d | Secondary and abstract only. [P4](#candidate-tests) |
| Circles were rare or absent before 1980 | Wessex Skeptics 1991 | Several hundred pre-1980 aerial photos of two sites; none found | Hypothesis C | [P5](#candidate-tests) |
| Designs grew more complex over time | Widely stated; Nickell; Meaden conceded it in 1991 | Descriptive only | T-A4 | Our test is the first measured one |
| The traces believers cite can be made by people | FGK 1997–98; Kutzer & Kleinferchner 1999; Hoos; Stern TV 2002; Sarraltroff 2018 | Experimental and planted formations | T-D2 | [Physical traces](#physical-traces) |
| Node lengthening 71% in a "genuine" circle against 11% in a man-made control | Haselhoff, Boerman & Bobbink 2014 | One formation, one control, one team | T-D2 | Not repeated |
| A 200–300 ft design takes 3–7 people about 2.5–7 hours; some formations took several nights | Circlemakers, the 1992 competition, German and Dutch makers, Grassi (CICAP) | 21 builds that meet T-A1's counting rule, 11 of them from one night in 1992 and 9 by one team; area and edge measured for 10 | T-A1 | [Build times](#how-makers-build-times-and-crews) |
| About 80% are man-made; makers known for 70% in Germany | Andrews 2000; Schwochow | No published data | Source stance | Already in `sources.md` |
| Chilbolton 2001 is an altered Arecibo message; Barbury Castle 2008 encodes π | Enthusiasts; Mike Reed | Readings of single formations | T-M1c, T-D1 | First `encoded_content` candidates |

## Reporting and coverage

- **Fuller's farmer survey (1987).** Paul Fuller, "Mystery circles: our
  golden opportunity", *Magonia* 31, Nov 1988
  ([repost](https://magoniamagazine.blogspot.com/2013/11/mystery-circles-our-golden-opportunity.html)).
  A BUFORA/TORRO postal survey of cereal farmers in Hampshire and
  Wiltshire, January 1987: 90 valid replies (the number sent is not
  given) described 19 formations on 11 holdings. 13 had been unknown to
  researchers and 2 had ever been publicised. Fuller concludes there were
  about ten times as many formations as were reported, and estimates one
  event per 34,800 ha a year, over 400 a year in England and Wales (90%
  interval 63–745). Fuller argued for the vortex theory, so the survey is
  reported by a party with a view, but the counts are simple. The
  original survey report is in BUFORA's *Controversy of the Circles*
  (Fuller and Randles, 1989), not yet read.
- **What it means for us.** If most formations go unreported, the
  archives hold mostly the ones someone saw: near roads, footpaths and
  towns, in famous places, and in years of high interest. T-A3 and T-A5
  then measure where formations are *seen* as much as where they are
  *made*. Hypothesis A predicts formations near roads, but so does
  detection, whoever the maker. This does not change the frozen tests; it
  is a caveat to report beside them, and a reason to look, in
  exploration, at formations first found from the air (where roads matter
  less for detection) apart from those found from the ground.
- **Nickell & Fischer (1992)**, "The crop-circle phenomenon: an
  investigative report", *Skeptical Inquirer* 16(2). Text not read. Per
  Nickell's later summary, it found that formations increased after media
  reports, that they avoid being seen while forming, that they stayed in
  southern England until media coverage spread them, and that complexity
  rose over time. No counts are given in any summary we could read.
- **Counts in the literature**, for cross-checking our index:

| Country | Count | Source |
|---|---|---|
| Britain | 75 (1987), 110 (1988), 305 (1989) | Meaden, 1990 conference proceedings (secondary) |
| Britain | over 700 in 1990, April to late August, in 30 counties: Wiltshire over 400, Hampshire over 50, Norfolk 18, Devon 17, Sussex 16 | Meaden, *J. Meteorology* 16:51, 1991 (via *Science Frontiers* 75) |
| Britain | about 2,000 over 1980–1991 | CCCS, questioned at the time (Hempstead 1991) |
| Britain | a handful in 1980 to nearly 1,000 in 1990 | Zuckerman, *New York Review of Books*, 21 Nov 1991 |
| Germany | about 330 in 1991–2004; 63 in 2003 | Schwochow |
| Netherlands | 98 reports in 1996; first newspaper mention Enschede, 1986 | nl.wikipedia, citing Omroep Brabant 2013 |
| Czech Republic | 58 cases 2006–2018 | KPUFO case album (our count) |
| Russia | 76 cases (2004) | Kosmopoisk, via *Rossiyskaya Gazeta* |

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
more) is dismissed by argument, not measured; Fuller's survey suggests it
is large.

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

## Where: terrain, geology and weather

- **Meaden and the *Journal of Meteorology*.** Terence Meaden edited the
  *Journal of Meteorology* (UK, TORRO) and published in it from 1981 that
  circles are made by stationary whirlwinds in the lee of hills, later by
  an electrically charged "plasma vortex". Papers known through *Science
  Frontiers* summaries: 6 (no. 57), 1981, on the 1980 Westbury circles;
  10:73, 1985, eight five-circle sets 1980–84, and a claim that circles
  form around evening; 13:203, 1988, circles 3–30 m, swirled clockwise in
  about half, formation seen twice; 13(9), 1988, five formations at Cley
  Hill 1982–87, all on the east (lee) side; 15(3), 1990, a night
  eyewitness account; 16:51 and 16:127, 1991, the 1990 season. In
  peer-edited outlets: *Weather* 44(1):2–10, 1989; 45(4):161–162 and
  45(7):273–274, 1990; and a chapter in Kikuchi (ed.), *Environmental and
  Space Electromagnetics* (Springer, 1991), beside Kikuchi's own
  "Electromagnetohydrodynamic vortices and corn circles". No catalogue,
  hill statistics with a baseline, or counts of formation times were
  found in any summary. A CERES analysis claiming that circles cluster
  around hills was publicised but not published; the Wessex Skeptics
  found it unconvincing, and by late 1991 Meaden held only that some
  simple circles might be natural
  ([Hempstead, *The Skeptic* 5(6), 1991](https://www.skeptic.org.uk/?p=51295)).
  Hypothesis C's "links to weather, terrain and time of night" has a test
  for weather (T-C1) but none for terrain.
- **Hicks (2026)**, "Crop circles as atmospheric plasma vortices: an MHD
  eigenmode model with retrospective classification and a 2026 test",
  Zenodo preprint ([10.5281/zenodo.20379566](https://doi.org/10.5281/zenodo.20379566)).
  Not peer-reviewed. Reports a preference for carbonate-aquifer regions
  and strong June–August seasonality in 1990–2020 formations, and sorts
  45 formations of 1990–2024 into "geometric" (24) and "symbolic" (18).
  Read from the abstract only; Zenodo refused the file. No baseline is
  mentioned. Chalk underlies most of Wessex, so a raw chalk share mostly
  restates the Avebury cluster; a fair test compares with random arable
  points in the same regions ([P6](#candidate-tests)). Freddy Silva made
  the same claim earlier, in interviews.
- **Wilson, ICCRA (2026).** In a news interview, ICCRA's director said
  about 98% of the cases his group examined were on lower hillsides or low
  points in fields, near water and close to power lines, and 85% had a
  transformer on the nearest pole. No count, years or comparison group
  were given, and he said the patterns do not establish a cause
  ([High Plains Journal, 30 Oct 2026](https://hpj.com/2026/10/30/crop-circles-remain-a-mystery-for-researchers-and-farmers/)).
  Most farmland is near power lines and many fields have low ground, so
  the figures mean nothing without a baseline. ICCRA's 556 records are in
  our index, mostly with county-level locations.
- **Visibility.** BUFORA's 1986 report (Fuller and Randles, *Mystery of
  the Circles*) noted that 5 of the 6 formation sets of 1985 were clearly
  visible from natural vantage points, "as if they were meant to be
  seen"; the sixth was found from an aeroplane. A testable claim
  ([P7](#candidate-tests)), and another face of the reporting problem.
- **Capron (1880).** John Rand Capron's letter "Storm effects", *Nature*
  22:290–291, 1880, describes circular flattened patches in wheat near
  Guildford and suggests "cyclonic wind action". The earliest
  contemporary report found; a later *Journal of Meteorology* article (Van
  Boorn, 2000) argued it was natural
  ([Nature](https://www.nature.com/articles/022290d0)). Not in our index.
- **Natural lodging** does happen: Grassi (CICAP) describes small circles
  of lodged crop at Cassano d'Adda 2012 and Masate 2010–11 (about 5 m),
  and Useinov et al. (2024, *J. Open Systems Evolution Problems*)
  describe a large area of regularly lodged wheat in Kazakhstan, which
  they attribute to a radiation pulse. Simple circles from weather are
  not ruled out by anything found here.

## When

No prior study of dates was found. What exists:
- **Weekends.** BUFORA (1986): 5 of the 6 formation sets of 1985 appeared
  over weekends, and the 1984 sets on Thursday or Friday nights. Our
  weekend test (T-A2) is already exploratory only, because the holdout was
  seen for it.
- **Time of night.** Meaden (1985) said circles form around evening;
  BUFORA (1986) found every 1985 set appeared overnight and was found in
  the morning, with nothing heard by people 250 yards away. Neither gives
  counts.
- **Astronomical dates.** Only anecdote: an Italian formation linked in
  the press to a solar eclipse did not appear on the eclipse day
  ([NBC](https://www.nbcnews.com/news/amp/wbna47803018)); makers are
  said to prefer new moon for darkness, though the 1992 competition ran
  under an almost full moon. H0001–H0004 are, as far as we can tell, the
  first tests of astronomical dates against a seasonal baseline.

## What: geometry and decoded content

- **Hawkins.** Gerald Hawkins (Boston University) reported that the ratios
  of diameters and areas in early formations fall on diatonic ratios (the
  white keys of a piano), and that four designs illustrate theorems not
  found in Euclid, all special cases of a fifth that he did not publish
  but challenged readers to find. A later formation was said to show the
  fifth theorem (1995 or 1996; sources disagree). Sources: Ivars
  Peterson, "Euclid's crop circles", *Science News* 141(5):76–77, 1992;
  Hawkins in *Science News* 150:239, 1996, on 25 formations of 1978–1988
  (as cited by Taylor 2011); Hawkins, "From Euclid to Ptolemy in English
  crop circles", American Astronomical Society meeting 191, abstract 35.06,
  1997, which mentions "hundreds" of formations and a 10/3 ratio after
  1993, with no counts or probabilities. Riese and Chen (1994,
  *Int. J. Math. Educ. Sci. Technol.* 25(3):343–346) proved further
  theorems on circles and polygons, prompted by Hawkins; no data. No
  source mentions a chance baseline. T-M1a and T-M1d test both claims with
  one.
  - **His publication is itself a copying route**: makers could read
    Hawkins from 1992 on. Diatonic hits after 1992 are expected under
    copying; formations before 1992 are the cleaner test
    ([P4](#candidate-tests)).
- **Taylor (2010, 2011).** Richard Taylor (University of Oregon), "The
  crop circle evolves", *Nature* 465:693, 2010, and "Coming soon to a
  field near you", *Physics World*, 4 Aug 2011
  ([link](https://physicsworld.com/a/coming-soon-to-a-field-near-you/)):
  reviews. Straight lines first appear in 1991, fractal motifs from 1991;
  he suggests makers may use GPS, lasers and magnetrons, and reports a
  BLT claim to reproduce node changes with a microwave-oven magnetron
  (unpublished). No data of his own. A reply by Grujić (*Physics World*
  24(11):25, 2011) argues crop circles are not modern, citing Serbia.
- **Glassner (2004)**, "Crop Art", *IEEE Computer Graphics and
  Applications*: how makers lay out designs. Already in `sources.md`.
- **Decoded content.** `encoded_content` is empty; two well-known readings
  are the first candidates:
  - Chilbolton, August 2001 (`CC-2001-GB-0091`, `-0092`, `-0147`): a
    block of cells in the format of the 1974 Arecibo message, read as a
    reply with changes to the planets, the figure and the DNA panel. The
    Arecibo message was published in 1974, so the content is not new
    knowledge (T-D1). It is a grid of cells, so a T-M1c candidate. Radford
    (*Skeptical Inquirer* 38(5), 2014) and Garratt (*The Skeptic*, 2023)
    argue it is human-made: made overnight, near roads, along tramlines.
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

## Physical traces

T-D2 asks whether a physical anomaly was reproduced by an investigator
with no stake, and is absent from known man-made formations tested the
same way. What the search found, beyond the papers in `sources.md`:

- **The one controlled comparison.** Haselhoff (*Anomalistik Handbuch*,
  ch. 29; Haselhoff, Boerman & Bobbink, *JSE* 28(1), 2014): the Hoeven
  1999 barley circle (9 m), sampled 6 days after it appeared on 3 lines
  of 9 points, showed mean node lengthening of 71% (114% at the centre),
  radially symmetric. A board-and-rope circle made in 2005 in barley at
  the same stage and sampled the same way showed 11% (44% at most), with
  no symmetry. The only witness to the Hoeven circle was Robbert van den
  Broeke. One formation, one control, one team; not repeated by anyone
  else. Disputed by Grassi, Cocheo & Russo (*JSE* 2005, 2007) and by
  Nanninga (*Skepter* 12(4), 1999).
- **Man-made formations showing the same traces.**
  - FGK's experimental formations "UNION" (Zierenberg, 1997) and
    "RE-UNION" (1998) reproduced most of the criteria believers used:
    bent unbroken stalks, single standing stalks, nodes thickened and
    kinked as stalks rose again over the following days (Hoos,
    *Zeitschrift für Anomalistik* 4:102–144, 2004,
    [PDF](https://www.anomalistik.de/images/pdf/zfa/zfa2004_123_102_hoos.pdf)).
    Hoos, who proposed the project, calls the work half-hearted and
    unscientific; the support is his own photos, with no measurements given.
  - BLT's own man-made circles: rolled wheat in Michigan (1994, Report 27)
    and planked wheat in Maryland (1997, in Levengood & Talbott 1999) had
    longer or thicker, bent nodes, though less than BLT reports from
    formations. See [T-D2](analysis.md#t-d2-do-physical-anomalies-hold-up).
  - Kutzer & Kleinferchner, *Skeptiker* 3/1999: flattening experiments
    reproduced the stalk lays, twists and weaves believers cite (seen
    only described).
  - At Ehlen 1998 BLT itself found a larger node increase in chaotically
    flattened crop (107%) than in the formation (32%; Lab Report 114). Hoos
    cites this against BLT; BLT read it as the same unknown energy.
  - A formation planted by a TV production firm for *Stern TV* (RTL, 9 Oct
    2002), seeded with industrial slag, drew reports of "energy" effects
    from visitors.
- **Researchers judging man-made formations genuine.** The Wessex
  Skeptics' 1990 formation fooled Meaden and others (Hempstead 1991);
  Delgado judged a Bower and Chorley formation genuine; a permitted
  formation by Hoos and Brunner (Saarland, 2002) was hailed as the year's
  highlight; a Dutch research group's chair was convinced by Delfgaauw's
  Schouwen formation; believers authenticated the Sarraltroff (Moselle)
  formation of June 2018, made by French sceptics, without knowing who
  made it.
- **Point-source claims without controls.** Donini (2026, Zenodo,
  [10.5281/zenodo.18817124](https://doi.org/10.5281/zenodo.18817124)),
  on Finale Emilia, 9 June 2013 (`CC-2013-IT-0004`), argues from node
  lengthening for a microwave point source, as Haselhoff did. Kosmopoisk
  (Russia) reports raised magnetic readings in 1 case in 5; KPUFO (Czech
  Republic) has a sampling protocol but publishes no results. None has a
  man-made control.
- **Critiques.** Nickell, "Levengood's crop-circle plant research",
  *Skeptical Briefs* 6(2), 1996: unblinded, no independent replication.
  Deardorff, *Physiologia Plantarum* 111:125, 2001: a comment arguing the
  cause cannot be natural vortices.
- **What it means for us.** Under T-D2 an anomaly scores only if it is
  reproduced without a stake and absent from man-made formations. The first
  is not shown for any trace, and BLT's and Haselhoff's own man-made
  circles show the node changes, at a lower level.

## How: makers, build times and crews

T-A1 needs at least 10 filmed or timed builds by known teams, with crew
size, and does not accept claimed rates in their place. Its sample is
formations with a source saying the field was empty the day before,
which matters because some formations took several nights: Grassi (CICAP)
shows from aerial photos that Tan Hill 2004 was built in 4 phases and
Alton Priors 2008 over at least 2 nights
([blog](https://francescograssi.blogspot.com/)), and the Milk Hill
"woman" of 2009 took three nights (Taylor 2011).

**The 1992 competition**, read in *The Cerealogist* No. 7 (Harvest 1992)
by OCR of the scan: night of 11–12 July, a wheat field on the Dashwood
estate at West Wycombe. 12 teams, "probably totalling over fifty"
people, started at 10 pm with 5½ hours allowed, without lights, to make a
set pictogram with rings and set lays. Most teams used the whole 5½
hours; all but one completed the design. Five judges (Jürgen Krönig,
Merrily Harpur, Busty Taylor, Richard Andrews, Stanley Morcom) worked from
the ground and from helicopter photographs taken at dawn. First: Adrian
Dexter's team of three design draughtsmen from Somerset (Yeovil); second,
close behind, Jim Schnabel alone; third, Sam Livingstone's team of four
students. A results table on page 8 gives every team's leader, size (1 to 6
people) and score, and page 7 prints the design, without dimensions: those
are in the rules sheet. So the competition gives crew sizes and an upper
bound on time (5½ hours) for 11 completed builds of one design, but not yet
their area.

**Other builds found.** "Seen" marks builds whose makers' or witnesses'
own account was read (Y) or only a secondary mention (S). Most times come
from the makers themselves; filming means a time could be checked, not
that it has been.

| Build | Crew | Design and size | Time | Filmed or witnessed | Source | Seen |
|---|---|---|---|---|---|---|
| Wiltshire, night of 25 July 1998; Lundberg, Dickinson, Russell | 3 | about 200 ft, 100 circles and a logo | 2.5 h (logo 20 min, layout about 30 min, circles about 100 min) | BBC *Countryfile*, infrared camera, no lights | [circlemakers.org](https://www.circlemakers.org/freddy.html) | Y |
| Near Winton, New Zealand, March 1998; the same three | 3 | over 300 ft, 100–150 circles | about 4 h (makers); about 6 h (a critic) | NBC *Unmasked* | circlemakers.org | Y |
| Beckhampton, late July 2001, night; the same three | 3 | 240 ft, eight-fold, 178 elements | about 4 h | HTV West documentary | [circlemakers.org](https://www.circlemakers.org/htv.html) | Y |
| Waden Hill, Avebury, 28 July 1999, night | 7 | 300 ft "cube" | 4.5–5.5 h (accounts differ) | *Daily Mail* journalist present | circlemakers.org; Patrick Gross | Y |
| Balerno, Scotland, 14 Sept 2002 | 6 | 250 ft portrait | just over 6 h | Channel 4 *Richard & Judy* | circlemakers.org; *Daily Record* | Y |
| Campigneulles-les-Grandes, France, 2005, daylight | 6 | 205 ft logo | about 7 h | *Sun* journalist present | circlemakers.org | Y |
| Silbury Hill, August 2004, daylight | 3 | 200 ft square spiral | 5 h with breaks for filming | National Geographic, time-lapse | circlemakers.org | Y |
| Inman Park, Atlanta, about 16 Aug 1991; Georgia Skeptics | 2 | three circles, 24 ft, 48 ft and one smaller | about 30 min | videotaped by the makers | *North Texas Skeptic*, Oct 1991 | Y |
| Ulsnis, Schleswig-Holstein, about 21–22 June 2003; Schwochow, Schindler, Müller, Frank | 4 | figure 114 m long | 23:40 to about 03:00 | NDR, for the first hour or so | Schindler, kornkreise.info | Y |
| Kerschlach near Weilheim, Bavaria, 22–23 July 2003 | 23 | "largest in Germany"; no size | 22:30 to 04:30, with 01:20–03:30 lost to a storm | organiser's account | Schwochow | Y |
| Nieuwerkerk, Schouwen-Duiveland, Netherlands, July 1997; Delfgaauw | 6 | 21 circles, largest 25 m | two nights; first circle 45 min, third 15 min | none | *Skepter* 12(4), 1999 | Y |
| Poynings, Sussex, August 2002, daylight | 3 makers and 5 band members | about 200 ft | about 4 h | music video | circlemakers.org | Y |
| Ayotzintepec, Mexico, 2006, in maize | 4 | 200 ft | 4.5 h | the client (Greenpeace) | circlemakers.org | Y |
| Nickell, 2002, wild grass | 2 | one 17 m circle | about 2 h | CNBC | Patrick Gross | S |
| Rügen, 17–18 July 2003; the Rügen maker | 1 | one circle | under 10 min, in heavy rain | researchers present | Schindler | Y |
| Székesfehérvár, Hungary, night of 8 June 1992 | 2 | one 36 m circle | about 3 h (own claim) | before and after photos; court case | circlemakers.org | Y |
| Commissions without filming (Cherhill 2005; Big Brother 2003; Mitsubishi 1998; Shredded Wheat 2006; Weetabix 2002) | 3–6 | 200–400 ft | 4 h to 16 h over several days | none | circlemakers.org | Y |
| Sarraltroff, Moselle, 2018; French sceptics | not given | not given | about 2 h (night demonstration) | France 3 | Patrick Gross | S |
| Julia Set, Stonehenge, 7 July 1996 | 3 (claimed) | 149–151 circles | about 2¾ h from about 02:45, per Dickinson, who said he knew the makers; others say under an hour in daylight | none | Lindemann interview, 1996; Radford, *Skeptical Inquirer* 46(3), 2022 | S |

**Against T-A1's bar** (the counting rule of 2026-12-20 in the
[change log](hypotheses.md#change-log)): 21 builds count. Ten of them
have a size and can be used, exactly the minimum. They are listed with reasons in
[`timed_builds.csv`](../data/reference/timed_builds.csv), which replaces
earlier counts made from the table above. Eleven are teams at the 1992
competition; the other ten are Milk Hill 1998, Mitsubishi 1998, Winton 1998,
Avebury 1999, Beckhampton 2002, Poynings 2002, Balerno 2002, Ulsnis 2003,
Silbury Hill 2004 and Campigneulles 2005. In the table above, Beckhampton
2001 and Ayotzintepec do not count (no outside witness stated), nor do Inman
Park (videotaped only by its makers) and Nickell's circle (wild grass).

Weaknesses for the work model: nine of those ten are by one team (the
Circlemakers) and six were made in daylight; most times are the makers' own;
the 11 competition times are only upper bounds, for one design on one night;
and no source states flattened area or edge length. For the ten, both are now
measured from plans or aerial photographs, with ranges, in
[`build_sizes.csv`](../data/reference/build_sizes.csv). The competition's plan
has no dimensions, so its builds cannot be measured until its size is found.

Open leads: the 1992 rules sheet; the BBC (1998–2000), NBC
*Unmasked* (1998), Channel 4 *SLAM* (2000, Erddig: filmed throughout, but no
time stated) and NDR films, to time builds independently; *Science et Vie* 878
(Nov 1990), on a French daytime build witnessed by a bailiff; *Focus*
(Italy), July 1999, on a CICAP build; Ridley, *Scientific American* 287(2),
2002; and Irving and Lundberg, *The Field Guide* (2006).

**Makers' claims and reporting.** Jan Schwochow
([kornkreise.info](http://www.kornkreise.info/schwochow/texte/text02.html))
says he knows the makers of 70% of about 330 German formations of
1991–2004; that one maker on Rügen made 22 of about 60 in 2003 and was
also the person who "discovered" and reported them; and that the Emstek
2002 makers were prompted by Haselhoff's book. Bower and Chorley claimed
about 250 formations from 1978 (*Today*, 9 Sept 1991).

## Claims, press and officials

- **Debunking timed to broadcast.** The *Stern TV* planted formation of
  2002 was exposed about three weeks before the broadcast. Of interest to
  T-B1, which looks at debunking stories around events.
- **Officials steering coverage.** Wendratama (*Jurnal Komunikasi* 5(1),
  2010) finds that Indonesian press coverage of the January 2011
  Yogyakarta formations (`CC-2011-ID-0001` to `-0005`) relied on official
  sources. Ikhsan (2011, Universitas Sumatera Utara) studied how that
  coverage affected students' belief. Relevant to hypothesis B, which
  predicts official influence on the story.
- **Conflicting accounts of one night.** Accounts of the 1996 Julia Set
  give it from 15 to 45 minutes in daylight (Silva, Haselhoff, Andrews)
  or about 2¾ hours before dawn (Dickinson). A worked example for the
  claims layer: each account is a claim with its own stake.
- ***Nature* 352:554 (1991)**, "Circles within circles", asked whether the
  circles were a media ploy (seen only as a snippet).

## History and culture

- **The Mowing-Devil (1678)**, a Hertfordshire pamphlet: usually read by
  historians as a moral tale; the woodcut shows the oats cut, not bent
  (Schnabel; Radford, *Skeptical Inquirer* 44(6), 2020)
  ([Wikipedia](https://en.wikipedia.org/wiki/Mowing-Devil)). Not a
  formation record.
- **Robert Plot**, *Natural History of Staffordshire* (1686), cited by
  Taylor (2011) as an early account. Not checked.
- **Pre-1978 cases.** Schwochow lists photographed cases from Australia
  (1973–74), Canada (1969, 1974) and Switzerland (1975–76); Andreas Müller
  claims an archive of over 300 cases before 1978 (not published). Our
  index has 32 formations dated before 1960, mostly from ICCRA.
- **Folklore and sociology** (no formation statistics):
  - Mason, "Belief, explanation and rhetoric in the crop circle phenomenon
    of Southern England", thesis, Memorial University of Newfoundland,
    1991 ([PDF](http://research.library.mun.ca/5497/1/Mason_BruceLionel.pdf)).
  - Meder, "Modern exempla: crop circle tales in the New Age era",
    *Fabula* 48(3–4):281–299, 2007; *In graancirkelkringen* (Amsterdam
    University Press, 2006); and with Margry and Roodenburg, "Crop circle
    tales" (2007).
  - Ghidina, "Finding God in grain", *Symbolic Interaction* 42(2):278–300,
    2019: fieldwork with believers in south-west England.
  - Kingsbury, "Go figural: crop circle research and the extraordinary
    rifts of landscape", *Cultural Geographies* 26(1):3–22, 2019: the 2017
    Devizes conference.
  - Northcote, *The Paranormal and the Politics of Truth* (Imprint
    Academic, 2007), from his 2001 Murdoch PhD thesis.
  - Roberts, "Trickster: performativity and critique in Rod Dickinson's
    crop-circles" (Brill, 2023): makers' work as art.
  - Irving and Lundberg, *The Field Guide* (2006), read the turn to
    stranger theories through Festinger's cognitive dissonance.

## Books

None of the main books holds an openly available catalogue or timed
builds. What each offers, from previews, reviews and the authors' own
articles:

| Book | What it holds for us |
|---|---|
| Delgado & Andrews, *Circular Evidence* (Bloomsbury, 1989); *Crop Circles: The Latest Evidence* (1990) | Claims that circles appear near barrows, Silbury Hill, Avebury and roads; hoaxing rejected. No catalogue found |
| Meaden, *The Circles Effect and its Mysteries* (Artetech, 1989; 2nd ed. 1990); (ed.) *Circles from the Sky* (Souvenir, 1991) | The vortex theory; three eyewitness accounts; the 1987–89 counts |
| Noyes (ed.), *The Crop Circle Enigma* (Gateway, 1990) | Essays for and against the vortex theory |
| Fuller & Randles, *Mystery of the Circles* (BUFORA, 1986); *Controversy of the Circles* (BUFORA, 1989) | The 1985 sets (read); the 1987 farmer survey (not yet read) |
| Schnabel, *Round in Circles* (Hamish Hamilton, 1993) | A history of the researchers; Schnabel was himself a maker |
| Haselhoff, *The Deepening Complexity of Crop Circles* (Frog, 2001) | The point-source model; an account of the Julia Set timing |
| Silva, *Secrets in the Fields* (Hampton Roads, 2002) | Claims of "dragon lines", chalk aquifers and sacred sites |
| Irving & Lundberg, *The Field Guide* (Strange Attractor, 2006) | The makers' history and methods; does not say which formations they made |
| Andrews, *The Andrews Catalog* (Archive House, 2011) | A catalogue of about 1,000 design types; a database of over 10,000 formations claimed but not released |
| Glickman, *Crop Circles: The Bones of God* (Frog, 2009) | Design readings; no data |

## A primary-source archive

[thecroppie.com](https://thecroppie.com/2021/12/26/documents-archive/)
hosts scans of *The Cerealogist* / *The Cereologist* (all 36 issues,
1990–2003), *The Circular* (CCCS, 1990–2005), the *Sussex Circular*
(1994–2001), BUFORA's reports, issues of *The Skeptic* (1990–94) and of
the *Journal of Meteorology* (1981–91). Its robots.txt allows access. The
scans need OCR; the macOS Vision framework reads them well enough. They
hold dated reports of individual formations, makers' and researchers'
claims at the time, and the papers Meaden built his theory on. A source
for the claims layer and for checking dates, not for bulk copying: the
collection rules in `sources.md` apply.

## Candidate tests

Ideas from this survey. None is registered; each would go through
`confirm.py log` in exploration and `confirm.py register` before the
holdout, and none changes a frozen test.

| ID | Idea | From | Notes |
|---|---|---|---|
| P1 | Share of English formations inside Northcote's published zones, against the share of arable land they cover | Northcote 2006 | Zones fixed in print, so no choice of ours. Report years other than 2002–03 apart. Needs locations to about 3 km |
| P2 | Formations sit on the lee side of hills more than random arable points do | Meaden, CERES; Fuller (Cley Hill) | Needs a terrain model (OS Terrain 50) and wind on the night (ERA5, as T-C1); locations to 500 m |
| P3 | Formations are lower in the field, nearer water and nearer power lines than random arable points | Wilson, ICCRA | Terrain model, rivers and power lines (OS Open Rivers, OpenStreetMap); the same random points as T-A3 |
| P4 | T-M1a split at 1992: diatonic hits before Hawkins' first publication and after | Hawkins | An exploratory variant of T-M1a unless registered |
| P5 | Search pre-1980 aerial photographs for circles in later hot spots | Wessex Skeptics 1991 | Data collection, not a test: Historic England's and Cambridge's aerial collections would need checking for access and terms |
| P6 | Formations sit on chalk or limestone more than random arable points in the same regions | Hicks 2026; Silva | Bedrock from the BGS 1:625,000 map; the regional matching matters, since Wessex is chalk |
| P7 | Formations are visible from more road and footpath length than random arable points | BUFORA 1986 | A viewshed from OS Terrain 50; separates "made to be seen" from "near a road" only partly, because seen formations are the ones reported |

## Not yet searched

- The *Journal of Meteorology* scans (1981–91) for Meaden's data, and
  *Controversy of the Circles* (1989) for the original farmer survey.
- The full text of Nickell & Fischer (1992) and of Nickell (1995, 2002).
- Pre-2010 *Journal of Scientific Exploration* letters and reviews (not
  searchable online).
- CICAP's own pages (behind a bot check, which we do not get round).
- Thesis databases (EThOS, ProQuest) and Japanese-language sources.
- Andreas Müller's books, and the 1992 competition rules sheet.
- The films listed under [build times](#how-makers-build-times-and-crews), to time builds independently of the makers.
