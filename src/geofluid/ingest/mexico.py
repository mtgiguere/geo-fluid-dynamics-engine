"""Ingest Mexico's 2022 presidential recall and 2018 presidential election.

The portability test of the engine. INE, Mexico's election authority,
publishes one row per polling table, keyed by state and electoral section.
The recall comes out as the same canonical referendum panel the US states
produce, with the five-digit INEGI municipality code in the `fips` column, so
everything downstream can run unchanged; 2018 supplies the partisan side.
"""

import io

import pandas as pd

from geofluid.ingest.referendum import _assemble_referendum_panel

_COLUMN_STARTS = {
    "ID_ENTIDAD": "state",
    "SECCI": "section",
    "QUE_SE_LE_REVOQUE": "yes_votes",
    "QUE_SIGA": "no_votes",
    "NULOS": "null_votes",
}


# Each 2018 candidate's columns: the coalition's parties and every mix of them
# (INE's presidencia_candidaturas_2018.csv). MC is Movimiento Ciudadano, PES
# is Encuentro Social, NA is Nueva Alianza.
_PRES2018 = {
    "lopez_obrador": [
        *("PT", "MORENA", "ENCUENTRO SOCIAL"),
        *("PT_MORENA_PES", "PT_MORENA", "PT_PES", "MORENA_PES"),
    ],
    "anaya": [
        *("PAN", "PRD", "MOVIMIENTO CIUDADANO"),
        *("PAN_PRD_MC", "PAN_PRD", "PAN_MC", "PRD_MC"),
    ],
    "meade": [
        *("PRI", "PVEM", "NUEVA ALIANZA"),
        *("PRI_PVEM_NA", "PRI_PVEM", "PRI_NA", "PVEM_NA"),
    ],
    "zavala": ["CAND_IND_01"],
    "rodriguez": ["CAND_IND_02"],
    "unregistered": ["CNR"],
    "null_votes": ["VN"],
}


def _read_ine(text: str, sep: str) -> tuple[pd.DataFrame, dict[str, int]]:
    """An INE results file: its polling tables as text, and the number of
    tables and of ballots its own preamble states."""
    lines = text.splitlines()
    header = next(i for i, line in enumerate(lines) if line.startswith("CLAVE_CASILLA"))
    at = next(i for i, line in enumerate(lines) if line.startswith("ACTAS_ESPERADAS"))
    preamble = dict(zip(lines[at].split(sep), lines[at + 1].split(sep), strict=True))
    stated = {
        key: int(preamble[key].replace(",", "")) for key in ("ACTAS_COMPUTADAS", "TOTAL_VOTOS")
    }
    body = io.StringIO("\n".join(lines[header:]))
    return pd.read_csv(body, sep=sep, dtype=str, index_col=False), stated


def _check_against_header(
    source: str, votes: pd.DataFrame, tables: int, stated: dict[str, int]
) -> None:
    """Refuse a file that does not add up to the totals it states itself."""
    ballots = int(votes.to_numpy().sum())
    if ballots != stated["TOTAL_VOTOS"]:
        raise ValueError(
            f"{source}: read {ballots} ballots, the header says {stated['TOTAL_VOTOS']}"
        )
    if tables != stated["ACTAS_COMPUTADAS"]:
        raise ValueError(
            f"{source}: read {tables} polling tables, the header says {stated['ACTAS_COMPUTADAS']}"
        )


def parse_rm2022(text: str) -> pd.DataFrame:
    """INE's recall file as one row per polling table: state, section and votes.

    YES is the thing proposed (revoke the mandate) and NO is the president
    continuing. Which side is "progressive" is the caller's decision.
    """
    raw, stated = _read_ine(text, ",")
    # Matched by how they start: the rest of two names carries accents that
    # depend on how the file was decoded.
    names = {
        column: name
        for column in raw.columns
        for start, name in _COLUMN_STARTS.items()
        if column.startswith(start)
    }
    out = raw.rename(columns=names).loc[:, list(_COLUMN_STARTS.values())].astype("int64")
    _check_against_header("RM2022", out.drop(columns=["state", "section"]), len(out), stated)
    return out


def parse_pres2018(text: str) -> pd.DataFrame:
    """INE's 2018 presidential file as one row per polling table: state,
    section and the votes of each candidate, summed over the coalition."""
    tables, stated = _read_ine(text, "|")
    ballot = [column for columns in _PRES2018.values() for column in columns]
    # "-" in every column is INE's mark for a table that was never counted.
    raw = tables[~(tables[ballot] == "-").all(axis=1)]
    out = raw.loc[:, ["ID_ESTADO", "SECCION"]].astype("int64")
    out.columns = ["state", "section"]
    for candidate, columns in _PRES2018.items():
        out[candidate] = raw[columns].astype("int64").sum(axis=1)
    _check_against_header("2018", out.drop(columns=["state", "section"]), len(tables), stated)
    return out.reset_index(drop=True)


def section_municipios(history: pd.DataFrame, *, on_map: set[str], year: int) -> pd.DataFrame:
    """Which municipality each electoral section belongs to, in map codes.

    `history` is Magar's section table read as text; `on_map` is the set of
    five-digit INEGI codes the map draws. A municipality created after the map
    is folded into the one its sections belonged to in `year`: INE and INEGI
    number municipalities differently, so the parent is found through sections
    that had the same INE code that year and are on the map today.
    """
    fips = history["inegi"].str.zfill(5)
    earlier = history[f"ife{year}"]
    drawn = fips.isin(on_map)
    candidates = fips[drawn].groupby(earlier[drawn])
    parent = candidates.first().where(candidates.nunique() == 1)
    lost = sorted(set(fips[~drawn & fips.notna() & earlier.map(parent).isna()]))
    if lost:
        raise ValueError(f"municipalities not on the map, with no single parent in {year}: {lost}")
    return pd.DataFrame(
        {
            "state": history["edon"].astype("int64"),
            "section": history["seccion"].astype("int64"),
            "fips": fips.where(drawn, earlier.map(parent)),
        }
    )


def municipio_votes(table: pd.DataFrame, sections: pd.DataFrame) -> pd.DataFrame:
    """Every vote column of a polling-table frame, added up by municipality.

    Ballots cast abroad (section 0) have no place on the map and are left out.
    """
    placed = table[table["section"] != 0].merge(sections, on=["state", "section"], how="left")
    homeless = placed.loc[placed["fips"].isna(), ["state", "section"]].drop_duplicates()
    if len(homeless) > 0:
        pairs = sorted((int(s), int(k)) for s, k in homeless.to_numpy())
        raise ValueError(f"(state, section) with votes but no municipality: {pairs[:20]}")
    return placed.drop(columns=["state", "section"]).groupby("fips").sum().reset_index()


def municipio_panel(casillas: pd.DataFrame, sections: pd.DataFrame) -> pd.DataFrame:
    """Polling tables added up to the canonical referendum panel, one row per
    municipality that hosted at least one table."""
    votes = municipio_votes(casillas, sections).melt(
        id_vars=["fips"], value_vars=["yes_votes", "no_votes"], var_name="side", value_name="votes"
    )
    return _assemble_referendum_panel(votes, "votes")


def recall_coverage(
    units: pd.DataFrame, sections: pd.DataFrame, *, voted: set[str]
) -> "pd.Series[str]":
    """How the 2022 recall reached each municipality: "own" (a polling table
    stood there), "neighbour" (its sections voted at a table elsewhere) or
    "none" (INE's list of voting units has none of its sections).

    `units` is INE's CATALOGO_UNIDADES_TERRITORIALES as (state, section);
    `voted` is the municipalities with results.
    """
    listed = set(units.merge(sections, on=["state", "section"])["fips"])
    fips = pd.Series(sorted(set(sections["fips"].dropna())))
    status = fips.map(lambda f: "own" if f in voted else "neighbour" if f in listed else "none")
    return status.set_axis(fips)
