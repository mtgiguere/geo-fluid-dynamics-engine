"""Tests for `geofluid.pendulum`: does the national mood move ballot measures?"""

import pandas as pd
import pytest

from geofluid.pendulum import forecast_left_out, mood_slope, repeat_slope

MOOD = pd.Series({2006: 10.0, 2010: -6.0, 2014: -2.0, 2018: 8.0})


def _measures(per_mood_point: float) -> pd.DataFrame:
    """Measures that obey the rule exactly: labor starts at 55 and cannabis at
    45 in 2010; labor gains 0.5 a year and cannabis 1.0; each point of state
    lean adds 0.3; a progressive "yes" adds 2; each point of mood adds
    `per_mood_point`."""
    rows = []
    for year, mood in MOOD.items():
        for topic, start, trend in (("labor", 55.0, 0.5), ("cannabis", 45.0, 1.0)):
            for lean, yes in ((-10.0, 1.0), (4.0, 0.0), (12.0, 1.0)):
                share = start + trend * (int(str(year)) - 2010) + 0.3 * lean + 2.0 * yes
                rows.append((year, topic, lean, yes, share + per_mood_point * mood))
    return pd.DataFrame(rows, columns=["year", "topic", "lean", "yes_side", "share"])


def test_mood_slope_finds_the_points_per_point_of_mood() -> None:
    """Everything else in the made-up measures is explained exactly, so the
    fit must return the 0.4 points per point of mood that was put in."""
    assert mood_slope(_measures(0.4), MOOD) == pytest.approx(0.4)


def test_each_election_is_forecast_from_the_others_only() -> None:
    """Measures that obey the rule exactly are forecast exactly, mood
    included. Then 2018 is spoiled by adding 9 points to its results: a
    forecast made without looking at 2018 cannot notice, so its forecasts
    stay where they were."""
    clean = _measures(0.4)
    spoiled = clean.copy()
    spoiled["share"] += 9.0 * (spoiled["year"] == 2018)

    before = forecast_left_out(clean, MOOD)
    after = forecast_left_out(spoiled, MOOD)

    assert before.tolist() == pytest.approx(clean["share"].tolist())
    in_2018 = clean["year"] == 2018
    assert after[in_2018].tolist() == pytest.approx(before[in_2018].tolist())


def test_without_a_mood_the_forecast_ignores_it() -> None:
    """The same forecast with no mood, for comparison. When mood truly has no
    effect it is exact; when it has, it must miss."""
    calm, moved = _measures(0.0), _measures(0.4)

    assert forecast_left_out(calm).tolist() == pytest.approx(calm["share"].tolist())
    assert (forecast_left_out(moved) - moved["share"]).abs().mean() > 1.0


def test_repeat_slope_compares_each_question_only_with_itself() -> None:
    """Two questions, each asked in three years. Labor in Ohio: 60 + 0.5 a
    year + 0.4 per point of mood. Cannabis in Utah: 30 + 1.0 a year + 0.4 per
    point. Their levels are 30 points apart, and a third question asked only
    once, at 99, has nothing to be compared with. The answer is 0.4."""
    rows = [
        (series, topic, year, level + trend * (year - 2010) + 0.4 * MOOD[year])
        for series, topic, level, trend in (
            ("oh_wage", "labor", 60.0, 0.5),
            ("ut_cannabis", "cannabis", 30.0, 1.0),
        )
        for year in (2006, 2010, 2018)
    ]
    rows.append(("wy_wage", "labor", 2014, 99.0))
    measures = pd.DataFrame(rows, columns=["series", "topic", "year", "share"])

    assert repeat_slope(measures, MOOD) == pytest.approx(0.4)


def test_a_topic_seen_in_no_other_election_has_no_forecast() -> None:
    """Housing appears only in 2018. With 2018 set aside nothing says what
    housing's normal level is, and the solver used to make one up. The honest
    answer is a blank; the other topics keep their forecasts."""
    measures = _measures(0.0)
    housing = measures[(measures["year"] == 2018) & (measures["topic"] == "labor")]
    measures = pd.concat([measures, housing.assign(topic="housing")], ignore_index=True)

    forecast = forecast_left_out(measures)

    assert list(forecast.isna()) == list(measures["topic"] == "housing")
