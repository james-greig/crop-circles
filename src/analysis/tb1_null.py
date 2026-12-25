"""How T-B1's baseline was chosen: a check on invented dates only.

T-B1 (docs/hypotheses.md) asks whether hoax and maker stories fall within 14
days after an event more often than a baseline says. This compares baselines.
It reads no file: no claim, press report, formation date or split. So it is
not a run of T-B1 and says nothing about its result.

    PYTHONPATH=src python3 src/analysis/tb1_null.py [worlds]

A world is 20 years of formations, 20 of them events (the most reported), 10
official statements at any time of year, and 100 stories, each about one
formation. Baselines compared:
  year      as first frozen: a year's events move together by 0-364 days, wrapping
            round within the year
  near N    a year's events move together by up to N days either way
  season    each event formation gets a random date from the formation season,
            each statement a random date
  swap N    adopted, with N = 42: each event formation is swapped for a formation found within N days
            of it that year (itself included); statements move by up to N days
The statistic is the number of stories 0-14 days after an event. With `own`
dropped, a story never counts for the formation it is about, in the real count
and in the baseline alike. A world passes when p <= 0.05 and the count is at
least 1.5 times the baseline's median.
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

SEED = 20261219
YEARS, PER_YEAR, EVENTS, STATEMENTS, STORIES = 20, 60, 20, 10, 100
WINDOW, DRAWS, ALPHA, MIN_RATIO = 14, 1000, 0.05, 1.5
PEAK = 195                      # mid July
NULLS = ("year", "near 28", "near 42", "season", "swap 28", "swap 42")


def season(rng, size, sd):
    """Days of the year: a summer peak of width sd, and one in ten at any time."""
    peak = np.clip(np.rint(rng.normal(PEAK, sd, size)), 0, 364)
    return np.where(rng.random(size) < 0.1, rng.integers(0, 365, size), peak).astype(int)


def world(rng, stories=STORIES, per_year=PER_YEAR, sd=30, flat=False, follow=False, bursts=0.0, own=0, linked=0.0):
    """{found: (years, formations) days, ey/ef: event formations, ty/td: statements,
    sy/st/sf: each story's year, day and formation}.

    follow   each story comes 0-7 days after the formation it is about; if not,
             stories follow the season alone
    bursts   share of formations that come in three busy fortnights a year
    own      extra stories about each event formation, 0-7 days after it
    linked   share of stories that react to an event, whatever they are about
    stories, per_year   how many stories in all, and formations a year
    """
    pick = (lambda size: rng.integers(0, 365, size)) if flat else (lambda size: season(rng, size, sd))
    found = pick((YEARS, per_year))
    centres = pick((YEARS, 3))
    busy = np.take_along_axis(centres, rng.integers(0, 3, found.shape), 1) + rng.integers(-7, 8, found.shape)
    found = np.where(rng.random(found.shape) < bursts, np.clip(busy, 0, 364), found)
    chosen = rng.choice(YEARS * per_year, EVENTS, replace=False)
    ey, ef = np.divmod(chosen, per_year)
    ty, td = rng.integers(0, YEARS, STATEMENTS), rng.integers(0, 365, STATEMENTS)
    sy, sf = rng.integers(0, YEARS, stories), rng.integers(0, per_year, stories)
    st = found[sy, sf] + rng.integers(0, 8, stories) if follow else pick(stories)
    k = rng.random(stories) < linked
    ay, ad = np.concatenate([ey, ty]), np.concatenate([found[ey, ef], td])
    to = rng.integers(0, len(ay), stories)
    sy = np.where(k, ay[to], sy)
    st = np.where(k, ad[to] + rng.integers(0, WINDOW + 1, stories), st)
    if own:
        sy, sf = np.concatenate([sy, np.repeat(ey, own)]), np.concatenate([sf, np.repeat(ef, own)])
        st = np.concatenate([st, np.repeat(found[ey, ef], own) + rng.integers(0, 8, EVENTS * own)])
    return dict(found=found, ey=ey, ef=ef, ty=ty, td=td, sy=sy, st=st, sf=sf)


def count(days, forms, stories, about, drop_own):
    """Stories 0-14 days after any event. days and forms are (draws, events); form -1 is a statement."""
    gap = stories[None, :, None] - days[:, None, :]
    hit = (gap >= 0) & (gap <= WINDOW)
    if drop_own:
        hit &= forms[:, None, :] != about[None, :, None]
    return hit.any(axis=2).sum(axis=1)


def judge(rng, w, null, sd=30, drop_own=True, draws=DRAWS):
    """(ratio, p) of one world under one baseline."""
    real, base = 0, np.zeros(draws, int)
    kind, n = null.split()[0], int((null.split() + ["0"])[1])
    for y in np.union1d(w["ey"], w["ty"]):
        here = w["sy"] == y
        s, about = w["st"][here], w["sf"][here]
        if not len(s):
            continue
        f, t = w["ef"][w["ey"] == y], w["td"][w["ty"] == y]
        days = np.concatenate([w["found"][y, f], t])[None, :]
        forms = np.concatenate([f, np.full(len(t), -1)])[None, :]
        real += int(count(days, forms, s, about, drop_own)[0])
        many = np.repeat(forms, draws, axis=0)
        if kind == "year":
            moved = (days + rng.integers(0, 365, (draws, 1))) % 365
        elif kind == "near":
            moved = days + rng.integers(-n, n + 1, (draws, 1))
        elif kind == "season":
            moved = np.hstack([season(rng, (draws, len(f)), sd), rng.integers(0, 365, (draws, len(t)))])
        else:
            swaps = [rng.choice(np.flatnonzero(abs(w["found"][y] - w["found"][y, i]) <= n), draws) for i in f]
            swaps = np.array(swaps, int).reshape(len(f), draws).T
            many = np.hstack([swaps, np.full((draws, len(t)), -1)])
            moved = np.hstack([w["found"][y][swaps], t[None, :] + rng.integers(-n, n + 1, (draws, 1))])
        base += count(moved, many, s, about, drop_own)
    p = (1 + int((base >= real).sum())) / (draws + 1)
    return real / max(float(np.median(base)), 0.5), p


def rates(worlds, nulls=NULLS, drop_own=True, draws=DRAWS, **kw):
    """{null: (median ratio, share with p <= 0.05, share that passes)} over many worlds."""
    rng = np.random.default_rng(SEED)
    got = {n: [] for n in nulls}
    for _ in range(worlds):
        w = world(rng, **kw)
        for n in nulls:
            got[n].append(judge(rng, w, n, kw.get("sd", 30), drop_own, draws))
    out = {}
    for n, v in got.items():
        r, p = np.array(v).T
        out[n] = (float(np.median(r)), float((p <= ALPHA).mean()),
                  float(((p <= ALPHA) & (r >= MIN_RATIO)).mean()))
    return out


# a holdout run: 30 stories, and 3 in 10 of the formations to swap with
HOLDOUT = dict(stories=30, per_year=18)

CASES = [
    ("No link: no season", dict(flat=True)),
    ("No link: summer season", dict()),
    ("No link: narrow season", dict(sd=20)),
    ("No link: stories follow their own formation", dict(follow=True)),
    ("No link: the same, half of formations in busy fortnights", dict(follow=True, bursts=0.5)),
    ("No link: the same, all in busy fortnights", dict(follow=True, bursts=1.0)),
    ("No link: events get an extra story each, own stories counted", dict(follow=True, own=1, drop_own=False)),
    ("No link: events get an extra story each, own stories dropped", dict(follow=True, own=1)),
    ("30 stories, as in a holdout. No link: half in busy fortnights", dict(HOLDOUT, follow=True, bursts=0.5)),
    ("30 stories. Real link: 1 story in 5", dict(HOLDOUT, follow=True, bursts=0.5, linked=0.2)),
    ("30 stories. Real link: 1 story in 3", dict(HOLDOUT, follow=True, bursts=0.5, linked=0.33)),
    ("30 stories. Real link: 1 story in 2", dict(HOLDOUT, follow=True, bursts=0.5, linked=0.5)),
    ("Real link: 1 story in 10", dict(follow=True, bursts=0.5, linked=0.1)),
    ("Real link: 1 story in 5", dict(follow=True, bursts=0.5, linked=0.2)),
    ("Real link: 1 story in 3", dict(follow=True, bursts=0.5, linked=0.33)),
]


def _case(job):
    worlds, kw = job
    return rates(worlds, **kw)


def main():
    worlds = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    print(f"{worlds} worlds a row. Each cell: median ratio, share with p <= 0.05, share that passes")
    print("| World | " + " | ".join(NULLS) + " |\n|---|" + "---|" * len(NULLS))
    with ProcessPoolExecutor(4) as pool:
        for (name, _), got in zip(CASES, pool.map(_case, [(worlds, kw) for _, kw in CASES])):
            print(f"| {name} | " + " | ".join(f"{a:.2f}, {b:.0%}, {c:.0%}" for a, b, c in got.values()) + " |",
                  flush=True)


if __name__ == "__main__":
    main()
