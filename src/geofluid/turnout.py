"""Turnout surprise: did more people vote than this state, in this kind of
year, usually sees?

Each state has a habit (Minnesota always votes more than Texas) and each year
a mood (2018 beat 2014 nearly everywhere). Expected turnout is the two added
together, learned from the other elections. What is left over is the surprise,
and that is where a cause such as a hot ballot measure would show.
"""

from collections.abc import Sequence

import numpy as np
import pandas as pd


def turnout_surprise(
    turnout: pd.DataFrame,
    hot: list[tuple[str, int]],
    controls: Sequence[pd.DataFrame] = (),
) -> pd.DataFrame:
    """Turnout minus what state and year predict, for a state x year table.

    The `hot` elections are kept out of the fit, so an effect we are looking
    for cannot hide itself by raising its own prediction. `controls` are other
    known causes (a Senate race on the ballot), as tables of the same shape;
    their effects are learned from the ordinary elections and taken out too.
    """
    absent = [h for h in hot if h[0] not in turnout.index or h[1] not in turnout.columns]
    if absent:
        raise ValueError(f"hot elections not in the turnout table: {absent}")
    cells = turnout.stack().dropna()
    ordinary = ~cells.index.isin(hot)
    design = pd.concat(
        [pd.get_dummies(cells.index.get_level_values(i), dtype=float) for i in (0, 1)], axis=1
    ).to_numpy()
    for control in controls:
        column = np.array([control.loc[state, year] for state, year in cells.index], dtype=float)
        if np.isnan(column).any():
            raise ValueError(f"control has no value for {list(cells.index[np.isnan(column)])}")
        design = np.column_stack([design, column])
    effects, *_ = np.linalg.lstsq(design[ordinary], cells.to_numpy()[ordinary], rcond=None)
    surprise = cells.to_numpy() - design @ effects
    # An ordinary election sat in its own fit and pulled the prediction toward
    # itself by its leverage h; dividing by 1 - h gives exactly the surprise
    # it would have had if it had been left out.
    fitted = design[ordinary]
    # State columns and year columns both add up to one, so one direction of
    # the fit is exactly zero. The cutoff must treat its rounding crumb as zero.
    inverse = np.linalg.pinv(fitted, rcond=1e-10)
    leverage = np.einsum("ij,ji->i", fitted, inverse)
    alone = leverage > 1 - 1e-8
    surprise[ordinary] /= np.where(alone, 1.0, 1 - leverage)
    # A state or year seen only once (or never) among ordinary elections has no
    # habit or mood to compare with. The solver would invent one: say NaN.
    known = inverse @ fitted
    unknowable = np.abs(design @ known - design).max(axis=1) > 1e-8
    unknowable[ordinary] |= alone
    surprise[unknowable] = np.nan
    out = pd.Series(surprise, index=cells.index)
    return out.unstack().reindex(index=turnout.index, columns=turnout.columns)
