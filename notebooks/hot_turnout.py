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
#
# **It is not the big race above it.** With Senate and close governor's races
# taken out, the midterm effect is still +1.9 points (chance of luck: 4 in
# 1,000).

# %%
from pathlib import Path

import numpy as np
import pandas as pd

from geofluid.ingest.major_races import parse_close_governors, senate_margins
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
def hot_versus_placebo(
    name: str,
    turnout: pd.DataFrame,
    hot: list[tuple[str, int]],
    controls: tuple[pd.DataFrame, ...] = (),
) -> pd.Series:
    in_table = [h for h in hot if h[1] in turnout.columns]
    surprise = turnout_surprise(turnout, in_table, controls).stack().dropna()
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
# ## Follow-up: is it the measure, or the big race above it?
#
# The same test, with the big races taken out first: a Senate race on the
# ballot, a Senate race decided by under 10 points, a governor's race decided
# by under 10. Planned in `docs/RESEARCH_LOG.md` before any race was linked to
# turnout.

# %%
senate_raw = pd.read_csv(
    RAW / "us_medsl_senate_20261229/1976-2024-senate-state.tab", sep="\t", dtype={"special": str}
)
senate = senate_margins(senate_raw).reindex(index=midterm.index, columns=midterm.columns)
governor = pd.DataFrame(
    {
        year: parse_close_governors(
            (RAW / f"us_wikipedia_governors_20261229/{year}.html").read_text("utf-8")
        )
        .rename(index=postal)
        .reindex(midterm.index)
        for year in midterm.columns
    }
)


def big_races(cutoff: float) -> tuple[pd.DataFrame, ...]:
    # A blank is "no race" or "not close", and both count as 0.
    return tuple(x.astype(float) for x in (senate.notna(), senate < cutoff, governor < cutoff))


names = ("Senate race", "Senate race under 10", "governor's race under 10")
hot_cells = midterm.stack().dropna().index.isin(hot_november)
for label, table in zip(names, big_races(10), strict=True):
    flag = table.stack()[midterm.stack().dropna().index]
    print(
        f"{label}: {flag[hot_cells].mean():.0%} of hot, {flag[~hot_cells].mean():.0%} of ordinary"
    )

controlled = hot_versus_placebo("Big races taken out", midterm, hot_november, big_races(10))
hot_versus_placebo("  cutoff 5 points", midterm, hot_november, big_races(5))
masked = midterm.copy()
masked.loc["HI", 1998] = np.nan
no_hawaii = [h for h in hot_november if h != ("HI", 1998)]
hot_versus_placebo("  without HI 1998", masked, no_hawaii, big_races(10))
print({f"{s} {y}": v for (s, y), v in controlled.items()})

# %% [markdown]
# ## Follow-up: what do the big jumps share?
#
# Not blind: we already knew which elections jumped. First question: are they
# jumps at all, or do ordinary elections move this much too?

# %%
surprise = turnout_surprise(
    midterm, [h for h in hot_november if h[1] in midterm.columns], big_races(10)
)
every = surprise.stack().dropna()
hot_mask = every.index.isin(hot_november)
for label, group in (("hot", every[hot_mask]), ("ordinary", every[~hot_mask])):
    print(
        f"{label}: {len(group)} elections, spread (std) {group.std():.1f}, "
        f"above +7: {(group > 7).sum()} ({(group > 7).mean():.1%}), "
        f"below -7: {(group < -7).sum()} ({(group < -7).mean():.1%}), "
        f"quartiles {group.quantile([0.25, 0.5, 0.75]).round(1).tolist()}"
    )
print({f"{s} {y}": round(v, 1) for (s, y), v in every[~hot_mask].nlargest(12).items()})

# %%
# How often would 26 elections drawn at random hold four or more such jumps?
rng = np.random.default_rng(SEED)
big = (every > 7).to_numpy()
random_sets = rng.random((DRAWS, len(big))).argsort(axis=1)[:, : hot_mask.sum()]
p_big = (1 + (big[random_sets].sum(axis=1) >= big[hot_mask].sum()).sum()) / (1 + DRAWS)
print(f"four or more by luck: p = {p_big:.3f}")

# %% [markdown]
# Three facts about each hot election, against its turnout surprise.

# %%
ratings = pd.read_csv(ROOT / "data/catalog/hot_stakes_ratings.csv").set_index("measure_id")
print("raters agree exactly:", f"{(ratings['stakes_a'] == ratings['stakes_b']).mean():.0%}")
print("raters' correlation:", round(ratings["stakes_a"].corr(ratings["stakes_b"]), 2))

facts = identity[identity["year"] <= 2022].copy()
facts["divided"] = -(facts["yes_pct"] - 50).abs()
earlier = catalog[["state", "topic", "election_date"]]
facts["first_time"] = [
    float(
        not (
            (earlier["state"] == m.state)
            & (earlier["topic"] == m.topic)
            & (earlier["election_date"] < m.election_date)
        ).any()
    )
    for m in facts.itertuples()
]
facts["stakes"] = facts["measure_id"].map(ratings[["stakes_a", "stakes_b"]].mean(axis=1))
FACTS = ["divided", "first_time", "stakes"]
by_election = facts.groupby(["state", "year"])[FACTS].max()


def fact_versus_surprise(fact: str, result: pd.Series) -> tuple[float, float, float]:
    """Rank correlation, with its two-sided and one-sided (positive) luck p."""
    x = by_election[fact].reindex(result.index).rank().to_numpy()
    y = result.rank().to_numpy()
    r = np.corrcoef(x, y)[0, 1]
    rng = np.random.default_rng(SEED)
    luck = np.array([np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(DRAWS)])
    # Tiny slack so equal orderings count as "as good" despite rounding.
    two_sided = (1 + (np.abs(luck) >= abs(r) - 1e-12).sum()) / (1 + DRAWS)
    one_sided = (1 + (luck >= r - 1e-12).sum()) / (1 + DRAWS)
    return r, two_sided, one_sided


hot_midterms = every[hot_mask]
for fact in FACTS:
    r, two_sided, _ = fact_versus_surprise(fact, hot_midterms)
    means = hot_midterms.groupby(by_election[fact].reindex(hot_midterms.index)).agg(
        ["size", "mean", "median"]
    )
    print(f"{fact}: rank r {r:+.2f}, two-sided p = {two_sided:.3f} (bar 0.017)")
    if fact != "divided":
        print(means.round(1).to_string(), "\n")

# %%
hot_presidential = turnout_surprise(
    presidential, [h for h in hot_november if h[1] in presidential.columns]
).stack()
hot_presidential = hot_presidential[hot_presidential.index.isin(hot_november)].dropna()
for fact in FACTS:
    r, _, one_sided = fact_versus_surprise(fact, hot_presidential)
    print(f"presidential years, {fact}: rank r {r:+.2f}, one-sided p = {one_sided:.3f}")

table = by_election.reindex(hot_midterms.index).assign(surprise=hot_midterms)
print(table.sort_values("surprise", ascending=False).round(1).to_string())

# %% [markdown]
# After the test, labelled so: the few elections with the highest stakes (1.5
# or 2) against the rest, in both kinds of year.

# %%
for label, result in (("midterms", hot_midterms), ("presidential years", hot_presidential)):
    high = by_election["stakes"].reindex(result.index) >= 1.5
    print(
        f"{label}: high stakes {high.sum()} elections, average {result[high].mean():+.1f}; "
        f"the rest {(~high).sum()}, {result[~high].mean():+.1f}",
        {f"{s} {y}": round(v, 1) for (s, y), v in result[high].items()},
    )

# %% [markdown]
# **How to read it.** The measure keeps its credit: +1.9 points with the big
# races taken out, the same as before. They were not hiding behind it: hot and
# ordinary elections had close races about equally often. No single state makes
# the result either, though Hawaii 1998 is a big part: without it, +1.5.
#
# But it is a few big jumps, not a steady lift. The middle hot election is only
# +0.6 above expected, and 10 of 26 are below it. Ordinary midterms swing just as
# widely: 16 of 296 jumped more than 7 points with no hot measure. Hot ones did
# it more often (4 of 26), which luck alone would do about 6 times in 100.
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
# * Do not budget on a turnout jump. Most hot midterms got little or none; a
#   few got five points or more. We cannot yet say beforehand which.
# * Three facts were tried as an early sign (a close vote, a first vote on the
#   topic, high stakes) and none passed. The three largest jumps did all have
#   high stakes and a first vote: a hunch to test on 2026, not a rule to spend
#   money on.
#
# **Limits.** States choose when to put a measure on the ballot, so this is
# association, not proof of cause. The final margin stands in for how close a
# race looked beforehand; money and candidates are not measured.
# The primaries were picked from our catalog of five topics, and their table
# was read before the plan was written. Turnout data: Michael
# McDonald, UF Election Lab (CC BY 4.0), and NCSL. Races: MIT Election Lab
# and Wikipedia (CC BY-SA 4.0).
