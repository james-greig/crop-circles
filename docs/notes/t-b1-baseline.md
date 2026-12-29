# T-B1: the change to its baseline (2026-12-25)

**Adopted by James Greig on 2026-12-25 ("Adopt it"), as drafted.** The change is in
the [change log](../hypotheses.md#change-log). T-B1 has not been run or registered.
The open definitions at the end were settled on 2026-12-29, when T-B1 was recorded as
not run, for too little data: [t-b1-definitions.md](t-b1-definitions.md).

T-B1 asks whether hoax and maker stories bunch in the 14 days after an event: the
20 formations with the most press, and official UFO statements. The first
baseline, frozen on 2026-12-20, shifted the events by a random number of days within each year.

**The problem:** it would pass with nothing going on. Formations, press and hoax
stories all fall in summer, so moving the events to other months lowers the
baseline by itself.

**The change:** compare each event formation with ordinary formations found in
the same few weeks. The question is now whether hoax stories gather after the
most reported formations more than after others of the same weeks.

## Text of the change

> **Changed T-B1's baseline, before any run.** (1) **Baseline:** in each of the
> 10,000 draws, every event formation is swapped for a formation picked at random
> from those of the same country and year found, to the day, within 42 days of it
> (itself included). Each year's official statements move together by a random
> number of days, up to 42 either way. This replaces "the event list shifted by a
> random number of days within each year". (2) **Own stories:** a claim never
> counts for the formation it is about, or for another in the same split group, in
> the real count and in the draws alike. (3) **Event date:** the date found, to
> the day, for a formation; the date issued for a statement. (4) **Unchanged:** the
> 14 days, the 1.5 times (now over the median draw), the claim kinds, and at least
> 30 groups in each split. | The frozen baseline moves summer events out of
> summer, so it passes without any link between stories and events. Chosen on
> invented dates (`src/analysis/tb1_null.py`), before any claim date was compared
> with an event.

## How it was checked

`src/analysis/tb1_null.py` makes up 20 years of formations, events and stories. It
reads no project data. Each figure is the share of 400 invented worlds in which
T-B1 passes. With no real link it should be about 5% or less.

| Invented world | First baseline | Shift, up to 28 days | Date from the season | **Swap, 42 days** |
|---|---|---|---|---|
| **No link** | | | | |
| Stories spread over the summer | 65% | 4% | 3% | **2%** |
| Stories follow their own formation | 66% | 4% | 3% | **2%** |
| Same, half of formations in busy fortnights | 87% | 16% | 21% | **2%** |
| Same, all in busy fortnights | 100% | 77% | 89% | **0%** |
| 30 stories, half in busy fortnights | 48% | 8% | 10% | **3%** |
| **Real link** | | | | |
| 1 story in 10 reacts to an event | 100% | 76% | 80% | **27%** |
| 1 in 5 | 100% | 98% | 100% | **78%** |
| 1 in 3 | 100% | 100% | 100% | **98%** |
| 30 stories, 1 in 5 | 98% | 72% | 82% | **53%** |
| 30 stories, 1 in 3 | 100% | 93% | 96% | **81%** |

- **A shift within the season is not enough.** It was the first idea
  ([evidence-collection.md](../evidence-collection.md)). It deals with summer, but
  not with formations that come in waves, each with its own stories.
- **Own stories have to go.** If each event formation gets one extra story about
  itself, the swap passes 75% of the time when they count, and 0% when they do not.
- **42 days rather than 28.** False passes are as rare, and real links are found
  more often. That is also the choice the "generous to the hypothesis" rule asks for.

The worlds are simple, so the figures compare baselines. They do not predict what
T-B1 will find.

## What it costs

- **A narrower question.** A burst of hoax claims about a famous formation itself
  no longer counts for B. Makers, hoaxers and reporters would produce that
  anyway, so it does not tell B from A, but it is part of what B predicts.
- **Weak links are missed.** With about 30 stories in the holdout, a link behind
  1 story in 5 is found about half the time.
- **It departs from the version registered on OSF**, and the final report must say so.
- **It was not proposed blind.** The model that drafted it had collected the
  claims and knew 42 of 63 day-dated ones fall in June to August. No claim has been
  compared with an event.

## What it does not settle

- **What a pass means.** Reporters looking at crop circles during a big story could
  raise hoax stories everywhere, with no agency involved. A pass would show a
  link, not who caused it.
- **The event list.** There is too little press to rank 20 formations, the
  duplicate records come first, and no list of official statements exists. Both
  lists must be fixed before a run
  ([rule 22](../evidence-collection.md)).
- **Open definitions, with what I would propose:** use the whole event list in both
  splits, since it is a public list; swap only with formations in the split being
  run; leave out an event with fewer than 5 formations to swap with, and report how
  many; count one source's claims made on one day as one story.
- **Numbers.** There are 59 groups with a day-dated claim and about 107 are needed.
