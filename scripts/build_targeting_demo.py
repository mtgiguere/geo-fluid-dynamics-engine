"""Build the prescriptive-targeting demo (assembly only; the logic is tested library code).

Runs the REAL Kansas Aug-2022 abortion data through the tested targeting engine
(geofluid.targeting) + distance helpers (geofluid.spatial.distance) for a
Kansas City home county, then renders a self-contained HTML demo: a three-act
narrative (the result map -> the counties ahead of their party + the 2026 repeat
-> the weekend plan). The plan is the November receipt's own rule
(targeting.build_playbook): counties within eight points of even are persuasion
ground, ranked by what one point is worth in votes; counties past that are turnout.
Every county, count and cutoff in the copy is filled in from the data, the
featured county included: when the method changes, so does the page.
Needs the Kansas canvass in data/raw/ (see docs/DATA_SOURCES.md) for votes cast.

Like scripts/export_web_data.py this is thin glue over tested library code, not
itself under test. Run:  uv run python scripts/build_targeting_demo.py
"""

import json
from pathlib import Path

import pandas as pd

from geofluid.ingest.referendum import load_ks_referendum_workbook
from geofluid.map.svg import lerp_hex, project_rings
from geofluid.report import abortion_repeat, county_grade, graded_calls, latest_prediction_file
from geofluid.spatial.distance import bounding_box_center, haversine_miles
from geofluid.targeting import build_itinerary, build_playbook

ROOT = Path(__file__).resolve().parents[1]
HOME_FIPS = "20209"  # Wyandotte County = Kansas City, KS
AHEAD_MIN = 0.04  # a False Bastion runs at least this far ahead of its political peers
BAND = 0.08  # persuasion ground: within this of an even split (the receipt's band)
N_STOPS = 4
REACH_MI = 75  # how far a one-weekend plan looks, straight-line
# Served as a static page from the deployed site (web/public/ → the Pages root),
# so it is PUBLIC — anyone can open it, no login — and fully self-contained
# (inline SVG/CSS/JS, zero runtime fetches), so it cannot hit a base-path/data
# bug. The main app links to it with a "Demo" button.
HTML_OUT = ROOT / "web/public/demo.html"

# ── palette (mirrors the design plan; baked into the rendered CSS) ───────────
INK = "#15202B"
EMBER = "#E8A33D"
EMBER_DEEP = "#C8791F"
SLATE = "#5B7C99"
TEAL = "#6FB3A2"
ASH = "#3A4654"

# Inline emoji favicon (compass) — avoids a /favicon.ico 404 that would show in
# the demo page's console. Split so no source line exceeds the line-length cap.
_FAVICON = (
    "data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 "
    "viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🧭</text></svg>"
)


def _fill(bucket: str) -> str:
    """The plan map. Turnout ground keeps the deep amber it has on the result map
    (amber always means No); persuasion ground is teal; the rest recedes."""
    return {"persuade": TEAL, "turnout": EMBER_DEEP}.get(bucket, ASH)


def _result_fill(share: float) -> str:
    """The Act 1 map: slate where No lost, amber where it won, full colour at
    30 points either side of an even split."""
    t = max(-1.0, min(1.0, (share - 0.5) / 0.3))
    return lerp_hex("#EDEBE3", EMBER_DEEP if t > 0 else "#3F5F7C", abs(t))


def main() -> None:
    overlay = json.loads((ROOT / "web/public/data/measure_ks_abortion_2022.json").read_text())
    geo = json.loads((ROOT / "web/public/data/counties.geojson").read_text())

    names: dict[str, str] = {}
    centers: dict[str, tuple[float, float]] = {}
    rings: dict[str, list] = {}
    for f in geo["features"]:
        fid = f["id"]
        if fid.startswith("20"):  # Kansas
            names[fid] = f["properties"]["NAME"]
            centers[fid] = bounding_box_center(f["geometry"])
            geom = f["geometry"]
            rings[fid] = (
                geom["coordinates"]
                if geom["type"] == "MultiPolygon"
                else [geom["coordinates"]]  # normalize Polygon -> MultiPolygon nesting
            )

    rows = [
        {
            "fips": fid,
            "name": names[fid],
            "progressive_share": d["no_share"],
            "partisan_share": d["partisan_share"],
        }
        for fid, d in overlay.items()
        if fid in names and d["partisan_share"] is not None
    ]
    counties = pd.DataFrame(rows)
    canvass = load_ks_referendum_workbook(
        ROOT / "data/raw/ks_amendment_2022_precinct.xlsx",
        {name.upper(): fid for fid, name in names.items()},
    ).set_index("fips")
    counties["votes"] = counties["fips"].map(canvass["total_votes"])
    statewide_no = float(canvass["no_votes"].sum() / canvass["total_votes"].sum())
    distances = {fid: haversine_miles(centers[HOME_FIPS], centers[fid]) for fid in counties["fips"]}
    # Residualized dissonance (how far a county ran ahead of its similarly-partisan
    # peers), not the raw gap: on a measure that ran ahead of party everywhere the raw
    # gap called 81 of 104 counties targets. AHEAD_MIN is a stated choice: four points.
    itinerary = build_itinerary(
        counties,
        distances_mi=distances,
        home_fips=HOME_FIPS,
        target_dissonance_min=AHEAD_MIN,
        residualize=True,
    )

    plan = _plan(itinerary)

    shares = counties.set_index("fips")["progressive_share"]
    html = _render_html(plan, rings, names, shares, statewide_no)
    _print_talking_points(plan, names[HOME_FIPS])
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"\nwrote {HTML_OUT.name}")


def _plan(itinerary: pd.DataFrame) -> pd.DataFrame:
    """The itinerary's facts (distance, gap to peers) with the receipt's plan
    laid over them. The record is each county's 2022 No share: the last vote
    on this very question, read at the level it was cast. One vote cannot show
    who skips midterms, so nothing is priced as at risk."""
    facts = itinerary.set_index("fips")
    record = pd.DataFrame(
        {
            "expected_share": facts["progressive_share"],
            "mean_gap": facts["dissonance"],
            "midterm_penalty": 0.0,
        }
    )
    playbook = build_playbook(record, facts["votes"], side="progressive", competitive_band=BAND)
    return playbook[["fips", "bucket", "votes_per_point", "priority"]].join(facts, on="fips")


def _in_play(plan: pd.DataFrame) -> pd.DataFrame:
    """Persuasion ground within reach, the most votes per point first."""
    near = (plan["bucket"] == "persuade") & (plan["distance_mi"] <= REACH_MI)
    return plan[near].sort_values("priority")


def _print_talking_points(plan: pd.DataFrame, home: str) -> None:
    print(f"HOME: {home} County (Kansas City, KS)\n\nSTOPS:")
    for _, r in _in_play(plan).head(N_STOPS).iterrows():
        print(
            f"  {r['name']:12s} {r['distance_mi']:4.0f} mi  one point = "
            f"{r['votes_per_point']:,.0f} votes  {r['progressive_share'] * 100:4.1f}% No vs "
            f"{r['partisan_share'] * 100:4.1f}% Dem, {r['dissonance'] * 100:+5.1f} pts"
        )
    print(f"\ncounts: {plan['bucket'].value_counts().to_dict()}")


def _november() -> dict[str, object]:
    """The graded 2026 record behind the proof box, from tested code."""
    pred, results = ROOT / "data/predictions", ROOT / "data/results"
    reg = pd.read_csv(latest_prediction_file(pred, "mo_2026-11-03")[0], dtype={"fips": str})
    other = pd.read_csv(latest_prediction_file(pred, "statewide_only_2026-11-03")[0])
    receipts = pd.read_csv(
        latest_prediction_file(pred, "county_receipts_mo")[0], dtype={"fips": str}
    )
    votes = pd.read_csv(results / "mo_2026-11-03_CERTIFIED_2026-12-04.csv", dtype={"fips": str})
    other_votes = pd.read_csv(results / "statewide_only_2026-11-03.csv")
    graded = graded_calls(
        pd.concat([reg.drop_duplicates("measure_id"), other]), pd.concat([votes, other_votes])
    )
    leaders, repeated = abortion_repeat(reg, receipts, votes)
    return {
        "n_leaders": leaders,
        "n_repeated": repeated,
        "n_calls": len(graded),
        "n_correct": int(graded["winner_correct"].sum()),
        "skill_abortion": county_grade(reg, votes).skill["mo_20261103_amendment_3"] * 100,
    }


def _render_html(
    plan: pd.DataFrame,
    rings: dict[str, list],
    names: dict[str, str],
    shares: "pd.Series[float]",
    statewide_no: float,
) -> str:
    paths, cpx, height = project_rings(rings)
    buckets = plan.set_index("fips")["bucket"]
    in_play = _in_play(plan)
    stops = in_play.head(N_STOPS).to_dict("records")
    also = in_play.iloc[N_STOPS:].to_dict("records")

    # Home is left out of the plan (you don't drive to yourself); Kansas City
    # is turnout ground and is drawn that way.
    poly_svg = [
        f'<path d="{d}" fill="{_fill(buckets.get(fid, "turnout"))}" data-fips="{fid}" '
        f'class="county"><title>{names[fid]} County</title></path>'
        for fid, d in paths.items()
    ]
    pins = [
        f'<g class="pin"><circle cx="{cpx[r["fips"]][0]}" cy="{cpx[r["fips"]][1]}" r="15"/>'
        f'<text x="{cpx[r["fips"]][0]}" y="{cpx[r["fips"]][1] + 7}">{i + 1}</text></g>'
        for i, r in enumerate(stops)
    ]
    result_svg = [
        f'<path d="{dstr}" fill="{_result_fill(shares[fid])}" class="rcounty">'
        f"<title>{names[fid]} County: {shares[fid] * 100:.0f}% No</title></path>"
        for fid, dstr in paths.items()
    ]
    hx, hy = cpx[HOME_FIPS]
    home_marker = (
        f'<circle cx="{hx}" cy="{hy}" r="9" class="home-dot"/>'
        f'<circle cx="{hx}" cy="{hy}" r="9" class="home-ring"/>'
    )

    # The copy says every stop votes Republican for president and voted No;
    # refuse to publish the sentence if the data stops saying so.
    if not all(r["progressive_share"] > 0.5 > r["partisan_share"] for r in stops):
        raise ValueError("a stop no longer voted Republican and No: rewrite the Act 3 copy")
    rows_html = "\n".join(
        f"""<li class="trow" data-fips="{r["fips"]}" tabindex="0">
          <span class="rank">{i + 1}</span>
          <span class="tname">{r["name"]} County</span>
          <span class="tmiles">{r["distance_mi"]:.0f} mi</span>
          <span class="twhy"><b>{r["progressive_share"] * 100:.0f}%</b> voted No.
            <b>{r["partisan_share"] * 100:.0f}%</b> voted Democratic for president.
            <span class="tgap">Move one voter in 100 and you gain
            {r["votes_per_point"]:,.0f} votes</span></span>
        </li>"""
        for i, r in enumerate(stops)
    )

    turnout = plan[(plan["bucket"] == "turnout") & (plan["distance_mi"] <= REACH_MI)].sort_values(
        "distance_mi"
    )
    biggest = turnout.nlargest(1, "votes").iloc[0]
    turnout_near = ", ".join(
        f"<b>{r['name']}</b> ({r['progressive_share'] * 100:.0f}% No, {r['distance_mi']:.0f} mi)"
        for r in turnout.to_dict("records")
    )
    # The page's example is the stop that ran furthest ahead of its party.
    star = max(stops, key=lambda r: r["dissonance"])
    counts = plan["bucket"].value_counts()
    number = {3: "three", 4: "four", 5: "five"}[len(stops)]

    return _TEMPLATE.format(
        polys="\n".join(poly_svg),
        pins="\n".join(pins),
        home_marker=home_marker,
        height=round(height, 1),
        rows=rows_html,
        also_near=", ".join(f"<b>{r['name']}</b> ({r['distance_mi']:.0f} mi)" for r in also),
        turnout_near=turnout_near,
        big_name=biggest["name"],
        big_votes=biggest["votes"],
        big_mi=biggest["distance_mi"],
        result_polys="\n".join(result_svg),
        statewide_no=statewide_no * 100,
        star=star["name"],
        star_dem=star["partisan_share"] * 100,
        star_no=star["progressive_share"] * 100,
        star_ahead=star["dissonance"] * 100,
        n_stops=number.capitalize(),
        n_stops_lower=number,
        band=BAND * 100,
        reach=REACH_MI,
        n_ahead=int((plan["category"] == "target").sum()),
        ahead_min=AHEAD_MIN * 100,
        **_november(),
        n_persuade=int(counts["persuade"]),
        n_turnout=int(counts["turnout"]),
        n_hard=int(counts["hard"]),
        n_total=len(plan),
        ember=EMBER,
        ember_deep=EMBER_DEEP,
        slate=SLATE,
        teal=TEAL,
        ash=ASH,
        ink=INK,
        favicon=_FAVICON,
    )


_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="{favicon}">
<title>The Art of the Possible — Geo-Fluid Dynamics Engine</title>
<style>
  :root {{
    --ink:{ink}; --ink-2:#1E2D3B; --paper:#F2F3EF; --graphite:#28313B;
    --muted:#5C6770; --ember:{ember}; --ember-deep:{ember_deep}; --ember-text:#9A5710;
    --slate:{slate}; --teal:{teal}; --ash:{ash}; --line:#D8DAD2;
    --sans: ui-sans-serif,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    --serif: ui-serif,Georgia,"Times New Roman",serif;
    --mono: ui-monospace,"SFMono-Regular","Cascadia Code",Menlo,Consolas,monospace;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--paper); color:var(--graphite);
    font-family:var(--sans); line-height:1.6; -webkit-font-smoothing:antialiased; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:0 28px; }}
  .eyebrow {{ font:600 12px/1 var(--mono); letter-spacing:.18em; text-transform:uppercase;
    color:var(--ember-text); }}
  h1,h2,h3 {{ text-wrap:balance; letter-spacing:-.02em; }}

  /* hero */
  .hero {{ background:var(--ink); color:#EAF0F4; padding:72px 0 64px; }}
  .hero .eyebrow {{ color:var(--ember); }}
  .hero h1 {{ font-size:clamp(34px,5.4vw,60px); font-weight:800; margin:.35em 0 .2em;
    line-height:1.02; }}
  .hero h1 .amber {{ color:var(--ember); }}
  .lede {{ font-size:clamp(17px,2vw,21px); color:#B7C4CE; max-width:60ch; }}

  /* sections */
  section {{ padding:64px 0; border-bottom:1px solid var(--line); }}
  section.wrap {{ padding:64px 28px; }}  /* .wrap alone would zero the vertical padding */
  .act {{ display:flex; align-items:center; gap:12px; font:700 14px/1 var(--sans);
    letter-spacing:.08em; text-transform:uppercase; color:var(--ink); padding-top:6px;
    border-top:3px solid var(--ember); width:max-content; padding-right:14px; }}
  .act .n {{ display:inline-flex; align-items:center; justify-content:center; min-width:30px;
    height:30px; padding:0 9px; border-radius:999px; background:var(--ember);
    color:var(--ink); font:800 13px var(--mono); letter-spacing:.04em; }}
  section h2 {{ font-size:clamp(26px,3.4vw,38px); font-weight:800; margin:.25em 0 .5em;
    line-height:1.15; }}
  .thesis {{ font-family:var(--serif); font-size:clamp(20px,2.5vw,27px); line-height:1.4;
    color:var(--ink); max-width:30ch; }}
  p {{ max-width:64ch; }}
  .col2 {{ display:grid; grid-template-columns:1fr 1fr; gap:40px; align-items:start; }}
  @media (max-width:760px) {{ .col2 {{ grid-template-columns:1fr; gap:24px; }} }}

  /* Ohio proof callout */
  .proof {{ background:var(--ink-2); color:#E7EEF3; border-radius:4px; padding:28px 30px;
    border-left:4px solid var(--ember); }}
  .proof .stat {{ font:800 42px/1 var(--mono); color:var(--ember); }}
  .proof p {{ color:#B7C4CE; margin:.5em 0 0; }}
  .rcounty {{ stroke:#fff; stroke-width:.8; }}
  .ramp {{ display:inline-block; width:120px; height:11px; border-radius:3px; vertical-align:-1px;
    margin:0 8px; background:linear-gradient(90deg,#3F5F7C,#EDEBE3,var(--ember-deep)); }}
  .rkey {{ font-size:13px; color:var(--muted); margin-top:8px; }}

  /* map + itinerary */
  .ops {{ background:var(--ink); color:#EAF0F4; border-bottom:none; }}
  .ops .act {{ color:#fff; }}
  .ops h2 {{ color:#fff; }}
  .ops .lede {{ margin-bottom:34px; }}
  .opsgrid {{ display:grid; grid-template-columns:1.05fr .95fr; gap:36px; align-items:start; }}
  @media (max-width:860px) {{ .opsgrid {{ grid-template-columns:1fr; }} }}
  .mapcard {{ background:#101A24; border:1px solid #233240; border-radius:6px; padding:14px; }}
  svg.map {{ width:100%; height:auto; display:block; }}
  .county {{ stroke:#101A24; stroke-width:.8; transition:fill .12s,opacity .12s; }}
  .county.dim {{ opacity:.32; }}
  .county.lit {{ stroke:#fff; stroke-width:2.2; }}
  .pin {{ pointer-events:none; }}
  .pin circle {{ fill:#fff; stroke:{ink}; stroke-width:2; }}
  .pin text {{ font:800 20px var(--sans); fill:{ink}; text-anchor:middle; }}
  .job {{ margin:0 0 12px; padding:0 14px; color:#B7C4CE; }} .job b {{ color:#fff; }}
  .home-dot {{ fill:#fff; }}
  .home-ring {{ fill:none; stroke:var(--ember); stroke-width:3; transform-origin:center;
    animation:pulse 2.4s ease-out infinite; }}
  @keyframes pulse {{ 0%{{r:9;opacity:1}} 70%{{r:26;opacity:0}} 100%{{opacity:0}} }}
  @media (prefers-reduced-motion:reduce) {{ .home-ring {{ animation:none; }} }}
  .legend {{ display:flex; flex-wrap:wrap; gap:16px; margin-top:12px; font:500 13px var(--sans);
    color:#B7C4CE; }}
  .legend i {{ display:inline-block; width:13px; height:13px; border-radius:3px;
    margin-right:6px; vertical-align:-1px; }}

  ol.itin {{ list-style:none; margin:0; padding:0; counter-reset:none; }}
  .trow {{ display:grid; grid-template-columns:auto 1fr auto; gap:4px 12px; align-items:baseline;
    padding:13px 14px; border-radius:6px; cursor:default; outline:none;
    border:1px solid transparent; }}
  .trow + .trow {{ margin-top:6px; }}
  .trow:hover, .trow:focus, .trow.lit {{ background:var(--ink-2); border-color:#33485A; }}
  .rank {{ font:800 14px var(--mono); color:var(--ember); }}
  .tname {{ font-weight:700; color:#fff; }}
  .tmiles {{ font:600 13px var(--mono); color:#8FA0AE; text-align:right;
    font-variant-numeric:tabular-nums; }}
  .twhy {{ grid-column:2 / 4; font-size:14px; color:#AEBDC8; }}
  .twhy b {{ color:#E7EEF3; }}
  .tgap {{ display:inline-block; margin-top:3px; font:600 12px var(--mono); color:var(--ember); }}
  .skip {{ margin-top:22px; padding:16px 18px; background:#101A24; border-radius:6px;
    border:1px solid #233240; font-size:14px; color:#AEBDC8; }}
  .skip b {{ color:#cdd8e0; }}

  .wave {{ background:var(--paper); }}
  .wave .thesis {{ max-width:42ch; }}
  footer {{ background:var(--ink); color:#8FA0AE; padding:40px 0 56px; font-size:13.5px; }}
  footer b {{ color:#cdd8e0; }}
  .chips {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:14px; }}
  .chip {{ font:600 12px var(--mono); padding:5px 10px; border-radius:999px;
    border:1px solid #2B3A47; }}
  .chip.t {{ color:var(--ember); border-color:#5a4524; }}
  .chip.b {{ color:#9DB6CB; }} .chip.m {{ color:var(--teal); }}
  .chip.h {{ color:#7E8EA0; }}
  .backlink {{ font:600 13px var(--mono); color:#8FA0AE; text-decoration:none;
    letter-spacing:.04em; }}
  .backlink:hover {{ color:var(--ember); }}
  .hero .backlink {{ display:inline-block; margin-bottom:24px; }}
  a {{ color:var(--ember-text); }}
  :focus-visible {{ outline:2px solid var(--ember); outline-offset:3px; border-radius:2px; }}
</style>
</head>
<body>

<header class="hero"><div class="wrap">
  <a class="backlink" href="./">&larr; Back to the live map</a>
  <div class="eyebrow">Geo-Fluid Dynamics Engine · The Art of the Possible</div>
  <h1>Don't show me the map.<br><span class="amber">Tell me where to drive.</span></h1>
  <p class="lede">You're a volunteer with one free weekend. Where do you go? Here is the answer
  for a real place: {n_stops_lower} stops, biggest payoff first, each with its reason in
  plain English. Built entirely from free public election records.</p>
</div></header>

<section class="wrap">
  <div class="act"><span class="n">Act 1</span>The map we started from</div>
  <h2>A map tells you what happened.</h2>
  <div class="col2">
    <div>
      <p>In August 2022, Kansas voted on whether to remove the right to abortion from its state
      constitution. <b>Yes</b> would remove it. <b>No</b> would keep it. In a state that votes
      Republican for president, <b>No won with {statewide_no:.0f}%</b>.</p>
      <p>Now suppose that question is coming back, and you want to help. The map shows you the
      result. It's a great place to start, and this page takes the next step: what to do on
      Saturday morning.</p>
      <p class="thesis">A map answers “what is.” This answers “what do I do.”</p>
    </div>
    <div>
      <svg class="map" viewBox="0 0 1000 {height}" role="img"
           aria-label="Kansas counties shaded by the August 2022 vote">
        {result_polys}
      </svg>
      <div class="rkey">More Yes<span class="ramp"></span>More No</div>
    </div>
  </div>
</section>

<section class="wrap">
  <div class="act"><span class="n">Act 2</span>The tell</div>
  <h2>The party map says skip them. Their own votes say go.</h2>
  <div class="col2">
    <div>
      <p>Take <b>{star} County</b>. Only <b>{star_dem:.0f}%</b> voted Democratic for president in
      2020. On the abortion question, <b>{star_no:.0f}%</b> voted No. That's
      <b>{star_ahead:.0f} points ahead</b> of Kansas counties with the same politics.</p>
      <p>That comparison is the whole trick. We line each county up against the ones that vote
      like it for president, and look for the ones that broke away on the issue. We call them
      <b>False Bastions</b>: solid red on the party map, and further your way on this question
      than their politics predict. Kansas has {n_ahead} of them.</p>
      <p>Party alone would tell you to drive right past {star} County. Its own voters say
      stop here.</p>
    </div>
    <div class="proof">
      <div class="eyebrow" style="color:var(--ember)">They do it again</div>
      <div class="stat">{n_repeated} of {n_leaders}</div>
      <p>We took Missouri's red counties that ran furthest ahead of their party on abortion in
      2024, and checked them when abortion was on the ballot again in November 2026.
      <b>{n_repeated} of the {n_leaders} were ahead again.</b> Luck alone would give about half. A
      county's record on an issue is something you can plan around.</p>
      <p>And we put our own forecast in writing first: <b>{n_correct} of {n_calls} winners called
      correctly</b>, three weeks before the vote, with county misses on abortion
      {skill_abortion:.0f}% smaller than a forecast built on party alone.
      <a href="forecast.html" style="color:var(--ember)">See the November receipt</a>.</p>
    </div>
  </div>
</section>

<section class="ops"><div class="wrap">
  <div class="act"><span class="n">Act 3</span>The marching orders</div>
  <h2>You live in Kansas City, Kansas. Here's your weekend.</h2>
  <p class="lede">{n_stops} stops within {reach} miles, ranked by what moving one voter in 100 is
  worth. Every one votes Republican for president. Every one voted No, and every one was close
  enough to go either way next time. Pick two and make a day of it.</p>
  <div class="opsgrid">
    <div>
      <div class="mapcard">
        <svg class="map" viewBox="0 0 1000 {height}" role="img"
             aria-label="Kansas counties shaded by their part in the plan">
          {polys}
          {home_marker}
          {pins}
        </svg>
      </div>
      <div class="legend">
        <span><i style="background:var(--teal)"></i>In play: persuade</span>
        <span><i style="background:var(--ember-deep)"></i>Strong No: turn them out</span>
        <span><i style="background:var(--ash);outline:1px solid #5C6770"></i>Save for later</span>
        <span><i style="background:#fff;border-radius:50%"></i>You are here</span>
      </div>
    </div>
    <div>
      <p class="job"><b>The job at every stop: persuade.</b> Find the neighbors who could go
      either way, and have the conversation.</p>
      <ol class="itin">
        {rows}
      </ol>
      <div class="skip"><b>Only have the morning? Turn people out.</b> {turnout_near}. No is
      already comfortably ahead here, so the job is getting your people to the polls.
      {big_name} alone cast {big_votes:,} votes, and it's {big_mi:.0f} miles away.</div>
      <div class="skip"><b>Also in play:</b> {also_near}. Next weekend.</div>
    </div>
  </div>
</div></section>

<section class="wave"><div class="wrap">
  <div class="act"><span class="n">+</span>Catching the next wave</div>
  <div class="col2">
    <p class="thesis">Catch an idea early, and the place to be is next door.</p>
    <p>News reaches everyone at once: after the Dobbs ruling, 735 of the 797 counties where
    giving surged did so the same day. Ideas that build slowly travel neighbor to neighbor.
    Rooftop solar did. So did baby names, state laws, and the donors behind a new candidate. For
    those, get there before the neighbors do.
    <a href="waves.html">Press play and watch one move</a>.</p>
  </div>
</div></section>

<section class="wave"><div class="wrap">
  <div class="act"><span class="n">+</span>Your turn</div>
  <div class="col2">
    <p class="thesis">This is one volunteer, one state, one weekend. It works the same for a whole
    organization.</p>
    <p>This plan is drawn for the No side; the same public record draws one for Yes. To see the
    organization's version, with every county priced in votes and a budget you can adjust, open
    <a href="forecast.html">the November receipt</a>. To see how it was built, read
    <a href="blueprint.html">the blueprint</a>.</p>
  </div>
</div></section>

<footer><div class="wrap">
  Every number here is computed by <b>tested code</b> from public records: the Kansas Secretary of
  State's results for August 2022, county presidential returns, and Missouri's certified results
  for November 2026. Every county gets the same rule, the one behind the November receipt: within
  {band:.0f} points of an even split is in play, above that is turnout. A False Bastion ran at
  least {ahead_min:.0f} points ahead of counties with the same 2020 presidential vote. Miles are
  straight-line, county center to county center.
  <div class="chips">
    <span class="chip m">{n_persuade} in play</span>
    <span class="chip t">{n_turnout} for turnout</span>
    <span class="chip h">{n_hard} for later</span>
    <span class="chip">{n_total} counties ranked</span>
  </div>
  <p style="margin-top:22px"><a class="backlink" href="./">&larr; Back to the live map</a>
  &nbsp;·&nbsp; <a class="backlink" href="forecast.html">The November receipt &rarr;</a>
  &nbsp;·&nbsp; <a class="backlink" href="waves.html">Watch an idea travel &rarr;</a>
  &nbsp;·&nbsp; <a class="backlink" href="blueprint.html">The blueprint &rarr;</a></p>
</div></footer>

<script>
  const sel = f => document.querySelectorAll('[data-fips="'+f+'"]');
  function link(on) {{
    return e => {{
      const f = e.currentTarget.getAttribute('data-fips');
      sel(f).forEach(el => el.classList.toggle('lit', on));
      if (on) document.querySelectorAll('.county').forEach(c =>
        c.getAttribute('data-fips') === f || c.classList.add('dim'));
      else document.querySelectorAll('.county.dim').forEach(c => c.classList.remove('dim'));
    }};
  }}
  document.querySelectorAll('.county, .trow').forEach(el => {{
    el.addEventListener('mouseenter', link(true));
    el.addEventListener('mouseleave', link(false));
    el.addEventListener('focus', link(true));
    el.addEventListener('blur', link(false));
  }});
</script>

</body>
</html>
"""


if __name__ == "__main__":
    main()
