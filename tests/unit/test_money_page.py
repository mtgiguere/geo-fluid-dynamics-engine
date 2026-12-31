"""The money page (web/public/money.html) quotes the locked Missouri plan.

A public sentence is a claim: every number a treasurer reads there is
recomputed here from the frozen county record. If either moves, this fails.
"""

import json
import re
from pathlib import Path

import pandas as pd

from geofluid.targeting import build_playbook, record_at_level

ROOT = Path(__file__).resolve().parents[2]
CERTIFIED = ROOT / "data/results/mo_2026-11-03_CERTIFIED_2026-12-04.csv"
RECORD = ROOT / "data/predictions/county_record_buckets_mo_REGISTERED_2026-10-14.csv"


def _plan() -> pd.DataFrame:
    """The Amendment 3 plan for keeping abortion rights, at the registered 55."""
    rec = pd.read_csv(RECORD, dtype={"fips": str}).set_index("fips")
    record = record_at_level(rec["abortion_2024_gap"], rec["midterm_penalty"], level=0.55)
    plan = build_playbook(record, rec["expected_votes_2026"], side="progressive")
    return plan.assign(county=plan["fips"].map(rec["county"]))


def _page() -> str:
    return (ROOT / "web/public/money.html").read_text(encoding="utf-8")


def test_every_number_on_the_money_page_comes_from_the_locked_plan() -> None:
    """Every share names what it is out of.

    Doors: of the votes this side drops in midterms across its strongest places
    (the turnout bucket, and only that), the share dropped in the top one. Out
    of the whole state it would be 58%, so the page must say "strongest places".
    Mail: of all the voters expected in the close counties (the persuade
    bucket, settled voters included), the share living in the largest five.
    Skip: the hard counties. One round of mail at $1 a voter costs a dollar for each vote
    expected in the persuade counties, to the nearest thousand."""
    plan = _plan()
    persuade = plan[plan["bucket"] == "persuade"]["votes_per_point"]
    at_risk = plan[plan["bucket"] == "turnout"].set_index("county")["votes_at_risk_midterm"]

    expected = {
        "mail-round": f"${round(persuade.sum() * 100, -3):,.0f}",
        "doors-place": at_risk.idxmax(),
        "doors-places": str(len(at_risk)),
        "doors-share": f"{at_risk.max() / at_risk.sum() * 100:.0f}%",
        "ads-counties": str(len(persuade)),
        "ads-top-five": f"{persuade.nlargest(5).sum() / persuade.sum() * 100:.0f}%",
        "skip": str((plan["bucket"] == "hard").sum()),
        "places": str(len(plan)),
    }

    found = dict(re.findall(r'data-fact="([\w-]+)">([^<]+)<', _page()))
    assert {k: v for k, v in found.items() if not k.startswith("held-")} == expected


def test_the_results_line_comes_from_the_certified_count() -> None:
    """How the plan's three lists turned out, against the certified votes.

    The side was NO, so its share in a county is no / (yes + no). A place we
    said to skip held if that side finished under half there; a strong place if
    it finished over half; a close county if it finished within 8 points of
    even, the same 8 points that put it on the list."""
    votes = pd.read_csv(CERTIFIED, dtype={"fips": str})
    votes = votes[votes["measure_id"] == "mo_20261103_amendment_3"].set_index("fips")
    plan = _plan().set_index("fips")
    share = (votes["no_votes"] / (votes["no_votes"] + votes["yes_votes"])).reindex(plan.index)
    bucket = plan["bucket"]

    skip, strong, close = (share[bucket == b] for b in ("hard", "turnout", "persuade"))
    expected = {
        "held-skip": f"{(skip < 0.5).sum()} of {len(skip)}",
        "held-strong": f"{(strong > 0.5).sum()} of {len(strong)}",
        "held-close": f"{((close - 0.5).abs() <= 0.08).sum()} of {len(close)}",
    }

    found = dict(re.findall(r'data-fact="([\w-]+)">([^<]+)<', _page()))
    assert {k: v for k, v in found.items() if k.startswith("held-")} == expected


def test_the_calculator_spends_by_the_whole_locked_plan() -> None:
    """The page's calculator is given every persuade county with the votes one
    point is worth there, largest first, so no county is quietly left out."""
    plan = _plan()
    persuade = plan[plan["bucket"] == "persuade"].sort_values("votes_per_point", ascending=False)

    embedded = re.search(
        r'<script type="application/json" id="plan">(.*?)</script>', _page(), re.DOTALL
    )
    assert embedded is not None
    assert json.loads(embedded.group(1)) == [
        [r["county"], round(float(r["votes_per_point"]), 1)] for _, r in persuade.iterrows()
    ]
