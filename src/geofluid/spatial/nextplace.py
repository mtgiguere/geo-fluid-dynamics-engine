"""Grading "where will it go next?" (Module 1, the forecast half).

An organization does not ask whether a wave exists. It asks: it has caught on
here and here, so where should we send people? Each function takes the waiting
list (`geofluid.spatial.timing.at_risk_table` rows, with a `wave` column and a
score for every place still waiting) and grades the ranking against what
happened next.
"""

import pandas as pd


def picks_hit(
    table: pd.DataFrame,
    score: str,
    picks: int,
    within: pd.DateOffset,
    record_ends: pd.Timestamp,
) -> pd.DataFrame:
    """Send people to the `picks` highest-scored places. What share of them take
    up the idea `within` the horizon, counting from the start of that period?

    One row per decision (a wave in a period): its `hit` share. A decision is
    graded only if the wave is moving (somebody takes off that period), more
    than `picks` places are waiting (otherwise there is nothing to choose), and
    the whole horizon falls before `record_ends`, the first moment after the data.
    """
    went = table.loc[table["event"] == 1, ["wave", "fips", "period"]]
    hits = table.merge(went.rename(columns={"period": "went"}), on=["wave", "fips"], how="left")
    deadline = hits["period"] + within
    # A place that never went has no date, and a comparison with no date is False.
    hits["hit"] = hits["went"] < deadline
    graded = []
    for (wave, period), waiting in hits[deadline <= record_ends].groupby(["wave", "period"]):
        if waiting["event"].any() and len(waiting) > picks:
            graded.append((wave, period, _top_hit(waiting, score, picks)))
    return pd.DataFrame(graded, columns=["wave", "period", "hit"])


def _top_hit(waiting: pd.DataFrame, score: str, picks: int) -> float:
    """The hit share of the top picks. Places tied for the last spots share them
    equally: the answer expected if the tie were broken by drawing lots, so no
    ranking gains from the order the rows happen to be in."""
    won, left = 0.0, picks
    best_first = waiting.sort_values(score, ascending=False)
    for _, tied in best_first.groupby(score, sort=False)["hit"]:
        taken = min(left, len(tied))
        won += taken * float(tied.mean())
        left -= taken
    return won / picks


def pairs_won(table: pd.DataFrame, score: str) -> pd.DataFrame:
    """Take one place that went this period and one that is still waiting. How
    often did the score rank the one that went higher? Half is a coin flip.

    One row per wave: pairs `won` (a tie is half a win) out of `pairs`.
    """
    went = table[table["event"] == 1]
    waited = table[table["event"] == 0]
    pairs = went.merge(waited, on=["wave", "period"], suffixes=("_went", "_waited"))
    ahead, behind = pairs[f"{score}_went"], pairs[f"{score}_waited"]
    won = (ahead > behind) + 0.5 * (ahead == behind)
    return pd.DataFrame({"wave": pairs["wave"], "won": won, "pairs": 1}).groupby("wave").sum()
