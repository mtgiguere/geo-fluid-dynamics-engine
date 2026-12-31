"""Forecasting a county's vote on a new ballot measure, four ways.

The method comparison (docs/RESEARCH_LOG.md, 2026-12-18) asks which way of
learning from past measures best predicts WHERE a new measure runs strong
and weak. Every method here builds a county pattern on the logit scale
(the log of yes-odds, where a shift means the same thing in a 50-50 county
and a 90-10 one): a partisan slope times the county's partisanship, plus a
shrunk share of the county's past surprises. The statewide level is a
separate judgement and is graded separately, so a pattern carries no
intercept that matters.

Politics-agnostic like everything upstream: shares are whichever side the
caller oriented them to.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import cast

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class MeasureInfo:
    """What is known about a measure before anyone votes on it: its subject,
    which crowd votes on it (presidential, midterm or primary), and when."""

    topic: str
    electorate: str
    year: int


def _logit(p: "pd.Series[float]") -> "pd.Series[float]":
    return cast("pd.Series[float]", np.log(p / (1 - p)))


def _require_complete(surprises: pd.DataFrame) -> None:
    """A blank past vote is not a vote with no surprise in it."""
    blank = list(surprises.index[surprises.isna().any(axis=1)])
    if blank:
        raise ValueError(f"a past measure is missing for: {blank}")


def partisan_fit(
    share: "pd.Series[float]", partisan: "pd.Series[float]"
) -> tuple[float, float, "pd.Series[float]"]:
    """How a measure followed party lines, and where counties broke from them.

    Ordinary least squares of logit(share) on logit(partisan share) across
    counties. Returns the slope (how party-line the vote was), the intercept,
    and each county's surprise: its logit share minus the line's prediction.
    A positive surprise is a county that ran ahead of its partisan peers.
    """
    y = _logit(share)
    x = _logit(partisan.reindex(share.index))
    slope, intercept = np.polyfit(x, y, 1)
    return float(slope), float(intercept), y - (intercept + slope * x)


def blend_pattern(
    partisan: "pd.Series[float]",
    slopes: "pd.Series[float]",
    surprises: pd.DataFrame,
    weights: "pd.Series[float]",
    *,
    k: float,
) -> "pd.Series[float]":
    """A new measure's county pattern, learned from a weighted mix of past ones.

    `slopes` and the columns of `surprises` are indexed by past measure;
    `weights` says how much each counts (any positive scale). The pattern is
    the weighted mean slope times logit(partisanship), plus k times each
    county's weighted mean surprise: k = 0.5 means a county that ran 6 points
    ahead before is expected to run about 3 ahead again.
    """
    w = weights / weights.sum()
    _require_complete(surprises[w.index[w > 0]])
    slope = float((slopes.reindex(w.index) * w).sum())
    surprise = (surprises[w.index] * w).sum(axis=1)
    return slope * _logit(partisan.reindex(surprises.index)) + k * surprise


def similarity_weights(target: MeasureInfo, past: Mapping[str, MeasureInfo]) -> "pd.Series[float]":
    """How much each past measure should teach about the target.

    Weight 1 for every past measure, plus 2 if it is on the same topic and 1
    if the same crowd voted on it. Topic counts double because a county's
    surprise on one issue repeats on the same issue far more than across
    issues (FINDINGS: same issue r 0.68, across issues median 0.09).
    """
    return pd.Series(
        {
            name: 1.0
            + 2.0 * (info.topic == target.topic)
            + 1.0 * (info.electorate == target.electorate)
            for name, info in past.items()
        }
    )


def single_analog_weights(
    target: MeasureInfo, past: Mapping[str, MeasureInfo]
) -> "pd.Series[float]":
    """The 2026 method, made mechanical: all the weight on the one past
    measure most like the target (by `similarity_weights`), none elsewhere.
    A tie goes to the most recent vote."""
    scores = similarity_weights(target, past)
    best = max(scores.index, key=lambda name: (scores[name], past[name].year))
    return pd.Series({name: float(name == best) for name in scores.index})


def surprise_trend(
    surprises: pd.DataFrame, years: "pd.Series[float]", *, target_year: int, damping: float
) -> "pd.Series[float]":
    """Each county's surprise as a straight line over time, carried forward.

    A least-squares line per county through its past surprises (columns are
    past measures, dated by `years`), read off at `target_year`. damping = 1
    is the pure trendline; damping = 0.5 keeps half the slope, so a county
    drifting one way is expected to keep drifting, but less (trends in
    small samples overshoot).
    """
    _require_complete(surprises)
    t = years.reindex(surprises.columns).astype(float)
    centred = t - t.mean()
    mean = surprises.mean(axis=1)
    slope = (surprises - mean.to_numpy()[:, None]).mul(centred, axis=1).sum(axis=1) / float(
        (centred**2).sum()
    )
    return mean + damping * slope * (target_year - t.mean())
