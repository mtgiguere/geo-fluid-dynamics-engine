"""The money page (web/public/money.html) quotes the locked Missouri plan.

A public sentence is a claim: every number a treasurer reads there is
recomputed here from the frozen county record. If either moves, this fails.
"""

import json
import re
from pathlib import Path

import pandas as pd

from geofluid.targeting import build_playbook, playbook_budget_split, record_at_level

ROOT = Path(__file__).resolve().parents[2]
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
    """Doors: the supporters who tend to skip midterms, and how many of them
    live in the top county. Ads and mail: the votes one point is worth in the
    persuade counties, and how much of that sits in the top five. Skip: the
    hard counties. The split is the plan's own, 78 to 22."""
    plan = _plan()
    split = playbook_budget_split(plan)
    persuade = plan[plan["bucket"] == "persuade"]["votes_per_point"]
    at_risk = plan[plan["bucket"] == "turnout"].set_index("county")["votes_at_risk_midterm"]

    expected = {
        "ads-split": f"{split['persuasion_share'] * 100:.0f}%",
        "doors-split": f"{split['turnout_share'] * 100:.0f}%",
        "doors-place": at_risk.idxmax(),
        "doors-share": f"{at_risk.max() / at_risk.sum() * 100:.0f}%",
        "ads-counties": str(len(persuade)),
        "ads-top-five": f"{persuade.nlargest(5).sum() / persuade.sum() * 100:.0f}%",
        "skip": str((plan["bucket"] == "hard").sum()),
        "places": str(len(plan)),
    }

    found = re.findall(r'data-fact="([\w-]+)">([^<]+)<', _page())
    assert dict(found) == expected


def test_the_calculator_spends_by_the_whole_locked_plan() -> None:
    """The page's calculator is given every persuade county and every county
    with supporters at risk, largest first, so no money is quietly moved from
    a county the page does not list."""
    plan = _plan()
    split = playbook_budget_split(plan)

    def rows(bucket: str, weight: str) -> list[list[object]]:
        chosen = plan[(plan["bucket"] == bucket) & (plan[weight] > 0)]
        ordered = chosen.sort_values(weight, ascending=False)
        return [[r["county"], round(float(r[weight]), 1)] for _, r in ordered.iterrows()]

    embedded = re.search(
        r'<script type="application/json" id="plan">(.*?)</script>', _page(), re.DOTALL
    )
    assert embedded is not None
    assert json.loads(embedded.group(1)) == {
        "persuasion_share": round(float(split["persuasion_share"]), 4),
        "turnout_share": round(float(split["turnout_share"]), 4),
        "persuade": rows("persuade", "votes_per_point"),
        "turnout": rows("turnout", "votes_at_risk_midterm"),
    }
