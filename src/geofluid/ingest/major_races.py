"""How close were the big races on a state's November ballot?

Turnout follows the contest at the top of the ballot, so any claim that a
ballot measure brought people out has to look at the Senate and governor's
races beside it.

Sources: MIT Election Lab, *U.S. Senate 1976-2024* (CC0); Wikipedia's lists of
the closest governor's races, one page per midterm (CC BY-SA 4.0).
"""

import re

import pandas as pd


def senate_margins(raw: pd.DataFrame) -> pd.DataFrame:
    """State × year table: points between the top two in the Senate race.

    Missing means no Senate race that November. With two races on one ballot
    (a special election beside the regular one) the closer one is given.
    """
    race = ["state_po", "year", "special"]
    november = raw[raw["stage"].str.lower() == "gen"]
    # Some states print ballots left blank, or marked twice, as if a candidate.
    november = november[~november["candidate"].str.contains("BLANK|OVERVOTE", na=False)]
    votes = november.groupby([*race, "candidate"])["candidatevotes"].sum()
    share = 100 * votes / votes.groupby(race).transform("sum")
    ranked = share.sort_values(ascending=False).groupby(race)
    first, second = (ranked.nth(i).droplevel("candidate") for i in (0, 1))
    # Unopposed: nobody in second place, so second place has zero.
    margins = first.sub(second, fill_value=0.0)
    return pd.DataFrame(margins.groupby(["state_po", "year"]).min().unstack())


def parse_close_governors(page: str) -> pd.Series:
    """Margin in points by state or territory name, for races under 10 points.

    Reads the "Closest races" section of one of Wikipedia's midterm pages. A
    state that is not listed had a wider margin or no race.
    """
    section = page.split('id="Closest_races"')[1].split("<h2")[0]
    items = re.findall(r"<li.*?</li>", section, flags=re.DOTALL)
    pairs = [re.sub(r"<[^>]+>", "", item).rsplit(", ", 1) for item in items]
    return pd.Series({name.strip(): float(margin.strip().rstrip("%")) for name, margin in pairs})
