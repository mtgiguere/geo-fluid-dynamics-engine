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
# # Driver or Passenger? Does a Hot Topic Predict a Party-Line Vote?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The slope and the
# pair count are tested library code (`geofluid.forecast`, `geofluid.scoring`).
# The score, the raters' instructions and the three tests were committed in
# `docs/RESEARCH_LOG.md` (2026-12-29) before any measure was scored.*
#
# **The bottom line, in plain English.** Hot topics do behave differently, but
# the score is not ready to forecast with.
#
# 1. **Hotter measures were more party-line** (rank r = 0.51 over 31 Missouri
#    measures; a shuffle does as well about 3 times in 1,000).
# 2. **Measures people go to the polls for also got more answers:** in 35 of
#    41 same-ballot pairs, the one with the higher "draw" had more votes cast.
#    It holds even when that question sits lower on the ballot (16 of 22).
# 3. **As a forecast it won one year and lost the next.** It beat the simple
#    average for 2024 and fell short for 2026. The rule was to win both, so it
#    **does not pass**.

# %%
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber

from geofluid.forecast import partisan_fit
from geofluid.ingest.referendum import parse_mo_canvass, parse_mo_enr_results
from geofluid.scoring import same_ballot_agreement

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"
SIGNS = ["draw", "identity", "parties", "simple", "personal"]

# %% [markdown]
# ## 1. The scores: two raters, five signs, 0 to 10

# %%
sheet = pd.read_csv(ROOT / "data/catalog/mo_hot_topic_sheet.csv").set_index("label")
ratings = pd.read_csv(ROOT / "data/catalog/mo_hot_topic_ratings.csv")
if not ratings[SIGNS].isin([0, 1, 2]).all(axis=None):
    raise ValueError("a rating is outside 0, 1, 2")
total = ratings.assign(total=ratings[SIGNS].sum(axis=1)).pivot(
    index="label", columns="rater", values="total"
)
if set(total.index) != set(sheet.index) or total.isna().any(axis=None):
    raise ValueError("every rater must score every measure on the sheet")
signs = ratings.groupby("label")[SIGNS].mean().reindex(sheet.index)
heat = signs.sum(axis=1).rename("heat")


def rank_r(a: "pd.Series[float]", b: "pd.Series[float]") -> float:
    return float(np.corrcoef(a.rank(), b.reindex(a.index).rank())[0, 1])


print(f"raters agree: rank r = {rank_r(total['A'], total['B']):.2f}; ", end="")
print(f"average gap {(total['A'] - total['B']).abs().mean():.1f} points of 10")

# %% [markdown]
# ## 2. The votes: how party-line each measure was

# %%
mit = pd.read_csv(
    RAW / "countypres_2000-2024.csv", dtype={"county_fips": "string"}, low_memory=False
)
mo = mit[mit["state_po"] == "MO"].copy()
names = mo[["county_name", "county_fips"]].drop_duplicates()
fips_map = {
    str(n).title(): str(f).zfill(5)
    for n, f in zip(names["county_name"], names["county_fips"], strict=True)
}
fips_map |= {
    "Kansas City": "2938000",
    "McDonald": "29119",
    "St. Louis": "29189",
    "De Kalb": "29063",
}
mo["fips"] = mo["county_name"].str.title().map(fips_map)


def dem_two_party(year: int) -> "pd.Series[float]":
    two = mo[(mo["year"] == year) & mo["party"].isin(["DEMOCRAT", "REPUBLICAN"])]
    pv = two.pivot_table(index="fips", columns="party", values="candidatevotes", aggfunc="sum")
    return pv["DEMOCRAT"] / (pv["DEMOCRAT"] + pv["REPUBLICAN"])


dem = {year: dem_two_party(year) for year in (2016, 2020, 2024)}
# As in the method comparison: partisanship known at the time of each vote.
PARTISAN = {
    2018: (dem[2016] + dem[2020]) / 2,
    2020: dem[2020],
    2022: dem[2020],
    2024: dem[2020],
    2026: dem[2024],
}

CANVASS = {
    "ActualResults-November62018-FINAL.pdf": {
        "cleanmo_2018": "Amendment 1",
        "cannabis_med_2018": "Amendment 2",
        "bingo_2018": "Amendment 4",
        "minwage_2018": "Proposition B",
        "gastax_2018": "Proposition D",
    },
    "ActualResults-August72018.pdf": {"rtw_2018p": "Proposition A"},
    "ActualResults-November32020.pdf": {
        "termlimits_2020": "Amendment 1",
        "cleanmo_repeal_2020": "Amendment 3",
    },
    "ActualResults-August42020.pdf": {"medicaid_2020p": "Amendment 2"},
    "ActualResults-November82022.pdf": {
        "treasurer_invest_2022": "Amendment 1",
        "marijuana_2022": "Amendment 3",
        "kcpolice_funding_2022": "Amendment 4",
        "national_guard_2022": "Amendment 5",
        "convention_2022": "Convention Question",
    },
    "ActualResults-November52024.pdf": {
        "sportsbet_2024": "Amendment 2",
        "abortion_2024": "Amendment 3",
        "casino_2024": "Amendment 5",
        "courtfees_2024": "Amendment 6",
        "rcvban_2024": "Amendment 7",
        "minwage_2024": "Proposition A",
    },
    "ActualResults-August62024.pdf": {
        "childcare_tax_2024p": "Amendment 1",
        "kcpolice_2024p": "Amendment 4",
    },
}
votes: dict[str, pd.DataFrame] = {}
for file, contests in CANVASS.items():
    with pdfplumber.open(RAW / file) as pdf:
        pages = [p.extract_text() or "" for p in pdf.pages]
    for label, contest in contests.items():
        votes[label] = parse_mo_canvass(pages, contest, fips_map).set_index("fips")
for label, number in {
    "parks_tax_2026p": 1,
    "jackson_assessor_2026p": 2,
    "init_restrict_2026p": 4,
    "income_tax_phaseout_2026p": 5,
}.items():
    text = (RAW / f"enr_mo_20260804_amendment_{number}.txt").read_text(encoding="utf-8")
    votes[label] = parse_mo_enr_results(text, fips_map).set_index("fips")
certified = pd.read_csv(
    ROOT / "data/results/mo_2026-11-03_CERTIFIED_2026-12-04.csv", dtype={"fips": str}
)
for measure, panel in certified.groupby("measure_id"):
    label = str(measure).removeprefix("mo_20261103_") + "_2026"
    votes[label] = panel.assign(total_votes=panel["yes_votes"] + panel["no_votes"]).set_index(
        "fips"
    )
if set(votes) != set(sheet.index):
    raise ValueError(f"sheet and votes differ: {set(votes) ^ set(sheet.index)}")

year = sheet["vote_date"].str[:4].astype(int)
# Turned so each measure rises with the Democratic vote: the slope's sign
# carries no meaning here, only how closely counties followed party.
slope = pd.Series(
    {
        m: abs(partisan_fit(v["yes_votes"] / v["total_votes"], PARTISAN[year[m]])[0])
        for m, v in votes.items()
    }
).reindex(sheet.index)
cast = pd.Series({m: float(v["total_votes"].sum()) for m, v in votes.items()}).reindex(sheet.index)
table = signs.assign(heat=heat, slope=slope.round(2), votes_cast=cast)
print(table.sort_values("heat", ascending=False).to_string())

# %% [markdown]
# ## 3. Test 1: does heat go with party-line voting?

# %%
r = rank_r(heat, slope)
rng = np.random.default_rng(20261229)  # recorded so the p-value can be re-derived
shuffles = [
    rank_r(heat, pd.Series(rng.permutation(slope.to_numpy()), index=slope.index))
    for _ in range(10_000)
]
p_value = (1 + sum(s >= r for s in shuffles)) / (1 + len(shuffles))
print(f"rank r(heat, party slope) = {r:.2f}, one-sided shuffle p = {p_value:.4f}, n = {len(heat)}")
print("each sign alone:", {s: round(rank_r(signs[s], slope), 2) for s in SIGNS})

# %% [markdown]
# ## 4. Test 2: does it help a forecast made in advance?

# %%
for target in (2024, 2026):
    before, now = year.index[year < target], year.index[year == target]
    b, a = np.polyfit(heat[before], slope[before], 1)
    by_heat = (a + b * heat[now] - slope[now]).abs()
    by_average = (slope[before].mean() - slope[now]).abs()
    print(
        f"{target}: {len(now)} measures from {len(before)} earlier ones. Average miss in slope: "
        f"heat {by_heat.mean():.3f}, past average {by_average.mean():.3f}; "
        f"heat closer on {(by_heat < by_average).sum()}"
    )
    print(
        pd.DataFrame(
            {
                "real": slope[now],
                "from heat": a + b * heat[now],
                "past average": slope[before].mean(),
            }
        )
        .round(2)
        .to_string()
    )

# %% [markdown]
# **Why 2026 failed** (read after the result, so ideas and not findings). The
# biggest miss is August's income tax phase-out: hot by every rater, with
# almost no party line (slope 0.04), because voters of both parties rejected
# it, 83 to 17. **Hot is not the same as divided.** The other two are quiet
# measures that came out more party-line than the score expected: Amendment 6
# and Amendment 8 (sheriffs).

# %% [markdown]
# ## 5. Test 3: do drivers get answered more than passengers on the same ballot?

# %%
agree, pairs = same_ballot_agreement(signs["draw"], cast, sheet["vote_date"])
print(f"draw: {agree} of {pairs} same-ballot pairs ordered the same way (chance: half)")

# %% [markdown]
# **How to read it.** The pairs overlap (one measure appears in several), so
# 35 of 41 is a strong pattern, not a formal test. Section 6 checks
# whether ballot order explains it.

# %% [markdown]
# **For the field: what this means for you.** Some questions bring people to
# the polls; others are answered because the voter is already there. For the
# first kind, make sure your people turn out. For the second, explain
# the question before they reach the bottom of the ballot, because more of
# them will leave it blank.
#
# **For the decision-maker.**
#
# * On a hot topic, start from the party map. Abortion, Medicaid and the
#   minimum wage all followed party lines closely.
# * But ask first whether the parties' *voters* disagree, not only their
#   leaders. The income tax plan had leaders on opposite sides and lost nearly
#   everywhere.
# * The score is a guide for discussion today. It does not set any forecast.
#
# **Limits.** One state, 31 measures, few of them hot. The two raters are
# language models: they agree closely (0.98), but they may share the same blind
# spots and may remember how some votes went. The signs were chosen by people
# who already knew abortion was party-line.

# %% [markdown]
# ## 6. Follow-up: is it the topic, or the place on the ballot?
#
# Planned in the research log before it was run. The strict half is the pairs
# where the higher-draw question sits **lower** on the ballot: place works
# against it there.

# %%
# Position in the state canvass: amendments by number, then the convention
# question, then propositions.
ORDER = {
    "2018-11-06": ["cleanmo_2018", "cannabis_med_2018", "bingo_2018", "minwage_2018"]
    + ["gastax_2018"],
    "2020-11-03": ["termlimits_2020", "cleanmo_repeal_2020"],
    "2022-11-08": ["treasurer_invest_2022", "marijuana_2022", "kcpolice_funding_2022"]
    + ["national_guard_2022", "convention_2022"],
    "2024-08-06": ["childcare_tax_2024p", "kcpolice_2024p"],
    "2024-11-05": ["sportsbet_2024", "abortion_2024", "casino_2024", "courtfees_2024"]
    + ["rcvban_2024", "minwage_2024"],
    "2026-08-04": ["parks_tax_2026p", "jackson_assessor_2026p", "init_restrict_2026p"]
    + ["income_tax_phaseout_2026p"],
    "2026-11-03": ["amendment_3_2026", "amendment_6_2026", "amendment_7_2026"]
    + ["amendment_8_2026", "map_referendum_2026"],
}
rows = []
for date, order in ORDER.items():
    if set(order) != set(sheet.index[sheet["vote_date"] == date]):
        raise ValueError(f"ballot order for {date} does not match the sheet")
    for i, first in enumerate(order):
        for later in order[i + 1 :]:
            gap = signs.loc[first, "draw"] - signs.loc[later, "draw"]
            rows.append(
                {
                    "date": date,
                    "first": first,
                    "later": later,
                    "higher draw": "first" if gap > 0 else "later" if gap < 0 else "tie",
                    "first has more votes": bool(cast[first] > cast[later]),
                }
            )
pairs_table = pd.DataFrame(rows)
wins = pairs_table.groupby("higher draw")["first has more votes"].agg(["sum", "count"])
print(f"earlier question has more votes: {wins['sum'].sum()} of {wins['count'].sum()} pairs")
print(f"with the order:    driver wins {wins.loc['first', 'sum']} of {wins.loc['first', 'count']}")
against = wins.loc["later"]
print(f"against the order: driver wins {against['count'] - against['sum']} of {against['count']}")
print(f"equal draw:        earlier wins {wins.loc['tie', 'sum']} of {wins.loc['tie', 'count']}")
print(pairs_table[pairs_table["higher draw"] == "later"].to_string(index=False))

# %% [markdown]
# **It is the topic, and place matters too.** Going against the order, the
# driver still had more votes in 16 of 22 pairs; going with it, in all 19.
# Three of the six exceptions are one measure: Prop A, the 2026 congressional
# map, listed last and answered least, though both raters gave it the top draw.
#
# **For the field:** if your question is near the bottom, tell people it is
# there. **For the decision-maker:** a hot topic mostly overcomes a low place on
# the ballot, but the map shows it is not guaranteed. The pairs overlap, so
# read this as a strong pattern, not a formal test.
