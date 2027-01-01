"""Build the public "blueprint" page (assembly only; the logic is tested library code).

The deep dive, in the order the work happened: the brainstorm (do ideas
travel across the ground like forests?), the five modules imagined, the data
gathered and the machinery built, the hypotheses tested and what the data
said (figures pulled straight from the executed research notebooks), the
November plan, and the lock-in. It is the companion to forecast.html: the
receipt says what we predict; the blueprint says how we got there.

This script only assembles; the facts it computes, the registration date and
the November grade, come from the tested geofluid.report. The figures are the notebooks'
own rendered outputs (matplotlib PNGs embedded as data URIs) so the page
cannot show a chart the research didn't produce.
Run:  uv run python scripts/build_blueprint.py
"""

import json
from pathlib import Path

import pandas as pd

from geofluid.report import (
    abortion_repeat,
    county_grade,
    graded_calls,
    latest_prediction_file,
    registration_dates,
)

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"
HTML_OUT = ROOT / "web/public/blueprint.html"

INK = "#15202B"
EMBER = "#E8A33D"
EMBER_DEEP = "#C8791F"
SLATE = "#5B7C99"

_FAVICON = (
    "data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 "
    "viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🧭</text></svg>"
)


def _figure(notebook: str, nth: int = 0) -> str:
    """The nth image/png output of an executed notebook, as a data URI."""
    cells = json.loads((NB / f"{notebook}.ipynb").read_text(encoding="utf-8"))["cells"]
    images = [
        o["data"]["image/png"]
        for c in cells
        for o in c.get("outputs", [])
        if "image/png" in o.get("data", {})
    ]
    return "data:image/png;base64," + images[nth].replace("\n", "")


def _spread(row: pd.Series) -> str:
    return f"{row['ratio']:.2f} [{row['ratio_lo']:.2f}, {row['ratio_hi']:.2f}]"


def main() -> None:
    figs = {
        "leadlag": _figure("leadlag_node_roles"),
        "ohio": _figure("issue_generality_ohio"),
        "minwage": _figure("minimum_wage_economic_bastions"),
        "horserace": _figure("diffusion_network_horse_race"),
        "flicker": _figure("education_channel_over_time"),
        "grid": _figure("mo_issue_space"),
        "panels": _figure("mo_2026_predictions"),
        "populist": _figure("gilded_age_rhyme"),
    }
    pred, results = ROOT / "data/predictions", ROOT / "data/results"
    reg_date, supplements = registration_dates(pred)
    reg = pd.read_csv(latest_prediction_file(pred, "mo_2026-11-03")[0], dtype={"fips": str})
    other = pd.read_csv(latest_prediction_file(pred, "statewide_only_2026-11-03")[0])
    votes = pd.read_csv(results / "mo_2026-11-03_CERTIFIED_2026-12-04.csv", dtype={"fips": str})
    other_votes = pd.read_csv(results / "statewide_only_2026-11-03.csv")
    graded = graded_calls(
        pd.concat([reg.drop_duplicates("measure_id"), other]), pd.concat([votes, other_votes])
    )
    county = county_grade(reg, votes)
    receipts = pd.read_csv(
        latest_prediction_file(pred, "county_receipts_mo")[0], dtype={"fips": str}
    )
    leaders, repeated = abortion_repeat(reg, receipts, votes)
    # Written by notebooks/names_and_laws_waves.py: of five states picked, the
    # share that took a name up within three years, by way of picking.
    donors = pd.read_csv(results / "donor_waves.csv").set_index("candidate")
    next_state = pd.read_csv(results / "where_next.csv").set_index(["idea", "ranking"])["hit"]
    html = _TEMPLATE.format(
        favicon=_FAVICON,
        ink=INK,
        ember=EMBER,
        ember_deep=EMBER_DEEP,
        slate=SLATE,
        reg_date=reg_date,
        supplements=" and ".join(supplements),
        n_leaders=leaders,
        n_repeated=repeated,
        donors_all=_spread(donors.loc["all 15"]),
        donors_buttigieg=_spread(donors.loc["Buttigieg"]),
        next_hit=next_state["names", "both"] * 100,
        next_random=next_state["names", "at random"] * 100,
        n_calls=len(graded),
        n_correct=int(graded["winner_correct"].sum()),
        n_in_range=int(graded["in_range"].sum()),
        skill_all=county.skill_overall * 100,
        skill_abortion=county.skill["mo_20261103_amendment_3"] * 100,
        **figs,
    )
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"wrote {HTML_OUT.name} ({len(html):,} bytes, {len(figs)} figures)")


_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="{favicon}">
<title>The Blueprint — Geo-Fluid Dynamics Engine</title>
<style>
  :root {{
    --ink:{ink}; --ink-2:#1E2D3B; --paper:#F2F3EF; --graphite:#28313B; --muted:#5C6770;
    --ember:{ember}; --ember-deep:{ember_deep};
    --ember-text:#9A5710; --slate:{slate}; --line:#D8DAD2;
    --sans: ui-sans-serif,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    --serif: ui-serif,Georgia,"Times New Roman",serif;
    --mono: ui-monospace,"SFMono-Regular","Cascadia Code",Menlo,Consolas,monospace;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--paper); color:var(--graphite); font-family:var(--sans);
    line-height:1.6; -webkit-font-smoothing:antialiased; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:0 28px; }}
  .eyebrow {{ font:600 12px/1 var(--mono); letter-spacing:.18em; text-transform:uppercase;
    color:var(--ember-text); }}
  h1,h2,h3 {{ text-wrap:balance; letter-spacing:-.02em; }}
  .hero {{ background:var(--ink); color:#EAF0F4; padding:72px 0 56px; }}
  .hero .eyebrow {{ color:var(--ember); }}
  .hero h1 {{ font-size:clamp(34px,5.4vw,60px); font-weight:800; margin:.35em 0 .2em;
    line-height:1.02; }}
  .hero h1 .amber {{ color:var(--ember); }}
  .lede {{ font-size:clamp(17px,2vw,21px); color:#B7C4CE; max-width:62ch; }}
  section {{ padding:60px 0; border-bottom:1px solid var(--line); }}
  section.wrap {{ padding:60px 28px; }}  /* .wrap alone would zero the vertical padding */
  .act {{ display:flex; align-items:center; gap:12px; font:700 14px/1 var(--sans);
    letter-spacing:.08em; text-transform:uppercase; color:var(--ink); padding-top:6px;
    border-top:3px solid var(--ember); width:max-content; padding-right:14px; }}
  .act .n {{ display:inline-flex; align-items:center; justify-content:center; min-width:30px;
    height:30px; padding:0 9px; border-radius:999px; background:var(--ember);
    color:var(--ink); font:800 15px var(--mono); }}
  section h2 {{ font-size:clamp(26px,3.4vw,38px); font-weight:800; margin:.25em 0 .5em;
    line-height:1.15; }}
  section h3 {{ font-size:18px; margin:1.4em 0 .4em; }}
  .thesis {{ font-family:var(--serif); font-size:clamp(20px,2.5vw,27px); line-height:1.4;
    color:var(--ink); max-width:34ch; }}
  p {{ max-width:66ch; }}
  .col2 {{ display:grid; grid-template-columns:1fr 1fr; gap:40px; align-items:start; }}
  @media (max-width:760px) {{ .col2 {{ grid-template-columns:1fr; gap:24px; }} }}
  details {{ margin:14px 0 0; padding:14px 18px; background:#E9EBE4; border-radius:6px;
    max-width:66ch; }}
  details summary {{ cursor:pointer; font:600 13px var(--mono); color:var(--ink);
    letter-spacing:.04em; }}
  details p {{ font-size:14.5px; margin:.6em 0 0; }}
  figure {{ margin:18px 0; background:#fff; border:1px solid var(--line); border-radius:8px;
    padding:12px; }}
  figure img {{ width:100%; height:auto; display:block; }}
  figcaption {{ font-size:13.5px; color:var(--muted); margin-top:8px; line-height:1.45; }}
  figcaption b {{ color:var(--graphite); }}
  .modules {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:16px;
    margin-top:22px; }}
  .mod {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:18px 20px; }}
  .mod h3 {{ margin:.2em 0 .4em; font-size:16px; }}
  .mod p {{ font-size:14px; margin:.3em 0; }}
  .badge {{ display:inline-block; font:700 11px var(--mono); letter-spacing:.08em;
    text-transform:uppercase; padding:3px 9px; border-radius:999px; margin-top:8px; }}
  .b-built {{ background:#DDE9E1; color:#1E5A3A; }}
  .b-falsified {{ background:#F3DDD3; color:#7A2E1A; }}
  .b-seed {{ background:#F6E7C8; color:#6B4A0E; }}
  .b-not {{ background:#E4E6E1; color:#5C6770; }}
  .findings {{ counter-reset:f; }}
  .finding {{ display:grid; grid-template-columns:1fr 1fr; gap:34px; align-items:start;
    padding:30px 0; border-top:1px dashed var(--line); }}
  @media (max-width:860px) {{ .finding {{ grid-template-columns:1fr; }} }}
  .finding h3 {{ margin:0 0 .4em; font-size:20px; }}
  .finding .num {{ font:800 13px var(--mono); color:var(--ember-text); letter-spacing:.1em; }}
  .finding p {{ font-size:15px; }}
  .stat {{ font:800 34px/1 var(--mono); color:var(--ember-text); margin:4px 0 6px; }}
  .locked {{ background:var(--ink); color:#EAF0F4; }}
  .locked h2 {{ color:#fff; }} .locked .act {{ color:#fff; }}
  .locked p {{ color:#B7C4CE; }}
  .locked .slot {{ margin-top:26px; padding:26px 28px; border:2px dashed #46535F; border-radius:8px;
    color:#8FA0AE; font-family:var(--serif); font-size:20px; max-width:60ch; }}
  .locked code {{ color:var(--ember); font:600 13px var(--mono); }}
  .cta {{ display:inline-block; margin-top:16px; padding:10px 16px; background:var(--ember);
    color:var(--ink); font:700 14px var(--sans); border-radius:6px; text-decoration:none; }}
  .cta:hover {{ background:var(--ember-deep); }}
  footer {{ background:var(--ink); color:#8FA0AE; padding:40px 0 56px; font-size:13.5px; }}
  footer b {{ color:#cdd8e0; }}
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
  <div class="eyebrow">Geo-Fluid Dynamics Engine · The Blueprint</div>
  <h1>Do ideas travel across the ground<br><span class="amber">the way forests do?</span></h1>
  <p class="lede"><b style="color:#fff">Yes, they do.</b> We watched rooftop solar, baby names,
  state laws and a new candidate's donors move from neighbor to neighbor. It took three tries to
  see it. Then we put a forecast in writing before an election and called
  <b style="color:#fff">{n_correct} of {n_calls} winners correctly</b>. This is the whole story:
  the hunch, the two times the data said no, the question that cracked it, and what your group
  can do with it. The technical detail folds open where you want it.</p>
</div></header>

<section class="wrap">
  <div class="act"><span class="n">1</span>The brainstorm</div>
  <h2>Ideas are shared with the people we actually talk to.</h2>
  <div class="col2">
    <div>
      <p>At church, at school pickup, at little league, on the porch. If that's how ideas move,
      then they should move across a map the way a forest spreads: from where they are to where
      they aren't, neighbor to neighbor, over years. A documentary about far-right support in
      Europe made the question concrete. Researchers had found
      that German towns that voted heavily for the Nazi party in the 1930s were more likely to
      vote for the far right today. Dormant for generations, then reactivated. Old ideas, still
      etched into the ground.</p>
      <p>Politics turned out to be the perfect laboratory for the question, not because politics
      is the point, but because it comes with free, county-by-county results going back a hundred
      and fifty years. If ideas travel
      across the ground, votes are where the footprints would show.</p>
      <p>One big question from the start: now that everyone has the internet, does the county
      next door still matter? It does. From 2004 to 2024, counties moved with their neighbors far
      more than with the counties most like them.</p>
    </div>
    <div>
      <p class="thesis">A geographer named Torsten Hägerstrand asked the same question in 1952
      about farm innovations in Sweden. We are asking it about ideas, with data he
      could only dream of.</p>
      <details><summary>For the technically minded</summary>
        <p>Hägerstrand's spatial diffusion model (hearth, contagious expansion, hierarchical
        leapfrogging) is the classic frame. The persistence literature is the second anchor:
        Cantoni, Hagemeister and Westcott (2019) on Nazi-era vote share predicting AfD support by
        municipality, with activation by a later shock, and Voigtländer and Voth (2012) on
        medieval pogroms predicting 1920s antisemitism. The engine's data spine: county
        presidential returns 1868–2024 (Algara–Sharif joined to MIT), ACS demographics, Census
        county geometry, and certified state ballot-measure canvasses.</p>
      </details>
    </div>
  </div>
</section>

<section class="wrap">
  <div class="act"><span class="n">2</span>The modules we imagined</div>
  <h2>Five instruments for one question.</h2>
  <p>The original plan broke the question into five pieces, from "where is an idea going" to
  "when do the rules of the game break." The data decided what each one became.</p>
  <div class="modules">
    <div class="mod"><h3>1 · Wave Predictor</h3>
      <p>Where change starts and where it spreads next: neighbor-to-neighbor diffusion.</p>
      <p>Built, and the wave is real: slow-building ideas move neighbor to neighbor, and knowing
      where one has been helps call where it goes next.</p>
      <span class="badge b-built">built · wave found</span></div>
    <div class="mod"><h3>2 · Gravity Engine</h3>
      <p>Which places lead and which follow: the influence hubs.</p>
      <p>The search for leader counties came up empty twice, and led to something more useful:
      counties that run ahead of their party on an issue, and do it again.</p>
      <span class="badge b-built">became the county record</span></div>
    <div class="mod"><h3>3 · Friction &amp; Dissonance</h3>
      <p>Where a place's vote on an issue diverges from its party label.</p>
      <p>Live on the map for the Kansas, Kentucky and Ohio abortion votes. Missouri's record is
      graded in the November receipt, and Mexico has a map of its own.</p>
      <span class="badge b-built">live</span></div>
    <div class="mod"><h3>4 · Chaos &amp; Anomaly Sensor</h3>
      <p>When a variable that used to be noise becomes the signal, like education in 2016.</p>
      <p>The first piece works: it scores each county's surprise against its own trend. The live
      monitor comes next.</p>
      <span class="badge b-seed">first piece built</span></div>
    <div class="mod"><h3>5 · Phase Transition</h3>
      <p>When a losing side stops accepting the result: structural early warning.</p>
      <p>The first gauge asks whether ballot measures are turning into party-line votes. We
      registered it before November 2026, and it read steady, as we called it.</p>
      <span class="badge b-seed">first gauge tested</span></div>
  </div>
</section>

<section class="wrap">
  <div class="act"><span class="n">3</span>Gathering, building, testing</div>
  <h2>Free data, tested code, and official totals matched to the vote.</h2>
  <div class="col2">
    <div>
      <h3>The data</h3>
      <p>County presidential returns for every election since 1868, joined across two sources
      and cross-checked where they overlap. Demographics for every county from the Census.
      County shapes. And the expensive part: certified ballot-measure results, county by county,
      from each state's election office, each in its own format. Missouri's came as PDF
      canvasses and turned out to be the cleanest data any state gave us: 21 statewide measures
      since 2018 on the same 116 jurisdictions.</p>
      <h3>The machinery</h3>
      <p>Which counties touch which. A test for whether a pattern on the map is clustered or
      random. A regression that lets neighbors influence each other, with an honesty check that
      the influence isn't just neighbors looking alike. A way to measure how far a county's
      issue vote runs ahead of its party. A county's record read as turnout ground, persuasion
      ground, or hard ground. A plan generator that prices a county in votes.</p>
    </div>
    <div>
      <h3>The discipline</h3>
      <p>Every piece of machinery was written test-first: a failing test, then the smallest code
      that passes it. Every loader of real data had to reproduce its state's certified totals to
      the vote before anything downstream could use it. Numerical code is verified without
      random seeds, on constructions where the right answer is known exactly. And the November
      forecast was locked before the vote, with the yardstick chosen in advance.</p>
      <details><summary>For the technically minded</summary>
        <p>Queen adjacency with row-standardised weights; global and local Moran's I with
        permutation significance; a maximum-likelihood spatial-lag model with a Durbin control;
        an attribute-similarity k-nearest-neighbour network as the rival to geography;
        partisanship-controlled issue residuals (OLS); record-based buckets with consistency and
        a midterm penalty; a side-agnostic playbook generator; a scorer with relevelling; a
        discrete-time hazard model for waves. Branch coverage is held at 90% or better, with
        mutation testing as the watchdog for hollow tests. One state's loader
        is days of work; the certified-total check is its lie detector.</p>
      </details>
    </div>
  </div>
</section>

<section class="wrap">
  <div class="act"><span class="n">4</span>What the data said</div>
  <h2>Nine results. The first one sent us looking for the last one.</h2>
  <p>In the order the argument built. Every chart is the research notebook's own output; the
  page cannot show a figure the analysis didn't produce.</p>
  <div class="findings">

    <div class="finding">
      <div>
        <div class="num">FINDING 1</div>
        <h3>Elections move like a flock.</h3>
        <p>The founding hope was to find where change starts and forecast where it spreads. We
        looked for counties that move before their neighbors, then looked again across 150 years
        of returns. Both times the answer was no: in a presidential election, nearly every county
        turns together.</p>
        <p><b>That gave us two things.</b> The formation is stable, so a county's place in it can
        be forecast. And it left a question we couldn't put down: were ideas really standing
        still, or were we looking too rarely to see them move? Finding 9 is the answer.</p>
      </div>
      <figure><img src="{leadlag}" alt="Lead-lag timing field across counties, weak and incoherent">
        <figcaption><b>The lead-lag test.</b> Own swing versus the neighborhood one election
        ahead minus one behind, on the 1868–2024 spine. The field exists but is spatially
        incoherent, and its extremes are small counties. No leaders, so we changed the
        question.</figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 2</div>
        <h3>Party is a label. Disposition is the signal.</h3>
        <p>Over the long span the South and the Northeast swapped party labels while their
        underlying dispositions barely moved. So the thing to track is not the party vote but
        the disposition, and the cleanest place to see disposition stripped of party and
        personality is a direct vote on an issue: a ballot measure.</p>
      </div>
      <div>
        <div class="num">FINDING 3</div>
        <h3>False Bastions, on both axes.</h3>
        <p>Places whose issue vote runs ahead of their party: red on the map, and
        further along on the question than their politics predict. The best part is
        that they do it again. We took Missouri's red counties that ran furthest ahead of
        their party on abortion in 2024 and checked them in November 2026.</p>
        <div class="stat">{n_repeated} of {n_leaders}</div>
        <p>were ahead again. Luck alone would give about half. And it isn't only
        social issues. Across ten minimum-wage measures, every one beat its state's
        Democratic share, by 15 points on average.</p>
      </div>
    </div>

    <div class="finding">
      <figure><img src="{ohio}" alt="Ohio counties: abortion resistance versus cannabis resistance">
        <figcaption><b>Ohio, November 2023.</b> Each dot is a county; the axes are how far it
        ran ahead of its partisanship on abortion and on cannabis. On
        related issues decided the same day, the counties ahead on one tended to be ahead on the
        other (correlation 0.62).</figcaption></figure>
      <figure><img src="{minwage}"
        alt="Ten minimum-wage measures: economic dissonance against state partisan lean">
        <figcaption><b>Ten minimum-wage measures, 2006–2020.</b> Every one beat its
        state's Democratic share for president. Missouri's two ran 31 and 24 points
        ahead.</figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 4</div>
        <h3>Geography beats similarity. Education is the runner-up.</h3>
        <p>When places change together, is it because they touch
        or because they resemble each other, college town to college town? We built a
        network of look-alike counties and raced it against plain adjacency.</p>
        <div class="stat">0.62 vs 0.28</div>
        <p>Geography wins decisively. Among the
        ways counties can resemble each other, education matters most and survives the
        controls. The ground still matters.</p>
      </div>
      <figure><img src="{horserace}"
        alt="Moran's I of residual swing under geographic versus similarity networks">
        <figcaption><b>The horse race.</b> Clustering of residual swing, 2004–2024, under
        geographic adjacency versus the best attribute-similarity network.</figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 5</div>
        <h3>Realignments flicker. They don't ratchet.</h3>
        <p>Measured election by election, the education cleavage was invisible through 2012,
        lit up in 2016 and 2020, and vanished in 2024, while geography stayed the dominant
        organizer throughout. The "diploma divide" defined two elections' swings, not a new
        permanent map. For a campaign, that means checking which divide is live this year before
        spending on it.</p>
      </div>
      <figure><img src="{flicker}" alt="Each network's organizing power, election by election">
        <figcaption><b>The flicker.</b> How strongly residual swing organizes along each
        network, per election. Education spikes in 2016 and 2020 and collapses in 2024.
        </figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 6</div>
        <h3>On the same issue, counties do it again.</h3>
        <p>A county's record on an issue carries forward. Missouri counties that ran ahead of
        their party on the minimum wage in 2018 tended to do it again in 2024, six years later
        (correlation 0.68). Switch to a different issue and the link mostly fades, so a county's
        best guide is its own last vote on the same question.</p>
        <p>The same grid showed us how to use it: match the issue to the issue and the kind of
        election to the kind of election. That's the rule behind the November forecast.</p>
      </div>
      <figure><img src="{grid}" alt="Issue-resistance correlation grid across Missouri measures">
        <figcaption><b>The resistance grid.</b> Correlations of partisanship-controlled
        residuals across Missouri measures. General-election measures cohere with each other;
        August primaries cohere with each other; so we compare
        like with like.</figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 7</div>
        <h3>Party gets you close. The county's own record gets you closer.</h3>
        <p>Before November we raced two ideas against party alone on Missouri's past measures.
        The winner adds what the county did last time on the same kind of question, and that's
        the one we took to the vote.</p>
        <p>Then we gave the idea a harder test. We hid Missouri's eight 2024 measures and
        forecast them using only votes through 2022. With a past vote on the same subject to
        learn from, it beat party alone 6 times out of 7. On the minimum wage it missed the
        typical county by 3.2 points, against 6.1 for party alone. On court fees, learned from
        the 2022 police funding vote, 3.8 against 8.0.</p>
      </div>
      <figure><img src="{panels}"
        alt="Five Missouri measures: predicted share against partisanship, model versus baseline">
        <figcaption><b>The five November measures.</b> Each dot a county: partisanship across,
        predicted share up. Solid dots are the registered model, faint dots partisanship alone.
        Where a solid dot sits above its twin, the record says the county runs ahead of its
        politics.</figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 8</div>
        <h3>Deep time: the Populist reservoir discharged into the New Deal.</h3>
        <p>The brainstorm's hunch, tested on our own ground. The 1892 Populist vote did not
        become 1912 Progressivism; the places that carried the idea sat out a generation. But it
        did predict which counties broke from their forty-year trend in 1932, when the
        Depression and a willing party arrived. Structure waited forty years for a catalyst.
        The German persistence story, in Kansas and Nebraska.</p>
        <div class="stat">r = +0.38</div>
      </div>
      <figure><img src="{populist}"
        alt="1892 Populist share against the 1932 trend break, by county">
        <figcaption><b>The reservoir.</b> 1892 People's Party share against each county's 1932
        surprise from its own trend, outside the South. The 1892 map was paired with four later
        elections, not searched across all of them: 1912, 1932, 1936 and 2016; 1932 is the
        one that held strongly.
        </figcaption></figure>
    </div>

    <div class="finding">
      <div>
        <div class="num">FINDING 9</div>
        <h3>Ideas travel neighbor to neighbor. We caught them moving.</h3>
        <p>A presidential election photographs the country every four years. So we went to things
        with a date on every single adoption, starting with one everyone agrees spreads: rooftop
        solar. There it was. A county goes solar sooner when its neighbors already have, even after
        taking out whatever hit the whole state at once.</p>
        <p>Then we looked at solar the way we had been looking at politics, once every four years.
        <b>The wave vanished:</b> 68% of neighboring pairs looked simultaneous, and scrambled
        maps scored just as well as the real one. Every two years, it was plain to see. The
        wave hadn't been missing. The camera was too slow.</p>
        <p>State laws and baby names move the same way. So does politics, when you look closely
        enough: in the 2019 primary, a new candidate's donors spread county to county over
        months. And it's useful: know which states usually go first and where a baby name
        has already landed, and {next_hit:.0f}% of your next five picks adopt it within three years,
        against {next_random:.0f}% picking at random.</p>
        <p>The data told us no twice. We didn't quit. We built a better camera, and there was the
        wave. <a href="https://github.com/mtgiguere/geo-fluid-dynamics-engine/blob/main/docs/ENGINEERING_JOURNAL.md">Read
        the engineering journal</a>, wrong turns included.</p>
        <a class="cta" href="waves.html">Press play and watch one &rarr;</a>
      </div>
      <div>
        <p class="thesis">News lands everywhere at once. Ideas that build slowly go next door
        first. Knowing which one you have tells you what to do on Monday.</p>
        <details><summary>For the technically minded</summary>
          <p>A discrete-time hazard model with each state's own clock removed. The learning ratio
          compares neighbors who went before with neighbors who went after, who could not have
          been copied: solar 2.6 to 3.1, state laws about 1.6, baby names about 10, a new
          candidate's donors {donors_all}, Buttigieg {donors_buttigieg}. Giving after the
          Dobbs ruling shows none: 735 of the 797 counties that surged did so the same day. Solar
          is the calibration case, already established by Bollinger and Gillingham (2012). The
          model shows neighbors going first; an experiment is what shows cause.</p>
        </details>
      </div>
    </div>
  </div>
</section>

<section class="wrap">
  <div class="act"><span class="n">5</span>The November test</div>
  <h2>We tested it on a vote that hadn't happened yet. It worked.</h2>
  <div class="col2">
    <div>
      <p>We chose a test nobody could rig, us included: Missouri's November 3, 2026 ballot.
      Five statewide measures, including the repeal of the 2024 abortion amendment and a
      referendum on the legislature's new congressional map, predicted for every one of the
      116 jurisdictions, plus statewide calls for Nevada and Massachusetts. Each statewide
      number is a range, with room for the national mood; each county is a point, because the
      formation holds.</p>
      <p>Then came the part a campaign can use: for each measure and for each side, a
      campaign plan priced in votes, sealed as fingerprints and revealed after the scorecard,
      so nobody can say the advice was written after the fact.</p>
      <a class="cta" href="forecast.html">Read the November receipt &rarr;</a>
    </div>
    <div>
      <p class="thesis">The yardstick was chosen before the votes were counted: our county errors
      against partisanship alone, a calibration band, and every
      statewide call.</p>
      <details><summary>For the technically minded</summary>
        <p>Model: logit-linear on 2024 two-party presidential share plus 0.5 × the same-issue
        analog's partisanship residual, levelled to a stated statewide bracket with 2018-midterm
        turnout weights. Pre-registered test: one-sided paired Wilcoxon on absolute county
        errors over 580 rows, both model and baseline relevelled to the certified statewide
        share. Diagnostics registered on the engine itself: Moran's I of the Amendment 3 errors
        (does the spatial layer hold information the model left out?) and the correlation of
        errors with the 2026/2018 turnout ratio (did composition drive the misses?). One
        Module 5 gauge: whether the 2026 partisan slope is at least as steep as 2024's.</p>
      </details>
    </div>
  </div>
</section>

<section class="locked"><div class="wrap">
  <div class="act"><span class="n">6</span>Locking it in</div>
  <h2>Registered {reg_date}. Never edited again.</h2>
  <div class="col2">
    <div>
      <p>On {reg_date}, every prediction file was copied to a registered name and committed to
      the public repository under the tag <code>registration-2026-11-03</code>. A test now
      re-hashes every registered file on every run of the test suite; any commit, on any
      branch, that changes a byte of them fails. The raw inputs are fingerprinted alongside, so
      anyone can confirm that the predictions came from exactly these certified
      files. The ten sealed playbooks were public only as digests until Missouri
      certified; all ten then matched, byte for byte.</p>
      <p>Supplements are new dated files ({supplements}); nothing registered is ever
      edited, and the original still gets scored.</p>
    </div>
    <div>
      <p>Then we waited. Missouri voted on November 3 and certified on December 4, and we graded
      every call against the official counts.</p>
      <div class="slot"><b>{n_correct} of {n_calls} winners called correctly.</b><br>
      County misses {skill_all:.1f}% smaller than party alone, and {skill_abortion:.0f}% smaller on
      abortion.<br>{n_in_range} of {n_calls} statewide ranges held: the next version gives them
      more room.</div>
      <p><a class="cta" href="forecast.html#result">See the full result &rarr;</a></p>
    </div>
  </div>
</div></section>

<section class="wrap">
  <div class="act"><span class="n">7</span>So what</div>
  <h2>What your group can do with it.</h2>
  <div class="col2">
    <div>
      <h3>The problem it solves</h3>
      <p>A ballot measure is decided by people who vote one way for president and another way on
      the question. A party map can't show you that. This engine is built for the question on the
      ballot, and it comes with a grade.</p>
      <h3>What you get</h3>
      <p><b>A county receipt</b> for every jurisdiction: its full record on every certified
      measure, next to the state's, checkable line by line. <b>A plan priced in votes</b>:
      where a point of persuasion buys the most, where showing up is the whole job, where to
      spend nothing, and <a href="money.html">where your budget goes first</a>, at your own prices.
      <b>The other side's best plan</b> from the same record, so you know where to expect them.
      <b>A statewide call with a range</b> and a straight answer to whether your money changes
      the odds or only the margin. And <b>a grade</b>: predictions written down before the vote
      and scored after it, against the obvious alternative.</p>
      <h3>What it costs you</h3>
      <p>Your state's certified county results file, which your election office already
      publishes, and one careful human decision about which side of the measure is which. The
      loader for a new state is days of work with a built-in lie detector: it must reproduce the
      state's certified totals before anything is built on it. No voter file, no polling, no
      license to a data broker.</p>
    </div>
    <div>
      <h3>Where it fits</h3>
      <p>Right alongside your voter file. This picks the places; your file picks the doors.
      November showed the county map beats party alone, so you start on better ground.</p>
      <h3>Try it with us</h3>
      <p>Want to know what your effort was worth? The first group to run this plan will: what
      changed, county by county, read straight from the certified results. Here's how.
      Run the plan in half of a matched set of places and business as usual in the
      other half, log the effort by county, and compare. We use whole media markets, or pairs of
      counties that don't touch, so the comparison stays clean. The more places in the test, the
      sharper the answer.</p>
      <p>You know the ground. We bring the map, the plan and the measuring stick. You walk away
      knowing what your work bought.</p>
      <p class="thesis" style="margin-top:22px">A map priced in votes, with the other side's
      best plan beside it, graded in public.</p>
      <p>To see the idea at the smallest scale, one volunteer with one free weekend and a tank of
      gas, start with the Kansas example.</p>
      <a class="cta" href="demo.html">The art of the possible &rarr;</a>
    </div>
  </div>
</section>

<footer><div class="wrap">
  Every figure on this page is a research notebook's own rendered output, computed by
  <b>tested code</b> from certified public records. The notebooks, the findings document, the
  prediction files and the registration tag are in the public repository.
  <p style="margin-top:22px"><a class="backlink" href="./">&larr; Back to the live map</a>
  &nbsp;·&nbsp; <a class="backlink" href="forecast.html">The November receipt &rarr;</a>
  &nbsp;·&nbsp; <a class="backlink" href="demo.html">The art of the possible &rarr;</a>
  &nbsp;·&nbsp; <a class="backlink" href="waves.html">Watch an idea travel &rarr;</a></p>
</div></footer>

</body>
</html>
"""


if __name__ == "__main__":
    main()
