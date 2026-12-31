"""The scorecard: grading the 2026 registration against certified results.

Written before any result exists (see MEASUREMENT_DESIGN.md s7) so that the
yardstick is fixed in advance. Three gradings:

  * pattern  - per-county error of the registered prediction vs the
               partisanship-only baseline, both compared at the same
               statewide level so the comparison is about WHERE, not how much
  * level    - did the certified statewide share land inside the bracket
  * calibration - did roughly 90% of counties land inside their 90% interval

Politics-agnostic like everything upstream: shares are "progressive side"
by the loaders' orientation convention; the grade does not care which side
that is.
"""

import math
from itertools import combinations
from typing import cast

import numpy as np
import pandas as pd


def score_counties(predictions: pd.DataFrame, actual: "pd.Series[float]") -> pd.DataFrame:
    """Per-county grade. `predictions` is the registered file (fips,
    pred_progressive_share, pred_low_90, pred_high_90, baseline_partisan_only);
    `actual` is fips -> certified progressive share. Errors are prediction
    minus actual, so a positive error means we were too optimistic for the
    tracked side; in_interval_90 is the calibration hit."""
    out = predictions.copy()
    out["actual"] = out["fips"].map(actual)
    ungraded = list(out.loc[out["actual"].isna(), "fips"])
    if ungraded:
        raise ValueError(f"no certified result for: {ungraded}")
    out["error"] = out["pred_progressive_share"] - out["actual"]
    out["abs_error"] = out["error"].abs()
    out["baseline_error"] = out["baseline_partisan_only"] - out["actual"]
    out["in_interval_90"] = (out["actual"] >= out["pred_low_90"]) & (
        out["actual"] <= out["pred_high_90"]
    )
    return out


def score_summary(scored: pd.DataFrame) -> "pd.Series[float]":
    """The headline numbers from score_counties' output: root-mean-square and
    mean-absolute county error for the model, the baseline's RMSE, the skill
    (1 - RMSE_model / RMSE_baseline: positive means we beat partisanship
    alone), and 90% interval coverage (target about 0.9)."""
    rmse_model = float((scored["error"] ** 2).mean() ** 0.5)
    rmse_baseline = float((scored["baseline_error"] ** 2).mean() ** 0.5)
    return pd.Series(
        {
            "n_counties": float(len(scored)),
            "rmse_model": rmse_model,
            "rmse_baseline": rmse_baseline,
            "mae_model": float(scored["abs_error"].mean()),
            "skill_vs_baseline": 1 - rmse_model / rmse_baseline,
            "coverage_90": float(scored["in_interval_90"].mean()),
        }
    )


def relevel(
    shares: "pd.Series[float]", *, target: float, weights: "pd.Series[float]"
) -> "pd.Series[float]":
    """Shift a county pattern on the logit scale until its weighted mean
    equals `target` (bisection on the shift; the map is monotone so the
    county ORDER is untouched). This is how pattern skill is isolated from
    the level call: both the registered prediction and the baseline are
    relevelled to the certified statewide share before their county errors
    are compared."""
    w = weights.reindex(shares.index)
    blank = list(shares.index[shares.isna() | w.isna()])
    if blank:
        raise ValueError(f"no share or no weight for: {blank}")
    w = w / w.sum()
    z = np.log(shares / (1 - shares))
    lo, hi = -10.0, 10.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if float(((1 / (1 + np.exp(-(z + mid)))) * w).sum()) < target:
            lo = mid
        else:
            hi = mid
    shift = (lo + hi) / 2
    return pd.Series(1 / (1 + np.exp(-(z + shift))), index=shares.index)


def score_level(*, low: float, central: float, high: float, actual: float) -> "pd.Series[float]":
    """The level grade: how far the central call was from the certified
    statewide share (central minus actual) and whether the certified share
    fell inside the registered bracket (edges inclusive)."""
    return pd.Series(
        {
            "level_error": central - actual,
            "in_bracket": float(low <= actual <= high),
        }
    )


def coupling_slope(shares: "pd.Series[float]", partisan: "pd.Series[float]") -> float:
    """The issue-party coupling: OLS slope of logit(share) on logit(partisan
    share) across counties. The Module 5 order parameter the registered
    proposition is scored on - steeper means the measure votes more like a
    party-line contest."""
    y = np.log(shares / (1 - shares))
    x = np.log(partisan.reindex(shares.index) / (1 - partisan.reindex(shares.index)))
    slope, _intercept = np.polyfit(x, y, 1)
    return float(slope)


def classify_coupling(slope: float, *, reference: float, tolerance: float) -> str:
    """STEEPEN / HOLD / RELAX against a reference slope, with a tolerance
    band inside which the verdict is HOLD (band edges inclusive)."""
    if slope > reference + tolerance:
        return "STEEPEN"
    if slope < reference - tolerance:
        return "RELAX"
    return "HOLD"


def bracket_odds(
    *, low: float, central: float, high: float, shift: float = 0.01
) -> tuple[float, float, float]:
    """The chance the tracked side is above 50, read off a registered bracket.

    The bracket is read as a 90% interval around the central call, with a
    SPLIT normal so a deliberately lopsided bracket keeps its lopsidedness:
    the half-width on each side is 1.645 sd for that side. Whether the
    tracked side is above 50 is decided by the tail that faces 50, so a
    central call above 50 uses the lower half-width and one below uses the
    upper. Returns the chance as things stand, the chance if the state moves
    `shift` the tracked side's way (one point by default - the "does my money
    change the odds?" lever), and the sd used. A derived reading of the
    frozen numbers, not a new prediction.
    """
    sd_low = (central - low) / 1.645
    sd_high = (high - central) / 1.645
    sd = sd_low if central >= 0.5 else sd_high

    def phi(z: float) -> float:
        return 0.5 * (1 + math.erf(z / math.sqrt(2)))

    return phi((central - 0.5) / sd), phi((central + shift - 0.5) / sd), sd


def pattern_rmse(
    pred: "pd.Series[float]", actual: "pd.Series[float]", turnout: "pd.Series[float]"
) -> float:
    """How well a forecast called WHERE a measure ran strong and weak.

    The forecast is first shifted (`relevel`) so its turnout-weighted
    statewide share equals the real one, which takes the level call out of
    the grade. What is left is the root-mean-square county miss, in points
    out of 100.
    """
    shifted = _at_actual_level(pred, actual, turnout)
    return float(np.sqrt(((shifted - actual) ** 2).mean()) * 100)


def pattern_logit_rmse(
    pred: "pd.Series[float]", actual: "pd.Series[float]", turnout: "pd.Series[float]"
) -> float:
    """The same pattern miss as `pattern_rmse`, on the logit scale: the
    typical miss used to size a county range (a 90% range is 1.645 times it
    either side)."""
    shifted = _at_actual_level(pred, actual, turnout)
    return float(np.sqrt(((_logit(shifted) - _logit(actual)) ** 2).mean()))


def _at_actual_level(
    pred: "pd.Series[float]", actual: "pd.Series[float]", turnout: "pd.Series[float]"
) -> "pd.Series[float]":
    w = turnout.reindex(actual.index)
    target = float((actual * w).sum() / w.sum())
    return relevel(pred.reindex(actual.index), target=target, weights=w)


def range_coverage(
    pred: "pd.Series[float]",
    actual: "pd.Series[float]",
    turnout: "pd.Series[float]",
    *,
    half_width: float,
) -> float:
    """The share of counties whose real vote fell inside their range.

    Each county's range is its forecast, at the real statewide level, plus or
    minus `half_width` on the logit scale (so a range is narrower in points
    near 0 or 100 than near 50, as real votes are). A 90% range should hold
    about 0.9 of counties.
    """
    centre = _logit(_at_actual_level(pred, actual, turnout))
    inside = (_logit(actual) - centre).abs() <= half_width
    return float(inside.mean())


def same_ballot_agreement(
    a: "pd.Series[float]", b: "pd.Series[float]", ballot: "pd.Series[str]"
) -> tuple[int, int]:
    """Of the pairs of measures on the same ballot, how many do `a` and `b`
    order the same way? Returns (agreeing, pairs). Only pairs from one ballot
    are compared, because everyone who voted that day saw both questions."""
    agree = pairs = 0
    for _, group in ballot.groupby(ballot):
        for i, j in combinations(group.index, 2):
            product = (a[i] - a[j]) * (b[i] - b[j])
            # A tie or a missing value gives no ordering to compare.
            pairs += int(product != 0 and not np.isnan(product))
            agree += int(product > 0)
    return agree, pairs


def _logit(p: "pd.Series[float]") -> "pd.Series[float]":
    return cast("pd.Series[float]", np.log(p / (1 - p)))
