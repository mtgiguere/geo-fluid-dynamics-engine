"""Tests for the Mexico ingest: the 2022 presidential recall.

Mexico is the portability test: another country, language and election
authority, and the same engine. Two sources meet here.

* INE's casilla file (`..._COMPUTOS_RM2022.csv`). Latin-1 text; a preamble
  that states the national totals; then one row per polling table, keyed by
  state and electoral section, with no municipality.
* The section history kept by Eric Magar (github.com/emagar/mxDistritos, MIT;
  Magar, Trelles, Altman and McDonald 2017, Political Geography 57). It says
  which municipality each section belongs to.

INE writes the totals into its own file, so every load can check itself: a
file that does not add up to its own header is refused, as in Missouri.
"""

import pandas as pd
import pytest

from geofluid.ingest.mexico import municipio_panel, parse_rm2022, section_municipios

REVOKE = "QUE_SE_LE_REVOQUE_EL_MANDATO_POR_PÉRDIDA_DE_LA_CONFIANZA"
KEEP = "QUE_SIGA_EN_LA_PRESIDENCIA_DE_LA_REPÚBLICA"


def _rm2022(rows: list[tuple[int, str, int, int, int]], *, total: int, actas: int) -> str:
    """The recall file in miniature, preamble and all. Each row is (state,
    section, revoke, keep, null); sections keep INE's zero padding."""
    body = [
        f"'{s:02d}{sec}B0100',{s},{sec},{rev},{keep},{null},{rev + keep + null}"
        for s, sec, rev, keep, null in rows
    ]
    return "\n".join(
        [
            "sep=,",
            "REVOCACION MANDATO 2022",
            "11/04/2022 18:45 (UTC-5)",
            "ACTAS_ESPERADAS,ACTAS_COMPUTADAS,PORCENTAJE_ACTAS_COMPUTADAS,TOTAL_VOTOS",
            f'{actas},{actas},="100.0000",{total}',
            "",
            f"CLAVE_CASILLA,ID_ENTIDAD,SECCIÓN,{REVOKE},{KEEP},NULOS,TOTAL_VOTOS_CALCULADOS",
            *body,
        ]
    )


def test_a_recall_row_becomes_a_yes_and_a_no_for_its_section() -> None:
    """The question put to voters was whether to recall the president, so
    YES = revoke and NO = let him continue. Section "0338" of state 1 with 22
    revoke, 413 continue and 9 null is (1, 338, 22, 413, 9): 444 ballots,
    the total its header states."""
    text = _rm2022([(1, "0338", 22, 413, 9)], total=444, actas=1)

    assert parse_rm2022(text).to_dict("records") == [
        {"state": 1, "section": 338, "yes_votes": 22, "no_votes": 413, "null_votes": 9}
    ]


def test_a_file_that_does_not_add_up_to_its_own_header_is_refused() -> None:
    """One polling table with 22 + 413 + 9 = 444 ballots under a header that
    claims 445: a ballot was lost in reading, and the error says both."""
    text = _rm2022([(1, "0338", 22, 413, 9)], total=445, actas=1)

    with pytest.raises(ValueError, match="444.*445"):
        parse_rm2022(text)


def test_a_missing_polling_table_is_refused_even_when_the_votes_add_up() -> None:
    """The header promises 2 polling tables and the file holds 1. If the
    missing one had no ballots the vote totals would still agree, so the
    count of tables is checked as well."""
    text = _rm2022([(1, "0338", 22, 413, 9)], total=444, actas=2)

    with pytest.raises(ValueError, match="1 polling tables.*2"):
        parse_rm2022(text)


def _history(rows: list[tuple[str, str, str | None, str]]) -> pd.DataFrame:
    """The section history in miniature, read as text: (state, section, INEGI
    municipality today, INE municipality in 2021)."""
    return pd.DataFrame(rows, columns=["edon", "seccion", "inegi", "ife2021"])


def test_a_section_gets_its_municipality_as_a_five_digit_code() -> None:
    """The history writes Aguascalientes as 1001; the map's key is the
    five-digit INEGI code, "01001" (state 01, municipality 001)."""
    out = section_municipios(_history([("1", "338", "1001", "1001")]), on_map={"01001"}, year=2021)

    assert out.to_dict("records") == [{"state": 1, "section": 338, "fips": "01001"}]


def test_a_municipality_newer_than_the_map_is_folded_into_its_parent() -> None:
    """Eldorado (25019) was split from Culiacan (25006) after the map was
    drawn. Its section 900 carried INE code 25006 in 2021, the code Culiacan's
    section 800 still has, so on a map without Eldorado it is Culiacan."""
    history = _history(
        [("25", "800", "25006", "25006"), ("25", "900", "25019", "25006")],
    )

    out = section_municipios(history, on_map={"25006"}, year=2021)

    assert out["fips"].tolist() == ["25006", "25006"]


def test_two_possible_parents_are_refused_not_guessed() -> None:
    """Section 900's 2021 code, 25006, is shared by sections now in 25006 and
    in 25007. Nothing in the table says which is the parent, and taking the
    first would move real votes on a coin flip."""
    history = _history(
        [
            ("25", "800", "25006", "25006"),
            ("25", "801", "25007", "25006"),
            ("25", "900", "25019", "25006"),
        ],
    )

    with pytest.raises(ValueError, match="25019"):
        section_municipios(history, on_map={"25006", "25007"}, year=2021)


def _casillas(rows: list[tuple[int, int, int, int]]) -> pd.DataFrame:
    """Parsed polling tables: (state, section, yes, no)."""
    return pd.DataFrame(rows, columns=["state", "section", "yes_votes", "no_votes"])


def _sections(rows: list[tuple[int, int, str]]) -> pd.DataFrame:
    """Section to municipality: (state, section, fips)."""
    return pd.DataFrame(rows, columns=["state", "section", "fips"])


def test_polling_tables_add_up_to_the_canonical_municipality_panel() -> None:
    """Sections 1 and 2 are both in 01001: yes 10 + 20 = 30, no 40 + 30 = 70,
    so no_share = 70 / 100. Section 1 of state 2 is a different place from
    section 1 of state 1. The columns are the US states' referendum panel."""
    panel = municipio_panel(
        _casillas([(1, 1, 10, 40), (1, 2, 20, 30), (2, 1, 5, 15)]),
        _sections([(1, 1, "01001"), (1, 2, "01001"), (2, 1, "02001")]),
    )

    assert panel.to_dict("records") == [
        {"fips": "01001", "yes_votes": 30, "no_votes": 70, "total_votes": 100, "no_share": 0.7},
        {"fips": "02001", "yes_votes": 5, "no_votes": 15, "total_votes": 20, "no_share": 0.75},
    ]


def test_a_section_with_no_municipality_is_refused() -> None:
    """Section 7 of state 1 is not in the lookup. Left alone, its 50 votes
    would vanish in the groupby (a blank key is dropped silently)."""
    with pytest.raises(ValueError, match=r"\(1, 7\)"):
        municipio_panel(_casillas([(1, 7, 10, 40)]), _sections([(1, 1, "01001")]))


def test_votes_from_abroad_belong_to_no_municipality() -> None:
    """INE files ballots cast abroad under section 0 (in 2022 under state 0
    too). They count in the national total but happened in no place on the
    map, so the panel leaves them out instead of refusing the file."""
    panel = municipio_panel(
        _casillas([(0, 0, 1915, 6324), (1, 1, 10, 40)]), _sections([(1, 1, "01001")])
    )

    assert panel["total_votes"].tolist() == [50]
