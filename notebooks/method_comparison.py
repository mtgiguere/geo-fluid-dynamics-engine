# ---
# jupyter:
#   jupytext:
#     formats: py:percent,ipynb
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Which Forecasting Method? Part 1: Forecasting 2024 From 2022
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The methods and the
# grading are tested library code (`geofluid.forecast`, `geofluid.scoring`);
# this notebook only assembles them. The plan, including every setting, was
# written in `docs/RESEARCH_LOG.md` (2026-12-18) before any method was run.*
#
# **The bottom line, in plain English.** We hid Missouri's eight 2024 ballot
# measures, forecast where each would run strong and weak using only votes
# through 2022, then graded the forecasts against the real county results.
#
# 1. **Learning from one similar past vote wins on average.** It missed the
#    typical county by 6.35 points, against 6.84 for party alone: 7% better,
#    and better on 6 of the 8 measures.
# 2. **It wins 6 of the 7 times the past vote is on the same subject**
#    (minimum wage 3.2 points against 6.1; court fees 3.8 against 8.0), and
#    **loses badly when it is not** (abortion, learned from term limits: 16.2
#    against 10.0).
# 3. **Averaging every past vote, or weighting by likeness, adds almost
#    nothing; trendlines make it worse.** A county's surprises are tied to
#    the subject. Mixed across subjects, they cancel out.
# 4. **The biggest miss is how party-line a new measure will be.** Abortion
#    split far more along party lines than anything Missouri had voted on.
#    Knowing that alone would have cut its miss from 10 points to 2.8.
# 5. **The ranges held 88% of counties against a 90% aim**, but only 65%
#    on abortion, the measure that broke the pattern.
#
# **What it changes:** use a same-subject past vote whenever one exists, and
# make "how party-line will this be?" its own forecast. Part 2 (January)
# tests that rule, frozen now, on 2026.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pdfplumber

from geofluid.forecast import (
    MeasureInfo,
    blend_pattern,
    partisan_fit,
    similarity_weights,
    single_analog_weights,
    surprise_trend,
)
from geofluid.ingest.referendum import parse_mo_canvass
from geofluid.scoring import pattern_logit_rmse, pattern_rmse, range_coverage

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"
K = 0.5  # the 2026 registered shrinkage, not re-tuned (research log)
Z90 = 1.645  # a 90% range is 1.645 typical misses either side

# %% [markdown]
# ## 1. The data: every Missouri measure through 2022, and the eight of 2024
#
# Missouri reports 116 places: 114 counties, St. Louis City and Kansas City.
# Every measure below is read by the tested canvass loader, which refuses
# any contest whose places do not add up to the state's certified total.
# The November 2022 canvass is new here: the 2026 forecast never had it.

# %%
mit = pd.read_csv(
    RAW / "countypres_2000-2024.csv", dtype={"county_fips": "string"}, low_memory=False
)
mo_rows = mit[mit["state_po"] == "MO"]
names = mo_rows[["county_name", "county_fips"]].drop_duplicates()
fips_map = {
    str(n).title(): str(f).zfill(5)
    for n, f in zip(names["county_name"], names["county_fips"], strict=True)
}
fips_map.update(
    {
        "Kansas City": "2938000",  # MIT place-code convention (spans 4 counties)
        "McDonald": "29119",
        "St. Louis": "29189",
        "De Kalb": "29063",
    }
)


def dem_two_party(year: int) -> "pd.Series[float]":
    y = mo_rows[mo_rows["year"] == year].copy()
    y["fips"] = y["county_name"].str.title().map(fips_map)
    two = y[y["party"].isin(["DEMOCRAT", "REPUBLICAN"])]
    pv = two.pivot_table(index="fips", columns="party", values="candidatevotes", aggfunc="sum")
    return pv["DEMOCRAT"] / (pv["DEMOCRAT"] + pv["REPUBLICAN"])


dem = {year: dem_two_party(year) for year in (2016, 2020)}
# Partisanship as known at the time of each vote. A 2024 forecast may use
# only the 2020 presidential vote: 2024's was cast the same day.
PARTISAN = {2018: (dem[2016] + dem[2020]) / 2, 2020: dem[2020], 2022: dem[2020], 2024: dem[2020]}

NOV18 = "ActualResults-November62018-FINAL.pdf"
AUG18 = "ActualResults-August72018.pdf"
NOV20 = "ActualResults-November32020.pdf"
AUG20 = "ActualResults-August42020.pdf"
NOV22 = "ActualResults-November82022.pdf"
NOV24 = "ActualResults-November52024.pdf"
AUG24 = "ActualResults-August62024.pdf"

# (label, canvass, contest, topic, electorate, year). Topics are by subject,
# fixed here before any run (research log, 2026-12-18).
PAST_MEASURES = [
    ("cleanmo_2018", NOV18, "Amendment 1", "governance", "midterm", 2018),
    ("cannabis_med_2018", NOV18, "Amendment 2", "cannabis", "midterm", 2018),
    ("bingo_2018", NOV18, "Amendment 4", "gambling", "midterm", 2018),
    ("minwage_2018", NOV18, "Proposition B", "labor", "midterm", 2018),
    ("gastax_2018", NOV18, "Proposition D", "tax", "midterm", 2018),
    ("rtw_2018p", AUG18, "Proposition A", "labor", "primary", 2018),
    ("termlimits_2020", NOV20, "Amendment 1", "governance", "presidential", 2020),
    ("cleanmo_repeal_2020", NOV20, "Amendment 3", "governance", "presidential", 2020),
    ("medicaid_2020p", AUG20, "Amendment 2", "healthcare", "primary", 2020),
    ("treasurer_invest_2022", NOV22, "Amendment 1", "tax", "midterm", 2022),
    ("marijuana_2022", NOV22, "Amendment 3", "cannabis", "midterm", 2022),
    ("kcpolice_funding_2022", NOV22, "Amendment 4", "policing", "midterm", 2022),
    ("national_guard_2022", NOV22, "Amendment 5", "governance", "midterm", 2022),
    ("convention_2022", NOV22, "Convention Question", "governance", "midterm", 2022),
]
TARGETS = [
    ("sportsbet_2024", NOV24, "Amendment 2", "gambling", "presidential", 2024),
    ("abortion_2024", NOV24, "Amendment 3", "abortion", "presidential", 2024),
    ("casino_2024", NOV24, "Amendment 5", "gambling", "presidential", 2024),
    ("courtfees_2024", NOV24, "Amendment 6", "policing", "presidential", 2024),
    ("rcvban_2024", NOV24, "Amendment 7", "governance", "presidential", 2024),
    ("minwage_2024", NOV24, "Proposition A", "labor", "presidential", 2024),
    ("childcare_tax_2024p", AUG24, "Amendment 1", "tax", "primary", 2024),
    ("kcpolice_2024p", AUG24, "Amendment 4", "policing", "primary", 2024),
]

pages: dict[str, list[str]] = {}
for canvass in {m[1] for m in PAST_MEASURES + TARGETS}:
    with pdfplumber.open(RAW / canvass) as pdf:
        pages[canvass] = [page.extract_text() or "" for page in pdf.pages]

yes_share, turnout, info = {}, {}, {}
for label, canvass, contest, topic, electorate, year in PAST_MEASURES + TARGETS:
    panel = parse_mo_canvass(pages[canvass], contest, fips_map).set_index("fips")
    yes_share[label] = 1 - panel["no_share"]
    turnout[label] = panel["total_votes"]
    info[label] = MeasureInfo(topic=topic, electorate=electorate, year=year)

# Orientation, by rule: each measure is turned so its share rises with the
# Democratic vote (no side picked by hand).
share = {}
for label, yes in yes_share.items():
    slope, _i, _s = partisan_fit(yes, PARTISAN[info[label].year])
    share[label] = yes if slope >= 0 else 1 - yes
past = [m[0] for m in PAST_MEASURES]
targets = [m[0] for m in TARGETS]
print(f"{len(past)} past measures, {len(targets)} targets, {len(share[past[0]])} places")
print(
    pd.DataFrame(
        {
            "topic": {m: info[m].topic for m in past + targets},
            "electorate": {m: info[m].electorate for m in past + targets},
            "tracked side": {
                m: "yes" if share[m].equals(yes_share[m]) else "no" for m in past + targets
            },
            "statewide %": {
                m: round(float((share[m] * turnout[m]).sum() / turnout[m].sum()) * 100, 1)
                for m in past + targets
            },
        }
    ).to_string()
)

# %% [markdown]
# **For the field: what you just saw.**
#
# *What we did:* we gathered every statewide ballot question Missouri voted
# on from 2018 through 2022 (14 of them), plus the eight from 2024, for all
# 116 places the state reports. Every one adds up to the state's certified
# total to the last vote.
#
# *How to read the table:* one row per ballot question. "Topic" is its
# subject. "Electorate" is which crowd voted: a presidential November, a
# midterm November or an August primary. "Tracked side" is the side that
# does better in Democratic counties, chosen by a rule, not by us. The
# share is that side's statewide result.
#
# *What it means for you:* the forecasts below are built from real votes
# only, and only from votes cast before 2024.

# %% [markdown]
# ## 2. The five forecasts
#
# Every forecast is a county pattern on the logit scale: a partisan slope
# times the county's 2020 partisanship, plus half of its past surprises
# (how far it ran ahead of, or behind, its partisan peers). The methods
# differ only in which past measures they learn from:
#
# 1. **Partisanship only:** the average past slope, no surprises. The bar.
# 2. **Single analog:** everything from the one most similar past measure.
# 3. **Flat average:** every past measure counts the same.
# 4. **Similarity-weighted:** weight 1, plus 2 for the same topic, plus 1 for
#    the same electorate.
# 5. **Trendline:** each county's surprises as a line over time, carried to
#    the target year at half its slope (damped) or full slope (pure).

# %%
METHODS = [
    "partisanship only",
    "single analog",
    "flat average",
    "similarity-weighted",
    "trendline, damped",
    "trendline, pure",
]


def forecast(method: str, target: str, sources: list[str]) -> "pd.Series[float]":
    """The forecast share for `target`, learned only from `sources`."""
    partisan = PARTISAN[info[target].year]
    fits = {m: partisan_fit(share[m], PARTISAN[info[m].year]) for m in sources}
    slopes = pd.Series({m: fits[m][0] for m in sources})
    surprises = pd.DataFrame({m: fits[m][2] for m in sources})
    flat = pd.Series(1.0, index=sources)
    past_info = {m: info[m] for m in sources}
    if method == "partisanship only":
        z = blend_pattern(partisan, slopes, surprises, flat, k=0.0)
    elif method == "single analog":
        z = blend_pattern(
            partisan, slopes, surprises, single_analog_weights(info[target], past_info), k=K
        )
    elif method == "flat average":
        z = blend_pattern(partisan, slopes, surprises, flat, k=K)
    elif method == "similarity-weighted":
        z = blend_pattern(
            partisan, slopes, surprises, similarity_weights(info[target], past_info), k=K
        )
    else:
        damping = 0.5 if method == "trendline, damped" else 1.0
        years = pd.Series({m: float(info[m].year) for m in sources})
        trend = surprise_trend(surprises, years, target_year=info[target].year, damping=damping)
        mean_slope = pd.Series({"trend": float(slopes.mean())})
        one = pd.Series({"trend": 1.0})
        z = blend_pattern(partisan, mean_slope, trend.to_frame("trend"), one, k=K)
    return 1 / (1 + np.exp(-z))


past_info = {m: info[m] for m in past}
analogs = {t: str(single_analog_weights(info[t], past_info).idxmax()) for t in targets}
print("single analog chosen by the rule (most similar; ties to the most recent):")
for t, a in analogs.items():
    print(f"  {t:22s} <- {a}")

# %% [markdown]
# ## 3. The grade: how far each method missed the typical county in 2024
#
# Each forecast is first moved to the real statewide result, so the grade is
# about where, not how much. The number is the root-mean-square county miss,
# in points out of 100. Smaller is better.

# %%
miss = pd.DataFrame(
    {
        method: {t: pattern_rmse(forecast(method, t, past), share[t], turnout[t]) for t in targets}
        for method in METHODS
    }
)
print(miss.round(2).to_string())
print("\naverage over the 8 measures:")
print(miss.mean().round(2).to_string())
skill = 1 - miss.mean() / miss["partisanship only"].mean()
print("\nbetter than partisanship alone by:")
print((skill * 100).round(1).astype(str).add("%").to_string())
wins = (miss.drop(columns="partisanship only").lt(miss["partisanship only"], axis=0)).sum()
print("\nmeasures (of 8) where the method beat partisanship alone:")
print(wins.to_string())

# %% [markdown]
# **Reading the grade.**
#
# * **The single analog is the best method on average and the riskiest.**
#   All six wins came from an analog on the same subject: both gambling
#   measures from 2018 bingo, court fees and Kansas City police from the 2022
#   Kansas City police vote, minimum wage from minimum wage, the childcare
#   tax break from the 2022 treasurer vote. Both losses came from 2020 term
#   limits, a vote that barely followed party lines. For abortion, which had
#   no same-subject past vote, the rule fell back on the electorate. For the
#   ranked-choice ban, term limits shared the label "governance", but
#   "governance" turned out to be too broad: limiting legislators' terms
#   and banning a voting method are different questions to voters.
# * **Mixing many past votes adds almost nothing.** The flat average is
#   within 0.01 points of partisanship alone, and likeness weighting gains
#   1%. A county's surprises belong to a subject; averaged across subjects,
#   they cancel.
# * **Trendlines make it worse** (damped 1.2% worse, pure 3.6%). With three
#   election years, a county's drift is mostly noise.
#
# One check, run **after** the grade and labelled as such: how much of each
# miss is the slope, how strictly the measure followed party lines? Here each
# measure gets its own real slope, which no forecast could know in advance.

# %%
past_slopes = pd.Series({m: partisan_fit(share[m], PARTISAN[info[m].year])[0] for m in past})
own_slope_miss = {}
for t in targets:
    own = partisan_fit(share[t], PARTISAN[2024])[0]
    one = pd.Series({"own": 1.0})
    z = blend_pattern(
        PARTISAN[2024], pd.Series({"own": own}), pd.DataFrame({"own": 0.0 * share[t]}), one, k=0.0
    )
    own_slope_miss[t] = {
        "own slope": round(own, 2),
        "miss with own slope": round(pattern_rmse(1 / (1 + np.exp(-z)), share[t], turnout[t]), 2),
        "miss, party alone": round(miss.loc[t, "partisanship only"], 2),
    }
print(f"past slopes: average {past_slopes.mean():.2f}, highest {past_slopes.max():.2f}")
print(pd.DataFrame(own_slope_miss).T.to_string())

# %% [markdown]
# **The slope is most of the miss.** Abortion split along party lines with a
# slope of 0.80; the fourteen earlier votes averaged 0.35. Given its own
# slope, party alone would have missed abortion by 2.84 points, not 10.02.
# The analog wins mostly by getting the slope right too: the 2022 Kansas
# City police vote (0.11) foretold court fees and the 2024 police vote (both
# 0.01). So "how party-line will this be?" deserves its own forecast. The
# salience idea in `BACKLOG.md` (identity stakes make a vote party-line) is
# a candidate.

# %% [markdown]
# ## 4. Ranges from past misses: do they hold?
#
# Each method forecasts every past measure from the other thirteen. Its
# typical miss there (on the logit scale) sets the width of a 90% county
# range: 1.645 typical misses either side. Then we count how many 2024
# counties landed inside. A 90% range should hold about 90%.

# %%
typical = {}
for method in METHODS:
    squared = [
        pattern_logit_rmse(forecast(method, m, [o for o in past if o != m]), share[m], turnout[m])
        ** 2
        for m in past
    ]
    typical[method] = float(np.sqrt(np.mean(squared)))
coverage = pd.DataFrame(
    {
        method: {
            t: range_coverage(
                forecast(method, t, past), share[t], turnout[t], half_width=Z90 * typical[method]
            )
            for t in targets
        }
        for method in METHODS
    }
)
print("typical past miss (logit):", {m: round(v, 3) for m, v in typical.items()})
print((coverage * 100).round(0).to_string())
print("\nall 2024 counties inside their 90% range:")
print((coverage.mean() * 100).round(1).astype(str).add("%").to_string())

# %% [markdown]
# **Reading the ranges.** Pooled over the eight measures, every method's 90%
# range held 87-89% of counties: sized from past misses, the ranges are about
# right on average. The average hides the misses: 65% on abortion (party
# alone) and 28% with the wrong analog, because no past vote warned that
# abortion would split so hard along party lines. The 2026 registration's
# ranges held 65%; ranges sized from history hold on ordinary measures and
# fail on the one that breaks history.

# %%
fig, ax = plt.subplots(figsize=(9, 4.2))
order = ["partisanship only", "single analog", "flat average", "similarity-weighted"]
x = np.arange(len(targets))
width = 0.2
colors = ["#8c8c8c", "#2166ac", "#67a9cf", "#d6604d"]
for i, method in enumerate(order):
    ax.bar(x + (i - 1.5) * width, miss.loc[targets, method], width, label=method, color=colors[i])
ax.set_xticks(x)
labels = [t.replace("_2024p", " (Aug)").replace("_2024", "") for t in targets]
ax.set_xticklabels(labels, rotation=20)
ax.set_ylabel("typical county miss (points)")
ax.set_title("Forecasting Missouri's 2024 measures from votes through 2022")
ax.legend(frameon=False, ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2))
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
plt.show()

# %% [markdown]
# **For the field: what this means for you.**
#
# *What we did:* we pretended it was 2023, forecast every 2024 ballot
# question county by county four different ways, and checked them against
# what really happened.
#
# *How to read the numbers:* every number is how far off the forecast was
# in the typical county, in points out of 100, after lining it up with the
# real statewide result. Smaller is better.
#
# *What it means for you:* when a measure looks like one your area voted on
# before (same subject), the old vote is your best guide to which counties
# will surprise. When it is new ground, trust the county's party lean, and
# expect a hot-button issue to follow party lines more closely than usual.
#
# **For the decision-maker.**
#
# * On a repeat subject, the engine's county map is about twice as sharp as
#   party alone (minimum wage 3.2 points against 6.1; court fees 3.8 against
#   8.0). That is where to spend on its target list with confidence.
# * On a new subject, the county map is only as good as the call on how
#   party-line the vote will be. Treat that as its own judgement, and widen
#   the ranges when the issue touches identity.
# * Methods that average everything look safe and add nothing. The edge
#   comes from the right comparison, not from more data.
#
# ## What next
#
# Part 2 (January 17) repeats this from 2024 to 2026, and also tests the rule
# this part suggests, written down now before it is run: **use the single
# analog only when it shares the subject; otherwise use partisanship alone**
# (research log, 2026-12-18). The ranked-choice miss says subjects need
# finer labels than "governance"; any relabelling is fixed before part 2
# runs, never after.
