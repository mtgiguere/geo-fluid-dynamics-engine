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
# # Does a Hot Measure Bring People Out?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The yardstick
# (`geofluid.turnout.turnout_surprise`) and both loaders are tested library
# code. The plan was committed in `docs/RESEARCH_LOG.md` (2026-12-29) before
# any surprise was computed.*
#
# **The bottom line, in plain English.** Yes, some, and mostly when nothing
# else on the ballot is drawing a crowd.
#
# | Kind of election | Hot elections | Extra turnout | Chance of luck |
# |---|---|---|---|
# | Midterm primaries (seen beforehand) | 5 | +8.7 points | n/a |
# | **November midterms (the main test)** | 26 | **+1.9 points** | 1 in 100 |
# | Presidential years | 26 | +0.7 points | 9 in 100 |
#
# "Extra" means above what that state and that year usually see. The effect
# varies widely: Kansas 2022 was +24, and 10 of the 26 midterms came in below
# expectation.

# %%
from pathlib import Path

import numpy as np
import pandas as pd

from geofluid.ingest.turnout_rates import load_november_turnout, parse_primary_turnout
from geofluid.turnout import turnout_surprise

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"
DRAWS = 10_000
SEED = 20261229  # recorded so the published p-values can be re-derived

uf = pd.read_csv(RAW / "us_ufl_turnout_20261229/Turnout_1980_2022_v1.2.csv", dtype=str)
november = load_november_turnout(uf)
november = november.loc[:, november.columns >= 1996]
postal = uf.dropna(subset=["STATE_ABV"]).drop_duplicates("STATE").set_index("STATE")["STATE_ABV"]
primary_page = (RAW / "us_ncsl_primary_turnout_20261229/primary_turnout.html").read_text("utf-8")
primaries = parse_primary_turnout(primary_page).rename(index=postal)

catalog = pd.read_csv(ROOT / "data/catalog/ballot_measures.csv")
catalog["year"] = catalog["election_date"].str[:4].astype(int)
identity = catalog[
    (catalog["election_type"] == "general") & catalog["topic"].isin(["abortion", "marriage"])
]
hot_november = sorted(set(zip(identity["state"], identity["year"], strict=True)))
HOT_PRIMARIES = [("AK", 2010), ("MO", 2010), ("MO", 2018), ("OK", 2018), ("KS", 2022)]

# %% [markdown]
# ## The test: hot elections against ordinary ones
#
# Each hot election's surprise, then the average, against placebo sets: the
# same number of ordinary states drawn at random in each of the same years.


# %%
def hot_versus_placebo(name: str, turnout: pd.DataFrame, hot: list[tuple[str, int]]) -> pd.Series:
    in_table = [h for h in hot if h[1] in turnout.columns]
    surprise = turnout_surprise(turnout, in_table).stack().dropna()
    is_hot = surprise.index.isin(in_table)
    treated, ordinary = surprise[is_hot], surprise[~is_hot]
    if treated.empty:
        raise ValueError(f"{name}: no hot election has a surprise")
    rng = np.random.default_rng(SEED)
    draws = np.zeros(DRAWS)
    for year, n in treated.groupby(level=1).size().items():
        pool = ordinary[ordinary.index.get_level_values(1) == year].to_numpy()
        # n different states per draw: the first n of a random ordering.
        order = rng.random((DRAWS, len(pool))).argsort(axis=1)[:, :n]
        draws += pool[order].sum(axis=1)
    draws /= len(treated)
    p = (1 + (draws >= treated.mean()).sum()) / (1 + DRAWS)
    print(
        f"{name}: {len(treated)} hot elections ({len(in_table) - len(treated)} without data), "
        f"average surprise {treated.mean():+.2f} points, median {treated.median():+.2f}, "
        f"{(treated > 0).sum()} above expected; placebo 95% range "
        f"{np.quantile(draws, 0.025):+.2f} to {np.quantile(draws, 0.975):+.2f}; p = {p:.4f}"
    )
    return treated.sort_values(ascending=False).round(1)


midterm = november.loc[:, november.columns % 4 == 2]
presidential = november.loc[:, november.columns % 4 == 0]
main = hot_versus_placebo("1. November midterms (main test)", midterm, hot_november)
pres = hot_versus_placebo("2. November presidential years", presidential, hot_november)
prim = hot_versus_placebo("3. Midterm primaries (not blind)", primaries, HOT_PRIMARIES)

# %%
for name, result in (("midterms", main), ("presidential", pres), ("primaries", prim)):
    print(name, {f"{s} {y}": v for (s, y), v in result.items()}, "\n")

# %% [markdown]
# ## After the test, labelled so: does one state carry it?

# %%
for drop in main.index[:3]:
    masked = midterm.copy()
    masked.loc[drop[0], drop[1]] = np.nan
    hot_versus_placebo(
        f"midterms without {drop[0]} {drop[1]}", masked, [h for h in hot_november if h != drop]
    )
for topic in ("abortion", "marriage"):
    rows = identity[identity["topic"] == topic]
    only = set(zip(rows["state"], rows["year"], strict=True))
    print(topic, "midterms:", round(main[main.index.isin(only)].mean(), 2), "points")

# %% [markdown]
# **How to read it.** No single state makes the midterm result, but Hawaii 1998
# is a big part of it: without it the average is +1.4 points and luck becomes
# a 4-in-100 explanation. A real effect, probably between one and two points,
# not a settled number.
#
# **For the field: what this means for you.** A hot question can bring out
# people who would have stayed home, above all in a summer primary. In a
# presidential year they are coming anyway: spend the time on explaining the
# question instead.
#
# **For the decision-maker.**
#
# * *When* a hot measure is voted on matters as much as what it says. The
#   same topic moved turnout far more in primaries than in presidential years.
# * Extra voters are not all yours. This counts who came, not how they
#   voted.
# * Plan on a point or two in a midterm, not on a Kansas.
#
# **Limits.** States choose when to put a measure on the ballot, so this is
# association, not proof of cause. Big Senate and governor's races are not
# controlled for (Tennessee 2006 and Michigan 2022 had both a hot measure and a
# major race). The primaries were picked from our catalog of five topics, and
# their table was read before the plan was written. Turnout data: Michael
# McDonald, UF Election Lab (CC BY 4.0), and NCSL.
