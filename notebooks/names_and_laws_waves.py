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
# # Names and Laws: Do Ideas Cross State Lines, and Can We Call Where They Go Next?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The tested library
# (`geofluid`) does the computation. First run as scratch work in November
# (`docs/RESEARCH_LOG.md`, second to sixth looks, 2026-11-11); rebuilt here on
# 2026-12-31 so anyone can re-run it.*
#
# ## The question (plain language)
#
# A new law and a new baby name have something in common: each starts somewhere,
# and we know the year every state took it up. A law is chosen by a few hundred
# legislators. A name is chosen by millions of parents. Do both pass from a state to
# the state next door? And if so, can we say where one goes next?
#
# ## The bottom line
#
# * **Both cross borders, and the neighbors who went first matter most.** For names,
#   they pull about 10 times as hard as neighbors who go later. For laws, 1.6 times.
# * **Each kind of idea has its own roads.** Which state goes first is very steady
#   among names, and among laws, but the two barely agree with each other.
# * **You can call where a name goes next.** Pick five states using where the name is now
#   and who usually goes first: 56% take it up within three years. Five picked at
#   random: 41%.
# * **Laws are harder.** 27% against 22%.
#
# ## Why it matters
#
# An organization does not ask whether waves exist. It asks where to send people
# next. This is the test of that, on ideas the method had never seen.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from geofluid.ingest.county_geometry import county_shapefile_to_geojson
from geofluid.ingest.names import RAW_NAME_COLUMNS, load_state_names, name_takeoffs
from geofluid.ingest.spid import load_spid_adoptions
from geofluid.spatial.nextplace import pairs_won, picks_hit
from geofluid.spatial.timing import at_risk_waves, fit_hazard, resample_hazard
from geofluid.spatial.weights import county_adjacency, state_adjacency

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"

# The settings of the November runs (docs/RESEARCH_LOG.md, second to sixth looks).
MIN_STATES = 10  # a law counts as a wave if at least this many states passed it
PEAK_SHARE, BAR = 0.001, 0.25  # a name: 0.1% of its sex at its peak; takes off at a quarter of it
WINDOW = 5  # years "just before" and "just after"
SPLIT = 1980  # learn from waves that began earlier, forecast the later ones
PICKS, WITHIN = 5, pd.DateOffset(years=3)
DRAWS = 200
SEED = 20261231  # recorded so the intervals can be re-derived

BEFORE, AFTER = "past_window_share", "next_window_share"

# %% [markdown]
# ## 1. The data: 563 laws and 837 names, each with a date in each state

# %%
borders = state_adjacency(
    county_adjacency(county_shapefile_to_geojson(next((RAW / "cb_2021").rglob("*.shp"))))
)

spid = RAW / "us_spid_v12_20261111"
adoptions = load_spid_adoptions(
    pd.read_stata(spid / "SPID_v1.2.dta"), pd.read_stata(spid / "SPID_v1.2_policies.dta")
)
reach = adoptions.groupby("policy")["state_fips"].transform("nunique")
laws = pd.DataFrame(
    {
        "wave": adoptions["policy"],
        "fips": adoptions["state_fips"],
        "takeoff": pd.to_datetime(adoptions["adopt_year"].astype(int).astype(str) + "-01-01"),
    }
)[reach >= MIN_STATES]

ssa = RAW / "us_ssa_namesbystate_20261111"
births = load_state_names(
    pd.concat(
        # keep_default_na=False: "Nan" is a name, not a missing value.
        pd.read_csv(f, header=None, names=RAW_NAME_COLUMNS, keep_default_na=False)
        for f in sorted(ssa.glob("??.TXT"))
    )
)
names = name_takeoffs(births, PEAK_SHARE, BAR)

# Each idea: its take-offs, everyone who was watched, and the last year on record.
IDEAS = {
    "laws": (laws, sorted(adoptions["state_fips"].unique()), pd.Timestamp("2017-01-01")),
    "names": (names, sorted(births["state_fips"].unique()), pd.Timestamp("2025-01-01")),
}
for idea, (waves, watched, end) in IDEAS.items():
    print(
        f"{idea}: {waves['wave'].nunique()} waves, {len(watched)} places watched, "
        f"{len(waves):,} take-offs, {waves['takeoff'].dt.year.min()}-{end.year}"
    )

# %% [markdown]
# ## 2. Do neighbors pass ideas on?

# %%


def began(waves: pd.DataFrame) -> pd.Series:
    return waves.groupby("wave")["takeoff"].min().dt.year


def deciding_rows(table: pd.DataFrame) -> pd.DataFrame:
    """Only the years in which somebody, but not everybody waiting, moved. The fit
    sets the others aside anyway; dropping them first makes 200 refits quick."""
    moved = table.groupby(["wave", "period"])["event"].transform("mean")
    kept = table[(moved > 0) & (moved < 1)]
    return kept.assign(period=kept["period"].dt.year)


def before_after(label: str, table: pd.DataFrame, rng: np.random.Generator) -> dict:
    columns = [BEFORE, AFTER]
    fit = fit_hazard(table, columns, "national")
    draws = resample_hazard(table, columns, "national", by=table["wave"], draws=DRAWS, rng=rng)
    ratio = draws[BEFORE] / draws[AFTER]
    return {
        "idea": label,
        "waves": table["wave"].nunique(),
        "before": fit[BEFORE],
        "after": fit[AFTER],
        "ratio": fit[BEFORE] / fit[AFTER],
        "ratio_lo": ratio.quantile(0.025),
        "ratio_hi": ratio.quantile(0.975),
    }


rng = np.random.default_rng(SEED)
rows = []
for idea, (waves, watched, end) in IDEAS.items():
    table = deciding_rows(at_risk_waves(waves, borders, "YS", watched, end, WINDOW))
    first = table["wave"].map(began(waves))
    rows.append(before_after(idea, table, rng))
    rows.append(before_after(f"{idea}, began before 1960", table[first < 1960], rng))
    rows.append(before_after(f"{idea}, began 1960 or later", table[first >= 1960], rng))
learning = pd.DataFrame(rows)
learning.round(2)

# %% [markdown]
# **What this says.** "Before" is how many times the odds of taking an idea up rise when
# all of a state's neighbors took it up in the last five years, against none. "After" is
# the same for neighbors who take it up in the *next* five years. Those could not have
# been copied, so their pull is mostly states simply being alike. Before beats after
# everywhere. Names are nearly all learning. Laws are a mix, and the learning
# part was larger before 1960 (2.0) than since (1.4): the intervals do not overlap.
#
# **What it cannot say.** Each idea's own yearly clock is taken out, but not a push
# aimed at one region. "After" can also hold a little learning running the other way, which
# makes the ratio a cautious number.
#
# **For the field.** If the state next door just passed it, yours is likelier to be next.
#
# **For the decision-maker.** A win in one state raises the odds in the states it
# touches. Count that when choosing where to spend first.

# %% [markdown]
# ## 3. Do all ideas use the same roads?

# %%
DC = "11"  # the District passes no state laws, so its borders are left out here
BORDERS = sorted({tuple(sorted((a, b))) for a in borders for b in borders[a] if DC not in (a, b)})


def dates(waves: pd.DataFrame) -> pd.DataFrame:
    """Waves down, states across: the year each state took off, infinity if never."""
    return (
        waves.assign(year=waves["takeoff"].dt.year.astype(float))
        .pivot(index="wave", columns="fips", values="year")
        .fillna(np.inf)
    )


def directions(grid: pd.DataFrame) -> pd.Series:
    """For each border, the share of waves in which the first state went first."""
    return pd.Series(
        {(a, b): ((grid[a] < grid[b]) + 0.5 * (grid[a] == grid[b])).mean() for a, b in BORDERS}
    )


def agree(a: pd.DataFrame, b: pd.DataFrame) -> float:
    return directions(a).rank().corr(directions(b).rank())


def halves(grid: pd.DataFrame, rng: np.random.Generator) -> float:
    """The ceiling: one half of an idea's waves against the other, 50 random splits."""
    scores = []
    for _ in range(50):
        order = rng.permutation(len(grid))
        scores.append(agree(grid.iloc[order[::2]], grid.iloc[order[1::2]]))
    return float(np.mean(scores))


grids = {idea: dates(waves) for idea, (waves, _, _) in IDEAS.items()}
since_1960 = {idea: g[g.min(axis=1) >= 1960] for idea, g in grids.items()}
until_1960 = {idea: g[g.min(axis=1) < 1960] for idea, g in grids.items()}
roads = pd.Series(
    {
        "names against names": halves(grids["names"], rng),
        "laws against laws": halves(grids["laws"], rng),
        "laws against names": agree(grids["laws"], grids["names"]),
        "laws against names, since 1960": agree(since_1960["laws"], since_1960["names"]),
        "names before 1960 against after": agree(until_1960["names"], since_1960["names"]),
        "laws before 1960 against after": agree(until_1960["laws"], since_1960["laws"]),
    },
    name="agreement on who goes first",
)
print(f"{len(BORDERS)} borders")
roads.round(2)

# %% [markdown]
# **What this says.** 1 would mean two sets of ideas always cross borders in the same
# direction; 0 means they have nothing in common. One half of the names predicts the
# other almost perfectly (0.97), and laws come close (0.80). Laws against names is 0.33, and
# weaker still since 1960. Roads also drift: ideas from before 1960 and after agree
# only at 0.5 to 0.6.
#
# **For the field.** The states that lead on one thing are not the ones that lead on
# another.
#
# **For the decision-maker.** To plan for your idea, study how recent ideas *like yours*
# moved. A general map of "trendsetter states" will mislead you.

# %% [markdown]
# ## 4. Where does it go next?

# %%
RANKINGS = {
    "at random": "nothing",
    "biggest first": "size",
    "usual leaders": "leads",
    "where it is now": "neighbour_share",
    "both": "both",
}


def graded(idea: str) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Learn from the waves that began before 1980, then rank the states still
    waiting in every later wave, every year, with only what was known that year."""
    waves, watched, end = IDEAS[idea]
    table = at_risk_waves(waves, borders, "YS", watched, end)
    old = table["wave"].map(began(waves)) < SPLIT
    # Usual leaders: how early each state went in the OLD waves, on average. A
    # state that never took one up counts as last.
    grid = dates(waves)
    early = -grid[grid.min(axis=1) < SPLIT].rank(axis=1, pct=True).mean()
    table["leads"] = table["fips"].map((early - early.mean()) / early.std())
    table["size"] = table["fips"].map(
        births[births["year"] >= SPLIT].groupby("state_fips")["births"].sum()
    )
    table["nothing"] = 0.0
    pull = fit_hazard(table[old], ["neighbour_share", "leads"], "national")
    table["both"] = sum(np.log(v) * table[c] for c, v in pull.items())
    new = table[~old]
    after_record = end + pd.DateOffset(years=1)
    hits = {
        r: picks_hit(new, c, PICKS, WITHIN, after_record).set_index(["wave", "period"])["hit"]
        for r, c in RANKINGS.items()
    }
    pairs = {r: pairs_won(new, c) for r, c in RANKINGS.items()}
    return pd.DataFrame(hits), pairs


def resampled_share(won: pd.DataFrame, out_of: pd.Series, rng: np.random.Generator) -> pd.DataFrame:
    """The score on 2,000 draws of whole waves: wins over chances, per ranking."""
    picks = rng.integers(0, len(won), (2000, len(won)))
    return pd.DataFrame(
        won.to_numpy()[picks].sum(axis=1) / out_of.to_numpy()[picks].sum(axis=1)[:, None],
        columns=won.columns,
    )


next_rows = []
for idea in IDEAS:
    hits, pairs = graded(idea)
    by_wave = hits.groupby("wave")
    hit_draws = resampled_share(by_wave.sum(), by_wave.size(), rng)
    won = pd.DataFrame({r: p["won"] for r, p in pairs.items()})
    tries = pairs["both"]["pairs"]
    for ranking in RANKINGS:
        ahead = hit_draws[ranking] - hit_draws["at random"]
        next_rows.append(
            {
                "idea": idea,
                "ranking": ranking,
                "hit": hits[ranking].mean(),
                "hit_lo": hit_draws[ranking].quantile(0.025),
                "hit_hi": hit_draws[ranking].quantile(0.975),
                "ahead_of_random": hits[ranking].mean() - hits["at random"].mean(),
                "ahead_lo": ahead.quantile(0.025),
                "ahead_hi": ahead.quantile(0.975),
                "pairs_won": won[ranking].sum() / tries.sum(),
                "waves": hits.index.get_level_values("wave").nunique(),
                "decisions": len(hits),
            }
        )
where_next = pd.DataFrame(next_rows)
# The public pages quote this table, so they read it from here.
where_next.round(4).to_csv(ROOT / "data/results/where_next.csv", index=False, lineterminator="\n")
where_next.round(3)

# %% [markdown]
# **How it is graded.** The rankings learn from ideas that began before 1980 and are
# graded on ideas that began later. Each year an idea is moving, each ranking
# picks five of the states still waiting, knowing only what was known then. A pick is
# right if the state takes the idea up that year or in the two after it. "At random" is
# graded on exactly the same years and the same waiting states.
#
# **What this says.** For names, knowing both where the idea is and who usually goes first
# gets 56% of picks right [54%, 57%], against 41% at random: 14 points better [13, 15].
# For laws, where it is now does best: 27% against 22%, 5 points better [4, 6]. Who usually
# goes first adds nothing certain for laws, and picking the biggest states is no help
# for names.
#
# **Corrected 2026-12-31.** We first published "at random" as 36% for names and 20% for
# laws. That pooled every waiting state in every year, so it was weighted toward the early
# years, when many states wait and few are about to move. The picks were never graded
# that way. On the same decisions, random does better than we said, and our edge on names
# is 14 points, not 21.
#
# **For the field.** Look at the map of who has it now. Go to the states touching it.
#
# **For the decision-maker.** Following the idea turns 41 good picks in 100 into 56, at no
# extra cost. For a law, expect a smaller gain: 22 into 27.

# %%
INK, MUTED, BLUE, BAND = "#0b0b0b", "#52514e", "#2a78d6", "#c9c8c2"
fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
fig.patch.set_facecolor("#fcfcfb")
shown = ["both", "where it is now", "usual leaders", "at random"]
for ax, idea in zip(axes, ("names", "laws"), strict=True):
    one = where_next[where_next["idea"] == idea].set_index("ranking").loc[shown[::-1]]
    ax.barh(one.index, one["hit"], height=0.5, color=[BAND, BLUE, BLUE, BLUE])
    for y, v in enumerate(one["hit"]):
        ax.text(v + 0.01, y, f"{v:.0%}", va="center", color=INK)
    ax.set_xlim(0, 0.7)
    ax.set_xticks([])
    ax.set_title(
        f"{idea.capitalize()}: of 5 states picked,\nhow many took it up within 3 years",
        loc="left",
        color=INK,
    )
    ax.set_facecolor("#fcfcfb")
    ax.tick_params(length=0, colors=MUTED)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
fig.tight_layout()
plt.show()

# %% [markdown]
# ## What is still open
#
# - One split year (1980). Other years would show how steady the scores are.
# - A push from one organization to many states at once can look like a border wave.
# - These are states. Whether county roads are shared between ideas is untested.
