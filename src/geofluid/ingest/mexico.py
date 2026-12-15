"""Ingest Mexico's 2022 presidential recall (revocacion de mandato).

The portability test of the engine. INE, Mexico's election authority,
publishes one row per polling table, keyed by state and electoral section.
Output is the same canonical referendum panel the US states produce, with the
five-digit INEGI municipality code in the `fips` column, so everything
downstream runs unchanged.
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


def parse_rm2022(text: str) -> pd.DataFrame:
    """INE's recall file as one row per polling table: state, section and votes.

    YES is the thing proposed (revoke the mandate) and NO is the president
    continuing. Which side is "progressive" is the caller's decision.
    """
    lines = text.splitlines()
    header = next(i for i, line in enumerate(lines) if line.startswith("CLAVE_CASILLA"))
    raw = pd.read_csv(io.StringIO("\n".join(lines[header:])), index_col=False, low_memory=False)
    # Matched by how they start: the rest of two names carries accents that
    # depend on how the file was decoded.
    names = {
        column: name
        for column in raw.columns
        for start, name in _COLUMN_STARTS.items()
        if column.startswith(start)
    }
    out = raw.rename(columns=names).loc[:, list(_COLUMN_STARTS.values())].astype("int64")
    stated = next(
        dict(zip(lines[i].split(","), lines[i + 1].split(","), strict=True))
        for i in range(header)
        if lines[i].startswith("ACTAS_ESPERADAS")
    )
    ballots = int(out[["yes_votes", "no_votes", "null_votes"]].to_numpy().sum())
    if ballots != int(stated["TOTAL_VOTOS"]):
        raise ValueError(f"RM2022: read {ballots} ballots, the header says {stated['TOTAL_VOTOS']}")
    if len(out) != int(stated["ACTAS_COMPUTADAS"]):
        raise ValueError(
            f"RM2022: read {len(out)} polling tables, the header says {stated['ACTAS_COMPUTADAS']}"
        )
    return out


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


def municipio_panel(casillas: pd.DataFrame, sections: pd.DataFrame) -> pd.DataFrame:
    """Polling tables added up to the canonical referendum panel, one row per
    municipality that hosted at least one table. Ballots cast abroad (section
    0) have no place on the map and are left out."""
    placed = casillas[casillas["section"] != 0].merge(sections, on=["state", "section"], how="left")
    homeless = placed.loc[placed["fips"].isna(), ["state", "section"]].drop_duplicates()
    if len(homeless) > 0:
        pairs = sorted((int(s), int(k)) for s, k in homeless.to_numpy())
        raise ValueError(f"(state, section) with votes but no municipality: {pairs[:20]}")
    votes = placed.melt(
        id_vars=["fips"], value_vars=["yes_votes", "no_votes"], var_name="side", value_name="votes"
    )
    return _assemble_referendum_panel(votes, "votes")
