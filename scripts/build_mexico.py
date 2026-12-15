"""Build the Mexico page: `web/public/mexico.html` + `web/public/data/mexico.json`.

The portability demo. The engine was built on US counties; this points it at
Mexico's 2,475 municipalities without changing the measurement: the same
`issue_resistance` that found Missouri's False Bastions compares the 2022
presidential recall with the 2018 presidential vote.

This script only assembles. The votes come through `geofluid.ingest.mexico`
(which refuses a file that does not add up to INE's own totals), the gap from
`geofluid.dissonance`, the shapes from `geofluid.map.svg`. Needs the
gitignored raw data under data/raw/ (see docs/DATA_SOURCES.md).

    uv run python scripts/build_mexico.py
"""

import io
import json
import zipfile
from pathlib import Path

import pandas as pd
import shapefile

from geofluid.dissonance import issue_resistance
from geofluid.ingest.mexico import (
    municipio_panel,
    municipio_votes,
    parse_pres2018,
    parse_rm2022,
    recall_coverage,
    section_municipios,
)
from geofluid.map.svg import grid_paths, lerp_hex

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
DATA_OUT = ROOT / "web/public/data/mexico.json"
HTML_OUT = ROOT / "web/public/mexico.html"
TEMPLATE = ROOT / "scripts/mexico_template.html"
WIDTH = 2400  # grid steps across the country: about 1.3 km each

PALE, TEAL = "#ece8df", "#0b5563"
NEUTRAL, EMBER_DEEP, SLATE_DEEP = "#D8DAD2", "#C8791F", "#2F4A63"
NEIGHBOUR, NO_VOTE = "#b79fd0", "#b3261e"
CANDIDATES = ["lopez_obrador", "anaya", "meade", "zavala", "rodriguez"]
GAP_FULL = 0.20  # the gap, in shares, at which the colour is fully saturated


def _member(archive: zipfile.ZipFile, ending: str) -> bytes:
    return archive.read(next(n for n in archive.namelist() if n.endswith(ending)))


def _shapes(layers: zipfile.ZipFile, name: str, key: str) -> tuple[dict, dict]:
    reader = shapefile.Reader(
        shp=io.BytesIO(_member(layers, f"{name}.shp")),
        dbf=io.BytesIO(_member(layers, f"{name}.dbf")),
        shx=io.BytesIO(_member(layers, f"{name}.shx")),
        encoding="latin-1",
    )
    rings, names = {}, {}
    for item in reader.iterShapeRecords():
        geometry, record = item.shape.__geo_interface__, item.record.as_dict()
        parts = geometry["coordinates"]
        rings[record[key]] = parts if geometry["type"] == "MultiPolygon" else [parts]
        names[record[key]] = record["NOMGEO"]
    return rings, names


def _ramp(value: float, low: float, high: float) -> str:
    return lerp_hex(PALE, TEAL, min(1.0, max(0.0, (value - low) / (high - low))))


def _gap_colour(gap: float) -> str:
    return lerp_hex(NEUTRAL, EMBER_DEEP if gap > 0 else SLATE_DEEP, min(1.0, abs(gap) / GAP_FULL))


def main() -> None:
    inegi = zipfile.ZipFile(RAW / "mx_inegi_mg_202212_20261109/889463770541_s.zip")
    layers = zipfile.ZipFile(io.BytesIO(inegi.read("mg2022_integrado.zip")))
    rings, names = _shapes(layers, "00mun", "CVEGEO")
    state_rings, states = _shapes(layers, "00ent", "CVE_ENT")

    recall_zip = zipfile.ZipFile(
        RAW / "mx_ine_rm2022_20261109/20220411_1845_REVOCACION_MANDATO_2022.zip"
    )
    recall = parse_rm2022(_member(recall_zip, "COMPUTOS_RM2022.csv").decode("latin-1"))
    units = pd.read_csv(
        io.BytesIO(_member(recall_zip, "CATALOGO_UNIDADES_TERRITORIALES_RM2022.csv")),
        encoding="latin-1",
        skiprows=1,
    ).rename(columns={"ID_ENTIDAD": "state", "SECCION": "section"})[["state", "section"]]
    computos = zipfile.ZipFile(RAW / "mx_ine_pres2018_20261109/20180708_2130_CW.zip")
    presidency = zipfile.ZipFile(io.BytesIO(_member(computos, "presidencia.zip")))
    pres = parse_pres2018(_member(presidency, "presidencia.csv").decode("latin-1"))

    history = pd.read_csv(
        RAW / "mx_magar_secciones_20261215/tablaEquivalenciasSeccionalesDesde1994.csv",
        dtype=str,
        low_memory=False,
    )
    sections = section_municipios(history, on_map=set(rings), year=2021)
    panel = municipio_panel(recall, sections).set_index("fips")
    votes = municipio_votes(pres, sections).set_index("fips")
    won = votes["lopez_obrador"] / votes[CANDIDATES].sum(axis=1)
    coverage = recall_coverage(units, sections, voted=set(panel.index))
    # The engine's own measure, exactly as Missouri uses it: the recall's
    # "keep" share minus what the 2018 vote predicts.
    gap = issue_resistance(panel["no_share"], won)

    paths, height = grid_paths(
        {**rings, **{f"state{k}": v for k, v in state_rings.items()}}, width=WIDTH
    )
    places = {}
    for fips in sorted(rings):
        status = coverage[fips]
        if status == "own":
            keep, n, g = panel.at[fips, "no_share"], panel.at[fips, "total_votes"], gap[fips]
            fills = [_ramp(keep, 0.6, 1.0), _gap_colour(g)]
            side = "above" if g > 0 else "below"
            recall_text = f"Keep the president, 2022: <b>{keep * 100:.0f} of 100</b> ({n:,} votes)"
            gap_text = f"<b>{abs(g) * 100:.0f} points {side}</b> what its 2018 vote would suggest"
        elif status == "neighbour":
            fills = [NEIGHBOUR] * 2
            recall_text = "In 2022 its polling tables stood in a neighboring municipality."
            gap_text = ""
        else:
            fills = [NO_VOTE] * 2
            recall_text = "No recall vote was recorded here in 2022."
            gap_text = ""
        total = int(votes.loc[fips, CANDIDATES].sum())
        places[fips] = {
            "d": paths[fips],
            "name": f"{names[fips]}, {states[fips[:2]]}",
            "fill": [fills[1], fills[0], _ramp(won[fips], 0.1, 0.9)],
            "text": [
                gap_text,
                recall_text,
                f"López Obrador, 2018: <b>{won[fips] * 100:.0f} of 100</b> ({total:,} votes)",
            ],
        }
    data = {
        "width": WIDTH,
        "height": height,
        "places": places,
        "states": [paths[f"state{k}"] for k in sorted(state_rings)],
    }
    DATA_OUT.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    none = coverage[coverage == "none"].index
    large = votes[CANDIDATES].sum(axis=1) >= 20_000
    ranked = gap[large.reindex(gap.index)].sort_values()
    html = TEMPLATE.read_text(encoding="utf-8")
    for key, value in {
        "@MUNICIPIOS@": f"{len(rings):,}",
        "@TABLES@": f"{len(recall):,}",
        "@RECALL@": f"{int(recall[['yes_votes', 'no_votes', 'null_votes']].to_numpy().sum()):,}",
        "@PRES@": f"{int(pres.drop(columns=['state', 'section']).to_numpy().sum()):,}",
        "@NEIGHBOURS@": f"{int((coverage == 'neighbour').sum())}",
        "@NONE@": f"{len(none)}",
        "@NONE_NAMES@": ", ".join(names[f] for f in none),
        "@LOWEST@": names[ranked.index[0]],
        "@LOWEST_KEEP@": f"{panel.at[ranked.index[0], 'no_share'] * 100:.0f}",
        "@NATIONAL@": f"{panel['no_votes'].sum() / panel['total_votes'].sum() * 100:.0f}",
    }.items():
        html = html.replace(key, value)
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"{len(places)} places, {DATA_OUT.stat().st_size / 1e6:.1f} MB, height {height}")
    print(coverage.value_counts().to_dict(), "none:", [names[f] for f in none])
    for label, rows in (("below", ranked.head(6)), ("above", ranked.tail(6)[::-1])):
        print(label, [(names[f], round(v * 100, 1)) for f, v in rows.items()])


if __name__ == "__main__":
    main()
