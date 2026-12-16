"""Tests for the report layer: the numbers the public pages publish.

The page builders in scripts/ only assemble HTML. Anything that decides a
number or a date a reader sees (which file is the registered one, when the
registration happened, how a chance is worded) lives here, under test, so a
page cannot quietly drift from the record it claims to show
(TDD_CONTRACT.md, Section 7).
"""

import re
from pathlib import Path

import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from geofluid.report import (
    abortion_repeat,
    county_grade,
    graded_calls,
    latest_prediction_file,
    measure_call,
    reader_percent,
    registration_dates,
)
from geofluid.targeting import build_playbook, playbook_budget_split, record_at_level

# The frozen 2026 registration (never edited; test_registration_frozen guards it).
PRED = Path(__file__).resolve().parents[2] / "data" / "predictions"


def test_registration_date_is_the_first_hash_file_and_later_ones_are_supplements(
    tmp_path: Path,
) -> None:
    """Hash files dated 2026-10-14, 2026-10-15 and 2026-11-02 (written out of
    order): the registration happened on the FIRST date, 2026-10-14; the
    other two are dated supplements, oldest first. Reading the newest file as
    "the" registration date moved the blueprint's date with every supplement."""
    for day in ("2026-11-02", "2026-10-14", "2026-10-15"):
        (tmp_path / f"REGISTERED_SHA256_{day}.csv").write_text("file,sha256\n")

    first, supplements = registration_dates(tmp_path)

    assert first == "2026-10-14"
    assert supplements == ["2026-10-15", "2026-11-02"]


def test_registration_dates_with_no_hash_file_names_the_directory(tmp_path: Path) -> None:
    """An empty predictions folder has no registration to report. That must
    fail loudly and name the folder searched, not surface as a bare
    IndexError (Section 11: a failure names its subject)."""
    with pytest.raises(FileNotFoundError, match=re.escape(str(tmp_path))):
        registration_dates(tmp_path)


def test_golden_the_2026_registration_is_dated_october_14() -> None:
    """Golden number, read from the frozen data/predictions/ folder: the
    registration tag registration-2026-11-03 is commit 6149dfc of 2026-10-14;
    the outside-review supplement followed on 2026-10-15 and the pre-vote
    supplement (tag registration-supplement-2026-11-02) on 2026-11-02."""
    assert registration_dates(PRED) == ("2026-10-14", ["2026-10-15", "2026-11-02"])


def test_a_registered_file_wins_over_a_newer_draft(tmp_path: Path) -> None:
    """A draft dated 2026-10-20 and a registration dated 2026-10-14: the page
    shows the REGISTERED file even though the draft is newer, because only
    the registered numbers are the record that gets graded."""
    (tmp_path / "mo_REGISTERED_2026-10-14.csv").write_text("x")
    (tmp_path / "mo_DRAFT_2026-10-20.csv").write_text("x")

    path, status = latest_prediction_file(tmp_path, "mo")

    assert (path.name, status) == ("mo_REGISTERED_2026-10-14.csv", "REGISTERED")


def test_before_registration_the_newest_draft_is_shown_and_labelled_draft(
    tmp_path: Path,
) -> None:
    """Drafts of 2026-10-01 and 2026-10-09 and nothing registered: the page
    shows the 2026-10-09 draft and labels it DRAFT, so a reader can never
    mistake a working number for the frozen record."""
    (tmp_path / "mo_DRAFT_2026-10-01.csv").write_text("x")
    (tmp_path / "mo_DRAFT_2026-10-09.csv").write_text("x")

    path, status = latest_prediction_file(tmp_path, "mo")

    assert (path.name, status) == ("mo_DRAFT_2026-10-09.csv", "DRAFT")


def test_no_file_for_a_prefix_names_the_prefix_and_folder(tmp_path: Path) -> None:
    """Neither a registered file nor a draft for "mo": the error names both
    the prefix and the folder searched (Section 11)."""
    with pytest.raises(FileNotFoundError, match=rf"mo.*{re.escape(str(tmp_path))}"):
        latest_prediction_file(tmp_path, "mo")


def test_an_ordinary_chance_reads_as_a_whole_percent() -> None:
    """0.42 is printed as "42%": whole points, no false precision."""
    assert reader_percent(0.42) == "42%"


def test_extreme_chances_are_never_printed_as_certain() -> None:
    """0.001 and 0.999 would print as "0%" and "100%", which claim a
    certainty no forecast has. They read "under 1%" and "over 99%"."""
    assert (reader_percent(0.001), reader_percent(0.999)) == ("under 1%", "over 99%")


@given(st.floats(min_value=0.0, max_value=1.0))
def test_no_chance_from_zero_to_one_prints_as_zero_or_a_hundred(p: float) -> None:
    """Property over every chance in [0, 1]: the words "0%" and "100%" never
    appear. Rounding is where this breaks: the thresholds must sit on the
    rounded value, not on p, or a chance of exactly 0.005 rounds to "0%"."""
    assert reader_percent(p) not in ("0%", "100%")


def _one_measure(shares: list[float], low: float, central: float, high: float) -> pd.DataFrame:
    """Prediction rows for one measure, as the registered file lays them out:
    the statewide bracket repeated on every county row."""
    return pd.DataFrame(
        {
            "fips": [f"2900{i}" for i in range(len(shares))],
            "pred_progressive_share": shares,
            "level_low": low,
            "level_central": central,
            "level_high": high,
        }
    )


def test_a_measure_call_reports_the_bracket_and_the_counties_its_side_wins() -> None:
    """Three counties at 0.60, 0.40 and 0.55 under a 0.45 / 0.52 / 0.58
    bracket: the call is the bracket as registered, and the tracked side is
    expected to carry 2 of the 3 counties (those above one half)."""
    call = measure_call(_one_measure([0.60, 0.40, 0.55], 0.45, 0.52, 0.58))

    assert (call.low, call.central, call.high) == (0.45, 0.52, 0.58)
    assert (call.counties_won, call.n_counties) == (2, 3)


def test_a_measure_call_carries_the_chance_now_and_after_one_point() -> None:
    """Bracket 0.48355 / 0.50 / 0.52. A central call of exactly one half is a
    coin flip: chance now 0.5. The tail facing 50 is the lower one, so
    sd = (0.50 - 0.48355) / 1.645 = 0.01; one statewide point the tracked
    side's way puts the call one sd above 50: Phi(1) = 0.8413447."""
    call = measure_call(_one_measure([0.5], 0.48355, 0.50, 0.52))

    assert call.chance_now == pytest.approx(0.5)
    assert call.chance_plus_one == pytest.approx(0.8413447, abs=1e-6)


@pytest.mark.parametrize(
    ("measure_id", "published"),
    [
        ("mo_20261103_amendment_3", ("55", "48", "59", 11, "90%", "94%")),
        ("mo_20261103_amendment_6", ("62", "50", "70", 105, "95%", "96%")),
        ("mo_20261103_map_referendum", ("53", "46", "60", 12, "76%", "83%")),
        ("mo_20261103_amendment_7", ("58", "50", "68", 116, "95%", "97%")),
        ("mo_20261103_amendment_8", ("36", "28", "45", 0, "1%", "1%")),
    ],
)
def test_golden_the_receipt_cards_match_the_registered_file(
    measure_id: str, published: tuple[str, str, str, int, str, str]
) -> None:
    """Golden numbers: each card on the live November receipt (forecast.html,
    built 2026-10-15) as a reader sees it, recomputed from the frozen
    registered file: central, low, high (of every 100 votes), counties won
    of 116, chance now, chance after one point. If the page logic drifts from
    the record, this fails."""
    rows = pd.read_csv(PRED / "mo_2026-11-03_REGISTERED_2026-10-14.csv", dtype={"fips": str})
    call = measure_call(rows[rows["measure_id"] == measure_id])

    seen = (
        f"{call.central * 100:.0f}",
        f"{call.low * 100:.0f}",
        f"{call.high * 100:.0f}",
        call.counties_won,
        reader_percent(call.chance_now),
        reader_percent(call.chance_plus_one),
    )
    assert (seen, call.n_counties) == (published, 116)


def test_golden_the_receipt_worked_plan_matches_the_registered_record() -> None:
    """Golden numbers: the worked Amendment 3 plan (the NO side, which the
    data calls progressive) as the live receipt publishes it, rebuilt from
    the frozen county record at the registered central level 0.55: 30
    persuade, 7 turnout and 79 hard counties; reachable votes 78% persuasion,
    22% turnout; the top persuade county St. Charles at 1,701 votes per
    point, record 57, headroom +2,841; one statewide point is 23,687 votes."""
    rec = pd.read_csv(
        PRED / "county_record_buckets_mo_REGISTERED_2026-10-14.csv", dtype={"fips": str}
    ).set_index("fips")
    record = record_at_level(rec["abortion_2024_gap"], rec["midterm_penalty"], level=0.55)
    plan = build_playbook(record, rec["expected_votes_2026"], side="progressive")
    split = playbook_budget_split(plan)
    top = plan[plan["bucket"] == "persuade"].nlargest(1, "votes_per_point").iloc[0]

    assert plan["bucket"].value_counts().to_dict() == {"hard": 79, "persuade": 30, "turnout": 7}
    assert (
        round(float(split["persuasion_share"]) * 100),
        round(float(split["turnout_share"]) * 100),
    ) == (78, 22)
    assert rec.loc[top["fips"], "county"] == "St. Charles"
    assert (
        f"{top['votes_per_point']:,.0f}",
        f"{top['expected_share'] * 100:.0f}",
        f"{top['headroom_votes']:+,.0f}",
    ) == ("1,701", "57", "+2,841")
    assert f"{rec['expected_votes_2026'].sum() / 100:,.0f}" == "23,687"


def _call(side: str, low: float, central: float, high: float) -> pd.DataFrame:
    """One registered statewide call for measure "m"."""
    return pd.DataFrame(
        {
            "measure_id": ["m"],
            "progressive_side": [side],
            "level_low": [low],
            "level_central": [central],
            "level_high": [high],
        }
    )


def _votes(yes: list[int], no: list[int]) -> pd.DataFrame:
    """Certified votes for measure "m", one row per jurisdiction."""
    return pd.DataFrame({"measure_id": "m", "yes_votes": yes, "no_votes": no})


def test_a_graded_call_lands_on_the_share_of_the_side_we_tracked() -> None:
    """Two counties, yes 10 + 30 = 40 and no 50 + 10 = 60, tracking NO: the
    result is 60 / 100 = 0.60. Votes are summed before dividing; averaging
    the county shares (50/60 and 10/40) would give 0.54."""
    graded = graded_calls(_call("no", 0.45, 0.52, 0.58), _votes([10, 30], [50, 10]))

    assert graded.loc["m", "landed"] == pytest.approx(0.60)


def test_a_call_is_correct_when_the_side_it_favoured_won() -> None:
    """Tracking YES at a central 0.36, the call was that YES loses. YES then
    takes 49 of 100: it lost, so the call was correct although the margin was
    13 points out. Had YES taken 51, the call would have been wrong."""
    call = _call("yes", 0.28, 0.36, 0.45)

    assert bool(graded_calls(call, _votes([49], [51])).loc["m", "winner_correct"])
    assert not bool(graded_calls(call, _votes([51], [49])).loc["m", "winner_correct"])


def test_a_result_on_the_edge_of_the_range_is_inside_it() -> None:
    """Range 0.28 to 0.45. A result of exactly 45 of 100 is inside (the
    registered rule counts both edges); 46 of 100 is outside."""
    call = _call("yes", 0.28, 0.36, 0.45)

    assert bool(graded_calls(call, _votes([45], [55])).loc["m", "in_range"])
    assert not bool(graded_calls(call, _votes([46], [54])).loc["m", "in_range"])


def test_a_call_with_no_result_is_named_not_graded_as_wrong() -> None:
    """A call for "m" and votes only for another measure: a missing share
    compares as False everywhere, which would publish an ungraded call as a
    wrong one. It must raise and name the measure (Section 5)."""
    other = _votes([1], [1]).assign(measure_id="other")

    with pytest.raises(ValueError, match="no certified result.*'m'"):
        graded_calls(_call("yes", 0.28, 0.36, 0.45), other)


def _the_2026_record() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Registered county rows, and the seven statewide calls with their votes."""
    results = PRED.parent / "results"
    reg = pd.read_csv(PRED / "mo_2026-11-03_REGISTERED_2026-10-14.csv", dtype={"fips": str})
    other = pd.read_csv(PRED / "statewide_only_2026-11-03_REGISTERED_2026-10-14.csv")
    votes = pd.read_csv(results / "mo_2026-11-03_CERTIFIED_2026-12-04.csv", dtype={"fips": str})
    other_votes = pd.read_csv(results / "statewide_only_2026-11-03.csv")
    calls = pd.concat([reg.drop_duplicates("measure_id"), other])
    return reg, calls, pd.concat([votes, other_votes])


def test_golden_the_november_2026_statewide_grade() -> None:
    """Golden numbers, as graded in notebooks/mo_2026_scorecard.py on certified
    counts and published in FINDINGS 7: all seven winners correct, four of
    seven ranges held, and where each tracked side landed (of every 100)."""
    _reg, calls, votes = _the_2026_record()
    graded = graded_calls(calls, votes)

    assert (int(graded["winner_correct"].sum()), int(graded["in_range"].sum())) == (7, 4)
    assert (graded["landed"] * 100).round(1).to_dict() == {
        "mo_20261103_amendment_3": 55.5,
        "mo_20261103_amendment_6": 60.0,
        "mo_20261103_amendment_7": 60.5,
        "mo_20261103_amendment_8": 49.0,
        "mo_20261103_map_referendum": 61.9,
        "nv_20261103_question_6": 63.6,
        "ma_20261103_question_8": 75.7,
    }


def test_the_county_grade_compares_where_not_how_much() -> None:
    """Two equal counties, NO tracked, certified 0.60 and 0.40 (statewide
    0.50). Our forecast has the right pattern but the wrong level: both
    counties shifted by the same amount on the logit scale (odds x 2: 0.75
    and 4/7). Party alone says 0.50 in both. Relevelled to 0.50 statewide,
    ours is exact and the baseline misses by 0.10, so misses are 100%
    smaller, for the measure and overall."""
    registered = pd.DataFrame(
        {
            "measure_id": "m",
            "progressive_side": "no",
            "fips": ["29001", "29003"],
            "pred_progressive_share": [0.75, 4 / 7],
            "pred_low_90": [0.55, 0.45],
            "pred_high_90": [0.85, 0.70],
            "baseline_partisan_only": [0.50, 0.50],
        }
    )
    votes = _votes([40, 60], [60, 40]).assign(fips=["29001", "29003"])

    grade = county_grade(registered, votes)

    assert grade.skill["m"] == pytest.approx(1.0)
    assert grade.skill_overall == pytest.approx(1.0)


def test_county_ranges_are_graded_exactly_as_they_were_registered() -> None:
    """Certified 0.60 and 0.40 against published ranges 0.55-0.85 and
    0.45-0.70: the first is inside, the second outside, so half the ranges
    held. Ranges are NOT relevelled: they are graded as published."""
    registered = pd.DataFrame(
        {
            "measure_id": "m",
            "progressive_side": "no",
            "fips": ["29001", "29003"],
            "pred_progressive_share": [0.75, 4 / 7],
            "pred_low_90": [0.55, 0.45],
            "pred_high_90": [0.85, 0.70],
            "baseline_partisan_only": [0.50, 0.50],
        }
    )
    votes = _votes([40, 60], [60, 40]).assign(fips=["29001", "29003"])

    assert county_grade(registered, votes).ranges_held == pytest.approx(0.5)


def test_golden_the_november_2026_county_grade() -> None:
    """Golden numbers, as graded in notebooks/mo_2026_scorecard.py and
    published in FINDINGS 7: misses 5.5% smaller than party alone over 580
    rows; by measure 23, 0, 8, 6 and -6 percent; 75% of ranges held."""
    reg, _calls, votes = _the_2026_record()
    grade = county_grade(reg, votes)

    assert len(reg) == 580
    assert round(grade.skill_overall * 100, 1) == 5.5
    assert (grade.skill * 100).round(0).to_dict() == {
        "mo_20261103_amendment_3": 23,
        "mo_20261103_amendment_6": 0,
        "mo_20261103_amendment_7": 8,
        "mo_20261103_amendment_8": 6,
        "mo_20261103_map_referendum": -6,
    }
    assert round(grade.ranges_held * 100) == 75


def test_golden_red_counties_ahead_on_abortion_in_2024_were_ahead_again_in_2026() -> None:
    """The public pages say "25 of 27". Pinned here to the committed record:
    the 2024 county shares registered before the vote, and the certified 2026
    count. Red counties are those under 35% Democratic in the 2024
    presidential two-party vote (106 of them); the top quarter of 106 by
    linear interpolation starts at position 78.75, leaving positions 79-105:
    27 counties. notebooks/mo_2026_scorecard.py section 9 reports the same
    25 that stayed ahead."""
    registered = pd.read_csv(PRED / "mo_2026-11-03_REGISTERED_2026-10-14.csv", dtype={"fips": str})
    receipts = pd.read_csv(
        PRED / "county_receipts_mo_REGISTERED_2026-10-14.csv", dtype={"fips": str}
    )
    results = pd.read_csv(
        PRED.parent / "results" / "mo_2026-11-03_CERTIFIED_2026-12-04.csv", dtype={"fips": str}
    )

    assert abortion_repeat(registered, receipts, results) == (27, 25)
