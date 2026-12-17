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
# # The Solar Wave: Which Roads, and Can a Four-Year Camera See It?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The tested library
# (`geofluid`) does the computation. The plan and settings were written in
# `docs/RESEARCH_LOG.md` (2026-12-16) before any road or camera result.*
#
# ## The question (plain language)
#
# Our election maps say whole states move at once. Rooftop solar is an idea known
# to spread from neighbor to neighbor, and every install has a date. So we use it
# to ask two things about the engine itself. Which connections between places
# does an idea follow? And if we had only photographed solar as often as we
# elect presidents, would we have seen it spread at all?
#
# ## The bottom line
#
# * **The wave is real.** Neighbors who went solar just before a county pull on it
#   2.6 to 3.1 times as hard as neighbors who go just after. Those later
#   neighbors could not have been copied, so the difference is the learning.
# * **It follows places that touch, most of all where people also move between
#   them.** Commuting ties that jump over a county add a hint of their own. Moving
#   ties that jump add nothing we can measure.
# * **A four-year camera loses it.** Photographed on the presidential calendar, the
#   real map does no better than scrambled maps: 71% of them score as high.
# * **A two-year camera keeps it.** None of 500 scrambled maps matched the real
#   one.
#
# ## Why it matters
#
# Presidential results showed us no counties that lead the others. This is the
# proof that they could not have shown us a wave like solar, even with one
# passing through. It also says what to use instead: records at least every two
# years, which is what midterms and ballot measures are.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from geofluid.ingest.county_flows import load_commuting_flows, load_migration_flows
from geofluid.ingest.county_geometry import county_shapefile_to_geojson
from geofluid.ingest.solar import county_adoption_panel
from geofluid.ingest.zcta_county import zip_to_county
from geofluid.spatial.timing import (
    at_risk_table,
    fit_hazard,
    photograph_takeoffs,
    takeoff_quarters,
)
from geofluid.spatial.weights import county_adjacency, flow_adjacency

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"

# Fixed in docs/RESEARCH_LOG.md (2026-12-16) before any road or camera result.
TAKEOFF_SHARE = 0.10  # a county takes off at 10% of its own final count
MIN_INSTALLS = 25
PARTNERS = 6  # road partners per county, about the number of counties one touches
WINDOWS = (4, 8)  # quarters "just before" and "just after"
RESAMPLES = 1000
SEED = 20261216  # recorded so the intervals can be re-derived

BEFORE, AFTER = "past_window_share", "next_window_share"

# %% [markdown]
# ## 1. The data: 3.6 million households, dated
#
# Berkeley Lab's file lists rooftop systems with an install date and a ZIP.
# We count household installs per county per quarter, then find the quarter each
# county "takes off": the first in which it reaches 10% of the total it ends
# with. Each county is measured against itself, so a thinly reported state does
# not look late.

# %%
installs = pd.read_csv(
    RAW / "us_lbnl_dss2026_20261109/installs_canonical.csv.gz",
    dtype={"zip5": str},
    parse_dates=["install_date"],
)
zip_lookup = zip_to_county(
    pd.read_csv(
        RAW / "us_census_zcta_county2020_20261110/tab20_zcta520_county20_natl.txt",
        sep="|",
        dtype=str,
        encoding="utf-8-sig",
    )
)
panel = county_adoption_panel(installs, zip_lookup)
takeoffs = takeoff_quarters(panel, TAKEOFF_SHARE, MIN_INSTALLS)
timed = set(takeoffs["fips"])
print(f"household installs placed in a county: {panel['new_installs'].sum():,}")
states = set(takeoffs["fips"].str[:2]) - {"11"}  # 11 is the District of Columbia
print(f"counties timed: {len(takeoffs)} in {len(states)} states and DC")

# %% [markdown]
# ## 2. The three roads
#
# - **Touching:** counties that share a border or a corner.
# - **Commuting:** each county's 6 strongest ties by workers going either way.
# - **Moving:** each county's 6 strongest ties by households moving either way.

# %%
touching = county_adjacency(county_shapefile_to_geojson(next((RAW / "cb_2021").rglob("*.shp"))))
commuting = flow_adjacency(
    load_commuting_flows(
        pd.read_excel(RAW / "us_census_commuting2020_20261110/table1.xlsx", header=7, dtype=str)
    ),
    k=PARTNERS,
)
moving = flow_adjacency(
    load_migration_flows(
        pd.read_csv(
            RAW / "us_irs_migration2223_20261110/countyinflow2223.csv",
            dtype=str,
            encoding="latin-1",
        )
    ),
    k=PARTNERS,
)
ROADS = {"touching": touching, "commuting": commuting, "moving": moving}
for name in ("commuting", "moving"):
    road = ROADS[name]
    overlap = np.mean([len(road[f] & touching[f]) / len(road[f]) for f in timed if f in road])
    print(f"{name}: {overlap:.0%} of a county's partners also touch it")

# %% [markdown]
# ## 3. Is the wave there, and on which road?
#
# The test, for each road: in the quarter a county takes off, had more of its
# partners taken off **just before** it than take off **just after**? A
# partner that goes first can be learned from. A partner that goes later
# cannot, so its pull measures counties simply being alike. Each state's own
# clock is taken out, so a state rebate that lifts every county at once is not
# counted as a wave. Intervals come from resampling whole states.


# %%
def resampled(table: pd.DataFrame, columns: list[str]) -> tuple[pd.Series, pd.DataFrame]:
    """The fit, and the same fit on RESAMPLES draws of whole states.

    States, not counties, are drawn: counties in one state share programmes and
    installers, so they are not independent evidence. A state drawn twice counts
    twice."""
    by_state = [g for _, g in table.groupby(table["fips"].str[:2])]
    rng = np.random.default_rng(SEED)
    draws = [
        fit_hazard(
            pd.concat([by_state[i] for i in rng.integers(0, len(by_state), len(by_state))]),
            columns,
            clock="state",
        )
        for _ in range(RESAMPLES)
    ]
    return pd.Series(fit_hazard(table, columns, clock="state")), pd.DataFrame(draws)


def before_after(label: dict[str, object], table: pd.DataFrame, prefix: str = "") -> dict:
    """One row: before, after and before / after, each with a 95% interval."""
    columns = [c for c in table.columns if c.endswith((BEFORE, AFTER))]
    key = (tuple(columns), len(table), int(table["event"].sum()), float(table[columns].sum().sum()))
    if key not in _fits:
        _fits[key] = resampled(table, columns)
    fit, draws = _fits[key]
    b, a = prefix + BEFORE, prefix + AFTER
    row = dict(label, counties=table["fips"].nunique())
    for name, point, spread in (
        ("before", fit[b], draws[b]),
        ("after", fit[a], draws[a]),
        ("ratio", fit[b] / fit[a], draws[b] / draws[a]),
    ):
        row |= {
            name: point,
            f"{name}_lo": spread.quantile(0.025),
            f"{name}_hi": spread.quantile(0.975),
        }
    return row


_fits: dict = {}

one_road = pd.DataFrame(
    [
        before_after({"road": name, "quarters": w}, at_risk_table(takeoffs, road, window=w))
        for w in WINDOWS
        for name, road in ROADS.items()
    ]
)
one_road.round(2)

# %% [markdown]
# One road at a time, all three look alike, because they mostly are: about
# two thirds of commuting and moving partners also touch. So split each
# county's partners into three groups and fit them **together**. Only counties
# with at least one partner of every kind can answer, so the sample is smaller.


# %%
def split_table(road: dict[str, frozenset[str]], window: int) -> pd.DataFrame:
    """One at-risk table with a before and after share for each kind of partner."""
    shared = touching.keys() & road.keys()
    groups = {
        "touch and tied ": {f: touching[f] & road[f] for f in shared},
        "touch only ": {f: touching[f] - road[f] for f in shared},
        "tied only ": {f: road[f] - touching[f] for f in shared},
    }
    table = None
    for prefix, adjacency in groups.items():
        part = at_risk_table(takeoffs, adjacency, window=window)[
            ["fips", "period", "event", BEFORE, AFTER]
        ].rename(columns={BEFORE: prefix + BEFORE, AFTER: prefix + AFTER})
        table = part if table is None else table.merge(part, on=["fips", "period", "event"])
    return table


split_rows = []
for name in ("commuting", "moving"):
    for w in WINDOWS:
        table = split_table(ROADS[name], w)
        for kind in ("touch and tied ", "touch only ", "tied only "):
            split_rows.append(
                before_after({"road": name, "quarters": w, "partners": kind.strip()}, table, kind)
            )
split = pd.DataFrame(split_rows)
split.round(2)

# %% [markdown]
# **What this says.** Counties that touch *and* trade movers carry the clearest
# learning signal: before beats after by 2.7 to 2.9 times, and the interval stays
# above 1 at both window lengths. Commuting partners that do not touch show 1.9 times
# [1.1, 3.3] over one year, but at two years the interval includes 1: a lead, not a
# finding. Moving partners that do not touch show none.
#
# **What it cannot say.** The roads overlap too much to name a single winner, and
# the intervals are wide because there are only 24 states and DC to resample. The
# moving data is one recent year standing in for twenty-five. Connecticut sits this
# part out: both files use its new planning regions.
#
# **For the field.** Start next door. The town over, where your members' cousins
# and former neighbors live, is the first place to carry an idea. A city that
# your people commute to is worth a try as the second.
#
# **For the decision-maker.** Put the next dollar in the counties that border the ones
# you already have, and choose among them by where people move back and forth.

# %% [markdown]
# ## 4. What a four-year camera sees
#
# An election is a photograph: it shows who has moved by that day, never when
# they moved. Here the same solar wave is photographed every October of a
# presidential year, 2004 to 2024, and every county's take-off is dated to the
# first photograph that shows it.

# %%
SAME_STATE_PAIRS = sorted(
    {
        tuple(sorted((a, b)))
        for a in timed
        for b in touching.get(a, frozenset())
        if b in timed and a[:2] == b[:2]
    }
)
CAMERAS = {
    "every quarter": None,
    "every year": "YS-OCT",
    "every 2 years": "2YS-OCT",
    "every 4 years": "4YS-OCT",
}


def photographed(dates: pd.DataFrame, freq: str | None, start: int = 2004) -> pd.DataFrame:
    if freq is None:
        return dates
    return photograph_takeoffs(dates, pd.date_range(f"{start}-10-01", "2025-10-01", freq=freq))


simultaneous = {}
for label, freq in CAMERAS.items():
    seen = photographed(takeoffs, freq).set_index("fips")["takeoff"]
    pairs = [(a, b) for a, b in SAME_STATE_PAIRS if a in seen.index and b in seen.index]
    simultaneous[label] = np.mean([seen[a] == seen[b] for a, b in pairs])
pd.Series(simultaneous, name="touching pairs that look simultaneous").round(2)

# %% [markdown]
# ### The referee: a shuffle
#
# Slow pictures also distort the before / after comparison itself, so 1.0 is no
# longer what "no wave" looks like. The fair yardstick is the same calculation
# on scrambled maps: keep every state's take-off dates, deal them out at random
# to that state's counties, photograph, refit. If the real map does no better
# than the scrambled ones, that camera cannot see the wave. (Added after the
# first camera result, because that result showed it was needed.)

# %%
SHUFFLES = {"every quarter": 200, "every year": 500, "every 2 years": 500, "every 4 years": 500}


def shuffled_within_states(dates: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    state = dates["fips"].str[:2]
    dealt = dates.groupby(state)["takeoff"].transform(lambda v: rng.permutation(v.to_numpy()))
    return dates.assign(takeoff=dealt)


def camera_fit(dates: pd.DataFrame, freq: str | None, start: int = 2004) -> dict[str, float]:
    # "Just before" is one year for the quarterly record, one picture otherwise.
    step, window = ("QS", 4) if freq is None else (freq, 1)
    table = at_risk_table(photographed(dates, freq, start), touching, freq=step, window=window)
    fit = fit_hazard(table, [BEFORE, AFTER], clock="state")
    return {"before": fit[BEFORE], "after": fit[AFTER]}


def camera_row(label: str, freq: str | None, n: int, start: int = 2004) -> dict[str, object]:
    rng = np.random.default_rng(SEED)
    real = camera_fit(takeoffs, freq, start)
    chance = pd.DataFrame(
        [camera_fit(shuffled_within_states(takeoffs, rng), freq, start) for _ in range(n)]
    )
    return {
        "camera": label,
        "first picture": start if freq else "",
        "before": real["before"],
        "chance_lo": chance["before"].quantile(0.025),
        "chance_hi": chance["before"].quantile(0.975),
        "chance as high": (chance["before"] >= real["before"]).mean(),
        "after": real["after"],
        "after_chance_lo": chance["after"].quantile(0.025),
        "after_chance_hi": chance["after"].quantile(0.975),
        "scrambled maps": n,
    }


cameras = pd.DataFrame([camera_row(c, f, SHUFFLES[c]) for c, f in CAMERAS.items()])
cameras.round(3)

# %% [markdown]
# Is the four-year answer a fluke of starting in 2004? The same camera, started
# in each of the other three years, and the two-year camera started in an odd
# year.

# %%
other_starts = pd.DataFrame(
    [camera_row("every 4 years", "4YS-OCT", 300, start) for start in (2003, 2005, 2006)]
    + [camera_row("every 2 years", "2YS-OCT", 300, 2003)]
)
other_starts.round(3)

# %% [markdown]
# **What this says.** With pictures every quarter, every year or every two years,
# neighbors who went just before multiply a county's odds about tenfold, and
# scrambled maps almost never come close. With pictures every four years on the
# presidential calendar, the pull is 0.7 times, in the middle of what scrambled maps
# give. Starting the four-year camera in any other year does not rescue it: 9% to
# 32% of scrambled maps still do as well. The two-year camera started in an odd year
# still sees the wave (1% do as well).
#
# Something does survive at four years: neighbors still land in the same picture
# far more than chance, so very few are left to go "just after". The
# camera keeps *who is alike* and loses *who went first*. A wave photographed too
# slowly looks exactly like everyone moving together.
#
# **What it cannot say.** This is solar's speed, a slow decision that costs thousands
# of dollars. An idea that moves faster needs a faster camera, so two years is
# enough for solar and may not be enough for politics. And losing the wave at four
# years does not prove that presidential votes hide one. It proves that they could
# not have shown us one like this.
#
# **For the field.** If someone says "the whole state just moved at once," ask how
# often they looked.
#
# **For the decision-maker.** Do not judge whether a message is spreading by
# comparing two presidential elections. Track something dated: sign-ups, gifts,
# volunteers, by county and month.

# %%
INK, MUTED, BLUE, BAND = "#0b0b0b", "#52514e", "#2a78d6", "#dcdbd6"
fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2))
fig.patch.set_facecolor("#fcfcfb")
y = np.arange(len(CAMERAS))[::-1]

left.barh(y, list(simultaneous.values()), height=0.45, color=BLUE)
for yi, v in zip(y, simultaneous.values(), strict=True):
    left.text(v + 0.015, yi, f"{v:.0%}", va="center", color=INK)
left.set_xlim(0, 1)
left.set_xticks([])
left.set_title("Neighbors that look like they\nmoved at the same time", loc="left", color=INK)

right.barh(
    y,
    cameras["chance_hi"] - cameras["chance_lo"],
    left=cameras["chance_lo"],
    height=0.45,
    color=BAND,
    label="what scrambled maps give (95%)",
)
right.plot(cameras["before"], y, "o", ms=10, color=BLUE, label="the real map")
for yi, v in zip(y, cameras["before"], strict=True):
    right.text(v, yi + 0.33, f"{v:.1f}x", ha="center", va="bottom", color=INK)
right.set_xscale("log")
right.set_xlim(0.15, 30)
right.set_xticks([0.2, 0.5, 1, 2, 5, 10, 20], ["0.2x", "0.5x", "1x", "2x", "5x", "10x", "20x"])
right.minorticks_off()
right.set_ylim(-0.6, len(CAMERAS) - 0.2)
right.set_title(
    "Pull of neighbors who went just before:\nodds of taking off, all against none",
    loc="left",
    color=INK,
)
right.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
for ax in (left, right):
    ax.set_facecolor("#fcfcfb")
    ax.set_yticks(y, list(CAMERAS))
    ax.tick_params(length=0, colors=MUTED)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
fig.tight_layout()
plt.show()

# %% [markdown]
# ## What is still open
#
# - Other explanations for solar: utility territories, installers opening branches,
#   new housing (listed in `docs/RESEARCH_LOG.md`). A salesperson who works county by
#   county would look like a wave here.
# - The same two-year camera pointed at politics: midterms and ballot measures.
