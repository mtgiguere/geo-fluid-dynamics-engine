"""The master panel: county election returns joined with demographic context.

The ingest panels stay faithful to their sources; every geography
reconciliation between them is decided here, explicitly. The join policy is
specified in tests/unit/test_master_panel.py, one test per decision.
"""

import pandas as pd

# Counties renamed or recoded over the study period. Applied to the returns
# side before joining: the returns file spans 2000-2024 and uses whichever
# code was current when (or, for Shannon/Oglala Lakota, inconsistently even
# within one release); demographics use only the current code.
#   46113 -> 46102: Shannon County SD renamed Oglala Lakota County (2015).
#   51515 -> 51019: Bedford City VA, an independent city through 2013, merged
#                   into Bedford County; its 2000-2012 votes aggregate into
#                   the county's rows (current-geography harmonization).
#   2938000, 36000 -> 29095: Kansas City MO has its own election board, so the
#                   file reports it apart from Jackson County, under a place
#                   code through 2020 and a different one in 2024. They are
#                   Jackson County's voters. (Until 2026-12-31 both codes were
#                   dropped as "New York absentee votes", which showed the
#                   wrong winner in Jackson County from 2004 on.)
_FIPS_RECODES = {"46113": "46102", "51515": "51019", "2938000": "29095", "36000": "29095"}

_VOTE_COLUMNS = ["dem_votes", "rep_votes", "other_votes", "total_votes"]


def build_master_panel(returns: pd.DataFrame, demographics: pd.DataFrame) -> pd.DataFrame:
    """Join the returns panel with the demographics panel on county FIPS.

    The demographics panel's "year" column is renamed "acs_vintage": the
    election year and the survey vintage are different facts (a 2024 election
    viewed through 2023 ACS context) and must never collide in one column.
    """
    ret = returns.assign(fips=returns["fips"].replace(_FIPS_RECODES))

    # The one policy exclusion — a geography that can never join, removed
    # silently and deliberately (any OTHER unmatched code is an error, not
    # policy, and stops the build below):
    #  - Alaska (02xxx): elections are reported by legislative district,
    #    demographics by borough; no county-level crosswalk exists. Alaska
    #    is analyzed statewide, never at "county" level.
    is_alaska = ret["fips"].str.startswith("02")
    ret = ret[~is_alaska]

    # Recodes can merge two jurisdictions into one (Bedford City's votes join
    # Bedford County's for 2000-2012). Aggregate to one row per (fips, year),
    # recomputing the two-party share from the summed votes — an identity for
    # every county that was not part of a merge.
    ret = ret.groupby(["fips", "year"], as_index=False)[_VOTE_COLUMNS].sum()
    ret["dem_share_2p"] = ret["dem_votes"] / (ret["dem_votes"] + ret["rep_votes"])

    demo = demographics.rename(columns={"year": "acs_vintage"})
    panel = ret.merge(demo, on="fips", how="left")

    # Outside the policy exclusion, a county without demographics is a data
    # defect. A silent left-join NaN would propagate through every downstream
    # mean and model fit — fail here, naming the counties, so the defect is
    # diagnosable from the message alone.
    unmatched = sorted(panel.loc[panel["acs_vintage"].isna(), "fips"].unique())
    if unmatched:
        raise ValueError(f"Counties missing demographics: {unmatched}")
    # Recoding changes sort positions (46113 -> 46102 moves the county
    # earlier); re-sort so serialization and diffs stay deterministic.
    panel = panel.sort_values(["fips", "year"], ignore_index=True)

    # The wave quantity: swing_dem_2p is this election's two-party share minus
    # the same county's share in the preceding election. A county's first
    # appearance has no baseline — swing is NaN there, never zero, because
    # zero asserts "no movement", which is a real claim about the world.
    #
    # "Preceding" means the preceding PRESIDENTIAL election — year minus four,
    # the calendar's cadence — not the county's previous appearance. A county
    # absent in year t-4 must not have its t-8 share passed off as a
    # one-election baseline. (If this panel ever carries non-presidential
    # contests, this contract changes visibly, in tests first.)
    grouped = panel.groupby("fips")
    swing = panel["dem_share_2p"] - grouped["dem_share_2p"].shift(1)
    panel["swing_dem_2p"] = swing.where(grouped["year"].shift(1) == panel["year"] - 4)

    columns = [c for c in panel.columns if c not in ("swing_dem_2p",)]
    share_at = columns.index("dem_share_2p") + 1
    return panel.loc[:, [*columns[:share_at], "swing_dem_2p", *columns[share_at:]]]
