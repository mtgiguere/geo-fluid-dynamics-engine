"""Tests for the county-to-county flow loaders: the roads an idea might travel.

Counties that touch are one kind of road. The daily drive to work and the
household move are two others, and they can connect counties that share no
border. Two public files record them: the Census Bureau's commuting table
(ACS 2016-2020, `table1.xlsx`) and the IRS county-to-county migration file
(tax years 2022-2023, `countyinflow2223.csv`). Both load into one shape, a row
per ordered pair of counties with the size of the flow between them. This file
is the contract for that shape.
"""

import pandas as pd

from geofluid.ingest.county_flows import load_commuting_flows, load_migration_flows

FLOW_COLUMNS = ["from_fips", "to_fips", "flow"]

# The commuting table repeats its residence headings for the workplace; pandas
# marks the second set with ".1" when the sheet is read with header=7.
_COMMUTING_COLUMNS = [
    "State FIPS Code",
    "County FIPS Code",
    "State FIPS Code.1",
    "County FIPS Code.1",
    "Workers in Commuting Flow",
]


def _commuting(rows: list[tuple[str | None, ...]]) -> pd.DataFrame:
    """A raw commuting sheet, all text, as read with dtype=str."""
    return pd.DataFrame(rows, columns=_COMMUTING_COLUMNS, dtype="str")


def test_a_commuting_row_becomes_a_home_to_work_flow() -> None:
    """The file writes the home state with two digits ("01") and the workplace
    state with three ("001"). Both must come out as the usual five-digit
    county code. Autauga County, Alabama (01001) sends 7,000 workers to
    Montgomery County (01101)."""
    flows = load_commuting_flows(_commuting([("01", "001", "001", "101", "7000")]))

    assert list(flows.columns) == FLOW_COLUMNS
    assert flows.to_dict("records") == [{"from_fips": "01001", "to_fips": "01101", "flow": 7000}]


def test_rows_that_join_no_two_counties_are_left_out() -> None:
    """Four kinds of row in the real sheet are not a road between two US
    counties:
      - working in the home county (01001 to 01001), the largest row for most
        counties: it connects a county to nobody;
      - working abroad: Canada is workplace state "301" with no county. Cut to
        two digits it would read "01", Alabama, so it must go before that;
      - Puerto Rico ("072"), which has no counties on our map;
      - the footnotes under the table, text in the first column only.
    Only the 01001 to 01101 row is left."""
    raw = _commuting(
        [
            ("01", "001", "001", "001", "8671"),
            ("01", "001", "001", "101", "7000"),
            ("01", "001", "301", None, "26"),
            ("01", "001", "072", "127", "5"),
            ("Source: U.S. Census Bureau", None, None, None, None),
        ]
    )

    flows = load_commuting_flows(raw)

    assert flows.to_dict("records") == [{"from_fips": "01001", "to_fips": "01101", "flow": 7000}]


def _migration(rows: list[tuple[str, ...]]) -> pd.DataFrame:
    """A raw IRS inflow file, all text. `y2` is the county moved INTO, `y1` the
    county moved FROM; `n1` is the number of tax returns, close to households."""
    columns = ["y2_statefips", "y2_countyfips", "y1_statefips", "y1_countyfips", "n1"]
    return pd.DataFrame(rows, columns=columns, dtype="str")


def test_a_migration_row_becomes_a_flow_of_households_and_subtotals_are_left_out() -> None:
    """The IRS file lists, for each county, where its new households came from.
    443 households moved from Elmore County (01051) to Autauga (01001).

    The same county also has rows that are not a road between two counties:
      - "96", "97", "98": totals over all origins (adding these to the detail
        would count every household twice);
      - "58", "59", "57": small flows lumped together ("other flows");
      - 01001 to 01001: households that did not move.
    One row is left, from 01051 to 01001."""
    raw = _migration(
        [
            ("01", "001", "96", "000", "2148"),
            ("01", "001", "97", "001", "1357"),
            ("01", "001", "98", "000", "28"),
            ("01", "001", "01", "001", "20045"),
            ("01", "001", "01", "051", "443"),
            ("01", "001", "58", "000", "235"),
            ("01", "001", "59", "001", "-1"),
            ("01", "001", "57", "009", "12"),
        ]
    )

    flows = load_migration_flows(raw)

    assert list(flows.columns) == FLOW_COLUMNS
    assert flows.to_dict("records") == [{"from_fips": "01051", "to_fips": "01001", "flow": 443}]


def test_a_home_off_the_map_is_left_out_too() -> None:
    """Found on the real file: the workplace was checked, the home was not. A
    few Puerto Rico residents (home state "72") report a job on the mainland,
    and those rows named a home county the map does not have. Nothing is
    left."""
    flows = load_commuting_flows(_commuting([("72", "127", "012", "095", "40")]))

    assert list(flows.columns) == FLOW_COLUMNS
    assert flows.to_dict("records") == []
