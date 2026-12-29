"""Ingest campaign money for Missouri ballot measures: who spent what, on
which side.

Money is a gauge of how much voters heard about a question, and one that can
be read before the vote. Source: John Reed's "Follow the Money" page
(politics.johnreed3.com, CC BY 4.0), compiled from the committees' reports to
the Missouri Ethics Commission, whose own site does not serve scripts.

The loader stays politics-agnostic: it reports the YES and NO sides and never
says which one is "progressive".
"""

import html
import re

import pandas as pd

COMMITTEE_MONEY_COLUMNS = ["race", "committee", "mec_id", "side", "raised", "spent", "shared"]
# An empty cell is a side the page does not state; it is kept, never guessed.
_SIDES = {"Support": "yes", "Oppose": "no", "": None}


def _text(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _dollars(text: str) -> float:
    return float(text.replace("$", "").replace(",", ""))


def parse_committee_money(page: str) -> pd.DataFrame:
    """One row per committee per measure, from the page's HTML."""
    rows = []
    for block in re.split(r'<div id="rp-ftm-', page)[1:]:
        race = block[: block.index('"')]
        for line in re.findall(r"<tr.*?</tr>", block, flags=re.DOTALL):
            cells = dict(
                re.findall(r'<td[^>]*data-label="([^"]+)"[^>]*>(.*?)</td>', line, re.DOTALL)
            )
            if "Committee" not in cells:
                continue  # a donor or payee line, not a committee
            name, _, mec_id = cells["Committee"].partition("<br>")
            # The page prints $0 when it has not loaded a committee's reports.
            # That money is unknown, not zero.
            unknown = "no data downloaded" in cells["Notes"]
            side = _text(cells.get("Side", ""))
            if side not in _SIDES:
                raise ValueError(f"{_text(name)} in {race}: unknown side {side!r}")
            rows.append(
                {
                    "race": race,
                    "committee": _text(name),
                    "mec_id": _text(mec_id),
                    "side": _SIDES[side],
                    "raised": float("nan") if unknown else _dollars(_text(cells["Raised"])),
                    "spent": float("nan") if unknown else _dollars(_text(cells["Spent"])),
                    # Its whole total is printed under every measure it worked on.
                    "shared": "also in" in cells["Notes"],
                }
            )
    if not rows:
        raise ValueError("no committee lines found: has the page's markup changed?")
    out = pd.DataFrame(rows, columns=COMMITTEE_MONEY_COLUMNS)
    # The page does not always add the "also in" note. One committee with the
    # very same total under two measures is one total printed twice.
    repeated = out.duplicated(["mec_id", "spent"], keep=False) & out["spent"].gt(0)
    out["shared"] = out["shared"] | repeated
    return out


def spending_by_side(committees: pd.DataFrame) -> pd.DataFrame:
    """Dollars spent per measure: the YES side, the NO side, and money from
    committees that worked on several measures at once (in neither side)."""
    column = committees["side"].map({"yes": "yes_spent", "no": "no_spent"})
    column = column.mask(committees["shared"], "shared_spent")
    spent = committees["spent"].groupby([committees["race"], column]).sum().unstack(fill_value=0)
    spent = spent.reindex(columns=["yes_spent", "no_spent", "shared_spent"], fill_value=0.0)
    # A measure with no committee's figures loaded is unknown, not quiet.
    known = committees.groupby("race")["spent"].count() > 0
    return spent.reindex(known.index).where(known)
