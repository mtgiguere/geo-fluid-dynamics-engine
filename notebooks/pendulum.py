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
# # The Pendulum: Can We Read the National Mood Before a Measure Is Voted On?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The gauges
# (`geofluid.ingest.mood`) and the fit (`geofluid.pendulum`) are tested library
# code. The plan was committed in `docs/RESEARCH_LOG.md` (2026-12-29) before
# any mood reading was set beside a ballot measure.*
#
# **The bottom line, in plain English.** We can read the mood beforehand, but it
# does not tell us how ballot measures will do. Across 192 measures and 13
# elections, a national swing of 10 points toward Democrats went with only 2 to 3
# more points for the progressive side, and luck alone produces that often enough
# that we cannot count on it. Forecasts got no better with it.
#
# | Reading of the mood | Known beforehand? | Points per 10 points of mood | Chance of luck |
# |---|---|---|---|
# | National polls | yes | +1.9 | 22 in 100 |
# | Special elections | yes | +2.8 | 9 in 100 |
# | The actual House vote | no | +1.9 | 21 in 100 |

# %%
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

from geofluid.ingest.county_returns import load_county_returns
from geofluid.ingest.historical_returns import load_historical_returns
from geofluid.ingest.mood import generic_ballot, special_election_index
from geofluid.panel.spine import build_returns_spine
from geofluid.pendulum import forecast_left_out, mood_slope, repeat_slope

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"
DRAWS = 10_000
SEED = 20261229  # recorded so the published p-values can be re-derived

# %% [markdown]
# ## The gauges

# %%
polls = pd.read_csv(RAW / "us_538_polls_20261229/raw_polls.csv")
index_sheet = pd.read_csv(RAW / "us_special_elections_20261229/special_election_index.csv")
national = polls[polls["type_simple"] == "House-G-US"].groupby("cycle")
gauges = pd.DataFrame(
    {
        "polls": generic_ballot(polls, days=21),
        "special elections": special_election_index(index_sheet),
        "actual House vote": national["margin_actual"].first(),
    }
).loc[1998:2022]
print(gauges.round(1).to_string())
print(gauges.corr().round(2).to_string())

# %% [markdown]
# ## The measures
#
# A state's lean is its Democratic share of the two-party vote minus the
# country's, in the presidential election before the measure's year.

# %%
history = load_historical_returns(
    pyreadr.read_r(str(RAW / "_hist_pres.RData"))["pres_elections_release"]
)
modern = load_county_returns(pd.read_csv(RAW / "countypres_2000-2024.csv"))
spine = build_returns_spine(history, modern)
spine = spine[spine["year"] >= 1996]
print("rows without a county code since 1996:", spine["fips"].isna().sum())
senate = pd.read_csv(RAW / "us_medsl_senate_20261229/1976-2024-senate-state.tab", sep="\t")
postal = dict(zip(senate["state_fips"].astype(int), senate["state_po"], strict=True)) | {11: "DC"}
state = spine["fips"].str[:2].astype(int).map(postal).rename("state")
votes = spine.groupby([state, "year"])[["dem_votes", "rep_votes"]].sum()
country = votes.groupby("year").sum()
state_share = 100 * votes["dem_votes"] / votes.sum(axis=1)
lean = state_share - 100 * country["dem_votes"] / country.sum(axis=1)

catalog = pd.read_csv(ROOT / "data/catalog/ballot_measures.csv")
catalog["year"] = catalog["election_date"].str[:4].astype(int)
measures = catalog[
    (catalog["election_type"] == "general")
    & catalog["year"].isin(gauges.index)
    & catalog["yes_pct"].notna()
].copy()
measures["yes_side"] = (measures["progressive_side"] == "yes").astype(float)
measures["share"] = measures["yes_pct"].where(measures["yes_side"] == 1, 100 - measures["yes_pct"])
# The last presidential year strictly before the measure's year.
before = (measures["year"] - 1) // 4 * 4
measures["lean"] = [lean.get(key) for key in zip(measures["state"], before, strict=True)]
dropped = measures[measures["lean"].isna()]
print("no earlier presidential vote on file:", dropped["measure_id"].tolist())
measures = measures.dropna(subset=["lean"])
print(
    "a check on the leans, 2020:",
    lean.xs(2020, level="year")[["CA", "MO", "WY"]].round(1).to_dict(),
)
print(len(measures), "measures,", measures["state"].nunique(), "states")

# %% [markdown]
# ## The test

# %%
rng = np.random.default_rng(SEED)
for name, bar in (("polls", 0.025), ("special elections", 0.025), ("actual House vote", 0.05)):
    mood = gauges[name]
    slope = mood_slope(measures, mood)
    luck = np.array(
        [
            mood_slope(measures, pd.Series(rng.permutation(mood.to_numpy()), index=mood.index))
            for _ in range(DRAWS)
        ]
    )
    p = (1 + (luck >= slope).sum()) / (1 + DRAWS)
    print(
        f"{name}: {slope:+.2f} points per point of mood, p = {p:.3f} (bar {bar}); "
        f"luck's middle 95%: {np.quantile(luck, 0.025):+.2f} to {np.quantile(luck, 0.975):+.2f}"
    )

# %% [markdown]
# ## Does it help a forecast?

# %%
misses = pd.DataFrame(
    {"no mood": (forecast_left_out(measures) - measures["share"]).abs()}
    | {
        name: (forecast_left_out(measures, gauges[name]) - measures["share"]).abs()
        for name in gauges
    }
)
print("average miss, points:", misses.mean().round(2).to_dict())
by_year = (measures["share"] - forecast_left_out(measures)).groupby(measures["year"])
print(gauges.join(by_year.agg(["size", "mean"]).round(1)).round(1).to_string())

# %% [markdown]
# ## Sharper: the same question asked twice
#
# 34 repeats of a question in the same state, listed in
# `data/catalog/repeat_votes.csv` with the plan, before the run.

# %%
repeats = pd.read_csv(ROOT / "data/catalog/repeat_votes.csv").merge(
    catalog, on="measure_id", validate="1:1"
)
repeats["share"] = repeats["yes_pct"].where(
    repeats["progressive_side"] == "yes", 100 - repeats["yes_pct"]
)
print(len(repeats), "votes in", repeats["series"].nunique(), "series")
rng = np.random.default_rng(SEED)
for name, bar in (("polls", 0.025), ("special elections", 0.025), ("actual House vote", 0.05)):
    mood = gauges[name]
    slope = repeat_slope(repeats, mood)
    luck = np.array(
        [
            repeat_slope(repeats, pd.Series(rng.permutation(mood.to_numpy()), index=mood.index))
            for _ in range(DRAWS)
        ]
    )
    p = (1 + (luck >= slope).sum()) / (1 + DRAWS)
    print(
        f"{name}: {slope:+.2f} points per point of mood, p = {p:.3f} (bar {bar}); "
        f"luck's middle 95%: {np.quantile(luck, 0.025):+.2f} to {np.quantile(luck, 0.975):+.2f}"
    )

# %% [markdown]
# **How to read it.** The last line of the test is the telling one. Even the *real*
# wave, measured on the day, does not clearly move measures. So the gauges are not
# at fault: the polls follow the House vote closely (r = 0.90). Measures mostly go
# their own way.
#
# **The same question asked twice says the same.** Comparing each question only with
# itself (34 repeats) gives nearly the same small numbers, and still none passes.
# Special elections come closest (+2.8 points per 10, 5 in 100 by luck, against a
# bar of 2.5 in 100). It is the reading to watch in 2024 and 2026.
#
# **For the field: what this means for you.** Do not relax because it is a good
# year, and do not give up because it is a bad one. Measures have passed and failed
# in both.
#
# **For the decision-maker.**
#
# * Do not raise or lower a measure's expected result because of the national polls.
#   A party's wave is not a measure's wave.
# * A typical measure forecast from topic, state and trend misses by about 9 points,
#   and the mood does not shrink that. The same-subject past vote does far better
#   where one exists (`method_comparison`).
#
# **Limits.** Thirteen elections can only reveal a large effect: anything under about
# 4 points per 10 points of mood would look like luck here. A small wave effect may
# well be real. The catalog holds five topics, and states choose what goes on the
# ballot. This looks at whole states, not at who turned out in which county. Polls:
# FiveThirtyEight (CC BY 4.0). Special elections: Daniel Donner, Daily Kos Elections.
