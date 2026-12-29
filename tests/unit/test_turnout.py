"""Tests for the turnout surprise: did more people vote than this state, in
this kind of year, usually sees?

Why this is here: we want to know whether a hot ballot measure brings people
out. Raw turnout cannot say. Minnesota always votes more than Texas, and 2018
beat 2014 everywhere. So each election is compared with what its own state's
habit and its own year's mood predict, both learned only from the *other*
elections.

Derivations use an exactly additive table, turnout = state + year, with no
noise. The right answer is then known by hand, and no seed is involved.
"""

import pandas as pd
import pytest

from geofluid.turnout import turnout_surprise


def _additive() -> pd.DataFrame:
    """States A, B, C with habits 40, 50, 60; years with moods 0, +5, -3."""
    return pd.DataFrame(
        {2010: [40.0, 50.0, 60.0], 2014: [45.0, 55.0, 65.0], 2018: [37.0, 47.0, 57.0]},
        index=list("ABC"),
    )


def test_surprise_is_turnout_above_what_state_and_year_predict() -> None:
    """B in 2014 should be 50 + 5 = 55. Give it 65 and hide that election
    from the fit: the other eight still determine every habit and mood
    exactly, so B's 2014 surprise is 65 - 55 = 10 and every other
    election's is 0. If the 65 were allowed into the fit it would drag its
    own prediction up and shrink its own surprise."""
    turnout = _additive()
    turnout.loc["B", 2014] = 65.0

    out = turnout_surprise(turnout, hot=[("B", 2014)])

    expected = pd.DataFrame(0.0, index=turnout.index, columns=turnout.columns)
    expected.loc["B", 2014] = 10.0
    pd.testing.assert_frame_equal(out, expected, atol=1e-9)


def test_an_ordinary_election_is_also_judged_by_the_others_alone() -> None:
    """The hot elections are compared with ordinary ones, so both must be
    measured with the same ruler. A in 2010 gets 49 instead of 40, and nothing
    is marked hot. Judged by the other eight, which are exact, its surprise is
    49 - 40 = 9. Judged by a fit that includes itself it would look like only
    9 x (1 - 5/9) = 4, and every placebo would seem calmer than it was."""
    turnout = _additive()
    turnout.loc["A", 2010] = 49.0

    out = turnout_surprise(turnout, hot=[])

    assert out.loc["A", 2010] == pytest.approx(9.0)


def test_a_missing_election_stays_missing_and_does_not_disturb_the_rest() -> None:
    """Before 2010 some states did not report ballots cast. Drop C in 2018
    from the exact table: the others still determine everything, so every
    known election's surprise is 0 and the unknown one is NaN, never 0."""
    turnout = _additive()
    turnout.loc["C", 2018] = float("nan")

    out = turnout_surprise(turnout, hot=[])

    assert out.isna().sum().sum() == 1
    assert out[2018].isna().tolist() == [False, False, True]
    assert out.fillna(0.0).abs().to_numpy().max() == pytest.approx(0.0, abs=1e-9)


def test_a_state_with_no_ordinary_election_has_no_surprise() -> None:
    """If every one of A's elections is hot, nothing tells us A's habit. The
    solver would still return a number (it silently assumes a habit of about
    zero), so A must come out as NaN. B and C are unaffected."""
    turnout = _additive()

    out = turnout_surprise(turnout, hot=[("A", 2010), ("A", 2014), ("A", 2018)])

    assert out.T["A"].isna().tolist() == [True, True, True]
    assert out.loc[["B", "C"]].abs().to_numpy().max() == pytest.approx(0.0, abs=1e-9)


def test_a_state_seen_only_once_has_no_surprise() -> None:
    """D reported a single election, 2010. Its habit can only be read from
    that same election, so left out of its own fit there is nothing to expect:
    NaN. Without a guard the arithmetic divides a rounding error by zero, and
    with everyday numbers like 25.7 it comes out infinite. The other states'
    zeros are unaffected."""
    turnout = pd.concat([_additive() + 0.1, pd.DataFrame({2010: [25.7]}, index=["D"])])

    out = turnout_surprise(turnout, hot=[])

    assert out.T["D"].isna().tolist() == [True, True, True]
    assert out.loc[["A", "B", "C"]].abs().to_numpy().max() == pytest.approx(0.0, abs=1e-9)


def test_real_sized_tables_with_gaps_keep_every_surprise() -> None:
    """On the real November table every surprise once came out as NaN. State
    and year columns overlap by design (each set adds up to the same total),
    so one quantity in the fit is exactly zero; computed, it is a rounding
    crumb, and at real table sizes the crumb was taken for a number.

    Exact additive tables, 21 states by 6 years, with the first g states
    missing the first year (as before 2010) and one hot election: every
    known election must have a surprise, and it must be 0. Which g fails
    depends on the machine's rounding, so all of them are tried."""
    years = [2000 + 4 * k for k in range(6)]
    for gaps in range(18):
        turnout = pd.DataFrame(
            [[30.0 + s + 2.0 * k for k in range(6)] for s in range(21)],
            index=[f"S{s:02d}" for s in range(21)],
            columns=years,
        )
        turnout.iloc[:gaps, 0] = float("nan")
        for hot_state in ("S00", "S10", "S20"):
            out = turnout_surprise(turnout, hot=[(hot_state, 2020)])

            assert out.notna().equals(turnout.notna())
            assert out.abs().max(axis=None) == pytest.approx(0.0, abs=1e-8)


def test_a_hot_election_that_is_not_in_the_table_stops_the_run() -> None:
    """A misspelled state or a year outside the table would otherwise be
    skipped, and the analysis would describe fewer elections than it names."""
    with pytest.raises(ValueError, match="ZZ"):
        turnout_surprise(_additive(), hot=[("ZZ", 2014)])


def test_a_known_cause_is_taken_out_before_the_surprise_is_read() -> None:
    """A close Senate race adds exactly 4 points wherever there is one: A in
    2010, C in 2014 and B in 2018. B's 2018 election is also hot, and the hot
    measure adds 3 more. Without telling the fit about the races, B would look
    like a surprise of about 7. Told, it learns the 4 from the two ordinary
    races and leaves exactly 3 for the measure; every other election is 0."""
    race = pd.DataFrame(
        {2010: [1.0, 0.0, 0.0], 2014: [0.0, 0.0, 1.0], 2018: [0.0, 1.0, 0.0]}, index=list("ABC")
    )
    measure = pd.DataFrame(0.0, index=race.index, columns=race.columns)
    measure.loc["B", 2018] = 3.0
    turnout = _additive() + 4.0 * race + measure

    out = turnout_surprise(turnout, hot=[("B", 2018)], controls=[race])

    expected = pd.DataFrame(0.0, index=turnout.index, columns=turnout.columns)
    expected.loc["B", 2018] = 3.0
    pd.testing.assert_frame_equal(out, expected, atol=1e-9)


def test_a_control_with_a_gap_stops_the_run_and_names_it() -> None:
    """If we do not know whether B had a Senate race in 2014, the fit cannot
    use that election honestly. A blank would turn the whole answer into NaN
    or, worse, be read as "no race". The error names the election."""
    race = pd.DataFrame(0.0, index=list("ABC"), columns=[2010, 2014, 2018])
    race.loc["B", 2014] = float("nan")

    with pytest.raises(ValueError, match=r"B.*2014"):
        turnout_surprise(_additive(), hot=[], controls=[race])
