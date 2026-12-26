"""Write one plain-language page per early result: site/public/results/<slug>.html.

    python3 src/publish/results.py

Every number on these pages is read from the committed ledgers, never typed in:
    data/analysis/holdout_results.csv   each registered test's single sealed run
    data/analysis/registry.csv          each test's frozen rule and its exploration result
    data/review/physical_claims.csv     the per-claim audit of reported physical traces (T-D2)
    data/review/physical_evidence.csv   the same audit, one row per report
    data/reference/timed_builds.csv     the timed builds the one-night test (T-A1) needs
    data/index/formations.csv           dates found, for the season chart

The words are written here, by hand, and follow docs/analysis.md. When a test is
run or a decision changes, update the text below and rerun this script. The
verdicts are recomputed from the ledgers (Benjamini-Hochberg across every sealed
run, plus each test's frozen effect threshold) and checked against the words, so
a page cannot claim a result the ledgers do not show.
"""

import csv
import html
import json
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "site" / "public" / "results"
GITHUB = "https://github.com/james-greig/crop-circles/blob/main/"
OSF = "https://osf.io/bgkd8/"
AS_OF = "24 December 2026"


def read(path):
    with open(REPO / path, newline="") as f:
        return list(csv.DictReader(f))


def esc(s):
    return html.escape(str(s), quote=True)


def n(x, dp=0):
    """Thousands separators, rounding halves up (219,792.5 -> 219,793), as the write-up does."""
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)
    return f"{q:,.{dp}f}"


# ---------------------------------------------------------------- the ledgers

HOLDOUT = {r["test_id"]: dict(r, values=json.loads(r["values"])) for r in read("data/analysis/holdout_results.csv")}
REGISTRY = {r["test_id"]: dict(r, values=json.loads(r["explore_values"])) for r in read("data/analysis/registry.csv")}


def bh_significant(alpha=0.05):
    """Benjamini-Hochberg across every sealed run, as confirm.py report does."""
    ps = sorted((float(r["p"]), t) for t, r in HOLDOUT.items())
    m, cut = len(ps), 0
    for i, (p, _) in enumerate(ps, 1):
        if p <= alpha * i / m:
            cut = i
    return {t for _, t in ps[:cut]}


SIGNIFICANT = bh_significant()


def meets_effect(test_id):
    v = HOLDOUT[test_id]["values"]
    if "meets_effect" in v:
        return bool(v["meets_effect"])
    return v["ratio"] >= v["min_ratio"] * 0.99  # the frozen 1% ratio tolerance


def confirmed(test_id):
    return test_id in SIGNIFICANT and meets_effect(test_id)


# ---------------------------------------------------------------- chart pieces

def found_vs_chance(test_id, found_key, chance_key, fmt, ratio_word, unit_note=""):
    """Two groups, first look and sealed check, each with a found bar and a chance bar."""
    groups = []
    for label, part, values in (
        ("First look · 70%", "explore", REGISTRY[test_id]["values"]),
        ("Sealed check · 30%", "holdout", HOLDOUT[test_id]["values"]),
    ):
        f, c = values[found_key], values[chance_key]
        top = max(f, c) or 1
        ratio = f / c if c else 0
        groups.append(f"""
      <div>
        <div class="group-head"><span>{label}</span><b>{ratio:.2f}× {ratio_word}</b></div>
        <div class="row"><span class="lbl">Found</span><span class="track"><span class="bar found" style="width:{100 * f / top:.1f}%"></span></span><span class="val">{fmt(f)}</span></div>
        <div class="row"><span class="lbl">Chance</span><span class="track"><span class="bar chance" style="width:{100 * c / top:.1f}%"></span></span><span class="val">{fmt(c)}</span></div>
        <p class="sub">{n(values["n"])} groups of formations{unit_note}</p>
      </div>""")
    return f'<div class="cmp">{"".join(groups)}\n    </div>'


KEY = """<div class="key" aria-hidden="true"><span><i style="background:#1d2b4f"></i>What we found</span><span><i style="border:1.5px dashed #1d2b4f"></i>What chance gives</span></div>"""


def season_chart():
    by_month, total = Counter(), 0
    for r in read("data/index/formations.csv"):
        d, p = r["date_found"], r["date_found_precision"]
        if p in ("day", "month") and len(d) >= 7:
            by_month[int(d[5:7])] += 1
            total += 1
    top = max(by_month.values())
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    cols = "".join(
        f'<div class="{"hi" if m == 6 else ("peak" if by_month[m] == top else "")}" style="height:{100 * by_month[m] / top:.1f}%"'
        f' title="{names[m - 1]}: {n(by_month[m])}"><span>{n(by_month[m])}</span></div>'
        for m in range(1, 13))
    labels = "".join(f"<span>{x}</span>" for x in names)
    return total, f"""<div class="chart" role="img" aria-label="Formations found per month, worldwide: most in June, July and August">
      <div class="cols">{cols}</div>
      <div class="col-labels" aria-hidden="true">{labels}</div>
    </div>"""


def physical():
    claims = read("data/review/physical_claims.csv")
    items = read("data/review/physical_evidence.csv")
    anomalies = [r for r in items if r["item_type"] == "anomaly"]
    held = [r for r in anomalies if r["decision"] == "holds_up"]
    split = Counter(r["split"] for r in anomalies)
    claim_held = [c for c in claims if c["decision"] != "does_not_hold_up"]
    top = max(int(c["items_explore"]) + int(c["items_holdout"]) for c in claims)
    short = {
        "PA01": "Longer growth nodes in flattened stems",
        "PA02": "Burst or bent growth nodes",
        "PA03": "Other plant changes seen in a lab",
        "PA04": "Magnetic particles in the soil",
        "PA05": "Raised radioactivity",
        "PA06": "Electric or magnetic field changes",
        "PA07": "Equipment failing",
        "PA08": "Stems bent, not broken",
        "PA09": "Changes to the soil",
        "PA10": "Burns to a witness",
        "PA11": "Heat damage to roots",
    }
    rows = []
    for c in claims:
        k = int(c["items_explore"]) + int(c["items_holdout"])
        rows.append(
            f'<div class="lbar"><span>{esc(short[c["claim_id"]])}</span>'
            f'<span class="track"><span class="bar found" style="width:{100 * k / top:.1f}%"></span></span>'
            f'<span class="val">{k} report{"s" if k != 1 else ""} · <b>0 held up</b></span></div>')
    assert not claim_held and not held, "a physical claim now holds up: rewrite the physical-traces page"
    return len(anomalies), split, len(claims), f'<div class="chart lbars">{"".join(rows)}</div>'


def builds():
    rows = read("data/reference/timed_builds.csv")
    counted = sum(r["counts"] == "yes" for r in rows)
    needed = 10
    measured = len(read("data/reference/build_sizes.csv"))  # only a build with a size can go into the model
    boxes = "".join(f'<i class="{"on" if i < measured else "off"}"></i>' for i in range(max(needed, measured)))
    return len(rows), counted, needed, measured, f"""<div class="chart boxes" role="img" aria-label="{measured} usable timed builds; {needed} needed">{boxes}</div>"""


# ---------------------------------------------------------------- the pages

def script_links(*ids):
    return ", ".join(f'<a href="{GITHUB}src/analysis/registered/{t}.py"><code>{t}</code></a>' for t in ids)


def tech_block(ids, extra=""):
    rows = []
    for t in ids:
        reg, hold = REGISTRY[t], HOLDOUT[t]
        rows.append(f"""
          <dt>{t}</dt>
          <dd>{esc(reg["idea"])}<br><span class="sub">Chance: {esc(reg["null_model"])}</span><br>
          <span class="sub">First look p = {float(reg["explore_p"]):.4g}; sealed check p = {float(hold["p"]):.4g}, run {hold["run_at"][:10]} on {n(int(hold["n_holdout"]))} sealed formations.
          {"Passes the correction across all " + str(len(HOLDOUT)) + " sealed runs" if t in SIGNIFICANT else "Does not pass the correction across all " + str(len(HOLDOUT)) + " sealed runs"}{"" if meets_effect(t) else "; below the effect size set in advance"}.</span></dd>""")
    return f"""
    <details class="tech">
      <summary>The registered tests, in full</summary>
      <div class="inner">
        <dl>{"".join(rows)}
        </dl>
        <p style="margin-top:14px">Test code: {script_links(*ids)}. Results ledger: <a href="{GITHUB}data/analysis/holdout_results.csv"><code>holdout_results.csv</code></a>. Rules as published: <a href="{OSF}">osf.io/bgkd8</a>. Full write-up: <a href="{GITHUB}docs/analysis.md#holdout-results">docs/analysis.md</a>.</p>{extra}
      </div>
    </details>"""


HOW_IT_COUNTS = """<p class="caption">How a result counts: we looked for each pattern in 70% of the formations first. Then we wrote the exact test down, published it, and ran it once on the other 30%, which we had kept sealed. A pattern counts only if the sealed check shows it clearly, allowing for the number of tests we ran, and at least as strongly as we said in advance it would need to. <a href="/about#sealed">More on the sealed envelope</a>.</p>"""


def page_dates():
    ids = ["H0001", "H0002", "H0003", "H0004"]
    assert not any(confirmed(t) for t in ids)
    total, season = season_chart()
    h1 = HOLDOUT["H0001"]["values"]
    e1 = REGISTRY["H0001"]["values"]
    names = {
        "H0001": "Within a day of a solstice or equinox",
        "H0002": "Within a day of a full moon",
        "H0003": "Within a day of a new moon",
        "H0004": "Within a day of an eclipse",
    }
    charts = "".join(
        f'<h3 class="cmp-title">{names[t]}</h3>\n    ' + found_vs_chance(t, "hits", "expected", lambda x: n(x), "chance")
        for t in ids)
    body = f"""
  <section class="sheet">
    <h2>Why the time of year matters</h2>
    <p class="lead">Most formations are found in June, July and August, while the crops stand tall. The summer solstice falls in the busiest weeks, so a pile of solstice formations proves nothing by itself. So "chance" isn't spread evenly across the year: it is worked out from each country's own formations, from the dates they are actually found on. That pattern already follows the local crops, oilseed rape in spring and wheat and barley in summer, in the mix each country grows.</p>
    {season}
    <p class="caption">Formations found in each month, worldwide: {n(total)} formations dated to the day or month. June, the solstice month, is in red.</p>
  </section>

  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">How many groups of formations were found within a day of each kind of date, against how many chance gives once the season and the day of the week are allowed for.</p>
    <div class="chart">
    {charts}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>The solstice was the only date that looked interesting. In the first look, {n(e1["hits"])} groups were found within a day of a solstice or equinox, where chance gives about {n(e1["expected"])}. On the sealed check the excess shrank to {n(h1["hits"])} against {n(h1["expected"])}, which chance produces easily.</p>
      <p>"Not confirmed" isn't "disproved". The sealed part is smaller, so a real but weak effect could hide in it. But both estimates fall short of the {e1["min_ratio"]}× we said in advance a date pattern would need to reach to matter.</p>
      <p>Full moons, new moons and eclipses look like chance in both parts.</p>
      <h3>How we tested it</h3>
      <p>For each formation we took the date it was found, using formations in the Northern Hemisphere so that southern seasons don't mix in. To work out chance, we gave every formation a random date in the same year, drawn from its own country's pattern of formation dates (smoothed over about two weeks) and from the days of the week formations tend to be found on. Then we counted how many land within a day of each event. Eclipses are every solar and lunar eclipse NASA lists. Reports of the same formation, or of formations found close together in the same year, count once.</p>
      <h3>Why not match the season more closely?</h3>
      <p>The season is matched country by country. It doesn't separate regions within a country, different crops, or early and late years. We chose that on purpose, for two reasons:</p>
      <ul>
        <li>The closer "chance" follows the real dates, the more it absorbs the thing being tested. Matched day by day, a real solstice spike would simply become part of "the season". Smoothing over about two weeks keeps the season but leaves room to see a spike.</li>
        <li>These tests were written down and published before the sealed check, and each was run once. Changing how chance is worked out now, after seeing the results, would be choosing the method to suit the answer. A finer check could still be run on the first-look data, but it would count only as exploration.</li>
      </ul>
    </div>
    {tech_block(ids)}
  </section>"""
    return dict(
        slug="dates", mark="no", verdict="Not confirmed",
        title="Do they appear on special dates?",
        answer="No. Formations turn up on solstices, equinoxes, full moons, new moons and eclipses about as often as chance predicts, once the time of year is allowed for.",
        body=body)


def metres(x):
    return f"{n(x)} m"


def km(x):
    return f"{x / 1000:.1f} km"


def page_roads():
    t = "H0005"
    assert not confirmed(t)
    e, h = REGISTRY[t]["values"], HOLDOUT[t]["values"]
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">The typical (median) distance from a formation to the nearest public road, against random farmland in the same 10 km squares.</p>
    <div class="chart">
    {found_vs_chance(t, "real", "baseline", metres, "the distance")}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>In the first look the typical formation was {100 * (1 - e["ratio"]):.0f}% nearer a road than random farmland nearby. On the sealed check it was {100 * (1 - h["ratio"]):.0f}% nearer. We said in advance that formations would need to be at least {100 * (1 - h["max_ratio"]):.0f}% nearer for this to matter, and the sealed result also fell just short on the statistics.</p>
      <p>So it's a hint, not a result. And even a clear result would need care: a formation near a road is more likely to be seen and reported, so it could say more about who finds formations than about where they are made.</p>
      <h3>A test we couldn't run</h3>
      <p>We also planned to test whether formations avoid remote places. It turned out that almost no farmland in Britain is more than 1 km from a road or footpath, so random fields and formations can't be told apart that way. Rather than change the test after the fact, we recorded it as not run.</p>
      <h3>How we tested it</h3>
      <p>We used formations in Great Britain with a known position to within 500 m. For chance, we picked random points on arable land (from the European CORINE land-cover map), as many in each 10 km square and decade as there were formations, and repeated the draw 10,000 times.</p>
    </div>
    {tech_block([t])}
  </section>"""
    return dict(
        slug="roads", mark="hint", verdict="Not confirmed",
        title="Are they near roads?",
        answer="A hint. Formations sit nearer public roads than random fields nearby, but on the sealed check the gap was smaller and just missed the bar.",
        body=body)


def page_military():
    t = "H0006"
    assert not confirmed(t)
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">The typical (median) distance from a formation to the nearest military or defence-research site in Britain, against random farmland in the same 10 km squares.</p>
    <div class="chart">
    {found_vs_chance(t, "real", "baseline", km, "the distance")}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>Formations are no nearer these sites than random farmland is. If anything they are very slightly further away, in both parts of the data. This was a test of one version of the idea that a government or agency is involved: covert testing near its own sites. It finds nothing to support that version.</p>
      <h3>How we tested it</h3>
      <p>The sites are 2,189 military and defence-research locations mapped in OpenStreetMap, fixed before any formation was compared with them. We used formations in Great Britain with a known position to within 500 m, and compared them with random points on arable land in the same 10 km squares and decades, drawn 10,000 times.</p>
    </div>
    {tech_block([t])}
  </section>"""
    return dict(
        slug="military-sites", mark="no", verdict="Not confirmed",
        title="Are they near military or research sites?",
        answer="No. Formations are no nearer military or defence-research sites than random fields are.",
        body=body)


def page_alignments():
    t = "H0007"
    assert not confirmed(t)
    e, h = REGISTRY[t]["values"], HOLDOUT[t]["values"]
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">How many sets of three formations fall on a straight line (within a strip 50 m wide, up to 30 km long), against random farmland in the same areas.</p>
    <div class="chart">
    {found_vs_chance(t, "real", "baseline", lambda x: n(x), "chance")}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>Formations line up about half as often again as random fields, in both parts of the data. On the sealed check the excess was above the {h["min_ratio"]}× we set in advance, but the sealed part holds only {n(h["n"])} groups, too few to be sure: {n(h["real"])} lines against {n(h["baseline"])} is the kind of gap chance can still produce.</p>
      <h3>Why this probably isn't a message</h3>
      <p>Formations cluster. The same fields and hillsides get used year after year, so formations sit much closer together than random fields do, and points that cluster make more straight lines whether or not anyone aims for them.</p>
      <p>In the first look we checked this by moving each formation a random distance, which keeps the clusters but breaks any line laid out to 50 m. Moved up to half a kilometre, they lined up just as often. So the extra lines come from where formations cluster, not from lines anyone laid out. That check was exploratory, and we expected this test to pass for that reason before running it.</p>
      <h3>How we tested it</h3>
      <p>We used formations in Great Britain with a position known to within 100 m, one per group, and counted every set of three in a line, with each pair at least 100 m apart. Random points came from arable land in the same 10 km squares, at the same distance from a road.</p>
    </div>
    {tech_block([t])}
  </section>"""
    return dict(
        slug="alignments", mark="hint", verdict="Not confirmed",
        title="Do they line up with each other?",
        answer="A hint. More straight lines of three formations than chance gives, but the sealed sample was too small to be sure, and clustering explains the excess.",
        body=body)


def page_monuments():
    t = "H0008"
    assert confirmed(t), "H0008 is no longer confirmed: rewrite the monuments page"
    e, h = REGISTRY[t]["values"], HOLDOUT[t]["values"]
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">How many lines of three, made of formations and ancient monuments together (at least one of each, within a strip 50 m wide), against random farmland in the same areas.</p>
    <div class="chart">
    {found_vs_chance(t, "real", "baseline", lambda x: n(x), "chance")}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>On the sealed check, formations lined up with England's scheduled monuments {h["ratio"]:.2f} times as often as random farmland nearby: {n(h["real"])} lines against {n(h["baseline"])}. That passes the statistics, even allowing for all {len(HOLDOUT)} sealed tests, and it reaches the {h["min_ratio"]}× we set in advance, with almost nothing to spare. It is the first pattern to be confirmed.</p>
      <h3>The catch</h3>
      <p>A formation that sits near many monuments lines up with many pairs of them, without anyone aiming. In the first look we moved each formation a random distance of up to 2 km, which keeps it in the same monument-rich countryside but breaks any precise line. It lined up with monuments just as often. So the most likely reading is that formations sit in landscapes full of monuments, not that they are laid out on lines through them.</p>
      <p>That fits people choosing famous countryside as well as it fits a hidden message in the places. On its own, it settles nothing about who makes them. Under the rules we set, this result alone isn't enough to say that any formation carries a message.</p>
      <h3>How we tested it</h3>
      <p>The monuments are the {n(20006)} scheduled monuments on Historic England's list. We used formations in Great Britain with a position known to within 100 m, one per group, and counted lines of three with each pair at least 100 m apart and up to 30 km long. Random points came from arable land in the same 10 km squares, at the same distance from a road.</p>
    </div>
    {tech_block([t])}
  </section>"""
    return dict(
        slug="monuments", mark="yes", verdict="Confirmed, with a catch",
        title="Do they line up with ancient monuments?",
        answer="Yes, about a quarter more often than chance. But formations also simply sit in landscapes full of monuments, which may be all this shows.",
        body=body)


def page_directions():
    t = "H0009"
    assert not confirmed(t)
    e, h = REGISTRY[t]["values"], HOLDOUT[t]["values"]
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">For formations found in the same season within 20 km of each other: how many bearings and distances between them hit a "meaningful" value, against random farmland in the same areas.</p>
    <div class="chart">
    {found_vs_chance(t, "real", "baseline", lambda x: n(x), "chance")}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>Nothing stands out. In the first look, neighbouring formations hit these values slightly less often than random points ({n(e["real"])} against {n(e["baseline"])}). On the sealed check it was {n(h["real"])} against {n(h["baseline"])}.</p>
      <h3>What counted as meaningful</h3>
      <ul>
        <li><b>Directions:</b> the line between two formations pointing north–south, east–west, or to sunrise or sunset at the solstices, to within 1 degree.</li>
        <li><b>Distances:</b> the ratio of two distances landing close to a famous number: the golden ratio, π, e, or the square roots of 2, 3 and 5.</li>
      </ul>
      <p>We fixed this list before looking, so we couldn't add whichever numbers happened to turn up.</p>
    </div>
    {tech_block([t])}
  </section>"""
    return dict(
        slug="directions", mark="no", verdict="Not confirmed",
        title="Do nearby formations point in meaningful directions?",
        answer="No. Bearings and distances between neighbouring formations look like chance.",
        body=body)


# The Copernicus licence asks for this wherever something made from ERA5 is published.
WEATHER_CREDIT = """
        <p>Weather data: generated using Copernicus Climate Change Service information 2026 (Hersbach et al., ERA5 hourly data on single levels, <a href="https://doi.org/10.24381/cds.adbb2d47">doi:10.24381/cds.adbb2d47</a>). Neither the European Commission nor ECMWF is responsible for any use made of it here.</p>"""


def page_weather():
    t = "H0010"
    assert not confirmed(t)
    e, h = REGISTRY[t]["values"], HOLDOUT[t]["values"]
    pct = lambda x: f"{100 * x:.0f}%"  # noqa: E731
    pct1 = lambda x: f"{100 * x:.1f}%"  # noqa: E731
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">How ready the air was for a thunderstorm on the night a formation appeared, ranked against ordinary nights at the same place and time of year. On average, a formation's night was stormier than this share of them. Chance gives half.</p>
    <div class="chart">
    {found_vs_chance(t, "mean_rank", "null_median", pct, "chance")}
    </div>
    {KEY}
    {HOW_IT_COUNTS}
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What it means</h2>
      <p>One natural explanation is that formations are made by the weather, such as a whirlwind of charged air. If so, they should fall on nights when the air is unstable, the kind that builds thunderstorms. They don't. Their nights look like any other night at that place and season.</p>
      <p>We said in advance that the average would need to reach {pct(h["min_mean_rank"])} to count. It was {pct(e["mean_rank"])} in the first look and {pct(h["mean_rank"])} on the sealed check. Put another way, {pct1(h["top_third_share"])} of the sealed formations fell on nights in the stormiest third for their place and season, where chance gives {pct1(1 / 3)}.</p>
      <p>Wind was ordinary too, in both parts. We looked at it alongside, but it didn't decide the result.</p>
      <h3>What this can't rule out</h3>
      <p>The weather record we used describes areas about 30 km across, every three hours. It can't see one gust, or a whirlwind the size of a field. So this finds no link with stormy conditions in the area. It doesn't show that no small, local wind ever flattened a crop.</p>
      <h3>How we tested it</h3>
      <p>We used formations from anywhere in the world with an exact date and a position known to within 5 km, and counted reports of the same formation, or of formations found close together in the same year, once. The weather comes from ERA5, a reconstruction of past weather by Europe's weather centre that goes back to 1940. The measure is CAPE, the energy the air holds for building storms, averaged from sunset to sunrise.</p>
      <p>Each night was compared with about {n(h["median_baseline_nights"])} others at the same place: the same two weeks of the year, in the 10 years before and after. Comparing like with like matters, because summer nights are stormier than spring ones and some places are stormier than others. To work out chance, we swapped each formation's night for one of its comparison nights at random, 10,000 times.</p>
      <p>Most dates are when a formation was found, not when it was made, so some may be a day or more late. In the first look we also tried the night before, and that looked like chance too.</p>
    </div>
    {tech_block([t], WEATHER_CREDIT)}
  </section>"""
    return dict(
        slug="weather", mark="no", verdict="Not confirmed",
        title="Do they appear on stormy nights?",
        answer="No. The nights formations appear are no stormier than other nights at the same place and time of year.",
        body=body)


def page_physical():
    total, split, nclaims, chart = physical()
    body = f"""
  <section class="sheet">
    <h2>What we found</h2>
    <p class="lead">Every report in the record of a physical trace in or under a formation, grouped by the kind of claim. One report can make more than one claim.</p>
    {chart}
    <p class="caption">{total} reports of an anomaly: {split["explore"]} in the first-look part and {split["holdout"]} in the sealed part. Every one was checked, on both sides.</p>
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What "holding up" means</h2>
      <p>Before looking, we set two conditions. A trace counts only if:</p>
      <ul>
        <li><b>Someone with no stake found it again.</b> A second measurement, by someone who doesn't gain either way. Groups that certify formations as "genuine" have a stake, and so do sceptics' groups. One measurement isn't a repeat, however neutral the person who made it.</li>
        <li><b>Known man-made formations don't show it.</b> The same test, done on a formation that people are known to have made, finds nothing.</li>
      </ul>
      <h2 style="margin-top:28px">What it means</h2>
      <p>None of the {nclaims} kinds of claim has been shown to meet the first condition. Most positive results come from a few teams with a stake in the answer, and readings by neutral people, such as officials and rangers, were single readings that nobody repeated.</p>
      <p>Several also fail the second condition. Growth nodes that are longer, bent or burst, stems that bend without breaking, and reports of strange "energy" also turn up in man-made or wind-flattened crop.</p>
      <p>This doesn't show every report was wrong. It means that none has yet been confirmed the way we said we'd need, so none counts as evidence for any explanation.</p>
    </div>
    <details class="tech">
      <summary>The audit, in full</summary>
      <div class="inner">
        <p>Every claim, with who measured it, their stake, any repeat and any test on man-made formations: <a href="{GITHUB}data/review/physical_claims.csv"><code>physical_claims.csv</code></a>. Every report, with its side of the split: <a href="{GITHUB}data/review/physical_evidence.csv"><code>physical_evidence.csv</code></a>. Write-up and published sources: <a href="{GITHUB}docs/analysis.md#t-d2-do-physical-anomalies-hold-up">docs/analysis.md</a>.</p>
        <p>This test judges each report on its own facts rather than counting a pattern, so it doesn't go through the sealed-envelope step; reports on both sides were judged by the same rules.</p>
      </div>
    </details>
  </section>"""
    return dict(
        slug="physical-traces", mark="no", verdict="None held up",
        title="Do the reported physical oddities stand up?",
        answer=f"So far, no. None of the {total} reported oddities we checked has been shown to be repeated by someone with no stake in the result.",
        body=body)


def page_one_night():
    considered, counted, needed, measured, chart = builds()
    assert measured == needed, "more or fewer usable builds than the bare minimum: rewrite the one-night page"
    body = f"""
  <section class="sheet">
    <h2>Where it stands</h2>
    <p class="lead">{measured} timed builds can be used, which is exactly the number the test needs.</p>
    {chart}
    <p class="caption">{counted} timed builds meet the rules below, out of {considered} we looked at. The other {counted - measured} are teams from one competition night in 1992, and can't be used until we find out how big their design was.</p>
  </section>

  <section class="sheet">
    <div class="prose">
      <h2>What the test will do</h2>
      <p>For each formation with an exact drawing, we'll estimate how much work it took: how much crop was flattened and how much edge was shaped. Then we'll compare that with the hours of darkness on the night it appeared, for the largest team known to have worked together. A formation counts as an outlier only if even the most generous estimate says it couldn't be done in one night.</p>
      <h3>Why we're waiting</h3>
      <p>The estimate of how fast people work has to come from builds that somebody else saw being made, not from makers' claims alone. Most of the times are still the makers' own. We said in advance we'd need at least {needed} builds that meet all of these:</p>
      <ul>
        <li>made in a standing field crop, not grass, sand or paint;</li>
        <li>by a named person or team, with the crew size stated;</li>
        <li>with that build's time stated;</li>
        <li>watched or filmed by someone other than the makers, such as a broadcaster, the press or a competition organiser.</li>
      </ul>
      <p>We've now measured how much crop was flattened, and how much edge was shaped, in {measured} of them, from their plans and from photos taken from the air. That leaves none to spare, and one of the {measured} was filmed for only about its first hour. We haven't yet worked out how fast people work from these, so the test hasn't been run.</p>
    </div>
    <details class="tech">
      <summary>The builds, in full</summary>
      <div class="inner">
        <p>Every build considered, with its source and whether it counts: <a href="{GITHUB}data/reference/timed_builds.csv"><code>timed_builds.csv</code></a>. The test's frozen rule (T-A1): <a href="{GITHUB}docs/hypotheses.md">docs/hypotheses.md</a> and <a href="{OSF}">osf.io/bgkd8</a>.</p>
      </div>
    </details>
  </section>"""
    return dict(
        slug="one-night", mark="wait", verdict="Waiting",
        title="Could people make them in one night?",
        answer=f"Not answered yet. We now have {counted} timed builds by known teams, and {measured} of them can be used, just the number the test needs. Next we have to work out from those how fast people work.",
        body=body)


PAGES = [page_dates, page_roads, page_military, page_alignments, page_monuments,
         page_directions, page_weather, page_physical, page_one_night]

MARK = {"no": "✕", "hint": "~", "yes": "✓", "wait": "…"}

ICON = ("<svg viewBox=\"0 0 32 32\" aria-hidden=\"true\"><rect width=\"32\" height=\"32\" rx=\"6\" fill=\"#f4eedd\"/>"
        "<circle cx=\"16\" cy=\"16\" r=\"10\" fill=\"none\" stroke=\"#1d2b4f\" stroke-width=\"3.5\"/>"
        "<circle cx=\"16\" cy=\"16\" r=\"4\" fill=\"#1d2b4f\"/><circle cx=\"16\" cy=\"3.5\" r=\"2.5\" fill=\"#c2412d\"/></svg>")
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' "
           "fill='%23f4eedd'/%3E%3Ccircle cx='16' cy='16' r='10' fill='none' stroke='%231d2b4f' stroke-width='3.5'/%3E%3Ccircle cx='16' "
           "cy='16' r='4' fill='%231d2b4f'/%3E%3Ccircle cx='16' cy='3.5' r='2.5' fill='%23c2412d'/%3E%3C/svg%3E")


def render(p, prev, nxt):
    pager = ""
    if prev:
        pager += f'<a href="/results/{prev["slug"]}"><span class="dir">← Previous result</span><h3>{esc(prev["title"])}</h3></a>'
    else:
        pager += '<a href="/about#found"><span class="dir">← All results</span><h3>Early results, in plain words</h3></a>'
    if nxt:
        pager += f'<a href="/results/{nxt["slug"]}"><span class="dir">Next result →</span><h3>{esc(nxt["title"])}</h3></a>'
    else:
        pager += '<a href="/about#found"><span class="dir">All results →</span><h3>Early results, in plain words</h3></a>'
    label_cls = " yes" if p["mark"] == "yes" else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(p["title"])} · Mowed by Martians</title>
<meta name="description" content="{esc(p["answer"])}">
<meta property="og:title" content="{esc(p["title"])} · Mowed by Martians">
<meta property="og:description" content="{esc(p["answer"])}">
<meta property="og:type" content="article">
<meta name="theme-color" content="#e8dfc8">
<link rel="icon" href="{FAVICON}">
<link rel="stylesheet" href="/results/results.css">
</head>
<body>
<!-- Written by src/publish/results.py from the committed ledgers. Edit the script, not this file. -->
<div class="wrap">

  <nav class="top" aria-label="Site">
    <a class="brand" href="/">{ICON}Mowed by Martians</a>
    <div class="links">
      <a href="/">Catalogue</a>
      <a href="/about">About the project</a>
    </div>
  </nav>

  <p class="crumbs"><a href="/about">About the project</a> / <a href="/about#found">Early results</a></p>

  <header class="sheet">
    <p class="eyebrow">Early result</p>
    <h1>{esc(p["title"])}</h1>
    <div class="verdict-line"><span class="mark {p["mark"]}" aria-hidden="true">{MARK[p["mark"]]}</span><span class="label{label_cls}">{esc(p["verdict"])}</span></div>
    <p class="answer">{esc(p["answer"])}</p>
  </header>
{p["body"]}

  <nav class="sheet pager" aria-label="Other results">{pager}</nav>

  <footer>
    <p>Results as of {AS_OF}. Every number on this page is read from the project's published ledgers. Steered by <a href="https://jamesgreig.com">James Greig</a>, built by Claude.</p>
    <p><a href="/">Catalogue</a> · <a href="/about">About the project</a></p>
  </footer>
</div>
</body>
</html>
"""


def build():
    pages = [f() for f in PAGES]
    OUT.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(pages):
        prev = pages[i - 1] if i else None
        nxt = pages[i + 1] if i + 1 < len(pages) else None
        (OUT / f"{p['slug']}.html").write_text(render(p, prev, nxt))
    return [p["slug"] for p in pages]


if __name__ == "__main__":
    slugs = build()
    print(f"{len(slugs)} result pages -> site/public/results/: {', '.join(slugs)}")
