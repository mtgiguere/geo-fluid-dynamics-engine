"""Tests for geofluid.spatial.nextplace: grading "where will it go next?"."""

import pandas as pd
import pytest

from geofluid.spatial.nextplace import (
    pairs_won,
    picks_hit,
)


def _table() -> pd.DataFrame:
    """One wave over states A-D, watched 2001-2004. A goes in 2001, B in 2002,
    C in 2004, D never. A state leaves the table after the year it goes."""
    goes = {"A": 2001, "B": 2002, "C": 2004, "D": 9999}
    rows = [
        ("w", s, pd.Timestamp(f"{y}-01-01"), int(y == g))
        for s, g in goes.items()
        for y in range(2001, min(g, 2004) + 1)
    ]
    return pd.DataFrame(rows, columns=["wave", "fips", "period", "event"])


def test_picks_are_graded_on_who_goes_within_the_horizon() -> None:
    """Two picks, graded over two years (this one and the next).

    2001: waiting A B C D; A and B go by the end of 2002. The ranking puts B
    then C on top, so 1 of 2 is right: 0.5.
    2002: waiting B C D; only B goes by the end of 2003. Picks B, C: 0.5.
    2003: nobody moves that year, so there is no wave to follow: not graded.
    2004: its second year is past the end of the record: not graded.
    """
    table = _table()
    table["score"] = table["fips"].map({"A": 1.0, "B": 4.0, "C": 3.0, "D": 2.0})

    graded = picks_hit(
        table, "score", 2, pd.DateOffset(years=2), record_ends=pd.Timestamp("2005-01-01")
    )

    assert graded["period"].dt.year.tolist() == [2001, 2002]
    assert graded["hit"].tolist() == [0.5, 0.5]


def test_a_ranking_that_cannot_choose_scores_what_random_picks_would() -> None:
    """Every place has the same score, so the two picks are two places at random.

    2001: 2 of the 4 waiting go in time, so a random pick is right 1/2 the time.
    2002: 1 of 3, so 1/3. This is the fair "at random" line: the same decisions,
    graded the same way. Pooling everyone waiting would give (2 + 1) / (4 + 3) =
    0.43 instead of the 0.42 average, and the gap grows when early years, with many waiting
    and few about to move, swamp the pool.
    """
    table = _table().assign(score=0.0)

    graded = picks_hit(
        table, "score", 2, pd.DateOffset(years=2), record_ends=pd.Timestamp("2005-01-01")
    )

    assert graded["hit"].tolist() == pytest.approx([1 / 2, 1 / 3])


def test_pairs_won_counts_how_often_the_one_that_went_was_ranked_higher() -> None:
    """Each period, every place that went is paired with every one that waited.

    2001: A (score 1) against B (4), C (1), D (2): loses, ties, loses: 0.5 of 3.
    2002: B (4) against C (1), D (2): wins both: 2 of 2.
    2004: C (1) against D (2): loses: 0 of 1. In all 2.5 of 6 pairs.
    """
    table = _table()
    table["score"] = table["fips"].map({"A": 1.0, "B": 4.0, "C": 1.0, "D": 2.0})

    won = pairs_won(table, "score")

    assert won.loc["w"].to_dict() == {"won": 2.5, "pairs": 6}
