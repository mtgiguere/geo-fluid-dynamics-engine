# Geo-Fluid Dynamics Engine

**Live map: https://mtgiguere.github.io/geo-fluid-dynamics-engine/**
· [Doors or ads?](https://mtgiguere.github.io/geo-fluid-dynamics-engine/money.html)
· [The blueprint](https://mtgiguere.github.io/geo-fluid-dynamics-engine/blueprint.html)
· [The November receipt](https://mtgiguere.github.io/geo-fluid-dynamics-engine/forecast.html)
· [The art of the possible](https://mtgiguere.github.io/geo-fluid-dynamics-engine/demo.html)
· [Watch an idea travel](https://mtgiguere.github.io/geo-fluid-dynamics-engine/waves.html)

Do ideas travel across the ground the way forests do? **Yes, the slow-building
ones do.** Rooftop solar, baby names, state laws and a new candidate's donors
all moved from neighbor to neighbor. This is an open instrument for seeing it
happen and for putting it to work: it reads certified election results, finds
the counties that run ahead of their party on an issue, turns them into a plan
a campaign can act on, and makes predictions in writing that get graded.

It took two failed tests and a better question to get here. That story is in
the [engineering journal](docs/ENGINEERING_JOURNAL.md).

## Where it stands (December 2026)

**The pre-registered forecast met the vote, graded on certified county
counts (Missouri certified 2026-12-04):**

- **Winners: 7 of 7 called correctly** (Missouri's five measures, Nevada
  Question 6, Massachusetts Question 8).
- **County map: a real edge over party alone.** Across 580 county-measure
  rows our misses were 5.5% smaller than a partisanship-only forecast
  (95% interval 1.8% to 9.0%); on Amendment 3 (abortion), 23% smaller.
- **The False Bastions did it again:** of the 27 Missouri red counties furthest
  ahead of their party on abortion in 2024, 25 were ahead again in 2026.
- **What we're improving next:** our county ranges need more room (they held
  75% of results; the target was 90%), and three statewide results landed
  outside our range, with the winner still called correctly (Missouri
  Amendment 8 and Prop A, both toward No; Massachusetts Question 8). The
  misses also cluster on the map, which points to the next build: a model
  that uses neighbouring counties.

The predictions were committed on 2026-10-14 under the tag
`registration-2026-11-03` (a supplement under
`registration-supplement-2026-11-02`, before the vote), and a guard test
fails the suite if any registered file changes. The scorecard
(`notebooks/mo_2026_scorecard.py`) was re-run on the certified counts, and no
verdict moved. The full grading, hits and misses, is section 7 of
[`docs/FINDINGS.md`](docs/FINDINGS.md). See [`data/predictions/README.md`](data/predictions/README.md) and
the [runbook](docs/RUNBOOK_2026.md).

**What the research found** is in [`docs/FINDINGS.md`](docs/FINDINGS.md),
in the order the argument built, including the ideas that failed their tests:

- Presidential elections move like a flock: two searches for counties that
  lead the others found none.
- Slow-building ideas travel neighbor to neighbor. Knowing which states usually
  go first and where an idea is now helps call where it goes next (baby names:
  56% of picks correct against 41% at random). News lands everywhere at once.
- Party is a label; disposition is the signal. Direct issue votes expose it.
- "False Bastions": places whose issue vote runs ahead of their party, on the
  social axis (abortion) and the economic one (minimum wage, strongest in the
  reddest states). A county's record repeats on the same issue (Missouri
  minimum wage 2018 and 2024, r = 0.68).
- Geography beats demographic similarity as the organizer of change
  (Moran's I 0.62 vs 0.28); education is the secondary edge.
- Realignments flicker (the education cleavage lit in 2016–2020, faded 2024).
- For predicting a new measure, learn from the last vote on the same subject.
  Forecasting Missouri's eight 2024 measures from votes through 2022, it beat
  partisanship alone 6 of the 7 times one existed (minimum wage: 3.2 points of
  county error against 6.1; court fees, from the 2022 police funding vote: 3.8
  against 8.0). Over all eight, 6.35 against 6.84. With no same-subject vote,
  party is the better guide: on abortion, 10.0 against 16.2.
- Deep time: the 1892 Populist vote predicted the 1932 New Deal break forty
  years later (r = +0.38), the same dormant-then-activated structure seen in
  modern European persistence studies.

**What's live.** The interactive map (results, swing, wave anchors, six
demographic layers, ballot-measure dissonance for Kansas, Kentucky, Ohio;
scoped focus; a play-the-decades time-lapse). The money page (what a group
gets for its budget, doors or ads). Public pages built from
data by scripts: the blueprint (the whole arc with the notebooks' own
figures), the November receipt (the registered predictions explained for
volunteers and decision-makers, with a plan priced in votes), the art of the possible (one volunteer's weekend plan
from real Kansas data), the wave player (press play and watch an idea travel),
and Mexico (the same gap measure, unchanged, on 2,475
municipalities).

**Modules, by status.** Wave Predictor: built; waves found in slow-building
ideas. Gravity Engine: no influence hubs; became the county
record on an issue. Friction & Dissonance: live. Chaos & Anomaly
Sensor: seed built (trend surprise). Phase Transition: first
gauge registered and graded. The original spec is
`docs/geo-fluid-dynamics-engine.docx`; the forward research design is
[`docs/MEASUREMENT_DESIGN.md`](docs/MEASUREMENT_DESIGN.md).

## Documentation map

| If you want to… | Read |
|---|---|
| read how we got here, wrong turns included | [`docs/ENGINEERING_JOURNAL.md`](docs/ENGINEERING_JOURNAL.md) |
| understand what was learned | [`docs/FINDINGS.md`](docs/FINDINGS.md) |
| see the November predictions and how they were graded | [`data/predictions/README.md`](data/predictions/README.md), the receipt page |
| run election night and the December scorecard | [`docs/RUNBOOK_2026.md`](docs/RUNBOOK_2026.md) |
| bring your own state or issue (no programming) | [`docs/BRING_YOUR_OWN_STATE.md`](docs/BRING_YOUR_OWN_STATE.md) |
| write the loader for a new state (programming) | [`docs/ADD_A_STATE.md`](docs/ADD_A_STATE.md) |
| bring your own country | [`docs/BRING_YOUR_OWN_COUNTRY.md`](docs/BRING_YOUR_OWN_COUNTRY.md) |
| know where every raw file comes from | [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) |
| understand the research design and the 2026 protocol | [`docs/MEASUREMENT_DESIGN.md`](docs/MEASUREMENT_DESIGN.md) |
| give a five-minute demo | [`docs/DEMO.md`](docs/DEMO.md) |
| contribute | [`CONTRIBUTING.md`](CONTRIBUTING.md), then [`TDD_CONTRACT.md`](TDD_CONTRACT.md) |
| see what's deferred and why | [`BACKLOG.md`](BACKLOG.md) |
| navigate the code | [`CLAUDE.md`](CLAUDE.md) (layout and commands) |

## Quick start

```
uv sync                                # Python dependencies (lockfile)
git config core.hooksPath .githooks   # one-time: the pre-commit gate
uv run pytest                          # 300+ tests, no raw data needed
```

The test suite runs without any raw data. Everything below needs the
git-ignored inputs described in [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md).

**The map, locally**

```
export CENSUS_API_KEY=...                       # free key from api.census.gov
uv run python scripts/export_web_data.py        # -> web/public/data/*.json
cd web && cp .env.example .env.local            # add a Mapbox public token
npm install && npm run dev                      # http://localhost:5173
```

**The pages**

```
uv run python scripts/build_targeting_demo.py       # demo.html (Kansas itinerary)
uv run python scripts/build_prediction_receipt.py   # forecast.html (from data/predictions)
uv run python scripts/build_blueprint.py            # blueprint.html (figures from notebooks)
```

**The research notebooks** (jupytext percent scripts paired with executed
notebooks; exploratory, built on the tested library)

```
uv run jupytext --to ipynb --execute notebooks/mo_2026_predictions.py
```

**Election night** (Missouri's results portal, through the installed Chrome)

```
NODE_PATH=web/node_modules node scripts/fetch_mo_enr.cjs --out data/raw --prefix enr_mo_20261103
```

## How it's built

Strict test-driven development under a binding contract
([`TDD_CONTRACT.md`](TDD_CONTRACT.md)): one failing test at a time, no code
without a test that demanded it, no random seeds in numerical tests, and
every loader of real data must reproduce its state's certified totals before
anything downstream may use it. CI repeats the gates on Linux with branch
coverage ≥ 90%, a daily dependency audit, CodeQL, mutation testing as a
watchdog, and Playwright end-to-end tests against the production build on every
pull request and before every deploy.

## What it is not

Not a poll, not a voter file, not an oracle. It never says anything about an
individual, never estimates a map for an issue a state has not voted on, and
never predicts without writing the prediction down first. The limits are
stated next to every finding on purpose.

## License

See `LICENSE` (to be chosen by the author; the intent is a permissive
open-source license).
