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
# # A Candidate's Donors: Does Support Spread Next Door, or Land Everywhere at Once?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. The tested library
# (`geofluid`) does the computation. First run as scratch work in November
# (`docs/RESEARCH_LOG.md`, eighth and ninth looks); rebuilt here on 2026-12-31 so
# anyone can re-run it.*
#
# ## The question (plain language)
#
# Solar, laws and baby names pass from neighbor to neighbor. Does anything in politics?
# A donation has a date and a ZIP code, so we can watch a campaign's support arrive,
# county by county. We look at 15 Democratic presidential campaigns in 2019, then
# at a news shock for contrast: the 2022 Dobbs ruling.
#
# ## The bottom line
#
# * **Yes, a new candidate's base spreads next door.** Across all 15 campaigns,
#   neighbors who gave first pull 1.3 times as hard as neighbors who gave after.
# * **Newcomers spread. Household names land.** Pete Buttigieg: 1.7 times. Joe Biden:
#   1.1, no clear sign of a wave.
# * **It is not only local TV.** It shows between counties in different metro areas.
# * **News is different.** When Dobbs came down, 735 of the 797 counties that surged
#   did so the same day. There was nothing left for neighbors to pass on.
#
# ## Why it matters
#
# It tells a campaign which job it has. A slow idea can be followed, one county
# ahead. A news shock cannot: be ready everywhere on day one.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from geofluid.ingest.county_geometry import county_shapefile_to_geojson
from geofluid.ingest.zcta_county import zip_to_county
from geofluid.spatial.timing import at_risk_waves, fit_hazard, resample_hazard
from geofluid.spatial.weights import county_adjacency

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"

# The settings of the November runs (docs/RESEARCH_LOG.md, eighth and ninth looks).
SHARE, MIN_DONORS = 0.5, 20  # a county takes off at half its final donors, if it ends with 20
WINDOW = 4  # weeks "just before" and "just after"
LAST_WEEK = pd.Timestamp("2020-01-27")
DRAWS = 400
SEED = 20261231  # recorded so the intervals can be re-derived

BEFORE, AFTER = "past_window_share", "next_window_share"

# %% [markdown]
# ## 1. The data: every first gift, placed and dated

# %%
county_of = zip_to_county(
    pd.read_csv(
        RAW / "us_census_zcta_county2020_20261110/tab20_zcta520_county20_natl.txt",
        sep="|",
        dtype=str,
        encoding="utf-8-sig",
    )
)
touching = county_adjacency(county_shapefile_to_geojson(next((RAW / "cb_2021").rglob("*.shp"))))

# Counts only: new donors per candidate, ZIP and day. No names are in this file.
donors = pd.read_csv(
    RAW / "us_fec_actblue_raw_2019_20261111/actblue_2019_new_donors_by_zip_day.csv.gz",
    dtype={"zip5": str},
    keep_default_na=False,
    parse_dates=["date"],
)
placed = donors.merge(county_of, on="zip5")
print(
    f"{donors['new_donors'].sum():,} new donors to {donors['cand'].nunique()} candidates; "
    f"{placed['new_donors'].sum() / donors['new_donors'].sum():.1%} placed in a county "
    "(the rest gave a ZIP the Census does not map: PO boxes, military mail, typing errors)"
)

placed["week"] = placed["date"] - pd.to_timedelta(placed["date"].dt.day_of_week, unit="D")
weekly = placed.groupby(["cand", "fips", "week"])["new_donors"].sum().reset_index()
so_far = weekly.groupby(["cand", "fips"])["new_donors"].cumsum()
final = weekly.groupby(["cand", "fips"])["new_donors"].transform("sum")
reached = weekly[(final >= MIN_DONORS) & (so_far >= SHARE * final)]
takeoffs = (
    reached.groupby(["cand", "fips"])["week"]
    .min()
    .reset_index()
    .set_axis(["wave", "fips", "takeoff"], axis=1)
)
print(f"{len(takeoffs):,} take-offs in {takeoffs['fips'].nunique():,} counties")

# %% [markdown]
# ## 2. Does a donor base spread from county to county?

# %%


def deciding_rows(table: pd.DataFrame) -> pd.DataFrame:
    """Only the weeks in which some, not all, of a state's waiting counties moved.
    The fit sets the others aside anyway; dropping them first makes refits quick."""
    week = [table["wave"], table["fips"].str[:2], table["period"]]
    moved = table.groupby(week)["event"].transform("mean")
    return table[(moved > 0) & (moved < 1)]


def before_after(label: str, table: pd.DataFrame, rng: np.random.Generator) -> dict:
    fit = fit_hazard(table, [BEFORE, AFTER], "state")
    draws = resample_hazard(
        table, [BEFORE, AFTER], "state", by=table["fips"].str[:2], draws=DRAWS, rng=rng
    )
    ratio = draws[BEFORE] / draws[AFTER]
    return {
        "candidate": label,
        "before": fit[BEFORE],
        "after": fit[AFTER],
        "ratio": fit[BEFORE] / fit[AFTER],
        "ratio_lo": ratio.quantile(0.025),
        "ratio_hi": ratio.quantile(0.975),
    }


rng = np.random.default_rng(SEED)
waiting = at_risk_waves(takeoffs, touching, "W-MON", end=LAST_WEEK, window=WINDOW)
table = deciding_rows(waiting)
SHOWN = ["buttigieg", "warren", "sanders", "biden", "yang", "harris"]
spread = pd.DataFrame(
    [before_after("all 15", table, rng)]
    + [before_after(c.capitalize(), table[table["wave"] == c], rng) for c in SHOWN]
)
# The public pages quote these, so they read them from here.
spread.round(4).to_csv(ROOT / "data/results/donor_waves.csv", index=False, lineterminator="\n")
spread.round(2)

# %% [markdown]
# ### The referee: a shuffle
#
# The same dates, dealt out at random to the counties of the same state.

# %%
state = takeoffs["fips"].str[:2]
shuffled = []
for _ in range(10):
    dealt = takeoffs.groupby(["wave", state])["takeoff"].transform(
        lambda v: rng.permutation(v.to_numpy())
    )
    fit = fit_hazard(
        at_risk_waves(
            takeoffs.assign(takeoff=dealt), touching, "W-MON", end=LAST_WEEK, window=WINDOW
        ),
        [BEFORE, AFTER],
        "state",
    )
    shuffled.append(fit[BEFORE] / fit[AFTER])
print(f"scrambled maps: before / after runs from {min(shuffled):.2f} to {max(shuffled):.2f}")

# %% [markdown]
# **What this says.** "Before" and "after" are the pull of neighbors who reached half their
# final donors in the four weeks before a county, or the four weeks after. Each state's own weekly
# clock is taken out, so a debate night that lifts a whole state is not counted. Over
# all 15 campaigns the ratio is 1.27 [1.04, 1.51]. Scrambled maps give 0.63 to 0.76, so the
# real map stands well clear of chance. Buttigieg and Sanders are each above 1 on their own. Warren
# probably is; her interval includes 1. Biden, Yang and Harris show no clear wave.
#
# **What it cannot say.** The pull is modest, too faint to see on a map. A campaign
# that opened field offices one county at a time would look the same. These are ActBlue
# donors, so Democrats only, and people who give, not everyone who agrees.
#
# **For the field.** For a newer candidate, the next house party belongs in the county
# beside the one that just caught on.
#
# **For the decision-maker.** Ask first whether people already know your candidate. If not,
# growth has a direction and you can get ahead of it.

# %% [markdown]
# ## 3. Is it just local TV?

# %%
crosswalk = pd.read_csv(RAW / "us_nber_cbsa_fips_20261112/cbsa2fipsxw.csv", dtype=str)
metro = dict(
    zip(
        crosswalk["fipsstatecode"] + crosswalk["fipscountycode"],
        crosswalk["csacode"].fillna(crosswalk["cbsacode"]),
        strict=True,
    )
)


def kind(a: str, b: str) -> str:
    if a not in metro or b not in metro:
        return "a county in no metro"
    return "same metro" if metro[a] == metro[b] else "different metros"


KINDS = ["same metro", "different metros", "a county in no metro"]
split = waiting[["wave", "fips", "period", "event"]]
timed = takeoffs.groupby("wave")["fips"].agg(set)
for k in KINDS:
    partners = {f: frozenset(n for n in ns if kind(f, n) == k) for f, ns in touching.items()}
    part = at_risk_waves(takeoffs, partners, "W-MON", end=LAST_WEEK, window=WINDOW)
    # Each share is out of ALL a county's timed neighbors, so the three kinds add
    # up to the share in section 2 and can be read side by side.
    weight = {
        (w, f): len(partners[f] & known) / len(touching[f] & known)
        for w, known in timed.items()
        for f in known
        if touching.get(f, frozenset()) & known
    }
    of_all = pd.Series(list(zip(part["wave"], part["fips"], strict=True))).map(weight).to_numpy()
    part = part.assign(
        **{f"before, {k}": part[BEFORE] * of_all, f"after, {k}": part[AFTER] * of_all}
    )
    split = split.merge(
        part[["wave", "fips", "period", f"before, {k}", f"after, {k}"]],
        on=["wave", "fips", "period"],
        how="left",
    )
shares = [f"{when}, {k}" for k in KINDS for when in ("before", "after")]
# A county with no neighbor of a kind has a share of zero of that kind.
split[shares] = split[shares].fillna(0.0)
split = deciding_rows(split)
metro_fit = fit_hazard(split, shares, "state")
metro_draws = resample_hazard(
    split, shares, "state", by=split["fips"].str[:2], draws=DRAWS, rng=rng
)
by_metro = pd.DataFrame(
    [
        {
            "neighbors": k,
            "before": metro_fit[f"before, {k}"],
            "after": metro_fit[f"after, {k}"],
            "ratio": metro_fit[f"before, {k}"] / metro_fit[f"after, {k}"],
            "ratio_lo": (metro_draws[f"before, {k}"] / metro_draws[f"after, {k}"]).quantile(0.025),
            "ratio_hi": (metro_draws[f"before, {k}"] / metro_draws[f"after, {k}"]).quantile(0.975),
        }
        for k in KINDS
    ]
)
by_metro.round(2)

# %% [markdown]
# One TV station covers several neighboring counties, which could look like neighbors
# talking. Real TV markets are not public, so metro areas stand in for them.
#
# **What this says.** The pull is strongest inside a metro area (2.1 times). It is still there
# between counties in *different* metros: 1.30 [1.01, 1.62], just clear of 1. One local
# station covering both sides does not explain that part. Where a county outside any metro is
# involved, there is no sign of learning.
#
# **What it cannot say.** Inside a metro, TV and daily life cannot be told apart here. TV
# markets are larger than metro areas, so some of the pairs in different metros share a station.
#
# **For the field.** Work outward from a warm city: its suburbs first, then the next metro.
#
# **For the decision-maker.** Do not count on rural counties picking it up from the metro
# next door. Plan for them separately.

# %% [markdown]
# ## 4. The contrast: what news looks like

# %%
gifts = pd.read_csv(
    RAW / "us_fec_actblue_raw_20261111/actblue_zip_day_newcomers_2022.csv.gz",
    dtype={"zip5": str},
    keep_default_na=False,
    parse_dates=["date"],
)
gifts["newcomers"] = pd.to_numeric(gifts["newcomers"])
print(f"{gifts['gifts'].astype(int).sum():,} gifts, January to August 2022")
days = pd.date_range("2022-03-01", "2022-08-31")
daily = (
    gifts.merge(county_of, on="zip5")
    .groupby(["fips", "date"])["newcomers"]
    .sum()
    .unstack(fill_value=0)
    .reindex(columns=days, fill_value=0)
)
usual = daily.loc[:, "2022-03-01":"2022-04-30"].mean(axis=1)
measurable = usual >= 1  # at least one newcomer on a usual day, so a surge has a size
print(f"{measurable.sum()} counties with at least one newcomer on a usual day")


def first_surge(event: str, last: str) -> pd.Series:
    """The first day from `event` on with three times a county's usual newcomers."""
    after = daily.loc[measurable, event:last]
    surged = after.ge(3 * usual[measurable], axis=0)
    return surged[surged.any(axis=1)].idxmax(axis=1)


events = {
    "Dobbs ruling, June 24": first_surge("2022-06-24", "2022-07-24"),
    "Leaked draft, evening of May 2": first_surge("2022-05-02", "2022-06-01"),
}
surges = pd.DataFrame(
    {
        "counties that surged within a month": {e: len(d) for e, d in events.items()},
        "on the busiest day": {e: d.value_counts().iloc[0] for e, d in events.items()},
        "busiest day": {e: d.value_counts().index[0].date() for e, d in events.items()},
    }
)
surges

# %% [markdown]
# **What this says.** Of the 832 counties with at least one new donor on a usual day, 797
# saw a surge (three times their usual number) within a month of the ruling, and 735 of
# those surged on the day itself. The leaked draft broke in the evening: 556 of 752
# surged the next day. Seen day by day, there is no order for geography to explain.
#
# **What it cannot say.** "New" means new in the 2022 filings, not new ever.
#
# **For the field.** When news breaks, every county is ready on the same day. Ask that day.
#
# **For the decision-maker.** Money spent deciding *where* to react to a shock is wasted.
# Spend it beforehand, on being ready everywhere.

# %%
INK, MUTED, BLUE, BAND = "#0b0b0b", "#52514e", "#2a78d6", "#c9c8c2"
fig, ax = plt.subplots(figsize=(8.5, 4))
fig.patch.set_facecolor("#fcfcfb")
ax.set_facecolor("#fcfcfb")
ax.axvspan(min(shuffled), max(shuffled), color=BAND, label="what scrambled maps give, all 15")
ax.axvline(1, color=MUTED, lw=1)
ordered = spread.iloc[::-1].reset_index(drop=True)
for y, r in ordered.iterrows():
    ax.plot([r["ratio_lo"], r["ratio_hi"]], [y, y], color=BLUE, lw=2)
    ax.plot(r["ratio"], y, "o", ms=9, color=BLUE)
    ax.text(r["ratio"], y + 0.18, f"{r['ratio']:.1f}x", ha="center", va="bottom", color=INK)
ax.set_xscale("log")
ax.set_xticks([0.25, 0.5, 1, 2, 4], ["0.25x", "0.5x", "1x", "2x", "4x"])
ax.minorticks_off()
ax.set_ylim(-0.6, len(ordered) - 0.2)
ax.set_yticks(range(len(ordered)), ordered["candidate"])
ax.set_title(
    "Pull of neighbors who gave first, against those who gave after\n"
    "(95% intervals; above 1x is learning)",
    loc="left",
    color=INK,
)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
ax.tick_params(length=0, colors=MUTED)
for side in ("top", "right", "left", "bottom"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
plt.show()

# %% [markdown]
# ## What is still open
#
# - Real TV markets, to split "same station" from "same daily life".
# - Republican donors: WinRed's filings have not been run this way.
# - Whether working one county brings in the next. Only an experiment can show that.
