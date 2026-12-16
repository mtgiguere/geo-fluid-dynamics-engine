"""The report layer: every number and date a public page publishes.

The page builders in scripts/ (the November receipt, the blueprint, the
demo) are HTML assembly. The decisions behind what a reader sees (which file
is the registered record, when the registration happened, how a chance is
worded, what each measure's call and odds are) live here, under test. A page
can then only drift from the record if this module does, and its tests pin
it to the frozen registration files (TDD_CONTRACT.md, Section 7).
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from geofluid.dissonance import issue_resistance, repeat_leaders
from geofluid.scoring import bracket_odds, relevel, score_counties, score_summary


def registration_dates(pred_dir: Path) -> tuple[str, list[str]]:
    """The registration date and any dated supplements, oldest first.

    Every registration writes a `REGISTERED_SHA256_<date>.csv` hash file. The
    FIRST is the registration itself (the tagged, pre-vote record); each
    later one is a supplement that adds files and never edits the earlier
    ones. Dates are ISO, so sorting the names sorts them in time.
    """
    dates = sorted(p.stem.split("_")[-1] for p in pred_dir.glob("REGISTERED_SHA256_*.csv"))
    if not dates:
        raise FileNotFoundError(f"no REGISTERED_SHA256_*.csv in {pred_dir}")
    return dates[0], dates[1:]


def latest_prediction_file(pred_dir: Path, prefix: str) -> tuple[Path, str]:
    """The file a page shows for `prefix`, and its status.

    A REGISTERED file always wins over a draft, however new the draft: only
    the registered numbers are the record that gets graded.
    """
    registered = sorted(pred_dir.glob(f"{prefix}_REGISTERED_*.csv"))
    if registered:
        return registered[-1], "REGISTERED"
    drafts = sorted(pred_dir.glob(f"{prefix}_DRAFT_*.csv"))
    if not drafts:
        raise FileNotFoundError(f"no {prefix}_REGISTERED_* or {prefix}_DRAFT_* file in {pred_dir}")
    return drafts[-1], "DRAFT"


def reader_percent(p: float) -> str:
    """A chance as a reader sees it: whole percentage points, never certain.

    Nothing a forecast says is certain, so a chance that would print as 0% or
    100% reads "under 1%" or "over 99%". The test is made on the ROUNDED
    figure, the one the reader would see: thresholds on the raw chance leave
    a gap at the rounding edge (0.995 printed as "100%").
    """
    shown = f"{p * 100:.0f}"
    if shown == "0":
        return "under 1%"
    if shown == "100":
        return "over 99%"
    return f"{shown}%"


@dataclass(frozen=True)
class MeasureCall:
    """What a receipt card publishes for one measure (shares of the tracked side)."""

    low: float
    central: float
    high: float
    counties_won: int
    n_counties: int
    chance_now: float
    chance_plus_one: float


def measure_call(rows: pd.DataFrame) -> MeasureCall:
    """The published call for one measure, from its registered prediction rows.

    The statewide bracket (`level_low` / `level_central` / `level_high`) is
    repeated on every county row; `counties_won` counts the counties whose
    predicted share for the tracked side is above one half. The two chances
    are the bracket read as odds (`scoring.bracket_odds`): the tracked side
    ahead as things stand, and after one statewide point its way.
    """
    first = rows.iloc[0]
    low, central, high = (float(first[c]) for c in ("level_low", "level_central", "level_high"))
    now, plus_one, _sd = bracket_odds(low=low, central=central, high=high)
    return MeasureCall(
        low=low,
        central=central,
        high=high,
        counties_won=int((rows["pred_progressive_share"] > 0.5).sum()),
        n_counties=len(rows),
        chance_now=now,
        chance_plus_one=plus_one,
    )


def graded_calls(calls: pd.DataFrame, results: pd.DataFrame) -> pd.DataFrame:
    """Each registered statewide call next to the certified result.

    `calls` is one row per measure (measure_id, progressive_side and the
    registered bracket); `results` is certified yes/no votes, one row per
    jurisdiction. `landed` is the certified share of the side the call
    tracked, from summed votes.
    """
    out = calls.set_index("measure_id")
    votes = results.groupby("measure_id")[["yes_votes", "no_votes"]].sum()
    missing = sorted(set(out.index) - set(votes.index))
    if missing:
        raise ValueError(f"no certified result for {missing}")
    yes = (votes["yes_votes"] / votes.sum(axis=1)).reindex(out.index)
    out["landed"] = yes.where(out["progressive_side"] == "yes", 1 - yes)
    out["winner_correct"] = (out["level_central"] > 0.5) == (out["landed"] > 0.5)
    out["in_range"] = out["landed"].between(out["level_low"], out["level_high"])
    return out


@dataclass(frozen=True)
class CountyGrade:
    """How much smaller our county misses were than party alone's (0.05 = 5%),
    and the share of published county ranges that held the result."""

    skill: "pd.Series[float]"
    skill_overall: float
    ranges_held: float


def county_grade(registered: pd.DataFrame, results: pd.DataFrame) -> CountyGrade:
    """The registered county test: our map against the partisanship-only map.

    Both are first moved to the certified statewide share (`scoring.relevel`,
    weighted by votes cast), so the comparison is about WHERE, not how much.
    `results` is certified yes/no votes, one row per measure and county.
    """
    scored = {}
    for measure, rows in registered.groupby("measure_id"):
        g = rows.set_index("fips")
        v = results[results["measure_id"] == measure].set_index("fips")
        tracked = v[f"{g['progressive_side'].iloc[0]}_votes"]
        cast = v["yes_votes"] + v["no_votes"]
        for column in ("pred_progressive_share", "baseline_partisan_only"):
            g[column] = relevel(
                g[column], target=float(tracked.sum() / cast.sum()), weights=cast / cast.sum()
            )
        scored[str(measure)] = score_counties(g.reset_index(), tracked / cast)
    skill = {m: score_summary(s)["skill_vs_baseline"] for m, s in scored.items()}
    overall = score_summary(pd.concat(scored.values()))
    return CountyGrade(
        skill=pd.Series(skill),
        skill_overall=float(overall["skill_vs_baseline"]),
        ranges_held=float(overall["coverage_90"]),
    )


def abortion_repeat(
    registered: pd.DataFrame, receipts: pd.DataFrame, results: pd.DataFrame
) -> tuple[int, int]:
    """Missouri's red counties furthest ahead of their party on abortion in
    2024, and how many were ahead again in November 2026.

    Each year's gap is the county's abortion-rights share against counties
    with the same 2024 presidential vote, fitted over all 116 jurisdictions;
    only then are the red counties (under 35% Democratic) picked out, so
    "ahead" always means ahead of the whole state's pattern. In 2026 the
    abortion-rights side was NO. Returns (leaders, repeated).
    """
    a3 = "mo_20261103_amendment_3"
    dem = registered[registered["measure_id"] == a3].set_index("fips")["dem_two_party_2024"]
    v24 = receipts[receipts["measure"] == "abortion_2024"].set_index("fips")["county_share"]
    v26 = results[results["measure_id"] == a3].set_index("fips")
    share_26 = v26["no_votes"] / (v26["yes_votes"] + v26["no_votes"])
    red = dem.index[dem < 0.35]
    return repeat_leaders(
        issue_resistance(v24, dem).reindex(red), issue_resistance(share_26, dem).reindex(red)
    )
