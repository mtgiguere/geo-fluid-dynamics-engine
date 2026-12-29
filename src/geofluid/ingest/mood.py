"""The national mood, from numbers that existed before election day.

Positive always means toward Democrats.

Sources: FiveThirtyEight, *pollster-ratings/raw_polls.csv* (CC BY 4.0); Daniel
Donner, *Special Elections Index* (Daily Kos Elections).
"""

import pandas as pd


def generic_ballot(raw: pd.DataFrame, days: int) -> pd.Series:
    """Lead in "which party would you vote for in Congress?", by election year.

    Independent polls from the last `days` days, one average per pollster.
    """
    late = raw["time_to_election"] <= days
    independent = raw["partisan"].isna()
    polls = raw[(raw["type_simple"] == "House-G-US") & late & independent]
    lead = (polls["cand1_pct"] - polls["cand2_pct"]).rename("lead")
    by_pollster = lead.groupby([polls["cycle"], polls["pollster"]]).mean()
    return by_pollster.groupby("cycle").mean()


def special_election_index(raw: pd.DataFrame) -> pd.Series:
    """Two-year special-election swing by election year (first and fourth column)."""
    rows = raw[raw.iloc[:, 0].notna()]
    years = rows.iloc[:, 0].astype(int)
    return pd.Series(rows.iloc[:, 3].astype(float).to_numpy(), index=years.to_numpy())
