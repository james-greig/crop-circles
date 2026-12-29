# T-B1: its last definitions, and why it is not run (2026-12-29)

**Adopted by James Greig on 2026-12-29 ("Adopt and record"), as drafted: the eight definitions below, and T-B1 recorded as not run, for too little
data.** The decision is in the [change log](../hypotheses.md#change-log). T-B1 asks whether hoax and maker stories bunch in the 14 days after an event: the 20
formations with the most press, and official UFO statements. Its baseline was settled on 2026-12-25 ([t-b1-baseline.md](t-b1-baseline.md)).
In writing this no claim date was compared with an event, and the `split` column was not read.

## In short: it cannot run on the data held

The rule set beforehand ([hypotheses.md](../hypotheses.md)): where the data cannot support a setting, the test is "not run" and reported as such,
and the setting is not changed to make it runnable. Three things are short.

| | Needed | Held on 2026-12-29 |
|---|---|---|
| Groups with a hoax or maker claim dated to the day | about 107, for 30 in the holdout | 59; about 17 expected in the holdout |
| Press reports, to rank 20 formations | enough to tell the 20th from the 21st | 100 reports on 82 formations: 2 have three, 14 have two, 66 have one |
| Official UFO statements | a list fixed beforehand | none |

- **The top 20 would be partly a lottery.** Four of its places would be drawn from 66 formations with one report each.
- **A run on 17 stories would miss most links of modest size.** On invented dates (`src/analysis/tb1_null.py`, 400 worlds, one story per group):

| Real link | Found with 17 stories | With 30 |
|---|---|---|
| None (a false pass) | 2% | 2% |
| 1 story in 5 reacts to an event | 31% | 46% |
| 1 in 3 | 60% | 81% |
| 1 in 2 | 88% | 98% |

**What would make it runnable** is a person searching newspaper archives (the British Newspaper Archive; the Wiltshire and Hampshire papers), as
[evidence-collection.md](../evidence-collection.md) found. 135 groups have a hoax or maker claim with no day; about 50 of them would have to be dated.
The same search, made the same way for every formation (rule 21), would give the press counts too.

## The definitions

Numbers 1 to 4 were first proposed on 2026-12-25, numbers 5 to 8 on 2026-12-29.

1. **Both splits use the whole event list**, since it is a public list.
2. **Swaps** are drawn only from formations in the split being run.
3. **An event with fewer than 5 formations to swap with** is left out, and the number left out is reported.
4. **One source's claims made on one day** count as one story.
5. **Most press** is the number of reports in `press_reports.csv` when the list is fixed, whatever they say about origin. If the 20th place is tied,
   the places left are drawn from the tied formations with the fixed seed (20261219). The list is used only if every formation on it has at least 3
   reports; if not, the test is not run.
6. **An official UFO statement** is one made public by a government, an armed force or a parliament, dated to the day, about unidentified objects in
   general or a release of files on them. A statement about a crop formation is not one. The list is drawn up from official sources only, by someone who
   has not looked at the claims' dates, and committed before the test is registered.
7. **Country.** A story counts after an event in any country: the frozen text sets no limit, and adding one now would narrow the test.
8. **Days.** The window is day 0 to day 14, both counted. Claims, formations and statements without an exact day are left out, and counted.

The limit of 3 reports in number 5 was chosen knowing the counts above, so it cannot be called blind. It only stops the test; it cannot help it pass.

## What a result could not say

A pass would show that stories and events come together, not who caused it: reporters who look at crop circles during a big story could raise hoax
stories everywhere.

## If the data comes in later

T-B1 can be run once all three needs in the table are met, with these definitions unchanged. The event list is committed first (rule 22), then the test is
registered. Any other version would be a new idea, labelled as chosen after seeing these counts.
