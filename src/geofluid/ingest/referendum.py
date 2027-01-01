"""Ingest official referendum results into a county panel.

Referendums are the engine's purest fuel: actual county-level votes on
TOPICS (abortion, marijuana, wages) rather than parties — the data Module 3
needs to measure the gap between a county's partisan identity and its issue
behavior. One loader per state format (Kansas, Kentucky, Ohio, Missouri), all
returning the same panel.

Semantics: the panel carries raw yes/no plus no_share and stays agnostic
about politics. For Kansas 2022 specifically, "NO" preserved abortion
rights — which side is "liberal" is a per-measure fact that belongs to the
analysis layer, never hardcoded here.
"""

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

_SIDE_BY_CANDIDATE_SUFFIX = {'"YES"': "yes_votes", '"NO"': "no_votes"}

# The Kansas SoS workbook keeps most counties in one long sheet and splits
# its four largest into separate WIDE sheets (one column per side, the Yes/No
# labels declared in a data row). This is the main long sheet's name; every
# other sheet is a wide per-county sheet keyed by the county name.
_KS_MAIN_SHEET = "OfficialPrecinctLevelResults"
_AMENDMENT_COLUMN_PREFIX = "Constitutional Amendment"


def _side(candidate: str) -> str:
    """Map the official candidate string to a referendum side, loudly."""
    for suffix, side in _SIDE_BY_CANDIDATE_SUFFIX.items():
        if candidate.strip().endswith(suffix):
            return side
    raise ValueError(f"Unexpected referendum candidate label: {candidate!r}")


def _require_both_sides(df: pd.DataFrame) -> None:
    """A referendum has exactly two sides. A county that reports only one (a
    dropped row, a parse slip) must fail loudly — otherwise the pivot pads the
    missing side to 0 and emits a fabricated no_share that looks real. Each
    county must contribute both a "yes_votes" and a "no_votes"."""
    distinct_sides = df.groupby("name")["side"].nunique()
    bad = sorted(distinct_sides[distinct_sides != 2].index)
    if bad:
        raise ValueError(f"Counties not reporting both a Yes and a No row: {bad}")


def _assemble_referendum_panel(df: pd.DataFrame, votes_col: str) -> pd.DataFrame:
    """Pivot a long (fips, side, <votes_col>) frame into the canonical
    referendum panel: yes_votes, no_votes, total_votes, and no_share =
    NO / (YES + NO), one row per county, sorted by FIPS. Every per-state loader
    funnels through here so all sources — whatever their raw format — emit an
    identical schema for the dissonance layer to consume.
    """
    panel = (
        df.pivot_table(index="fips", columns="side", values=votes_col, aggfunc="sum", fill_value=0)
        .reindex(columns=["yes_votes", "no_votes"], fill_value=0)
        .reset_index()
    )
    panel[["yes_votes", "no_votes"]] = panel[["yes_votes", "no_votes"]].astype("int64")
    panel["total_votes"] = panel["yes_votes"] + panel["no_votes"]
    panel["no_share"] = panel["no_votes"] / panel["total_votes"]
    return panel.sort_values("fips", ignore_index=True).loc[
        :, ["fips", "yes_votes", "no_votes", "total_votes", "no_share"]
    ]


def load_ks_referendum(raw: pd.DataFrame, county_fips: Mapping[str, str]) -> pd.DataFrame:
    """Aggregate the Kansas precinct file to the county referendum panel.

    Counties arrive as names; the caller supplies the name->FIPS mapping
    (built from the project boundary file). Unknown names and unexpected
    candidate labels raise — silent dropping would shrink the panel
    invisibly, and a referendum has exactly two sides.
    """
    df = raw.loc[:, ["County", "Candidate", "Votes"]].copy()
    df["side"] = df["Candidate"].map(_side)

    names = df["County"].str.upper()
    unknown = sorted(set(names) - set(county_fips))
    if unknown:
        raise ValueError(f"County names with no FIPS mapping: {unknown}")
    df["fips"] = names.map(dict(county_fips))
    df["name"] = names
    _require_both_sides(df)
    return _assemble_referendum_panel(df, "Votes")


def _normalize_ky_county(name: str) -> str:
    """Map a KY result line's county name to the boundary-file join key.

    The KY export names counties "Adair County"; the FIPS map is keyed by the
    Census NAME field uppercased ("ADAIR"). Strip the suffix and upcase.
    """
    return name.removesuffix(" County").strip().upper()


def load_ky_referendum(path: str | Path, county_fips: Mapping[str, str]) -> pd.DataFrame:
    """Load the Kentucky Nov-2022 Amendment 2 panel from the SoS text export.

    A different source format from Kansas (plain text, not the precinct
    workbook), so a KY-specific reader — but it emits the SAME canonical panel
    (fips, yes_votes, no_votes, total_votes, no_share) so the dissonance layer
    consumes both identically. The file is a title line followed by per-county
    blocks: a "<X> County" name line, an estimate line, a tab-separated
    "Choices" header, and one "Yes" and one "No" row. Votes are read from the
    Total Votes column by the Yes/No label; the source's percent column (its
    own rounding) is ignored.
    """
    rows: list[dict[str, object]] = []
    current_fips: str | None = None
    current_name: str | None = None
    for raw_line in Path(path).read_text().splitlines():
        # A blank or junk line (title, estimate, header) falls through
        # harmlessly: its first cell is neither "Yes"/"No" nor a "... County"
        # name, so it matches no branch below and is skipped.
        line = raw_line.strip()
        cells = line.split("\t")
        label = cells[0].strip()
        if label in ("Yes", "No"):
            side = "yes_votes" if label == "Yes" else "no_votes"
            votes = int(cells[1].strip().replace(",", ""))
            rows.append({"fips": current_fips, "name": current_name, "side": side, "votes": votes})
        elif line.endswith("County"):
            current_name = _normalize_ky_county(line)
            if current_name not in county_fips:
                raise ValueError(f"County name with no FIPS mapping: {current_name!r}")
            current_fips = county_fips[current_name]

    df = pd.DataFrame(rows)

    _require_both_sides(df)
    return _assemble_referendum_panel(df, "votes")


def load_oh_referendum(
    path: str | Path, county_fips: Mapping[str, str], issue: int = 1
) -> pd.DataFrame:
    """Load an Ohio Nov-2023 statewide issue panel from the SoS canvass workbook.

    A third source format: the official precinct-summary workbook. Its one sheet
    ("Statewide Issues") carries the real column header on the third row (two
    title rows above it, hence header=2) and reports BOTH statewide issues side
    by side — Issue 1 (abortion) in the first Yes/No pair, Issue 2 (cannabis) in
    the second, which pandas dedups to Yes/No and Yes.1/No.1. `issue` selects
    which (1 = abortion, the default; 2 = cannabis). Politics stays with the
    analysis layer: a YES established abortion rights and a YES legalized
    cannabis, but the panel reports raw yes/no + no_share like every other
    state's, so the contest panel orients each.
    """
    issue_columns = {1: ("Yes", "No"), 2: ("Yes.1", "No.1")}
    if issue not in issue_columns:
        raise ValueError(f"issue must be 1 (abortion) or 2 (cannabis), got {issue}")
    yes_col, no_col = issue_columns[issue]

    df = pd.read_excel(path, sheet_name="Statewide Issues", header=2)

    # The sheet opens with two summary rows ("Total", "Percentage") that are not
    # counties. Drop them before aggregating — summing the Total row would
    # double the statewide count (the Bug #11 coexisting-totals pattern).
    df = df[~df["County Name"].isin(["Total", "Percentage"])]

    names = df["County Name"].astype(str).str.upper()
    unknown = sorted(set(names) - set(county_fips))
    if unknown:
        raise ValueError(f"County names with no FIPS mapping: {unknown}")
    long = pd.DataFrame(
        {"fips": names.map(dict(county_fips)), "yes_votes": df[yes_col], "no_votes": df[no_col]}
    ).melt(id_vars="fips", var_name="side", value_name="votes")
    return _assemble_referendum_panel(long, "votes")


def _wide_county_sheet_to_long(county_name: str, sheet: pd.DataFrame) -> pd.DataFrame:
    """Normalize one wide per-county sheet into the long (County, Candidate,
    Votes) shape the aggregator consumes.

    The two vote columns both start with "Constitutional Amendment"; which is
    Yes and which is No is declared in the data row whose two cells read
    YES/NO (a leading "NON" junk row precedes it in most counties). The
    county's count is taken from the sheet's own "COUNTY TOTALS" row, which is
    the SoS's authoritative figure — in Shawnee and Wyandotte it EXCEEDS the
    precinct sum because it includes provisional/advance votes not attributed
    to any precinct line, so summing precincts would silently drop real votes.
    """
    value_cols = [c for c in sheet.columns if str(c).startswith(_AMENDMENT_COLUMN_PREFIX)]
    side_label: dict[object, str] = {}
    for i in range(len(sheet)):
        cells = {str(sheet[c].iloc[i]).strip().upper() for c in value_cols}
        if cells == {"YES", "NO"}:
            side_label = {c: str(sheet[c].iloc[i]).strip().upper() for c in value_cols}
            break
    if not side_label:
        raise ValueError(f"No YES/NO marker row found in wide sheet for {county_name!r}")

    names = sheet["PRECINCT NAME"].astype(str).str.strip().str.upper()
    totals_rows = sheet[names == "COUNTY TOTALS"]
    if len(totals_rows) != 1:
        raise ValueError(
            f"Expected exactly one COUNTY TOTALS row in {county_name!r}, found {len(totals_rows)}"
        )
    totals = totals_rows.iloc[0]

    return pd.DataFrame(
        [
            {
                "County": county_name,
                "Candidate": f'Amendment, Constitutional - "{side_label[col]}"',
                "Votes": float(pd.to_numeric(totals[col])),
            }
            for col in value_cols
        ]
    )


def load_ks_referendum_workbook(path: str | Path, county_fips: Mapping[str, str]) -> pd.DataFrame:
    """Load the full Kansas referendum panel from the official workbook.

    Most counties are in the long main sheet; the four largest are split into
    separate WIDE sheets keyed by county name. Both layouts are normalized to
    the long shape and aggregated together — so the panel is complete, not
    the ~52% the main sheet alone yields (the gap the acceptance run caught).
    """
    workbook = pd.read_excel(path, sheet_name=None)
    long_frames = [workbook[_KS_MAIN_SHEET].loc[:, ["County", "Candidate", "Votes"]]]
    for sheet_name, sheet in workbook.items():
        if sheet_name == _KS_MAIN_SHEET:
            continue
        long_frames.append(_wide_county_sheet_to_long(sheet_name, sheet))
    return load_ks_referendum(pd.concat(long_frames, ignore_index=True), county_fips)


def parse_mo_canvass(
    pages: Iterable[str],
    contest: str,
    county_fips: Mapping[str, str],
) -> pd.DataFrame:
    """Parse Missouri SoS canvass text pages for one contest into the
    canonical referendum panel.

    The canvass repeats a "<contest> YES NO Total" header on every page of
    a contest's section, followed by "<name> <yes> <no> <total>" rows and a
    final statewide "Total" row. Jurisdictions are the 114 counties plus
    St. Louis City and Kansas City — KC spans four counties, so which fips
    (or pseudo-code) it maps to is the caller's explicit policy via
    county_fips.
    """
    header = f"{contest} YES NO Total"
    row_re = re.compile(r"^([A-Za-z .'\-]+?)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)$")

    names: list[str] = []
    yes_votes: list[int] = []
    no_votes: list[int] = []
    total_row: tuple[int, int] | None = None
    for page in pages:
        if header not in page:
            continue
        for line in page.splitlines():
            match = row_re.match(line.strip())
            if match is None:
                continue
            yes = int(match.group(2).replace(",", ""))
            no = int(match.group(3).replace(",", ""))
            if match.group(1) == "Total":
                total_row = (yes, no)
                continue
            names.append(match.group(1))
            yes_votes.append(yes)
            no_votes.append(no)

    # The canvass's own statewide Total row is the built-in integrity
    # check: if our jurisdictions don't reproduce it, we mis-parsed
    # (missed a page, split a row) — refuse rather than ship short counts.
    if total_row is None:
        raise ValueError(f"{contest}: no statewide Total row found — truncated section?")
    parsed = (sum(yes_votes), sum(no_votes))
    if parsed != total_row:
        raise ValueError(
            f"{contest}: parsed jurisdictions sum to {parsed} but the canvass "
            f"Total row says {total_row}"
        )

    return _mo_jurisdictions_to_panel(contest, names, yes_votes, no_votes, county_fips)


def _mo_jurisdictions_to_panel(
    contest: str,
    names: list[str],
    yes_votes: list[int],
    no_votes: list[int],
    county_fips: Mapping[str, str],
) -> pd.DataFrame:
    """Shared tail of the Missouri loaders: map jurisdiction names to fips
    (loudly refusing unknown ones) and assemble the canonical panel."""
    long = pd.DataFrame({"name": names, "yes_votes": yes_votes, "no_votes": no_votes})
    long["fips"] = long["name"].map(dict(county_fips))
    unmapped = long.loc[long["fips"].isna(), "name"]
    if len(unmapped) > 0:
        raise ValueError(
            f"{contest}: jurisdiction(s) missing from county_fips: "
            f"{sorted(unmapped)} — Kansas City and St. Louis City need an "
            "explicit mapping decision, never a silent drop"
        )
    melted = long.melt(
        id_vars=["fips"],
        value_vars=["yes_votes", "no_votes"],
        var_name="side",
        value_name="votes",
    )
    return _assemble_referendum_panel(melted, "votes")


def parse_mo_enr_results(text: str, county_fips: Mapping[str, str]) -> pd.DataFrame:
    """Parse the rendered text of a Missouri SoS Election Night Results race
    page (enr.sos.mo.gov, "Pick a Race") into the canonical referendum panel.

    Why a second Missouri loader: the SoS certifies results weeks before it
    posts the canvass PDF (the Aug 4 2026 primary was certified 2026-08-25
    and the PDF was still absent on 2026-09-14), but the portal serves the
    same certified county numbers immediately. Its text carries a statewide
    block -- "<tab>YES<tab><votes><tab><pct>" and the NO twin -- followed by a
    tab-separated "County / YES / NO" table, one row per jurisdiction (the
    canvass's 116). The statewide block is the built-in integrity check: the
    parsed jurisdictions must reproduce it exactly or we mis-parsed.
    """
    statewide: dict[str, int] = {}
    for side in ("YES", "NO"):
        match = re.search(rf"^[^\t\n]*\t{side}\t([\d,]+)\t", text, flags=re.MULTILINE)
        if match is None:
            raise ValueError(f"ENR page: no statewide {side} total found")
        statewide[side] = int(match.group(1).replace(",", ""))

    names: list[str] = []
    yes_votes: list[int] = []
    no_votes: list[int] = []
    row_re = re.compile(r"^([A-Za-z][A-Za-z .'\-]*?)\t([\d,]+)\t([\d,]+)$")
    in_table = False
    for line in text.splitlines():
        if line.startswith("County\tYES\tNO"):
            in_table = True
            continue
        if not in_table:
            continue
        match = row_re.match(line.rstrip("\r"))
        if match is None:
            continue
        names.append(match.group(1))
        yes_votes.append(int(match.group(2).replace(",", "")))
        no_votes.append(int(match.group(3).replace(",", "")))

    parsed = (sum(yes_votes), sum(no_votes))
    if parsed != (statewide["YES"], statewide["NO"]):
        raise ValueError(
            f"ENR page: parsed jurisdictions sum to {parsed} but the statewide "
            f"block says {(statewide['YES'], statewide['NO'])}"
        )
    return _mo_jurisdictions_to_panel("ENR page", names, yes_votes, no_votes, county_fips)


def load_mo_referendum(
    path: str | Path,
    contest: str,
    county_fips: Mapping[str, str],
) -> pd.DataFrame:
    """Load one contest from a Missouri SoS official canvass PDF.

    Thin extraction shell: pdfplumber renders page text, parse_mo_canvass
    (unit-tested) does all the work. Definition of done for each new
    canvass is a real-data acceptance run against the certified statewide
    totals (TDD_CONTRACT.md, Bugs #10-12).
    """
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return parse_mo_canvass(pages, contest, county_fips)
