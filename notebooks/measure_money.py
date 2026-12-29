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
# # Dollars to Donuts: Does Campaign Money Rank Measures the Way Voters Do?
#
# *An analysis notebook for the Geo-Fluid Dynamics Engine. Loading and counting
# are tested library code (`geofluid.ingest.mec_money`, `geofluid.scoring`).
# The plan was written in `docs/RESEARCH_LOG.md` (2026-12-29) before any
# comparison was computed.*
#
# Money data: John Reed, "Follow the Money" (politics.johnreed3.com), CC BY
# 4.0, from Missouri Ethics Commission reports as of 2026-12-06.
#
# **The bottom line, in plain English.** Money is a weak gauge of attention.
#
# 1. **Money and voters ordered 8 of 11 same-ballot pairs the same way.** Coin
#    flips would give about half. For November 2026 alone it is 6 of 9, and
#    38 of the 120 possible orderings do as well or better, so luck is a fair
#    explanation.
# 2. **It gets the hottest measure right.** Amendment 3 (abortion) had the most
#    money, $36.7 million, and the most votes.
# 3. **It misses Prop A, the congressional map.** $15.8 million, the second
#    most, and the fewest votes of the five: fewer than Amendments 7 and 8,
#    which had no campaigns at all.
#
# **What it changes:** spending alone cannot stand in for "how much did voters
# hear about this?" News coverage and ballot wording are the next two gauges.

# %%
import re
from itertools import permutations
from pathlib import Path

import pandas as pd
import pdfplumber

from geofluid.ingest.mec_money import parse_committee_money, spending_by_side
from geofluid.ingest.referendum import parse_mo_canvass, parse_mo_enr_results
from geofluid.scoring import same_ballot_agreement

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "pyproject.toml").exists())
RAW = ROOT / "data/raw"

# %% [markdown]
# ## 1. The money, checked against the page's own totals
#
# The page prints exact dollars raised per side. Our committee rows must add
# up to them. (One dollar of rounding is allowed per printed part.)

# %%
page = (RAW / "us_mo_mec_money_20261229/follow_the_money.html").read_text(encoding="utf-8")
committees = parse_committee_money(page)
checked = 0
for block in re.split(r'<div id="rp-ftm-', page)[1:]:
    race = block[: block.index('"')]
    for side, label in (("yes", "Yes side"), ("no", "No side")):
        parts = re.findall(rf'<span class=seg[^>]*title="{label}[^"]*?\$([\d,]+) from', block)
        printed = sum(int(x.replace(",", "")) for x in parts)
        mine = committees[(committees["race"] == race) & (committees["side"] == side)]
        if abs(mine["raised"].sum() - printed) > 2:
            raise ValueError(f"{race} {side}: {mine['raised'].sum():,.0f} vs printed {printed:,}")
        checked += bool(parts)
print(f"{len(committees)} committee rows; {checked} side totals match the page")

money = spending_by_side(committees)
# Neither had an organized committee, for or against (KOMU, Amendments 7 and 8
# "less prominent", 2026). A sourced zero, unlike the unloaded measures.
for quiet in ("amendment-7-2026-general", "amendment-8-2026-general"):
    money.loc[quiet] = 0.0
print((money / 1e6).round(2).to_string())

out = committees.assign(source="johnreed3.com Follow the Money, CC BY 4.0, MEC data 2026-12-06")
out.to_csv(ROOT / "data/catalog/mo_measure_money.csv", index=False, lineterminator="\n")

# %% [markdown]
# ## 2. Heat: how many voters answered each question
#
# Everyone who voted on a given day saw the same questions, so within one
# ballot, more votes cast means fewer people left it blank.

# %%
mit = pd.read_csv(
    RAW / "countypres_2000-2024.csv", dtype={"county_fips": "string"}, low_memory=False
)
names = mit[mit["state_po"] == "MO"][["county_name", "county_fips"]].drop_duplicates()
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

panels: dict[str, tuple[str, pd.DataFrame]] = {}
with pdfplumber.open(RAW / "ActualResults-November82022.pdf") as pdf:
    nov22 = [p.extract_text() or "" for p in pdf.pages]
for race, contest in {
    "amendment-3-adult-use-marijuana-2022-general": "Amendment 3",
    "amendment-4-sjr-38-2022-general": "Amendment 4",
}.items():
    panels[race] = ("Nov 2022", parse_mo_canvass(nov22, contest, fips_map))
for n in (4, 5):
    text = (RAW / f"enr_mo_20260804_amendment_{n}.txt").read_text(encoding="utf-8")
    panels[f"amendment-{n}-2026-primary"] = ("Aug 2026", parse_mo_enr_results(text, fips_map))
certified = pd.read_csv(ROOT / "data/results/mo_2026-11-03_CERTIFIED_2026-12-04.csv")
for measure, panel in certified.groupby("measure_id"):
    short = str(measure).removeprefix("mo_20261103_").replace("_", "-")
    race = "prop-a-2026-general" if short == "map-referendum" else f"{short}-2026-general"
    panel = panel.assign(total_votes=panel["yes_votes"] + panel["no_votes"])
    panels[race] = ("Nov 2026", panel)

table = pd.DataFrame(
    {
        "ballot": {r: b for r, (b, _) in panels.items()},
        "votes_cast": {r: float(p["total_votes"].sum()) for r, (_, p) in panels.items()},
        "yes_pct": {
            r: 100 * p["yes_votes"].sum() / p["total_votes"].sum() for r, (_, p) in panels.items()
        },
    }
).join(money)
if table["yes_spent"].isna().any():
    raise ValueError(f"no money row for {table.index[table['yes_spent'].isna()].tolist()}")
table["own_spent"] = table["yes_spent"] + table["no_spent"]
table["with_shared"] = table["own_spent"] + table["shared_spent"]
table = table.sort_values(["ballot", "own_spent"], ascending=[True, False])
print(table.round(1).to_string())

# %% [markdown]
# ## 3. The test: same-ballot pairs

# %%
for column in ("own_spent", "with_shared"):
    agree, pairs = same_ballot_agreement(table[column], table["votes_cast"], table["ballot"])
    print(f"{column}: {agree} of {pairs} pairs ordered the same way (chance: half)")

nov = table[table["ballot"] == "Nov 2026"]
observed = same_ballot_agreement(nov["own_spent"], nov["votes_cast"], nov["ballot"])
shuffled = [
    same_ballot_agreement(nov["own_spent"], pd.Series(v, index=nov.index), nov["ballot"])[0]
    for v in permutations(nov["votes_cast"])
]
as_good = sum(s >= observed[0] for s in shuffled)
print(f"Nov 2026: {observed[0]} of {observed[1]}; as good or better in {as_good} of 120 orderings")
top = nov["votes_cast"].max()
print((100 * (1 - nov["votes_cast"] / top)).round(2).rename("% fewer votes than the top measure"))

# %% [markdown]
# **How to read it.** The November differences are small: the least-answered
# measure drew 2.55% fewer votes than the most-answered one. The August pair
# is nearly a tie (593 votes out of 1.4 million). So one or two pairs could
# easily have gone the other way.
#
# **Why Prop A may break the pattern** (reasons to check, not results). Part of
# its money never spoke to voters: the page lists $2.75 million to one firm for
# collecting signatures. And a proposition may sit after the
# amendments on the ballot, where more people have stopped.

# %% [markdown]
# ## 4. After the test, labelled so: did the side with more money win?

# %%
won = (table["yes_pct"] > 50).map({True: "yes", False: "no"})
richer = (table["yes_spent"] > table["no_spent"]).map({True: "yes", False: "no"})
print(
    pd.DataFrame({"richer side": richer, "winner": won, "yes_pct": table["yes_pct"].round(1)})[
        table["own_spent"] > 0
    ]
)

# %% [markdown]
# The side that spent more won six of seven. The exception is Amendment 5 of
# August 2026 (the income tax phase-out): YES outspent NO, $7.9 million to
# $4.5 million, and lost with 17% of the vote. This does not show that money
# wins votes: donors also give to the side that is already ahead.

# %% [markdown]
# **For the field: what this means for you.** A big campaign budget does not
# mean the people on your street have heard of the measure. Prop A had
# millions behind it and still drew fewer votes than two measures nobody
# campaigned on. Ask at the door before you assume.
#
# **For the decision-maker.**
#
# * Do not read a rival's budget as voter awareness. Ask what the money bought:
#   signatures and lawyers do not explain a ballot question to anyone.
# * Outspending the other side is no guarantee: Amendment 5 lost by 67 points
#   with the bigger budget.
#
# **Limits.** One state, nine measures, 11 overlapping pairs. Five measures of
# November 2024 (sports betting, the casino, court fees, ranked choice and the
# minimum wage) are not in the source yet; adding them would add ten or more pairs. Totals
# are final reports, so they include bills paid after the vote. Money one
# committee gave another on the same side can be counted in both.
