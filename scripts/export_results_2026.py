"""Write the certified November 2026 results as small public tables (assembly only).

The raw Secretary of State pages are gitignored, so without this nobody could
check the published grades from the repository alone. Reads the five certified
Missouri pages through the tested `parse_mo_enr_results`, which refuses any
page whose jurisdictions do not sum to its own statewide block, and refuses
to run on a page the state still labels unofficial.
Run:  uv run python scripts/export_results_2026.py
"""

from pathlib import Path

import pandas as pd

from geofluid.ingest.referendum import parse_mo_enr_results

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PRED = ROOT / "data/predictions"
OUT = ROOT / "data/results"
PAGES = {
    "mo_20261103_amendment_3": "constitutional_amendment_no_3",
    "mo_20261103_amendment_6": "constitutional_amendment_no_6",
    "mo_20261103_amendment_7": "constitutional_amendment_no_7",
    "mo_20261103_amendment_8": "constitutional_amendment_no_8",
    "mo_20261103_map_referendum": "proposition_a",
}


def main() -> None:
    mit = pd.read_csv(
        RAW / "countypres_2000-2024.csv", dtype={"county_fips": "string"}, low_memory=False
    )
    names = mit.loc[mit["state_po"] == "MO", ["county_name", "county_fips"]].drop_duplicates()
    fips_map = {
        str(n).title(): str(f).zfill(5)
        for n, f in zip(names["county_name"], names["county_fips"], strict=True)
    }
    fips_map.update(
        {"Kansas City": "2938000", "McDonald": "29119", "St. Louis": "29189", "De Kalb": "29063"}
    )
    reg = pd.read_csv(PRED / "mo_2026-11-03_REGISTERED_2026-10-14.csv", dtype={"fips": str})
    county = reg.drop_duplicates("fips").set_index("fips")["county"]
    frames = []
    for mid, page in PAGES.items():
        text = (RAW / f"enr_mo_20261103_{page}.txt").read_text(encoding="utf-8")
        if "Unofficial Results" in text or "Official Results" not in text:
            raise ValueError(f"{page}: not marked Official Results by the state")
        panel = parse_mo_enr_results(text, fips_map)
        panel["measure_id"] = mid
        panel["county"] = panel["fips"].map(county)
        if panel["county"].isna().any() or len(panel) != 116:
            raise ValueError(f"{page}: jurisdictions do not match the registered 116")
        frames.append(panel[["measure_id", "fips", "county", "yes_votes", "no_votes"]])
    out = pd.concat(frames).sort_values(["measure_id", "fips"])
    OUT.mkdir(exist_ok=True)
    path = OUT / "mo_2026-11-03_CERTIFIED_2026-12-04.csv"
    out.to_csv(path, index=False, lineterminator="\n")
    print(f"wrote {path.relative_to(ROOT)}: {len(out)} rows")
    print(out.groupby("measure_id")[["yes_votes", "no_votes"]].sum())


if __name__ == "__main__":
    main()
