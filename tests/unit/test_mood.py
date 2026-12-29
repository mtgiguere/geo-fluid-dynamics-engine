"""Tests for `geofluid.ingest.mood`: the national mood, as it could be read before a vote."""

import pandas as pd
import pytest

from geofluid.ingest.mood import generic_ballot, special_election_index


def _polls(rows: list[tuple[int, str, str, int, str | None, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        rows,
        columns=[
            "cycle",
            "type_simple",
            "pollster",
            "time_to_election",
            "partisan",
            "cand1_pct",
            "cand2_pct",
        ],
    )


def test_generic_ballot_averages_pollsters_not_polls() -> None:
    """2018: Ann polled three times (D+10, D+10, D+4: her average is +8), Bob
    once (D+2). One voice each: (8 + 2) / 2 = 5. Averaging the four polls
    would give 6.5 and let the busiest pollster decide. A governor's poll in
    the same file is not a reading of the national mood."""
    raw = _polls(
        [
            (2018, "House-G-US", "Ann", 5, None, 50.0, 40.0),
            (2018, "House-G-US", "Ann", 9, None, 50.0, 40.0),
            (2018, "House-G-US", "Ann", 20, None, 47.0, 43.0),
            (2018, "House-G-US", "Bob", 3, None, 46.0, 44.0),
            (2018, "Gov-G", "Cal", 3, None, 70.0, 10.0),
        ]
    )

    assert generic_ballot(raw, days=21).to_dict() == {2018: pytest.approx(5.0)}


def test_generic_ballot_uses_only_late_independent_polls() -> None:
    """With 21 days: the poll from day 21 counts (D+6), the one from day 22
    does not, and neither does one paid for by a party. Including them would
    give (6 + 0 + 30) / 3 = 12."""
    raw = _polls(
        [
            (2010, "House-G-US", "Ann", 21, None, 48.0, 42.0),
            (2010, "House-G-US", "Bob", 22, None, 45.0, 45.0),
            (2010, "House-G-US", "Cal", 2, "DEM", 60.0, 30.0),
        ]
    )

    assert generic_ballot(raw, days=21).to_dict() == {2010: pytest.approx(6.0)}


def test_special_election_index_takes_the_two_year_values() -> None:
    """The sheet prints two tables side by side: two-year values on the left,
    one-year values on the right, with a blank left half in odd years. Real
    rows for 2017 to 2020: only the left value of 2018 and 2020 is wanted."""
    raw = pd.DataFrame(
        [
            [None, None, None, None, None, "2017", "141", "50", "12.0"],
            ["2018", "276", "96", "10.9", None, "2018", "135", "46", "9.7"],
            [None, None, None, None, None, "2019", "93", "38", "1.7"],
            ["2020", "178", "65", "5.1", None, "2020", "85", "27", "8.9"],
        ]
    )

    assert special_election_index(raw).to_dict() == {2018: 10.9, 2020: 5.1}
