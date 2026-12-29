"""Ingest turnout rates: ballots cast out of everyone eligible to vote, as a
state x year table in percent.

November elections: UF Election Lab, "1980-2022 General Election Turnout
Rates" v1.2 (Michael McDonald, CC BY 4.0). Midterm primaries: NCSL, "Primary
Election Turnout in Midterms Since 2010".
"""

import html
import re

import pandas as pd


def load_november_turnout(raw: pd.DataFrame) -> pd.DataFrame:
    """UF's file (read as text) by postal code. Unreported years stay NaN."""
    states = raw[raw["STATE_ABV"].notna()]  # the national row has no postal code
    rate = states["VEP_TURNOUT_RATE"].str.rstrip("%").astype(float)
    return rate.set_axis([states["STATE_ABV"], states["YEAR"].astype(int)]).unstack()


def parse_primary_turnout(page: str) -> pd.DataFrame:
    """The page's first table, by state name. Later tables repeat the states
    for runoffs and by primary type."""
    table = page[page.index("<table") : page.index("</table>")]
    rows = [
        [
            html.unescape(re.sub(r"<[^>]+>", "", cell)).strip()
            for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, flags=re.DOTALL)
        ]
        for row in re.findall(r"<tr.*?</tr>", table, flags=re.DOTALL)
    ]
    header, *body = rows
    return pd.DataFrame(
        {
            int(year): {
                row[0].rstrip("*"): pd.to_numeric(row[i].rstrip("%"), errors="coerce")
                for row in body
            }
            for i, year in enumerate(header)
            if i > 0
        }
    )
