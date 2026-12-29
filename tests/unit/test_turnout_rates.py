"""Tests for the turnout-rate ingest: ballots cast out of everyone eligible.

Two sources, one shape (state x year, in percent):

- November: UF Election Lab's 1980-2022 file (Michael McDonald, CC BY 4.0).
- Midterm primaries: the first table on NCSL's "Primary Election Turnout in
  Midterms Since 2010" page. Two later tables on that page repeat the same
  states for runoffs and by primary type, and must not be read.
"""

import pandas as pd

from geofluid.ingest.turnout_rates import load_november_turnout, parse_primary_turnout


def test_november_turnout_is_a_state_by_year_table_in_percent() -> None:
    """ "46.10%" becomes 46.1. The national row (no postal code) is not a state
    and is left out. A state that did not report its ballots cast that year is
    missing (NaN), as the file's documentation says, never zero."""
    raw = pd.DataFrame(
        {
            "YEAR": ["2022", "2022", "2002"],
            "STATE_ABV": [None, "KS", "KS"],
            "VEP_TURNOUT_RATE": ["46.12%", "46.10%", None],
        }
    )

    out = load_november_turnout(raw)

    assert list(out.index) == ["KS"]
    assert out.columns.equals(pd.Index([2002, 2022]))
    assert out.loc["KS", 2022] == 46.1
    assert out.T["KS"].isna().tolist() == [True, False]


def test_primary_turnout_reads_only_the_first_table() -> None:
    """Footnote stars are dropped ("Alabama*" is Alabama), "N/A" is missing,
    and the runoff table below, where Alabama is 18.5%, does not overwrite
    the primary's 25.7%."""
    page = (
        "<table><tr><th>State</th><th>2010</th><th>2014</th></tr>"
        "<tr><td>Alabama*</td><td>25.7%</td><td>19.0%</td></tr>"
        "<tr><td><p>Louisiana**</p></td><td>N/A</td><td>N/A</td></tr></table>"
        "<table><tr><th>State</th><th>2010</th></tr>"
        "<tr><td>Alabama</td><td>18.5%</td></tr></table>"
    )

    out = parse_primary_turnout(page)

    assert out.columns.equals(pd.Index([2010, 2014]))
    assert out.T["Alabama"].tolist() == [25.7, 19.0]
    assert out.T["Louisiana"].isna().tolist() == [True, True]
