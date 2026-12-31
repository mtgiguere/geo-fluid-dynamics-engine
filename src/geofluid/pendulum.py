"""The pendulum: does the national mood carry ballot measures with it?

A measure's result is explained first by things that have nothing to do with
this year's mood: its topic, that topic's own trend over the years, how the
state leans, and whether the progressive side was "yes" (people who are unsure
tend to vote no). What the mood explains on top of that is the pendulum.

Measures come as a table with `year`, `topic`, `lean`, `yes_side` (1 or 0) and
`share` (progressive share, percent). Mood is a series by year.
"""

import numpy as np
import pandas as pd


def _design(measures: pd.DataFrame) -> np.ndarray:
    topic = pd.get_dummies(measures["topic"], dtype=float)
    # Years counted from 2010 so that the numbers stay small.
    trend = topic.mul(measures["year"] - 2010, axis=0)
    return np.column_stack([topic, trend, measures[["lean", "yes_side"]]])


def mood_slope(measures: pd.DataFrame, mood: pd.Series) -> float:
    """Points of progressive vote share per point of national mood."""
    design = np.column_stack([measures["year"].map(mood), _design(measures)])
    effects, *_ = np.linalg.lstsq(design, measures["share"].to_numpy(), rcond=None)
    return float(effects[0])


def forecast_left_out(measures: pd.DataFrame, mood: pd.Series | None = None) -> pd.Series:
    """Forecast every measure from the other elections' measures only."""
    design = _design(measures)
    if mood is not None:
        design = np.column_stack([measures["year"].map(mood), design])
    share = measures["share"].to_numpy()
    forecast = np.empty(len(measures))
    for year in measures["year"].unique():
        out = (measures["year"] == year).to_numpy()
        effects, *_ = np.linalg.lstsq(design[~out], share[~out], rcond=None)
        forecast[out] = design[out] @ effects
        # A topic seen in no other election has no level or trend to learn. The
        # solver would invent one: a row the other elections cannot build
        # (its part outside their span is not zero) gets a blank instead.
        _, size, directions = np.linalg.svd(design[~out], full_matrices=False)
        span = directions[size > 1e-10 * size[0]]
        outside = np.abs(design[out] - design[out] @ span.T @ span).max(axis=1)
        forecast[out] = np.where(outside > 1e-6, np.nan, forecast[out])
    return pd.Series(forecast, index=measures.index)


def repeat_slope(measures: pd.DataFrame, mood: pd.Series) -> float:
    """The same, comparing each question only with itself in other years.

    `series` names a state and question; its own normal level takes the place
    of the state's lean and the yes/no side, which hardly change within it.
    """
    series = pd.get_dummies(measures["series"], dtype=float)
    trend = pd.get_dummies(measures["topic"], dtype=float).mul(measures["year"] - 2010, axis=0)
    design = np.column_stack([measures["year"].map(mood), series, trend])
    effects, *_ = np.linalg.lstsq(design, measures["share"].to_numpy(), rcond=None)
    return float(effects[0])
