"""Tests for `geofluid.ingest.major_races`: how close was the big race on the ballot?

Numbers are made up unless a test says otherwise; the layouts copy the real files.
"""

import pandas as pd
import pytest

from geofluid.ingest.major_races import parse_close_governors, senate_margins


def _senate(rows: list[tuple[int, str, str, str, str, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        rows, columns=["year", "state_po", "special", "stage", "candidate", "candidatevotes"]
    )


def test_senate_margin_is_the_gap_between_the_top_two_in_points() -> None:
    """Kansas 2022: 600 v 350 v 50 of 1,000 votes, so 60% - 35% = 25 points.
    Ohio 2018: 52 v 48, so 4. Kansas had no race in 2018: missing, not zero."""
    raw = _senate(
        [
            (2022, "KS", "False", "GEN", "ANN", 600.0),
            (2022, "KS", "False", "GEN", "BOB", 350.0),
            (2022, "KS", "False", "GEN", "CAL", 50.0),
            (2018, "OH", "False", "gen", "DEE", 52.0),
            (2018, "OH", "False", "gen", "ELI", 48.0),
        ]
    )

    out = senate_margins(raw)

    assert out[2022]["KS"] == pytest.approx(25.0)
    assert out[2018]["OH"] == pytest.approx(4.0)
    assert out.isna().sum().sum() == 2


def test_only_the_november_vote_counts() -> None:
    """Georgia 2022 lists November and the December runoff. November: 50 v 48
    of 100 with 2 for a third candidate, 2 points. Adding the runoff (80 v 20)
    would make it 130 v 68 of 200, 31 points."""
    raw = _senate(
        [
            (2022, "GA", "False", "GEN", "ANN", 50.0),
            (2022, "GA", "False", "GEN", "BOB", 48.0),
            (2022, "GA", "False", "GEN", "CAL", 2.0),
            (2022, "GA", "False", "GEN RUNOFF", "ANN", 80.0),
            (2022, "GA", "False", "GEN RUNOFF", "BOB", 20.0),
        ]
    )

    assert senate_margins(raw)[2022]["GA"] == pytest.approx(2.0)


def test_blank_ballots_are_not_votes() -> None:
    """New York counts blank ballots in its total. Real 1998 votes, each
    candidate's party lines added up: 2,551,065 v 2,058,988, with 60,752 for
    others and 319,072 blanks. Over votes cast for someone the gap is
    492,077 / 4,670,805 = 10.535 points. With the blanks in the total it
    would be 9.861 and the race would wrongly pass for one under 10."""
    raw = _senate(
        [
            (1998, "NY", "False", "gen", "SCHUMER", 2551065.0),
            (1998, "NY", "False", "gen", "DAMATO", 2058988.0),
            (1998, "NY", "False", "gen", "OTHERS", 60752.0),
            (1998, "NY", "False", "gen", "BLANK VOTE/SCATTERING", 319072.0),
        ]
    )

    assert senate_margins(raw)[1998]["NY"] == pytest.approx(10.535, abs=0.001)


def test_an_unopposed_senator_still_had_a_race() -> None:
    """South Dakota 2010: one name on the ballot. Nobody else got a vote, so
    the gap is 100 points. Missing would say there was no Senate race."""
    raw = _senate([(2010, "SD", "False", "gen", "JOHN THUNE", 227947.0)])

    assert senate_margins(raw)[2010]["SD"] == pytest.approx(100.0)


def test_two_senate_races_on_one_ballot_give_the_closer_one() -> None:
    """A special election beside the regular one, as in New York 2010.
    Regular: 70 v 30, 40 points. Special: 55 v 45, 10 points. The closer race
    is the one that could draw a crowd, so 10. Pooled, they would give
    70 v 55 of 200, or 7.5: a race that never happened."""
    raw = _senate(
        [
            (2010, "NY", "False", "gen", "ANN", 70.0),
            (2010, "NY", "False", "gen", "BOB", 30.0),
            (2010, "NY", "True", "gen", "CAL", 55.0),
            (2010, "NY", "True", "gen", "DEE", 45.0),
        ]
    )

    assert senate_margins(raw)[2010]["NY"] == pytest.approx(10.0)


def test_close_governor_races_are_read_from_the_list_of_closest_races() -> None:
    """The section is a few ordered lists of "State, margin%" items. The text
    around it has the same shape ("Ohio, 12.0%") and must not be read."""
    page = """
    <ol><li>Ohio, 12.0%</li></ol>
    <h2 id="Closest_races">Closest races</h2>
    <p>States where the margin of victory was under 1%:</p>
    <ol><li id="a"><b><span style="color:red;">Colorado, 0.6%</span></b></li></ol>
    <p>States where the margin of victory was under 10%:</p>
    <ol><li><b><span>South Carolina, 8.0%</span></b></li>
    <li><b><span>New York, 6.40%</span></b></li></ol>
    <h2 id="Alabama">Alabama</h2><ol><li>Alabama, 3.0%</li></ol>
    """

    out = parse_close_governors(page)

    assert out.to_dict() == {"Colorado": 0.6, "South Carolina": 8.0, "New York": 6.4}
