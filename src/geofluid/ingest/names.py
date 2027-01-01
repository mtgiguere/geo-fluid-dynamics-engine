"""Ingest the Social Security Administration's baby names by state.

Every name given to 5 or more babies of one sex in one state in one year,
1910-2025 (namesbystate.zip, public domain). Each new name is a wave that
millions of parents carry from state to state, a mass behaviour beside the
state laws (`geofluid.ingest.spid`) that a few hundred legislators carry.
The output keys the state by its two-digit FIPS code so it joins the county
and state data.
"""

import pandas as pd

from geofluid.ingest.solar import _STATE_POSTAL

# The state files have no header; these are the fields of each line.
RAW_NAME_COLUMNS = ["state", "sex", "year", "name", "births"]
NAME_COLUMNS = ["name", "sex", "state_fips", "year", "births"]

# Postal code -> FIPS, the inverse of the solar ingest's table (reference
# data kept in one place, not copied).
_POSTAL_FIPS = {postal: fips for fips, postal in _STATE_POSTAL.items()}


def load_state_names(raw: pd.DataFrame) -> pd.DataFrame:
    """Transform the raw state-file lines into canonical name counts."""
    out = raw.assign(state_fips=raw["state"].map(_POSTAL_FIPS))
    # A code with no FIPS (a territory, a typo) would become a blank state
    # and silently drop out of every neighbour count.
    unknown = sorted(set(out.loc[out["state_fips"].isna(), "state"]))
    if unknown:
        raise ValueError(f"SSA state codes with no FIPS code: {unknown}")
    return out.loc[:, NAME_COLUMNS]


# A name is a wave we can watch arrive only if the record opens before it does:
# in the first five years it must be under 2% of what it later becomes, and its
# peak must come after the record has had time to show the climb.
_OPENING_YEARS = (1910, 1914)
_RARE = 0.02
_PEAK_FROM = 1925


def name_takeoffs(names: pd.DataFrame, peak_share: float, bar: float) -> pd.DataFrame:
    """When each new name took off in each state.

    `names` is `load_state_names` output. A name (and sex) counts as a wave if it
    was rare when the record opens, peaked in 1925 or later, and at its national
    peak was given to at least `peak_share` of babies of its sex. It takes off in
    a state the first year it reaches `bar` of that national peak share there.
    One row per wave and state; a state that never gets there has no row.
    """
    # Every share is out of babies of ONE sex. Out of all babies it would be
    # about half as large, and half the names would miss the peak requirement.
    born = names.groupby(["sex", "year"])["births"].sum()
    national = names.groupby(["name", "sex", "year"])["births"].sum()
    share = (national / born).rename("share").reset_index()
    peak = share.loc[share.groupby(["name", "sex"])["share"].idxmax()].set_index(["name", "sex"])

    opening = names[names["year"].between(*_OPENING_YEARS)]
    at_opening = (
        opening.groupby(["name", "sex"])["births"].sum() / opening.groupby("sex")["births"].sum()
    ).reindex(peak.index, fill_value=0.0)
    waves = peak[
        (peak["share"] >= peak_share)
        & (peak["year"] >= _PEAK_FROM)
        & (at_opening < _RARE * peak["share"])
    ]

    in_state = names.assign(
        born=names.groupby(["state_fips", "sex", "year"])["births"].transform("sum")
    ).merge(waves["share"].rename("peak").reset_index(), on=["name", "sex"])
    reached = in_state[in_state["births"] / in_state["born"] >= bar * in_state["peak"]]
    first = reached.groupby(["name", "sex", "state_fips"])["year"].min().reset_index()
    return pd.DataFrame(
        {
            "wave": first["name"] + " " + first["sex"],
            "fips": first["state_fips"],
            "takeoff": pd.to_datetime(first["year"].astype(str) + "-01-01"),
        }
    )
