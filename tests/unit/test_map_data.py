"""The committed map data (web/public/data) against certified totals.

The site serves these files as they are, so they get the check every loader
gets: add the counties up and compare with the official statewide count.
"""

import json
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[2] / "web/public/data"


@pytest.mark.parametrize(
    ("year", "dem", "rep"),
    [(2020, 1_253_014, 1_718_736), (2024, 1_200_599, 1_751_986)],
)
def test_missouri_on_the_map_adds_up_to_the_certified_count(year: int, dem: int, rep: int) -> None:
    """Certified totals from the Secretary of State's official results (the
    November 3, 2020 and November 5, 2024 canvasses, U.S. President). Every
    Missouri vote belongs to a county, so the counties must sum to the state
    exactly. Without Kansas City they fall 107,660 Democratic votes short in
    2020, which is how this check was shown to fail."""
    metrics = json.loads((DATA / f"metrics_{year}.json").read_text(encoding="utf-8"))
    missouri = [row for fips, row in metrics.items() if fips.startswith("29")]

    assert sum(row["dem_votes"] for row in missouri) == dem
    assert sum(row["rep_votes"] for row in missouri) == rep
