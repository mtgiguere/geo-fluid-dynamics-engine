"""Tests for the campaign-money ingest: who spent what, for or against each
Missouri ballot measure.

Why this is here: the engine may miss what voters knew when they reached a
question. Money is one gauge of that which exists before the vote: a measure
with a $27 million campaign gets explained, one with no campaign does not.

The raw input is the "Follow the Money" page by John Reed (CC BY 4.0), built
from Missouri Ethics Commission reports. Each measure sits in its own block
(`<div id="rp-ftm-<race>">`) with one committee table, whose cells name their
column in a `data-label` attribute. Other tables in the block (donors, payees)
are not committee tables.
"""

import pytest

from geofluid.ingest.mec_money import parse_committee_money, spending_by_side


def _row(
    name: str, mec_id: str, side: str, raised: str = "$10", spent: str = "$7", notes: str = ""
) -> str:
    """One committee line, in the page's own markup."""
    cells = {
        "Committee": f"{name}<br><span class=muted>{mec_id}</span>",
        "Side": f'<span style="color:#00897B">{side}</span>',
        "Raised": raised,
        "Spent": spent,
        "Notes": notes,
    }
    tds = "".join(f'<td class="" data-label="{k}">{v}</td>' for k, v in cells.items())
    # On the real page an empty side cell carries no label at all.
    if not side:
        tds = tds.replace(f' data-label="Side">{cells["Side"]}', ">")
    return f"<tr>{tds}</tr>"


def _race(race: str, *rows: str) -> str:
    return (
        f'<div id="rp-ftm-{race}" class="rp-slot"><h2>{race}</h2>'
        f"<table class=stack><tbody>{''.join(rows)}</tbody></table>"
        '<table><tr><td class="" data-label="Donor">Someone</td>'
        '<td class="num" data-label="Amount">$5</td></tr></table></div>'
    )


def test_each_committee_becomes_one_row_with_its_side_and_dollars() -> None:
    """Two measures, one committee each. "Support" is the YES side and
    "Oppose" the NO side; "$27,272,157" is 27272157.0. The donor tables
    that follow each committee table add no rows, so 2 rows come out."""
    page = _race("a3", _row("Stop &amp; Go", "C1", "Oppose", "$27,712,847", "$27,272,157")) + _race(
        "a6", _row("Yes on 6", "C2", "Support", "$10", "$7")
    )

    out = parse_committee_money(page)

    assert out[["race", "committee", "mec_id", "side", "raised", "spent"]].to_dict("records") == [
        {
            "race": "a3",
            "committee": "Stop & Go",
            "mec_id": "C1",
            "side": "no",
            "raised": 27712847.0,
            "spent": 27272157.0,
        },
        {
            "race": "a6",
            "committee": "Yes on 6",
            "mec_id": "C2",
            "side": "yes",
            "raised": 10.0,
            "spent": 7.0,
        },
    ]


def test_a_committee_whose_reports_were_not_loaded_is_missing_not_zero() -> None:
    """The page prints $0 for a committee whose reports it has not loaded,
    with the note "no data downloaded". The "No On 4 Committee" of 2022 is
    one. That is not a campaign that spent nothing: its money is unknown, so
    both amounts are NaN. A committee that reported a true $0 keeps 0.0."""
    page = _race(
        "a4",
        _row("No On 4 Committee", "C1", "Support", "$0", "$0", "no data downloaded"),
        _row("Quiet PAC", "C2", "Support", "$0", "$0"),
    )

    out = parse_committee_money(page)

    assert out["raised"].isna().tolist() == [True, False]
    assert out["spent"].isna().tolist() == [True, False]
    assert out["spent"].iloc[1] == 0.0


def test_a_committee_working_on_several_measures_is_flagged_as_shared() -> None:
    """Protect Freedom and Democracy worked on three November 2026 measures
    and reports one total. The page lists that whole total under each of them,
    with a note "also in ...". Adding the measures up would count the same
    $1.2 million three times, so the row is flagged and the reader decides."""
    page = _race(
        "a3",
        _row("Shared PAC", "C1", "Oppose", notes="also in Amendment 6 — totals not split by race"),
        _row("Own PAC", "C2", "Oppose", notes="$400,000 from same-side committees not counted"),
    )

    out = parse_committee_money(page)

    assert out["shared"].tolist() == [True, False]


def test_a_committee_with_no_stated_side_is_kept_without_one() -> None:
    """Say Yes to Democracy (the 2022 convention question) has an empty side
    cell on the page. We do not guess a side from the name: the row stays,
    with a missing side."""
    out = parse_committee_money(_race("convention", _row("Say Yes to Democracy", "C1", "")))

    assert out["committee"].tolist() == ["Say Yes to Democracy"]
    assert out["side"].isna().tolist() == [True]


def test_an_unknown_side_label_stops_the_load_and_names_the_committee() -> None:
    """Only "Support", "Oppose" and an empty cell are known. Any other label
    means the page changed; treating it as "no side" would silently drop that
    committee's money from both totals."""
    with pytest.raises(ValueError, match=r"Odd PAC.*Neutral"):
        parse_committee_money(_race("a3", _row("Odd PAC", "C1", "Neutral")))


def test_a_page_with_no_committee_table_stops_the_load() -> None:
    """If the site changes its markup, every line would be skipped and the
    result would look like "nobody spent anything". An empty parse is an
    error, not an answer."""
    with pytest.raises(ValueError, match="no committee"):
        parse_committee_money("<html><body>redesigned</body></html>")


def test_spending_adds_up_by_side_with_shared_money_kept_apart() -> None:
    """NO side: $20 + $5 of its own committees = 25. YES side: $7. The shared
    committee's $9 also went to other measures, so it is in neither side's
    total and is reported in its own column."""
    page = _race(
        "a3",
        _row("A", "C1", "Oppose", spent="$20"),
        _row("B", "C2", "Oppose", spent="$5"),
        _row("C", "C3", "Support", spent="$7"),
        _row("D", "C4", "Oppose", spent="$9", notes="also in Amendment 6"),
    )

    out = spending_by_side(parse_committee_money(page))

    assert out.loc["a3"].to_dict() == {"yes_spent": 7.0, "no_spent": 25.0, "shared_spent": 9.0}


def test_a_measure_with_no_known_spending_is_missing_not_zero() -> None:
    """Three measures. "known": one YES committee spent $7 and nobody is
    listed against it, so YES 7, NO 0. "unloaded": its only committee's
    reports were not loaded, so its spending is unknown on every side.
    "sideless": same, and the page does not even state the side. A zero for
    either of the last two would say "a quiet campaign" when the truth is
    "we have not seen it". No measure disappears from the table."""
    page = (
        _race("known", _row("A", "C1", "Support", spent="$7"))
        + _race("unloaded", _row("B", "C2", "Support", "$0", "$0", "no data downloaded"))
        + _race("sideless", _row("C", "C3", "", "$0", "$0", "no data downloaded"))
    )

    out = spending_by_side(parse_committee_money(page))

    assert out.loc[["known"], ["yes_spent", "no_spent"]].values.tolist() == [[7.0, 0.0]]
    assert out.drop("known").isna().values.tolist() == [[True] * 3] * 2


def test_the_same_total_under_two_measures_is_shared_even_without_a_note() -> None:
    """In August 2026 the page lists Protect Freedom and Democracy at exactly
    $468,588 under both Amendment 4 and Amendment 5, with no "also in" note.
    One committee, one total, printed twice: shared. A committee active in two
    elections with different totals (Missouri Right to Life, 2024 and 2026)
    reported twice, so it is not. Nor are two committees that both spent $7."""
    page = _race(
        "a4",
        _row("Shared", "C1", "Oppose", spent="$468,588"),
        _row("Returning", "C2", "Oppose", spent="$7"),
    ) + _race(
        "a5",
        _row("Shared", "C1", "Oppose", spent="$468,588"),
        _row("Returning", "C2", "Oppose", spent="$8"),
        _row("Other", "C3", "Oppose", spent="$7"),
    )

    out = parse_committee_money(page)

    assert out["shared"].tolist() == [True, False, True, False, False]
