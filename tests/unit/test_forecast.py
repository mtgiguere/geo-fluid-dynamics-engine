"""Tests for the method comparison: forecasting a county's vote on a new measure.

Every method here builds the same thing, a county pattern on the logit scale:
a partisan slope times the county's partisanship, plus a shrunk share of the
county's past surprises (how far it ran ahead of, or behind, its partisan
peers). The methods differ only in which past measures they learn from and
how much weight each gets. The statewide level is graded separately, so a
pattern needs no intercept.
"""

import numpy as np
import pandas as pd
import pytest

from geofluid.forecast import (
    MeasureInfo,
    blend_pattern,
    partisan_fit,
    similarity_weights,
    single_analog_weights,
    surprise_trend,
)


def _logit(p: "pd.Series[float]") -> "pd.Series[float]":
    return pd.Series(np.log(p / (1 - p)), index=p.index)


def _share(z: "pd.Series[float]") -> "pd.Series[float]":
    return pd.Series(1 / (1 + np.exp(-z)), index=z.index)


def test_partisan_fit_recovers_a_noise_free_line() -> None:
    """Derivation: partisanship 0.3, 0.5, 0.7 is logit -0.847, 0, +0.847.
    Build the measure exactly on the line logit(share) = 0.2 + 1.5 * that,
    with nothing else. The fit must hand back slope 1.5, intercept 0.2, and
    no county surprises at all."""
    partisan = pd.Series([0.3, 0.5, 0.7], index=["A", "B", "C"])
    share = _share(0.2 + 1.5 * _logit(partisan))

    slope, intercept, surprise = partisan_fit(share, partisan)

    assert slope == pytest.approx(1.5)
    assert intercept == pytest.approx(0.2)
    assert np.allclose(surprise.to_numpy(), 0.0)


def test_blend_pattern_mixes_slopes_and_shrunk_surprises_by_weight() -> None:
    """Derivation: two past measures with slopes 1 and 2, weighted 3 to 1,
    so the mixed slope is (3*1 + 1*2) / 4 = 1.25 (weights need not sum to 1).
    County A's surprises are 0.4 and 0, mixing to 0.3; B's are 0 and 0.8,
    mixing to 0.2. Half of each is kept (k = 0.5): A 0.15, B 0.10.
    A's partisanship is 0.5 (logit 0) and B's is logit 1, so
    A = 1.25 * 0 + 0.15 = 0.15 and B = 1.25 * 1 + 0.10 = 1.35."""
    partisan = _share(pd.Series([0.0, 1.0], index=["A", "B"]))
    slopes = pd.Series({"m1": 1.0, "m2": 2.0})
    surprises = pd.DataFrame({"m1": [0.4, 0.0], "m2": [0.0, 0.8]}, index=["A", "B"])
    weights = pd.Series({"m1": 3.0, "m2": 1.0})

    pattern = blend_pattern(partisan, slopes, surprises, weights, k=0.5)

    assert pattern["A"] == pytest.approx(0.15)
    assert pattern["B"] == pytest.approx(1.35)


TARGET = MeasureInfo(topic="gambling", electorate="presidential", year=2024)
PAST = {
    "a": MeasureInfo(topic="gambling", electorate="midterm", year=2018),
    "b": MeasureInfo(topic="tax", electorate="presidential", year=2020),
    "c": MeasureInfo(topic="labor", electorate="midterm", year=2022),
}


def test_similarity_weights_count_topic_twice_and_electorate_once() -> None:
    """Derivation: weight = 1 + 2 if the topic matches + 1 if the electorate
    matches (the rule frozen in the research log, 2026-12-18). a shares the
    topic: 1 + 2 = 3. b shares the electorate: 1 + 1 = 2. c shares
    neither: 1. Every past measure keeps some weight."""
    weights = similarity_weights(TARGET, PAST)

    assert weights.to_dict() == {"a": 3.0, "b": 2.0, "c": 1.0}


def test_single_analog_puts_all_the_weight_on_the_most_similar_measure() -> None:
    """Derivation: the similarity scores are a 3, b 2, c 1 (test above), so
    the single analog is a, with weight 1, and the others get 0."""
    weights = single_analog_weights(TARGET, PAST)

    assert weights.to_dict() == {"a": 1.0, "b": 0.0, "c": 0.0}


def test_single_analog_breaks_a_tie_with_the_most_recent_measure() -> None:
    """Derivation: d, from 2022, scores 3 like a (2018): same topic, other
    electorate. A tie goes to the more recent vote, so d gets the weight."""
    past = {**PAST, "d": MeasureInfo(topic="gambling", electorate="midterm", year=2022)}

    weights = single_analog_weights(TARGET, past)

    assert weights.to_dict() == {"a": 0.0, "b": 0.0, "c": 0.0, "d": 1.0}


def test_surprise_trend_carries_each_county_line_forward_damped() -> None:
    """Derivation: county A's surprises are 0.1, 0.2, 0.3 in 2018, 2020 and
    2022: a line through 0.2 at 2020 rising 0.05 a year. Carried to 2024
    (4 years past the middle) at full slope it reaches 0.2 + 0.05 * 4 = 0.4;
    damped to half the slope, 0.2 + 0.1 = 0.3. County B is 0.5 every time,
    so it stays 0.5 either way."""
    surprises = pd.DataFrame(
        {"m18": [0.1, 0.5], "m20": [0.2, 0.5], "m22": [0.3, 0.5]}, index=["A", "B"]
    )
    years = pd.Series({"m18": 2018.0, "m20": 2020.0, "m22": 2022.0})

    damped = surprise_trend(surprises, years, target_year=2024, damping=0.5)

    assert damped["A"] == pytest.approx(0.3)
    assert damped["B"] == pytest.approx(0.5)


def test_blending_stops_on_a_county_missing_a_measure_it_leans_on() -> None:
    """County B has no surprise on m2, which carries half the weight. The blank
    was added in as zero, "no surprise", halving what m1 says about B. A
    measure with no weight may be blank: it teaches nothing."""
    partisan = pd.Series({"A": 0.5, "B": 0.5})
    slopes = pd.Series({"m1": 1.0, "m2": 1.0})
    surprises = pd.DataFrame({"m1": [0.4, 0.4], "m2": [0.0, float("nan")]}, index=["A", "B"])

    with pytest.raises(ValueError, match="B"):
        blend_pattern(partisan, slopes, surprises, pd.Series({"m1": 1.0, "m2": 1.0}), k=1.0)

    only_m1 = blend_pattern(partisan, slopes, surprises, pd.Series({"m1": 1.0, "m2": 0.0}), k=1.0)
    assert list(only_m1) == [0.4, 0.4]


def test_a_trendline_stops_on_a_county_missing_a_year() -> None:
    """B's line would be drawn through two years but divided by three years of
    spread, so its slope would come out too flat."""
    surprises = pd.DataFrame(
        {"m1": [0.1, float("nan")], "m2": [0.2, 0.2], "m3": [0.3, 0.3]}, index=["A", "B"]
    )
    years = pd.Series({"m1": 2018.0, "m2": 2020.0, "m3": 2022.0})

    with pytest.raises(ValueError, match="B"):
        surprise_trend(surprises, years, target_year=2024, damping=1.0)
