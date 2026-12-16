"""Ingest county-to-county flows: the roads an idea might travel.

Touching is one way counties are connected. People also carry ideas along the
daily drive to work and when a household moves, and those ties can join
counties that share no border. Each loader here turns one public file into the
same table: a row per ordered pair of counties with the size of the flow.
`geofluid.spatial.weights.flow_adjacency` turns that table into a neighbour map.
"""

import pandas as pd

FLOW_COLUMNS = ["from_fips", "to_fips", "flow"]

# The highest state code on our map (Wyoming). Above it both files put
# territories, other countries and subtotals.
_LAST_STATE = "56"


def load_commuting_flows(raw: pd.DataFrame) -> pd.DataFrame:
    """Workers by county of home and county of work.

    `raw` is the Census Bureau's ACS commuting table read as text:
    `pd.read_excel("table1.xlsx", header=7, dtype=str)`.
    """
    # The workplace state is written with three digits ("001"). Canada is
    # "301", so the comparison is made on all three: cut to two first, a job in
    # Canada would become a job in Alabama. Footnote rows have no workplace
    # state, and a missing value compares as False, so they go too.
    on_the_map = (raw["State FIPS Code.1"] <= "0" + _LAST_STATE) & (
        raw["State FIPS Code"] <= _LAST_STATE
    )
    raw = raw[on_the_map]
    flows = pd.DataFrame(
        {
            "from_fips": raw["State FIPS Code"] + raw["County FIPS Code"],
            "to_fips": raw["State FIPS Code.1"].str[-2:] + raw["County FIPS Code.1"],
            "flow": raw["Workers in Commuting Flow"].astype(int),
        }
    )
    # Someone who works in their home county connects it to nobody.
    flows = flows[flows["from_fips"] != flows["to_fips"]]
    return flows.loc[:, FLOW_COLUMNS]


def load_migration_flows(raw: pd.DataFrame) -> pd.DataFrame:
    """Households by the county they left and the county they moved to.

    `raw` is the IRS county INFLOW file read as text:
    `pd.read_csv("countyinflow2223.csv", dtype=str, encoding="latin-1")`. Tax
    returns (`n1`) stand in for households. The IRS names a pair of counties
    only when enough households moved between them; smaller flows are lumped
    into "other", so a missing pair is a weak tie, not a missing one.
    """
    # Origin codes above the last state are subtotals and lumped small flows.
    raw = raw[raw["y1_statefips"] <= _LAST_STATE]
    flows = pd.DataFrame(
        {
            "from_fips": raw["y1_statefips"] + raw["y1_countyfips"],
            "to_fips": raw["y2_statefips"] + raw["y2_countyfips"],
            "flow": raw["n1"].astype(int),
        }
    )
    # "Non-migrants": households that stayed where they were.
    flows = flows[flows["from_fips"] != flows["to_fips"]]
    return flows.loc[:, FLOW_COLUMNS]
