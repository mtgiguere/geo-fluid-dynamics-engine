"""Tests for the Mexico ingest: the 2022 presidential recall and the 2018
presidential election it is compared with.

Mexico is the portability test: another country, language and election
authority, and the same engine. Two sources meet here.

* INE's casilla files (`..._COMPUTOS_RM2022.csv`, `presidencia.csv`). Latin-1
  text; a preamble that states the national totals; then one row per polling table, keyed by
  state and electoral section, with no municipality.
* The section history kept by Eric Magar (github.com/emagar/mxDistritos, MIT;
  Magar, Trelles, Altman and McDonald 2017, Political Geography 57). It says
  which municipality each section belongs to.

INE writes the totals into its own file, so every load can check itself: a
file that does not add up to its own header is refused, as in Missouri.
"""

import pandas as pd
import pytest

from geofluid.ingest.mexico import (
    municipio_panel,
    municipio_votes,
    parse_pres2018,
    parse_rm2022,
    recall_coverage,
    section_municipios,
)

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


# The 2018 ballot let a voter mark any of a coalition's parties, alone or
# together, so one candidate's votes are spread over up to seven columns.
PRES_COLUMNS = [
    *("PAN", "PRI", "PRD", "PVEM", "PT", "MOVIMIENTO CIUDADANO", "NUEVA ALIANZA", "MORENA"),
    *("ENCUENTRO SOCIAL", "PAN_PRD_MC", "PAN_PRD", "PAN_MC", "PRD_MC", "PRI_PVEM_NA"),
    *("PRI_PVEM", "PRI_NA", "PVEM_NA", "PT_MORENA_PES", "PT_MORENA", "PT_PES", "MORENA_PES"),
    *("CAND_IND_01", "CAND_IND_02", "CNR", "VN"),
]


def _pres2018(rows: list[dict[str, object]], *, total: str, actas: str) -> str:
    """The 2018 presidential file in miniature: pipes, thousands commas in the
    preamble, and two nameless columns at the end of the header. Each row is
    one polling table of state 1, section 338, with the votes given."""
    body = [
        "|".join(
            ["'010338B0100'", "1", "0338"]
            + [str(row.get(c, row.get("every", 0))) for c in PRES_COLUMNS]
        )
        for row in rows
    ]
    return "\n".join(
        [
            "sep=|",
            "PRESIDENCIA",
            "21:30 (UTC-5)",
            "ACTAS_ESPERADAS|ACTAS_COMPUTADAS|TOTAL_VOTOS",
            f"{actas}|{actas}|{total}",
            "",
            "|".join(["CLAVE_CASILLA", "ID_ESTADO", "SECCION", *PRES_COLUMNS, "", ""]),
            *body,
        ]
    )


def test_a_candidate_gets_every_vote_for_any_mix_of_the_coalition() -> None:
    """Column i of the ballot (counting from 0) holds 2**i votes, so every
    total names exactly which columns went into it. Lopez Obrador is PT (4),
    MORENA (7), ENCUENTRO SOCIAL (8) and their four mixes (17-20):
    16 + 128 + 256 + 131072 + 262144 + 524288 + 1048576 = 1966480. Anaya:
    0, 2, 5, 9-12 = 1 + 4 + 32 + 512 + 1024 + 2048 + 4096 = 7717. Meade:
    1, 3, 6, 13-16 = 2 + 8 + 64 + 8192 + 16384 + 32768 + 65536 = 122954.
    Zavala 2**21, Rodriguez 2**22, unregistered names 2**23, null 2**24. All
    25 columns add to 2**25 - 1 = 33,554,431."""
    votes = {column: 2**i for i, column in enumerate(PRES_COLUMNS)}

    out = parse_pres2018(_pres2018([votes], total="33,554,431", actas="1"))

    assert out.to_dict("records") == [
        {
            "state": 1,
            "section": 338,
            "lopez_obrador": 1966480,
            "anaya": 7717,
            "meade": 122954,
            "zavala": 2**21,
            "rodriguez": 2**22,
            "unregistered": 2**23,
            "null_votes": 2**24,
        }
    ]


def test_a_table_that_was_never_counted_is_no_result_not_zero_votes() -> None:
    """INE writes "-" in every column of the 209 polling tables it never
    counted. The header still counts them as tables (2 here), but a table
    with no count is not a place where nobody voted, so it gives no row."""
    text = _pres2018([{"MORENA": 10}, {"every": "-"}], total="10", actas="2")

    assert parse_pres2018(text)["lopez_obrador"].tolist() == [10]


def test_candidate_votes_add_up_by_municipality() -> None:
    """Sections 1 and 2 are both in 01001: 10 + 20 = 30 for one candidate and
    4 + 1 = 5 for the other. The 7 votes from abroad (section 0) are in no
    municipality."""
    table = pd.DataFrame(
        {
            "state": [1, 1, 1],
            "section": [1, 2, 0],
            "lopez_obrador": [10, 20, 7],
            "anaya": [4, 1, 0],
        }
    )

    out = municipio_votes(table, _sections([(1, 1, "01001"), (1, 2, "01001")]))

    assert out.to_dict("records") == [{"fips": "01001", "lopez_obrador": 30, "anaya": 5}]


def test_each_municipality_says_how_the_recall_reached_it() -> None:
    """INE grouped sections into voting units and put each unit's table in one
    host section. 01001 has votes of its own. 01002's section is in INE's
    list of units but no table stood there: it voted with a neighbour. 01003
    is in no unit at all: no vote was recorded there, which is a different
    fact and must not be painted as the same one."""
    units = pd.DataFrame({"state": [1, 1], "section": [1, 2]})
    sections = _sections([(1, 1, "01001"), (1, 2, "01002"), (1, 3, "01003")])

    out = recall_coverage(units, sections, voted={"01001"})

    assert out.to_dict() == {"01001": "own", "01002": "neighbour", "01003": "none"}
