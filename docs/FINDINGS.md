# Findings — What the Engine Has Learned

A plain-language record of the research results behind the Geo-Fluid Dynamics
Engine, in the order the argument builds. Each finding names the notebook it
lives in and states its honest limits. The numbers here are from real public
data (county presidential returns, ACS demographics, certified ballot-measure
canvasses), computed by the tested `geofluid` library.

> **The through-line.** Party vote is a noisy, one-dimensional, *swappable* label.
> The durable, readable signal is **disposition** — and disposition is
> multi-dimensional. Geography describes *where* people are and is remarkably
> stable; the cleavages that move elections are *episodic*. So the engine earns
> its keep not as a crystal ball but as an instrument that **localizes** known
> forces to the unit of action, **flags where the simple story breaks**, and is
> honest about what it cannot predict.

---

## 1. Prediction of *change* is hard — and we proved it twice

The founding ambition was a "wave predictor": find where political change starts
and forecast where it spreads. Two serious attempts were **falsified on real
data**:

- **Contemporaneous conformity** (`county_influence`/`classify_nodes`): swing is
  so spatially autocorrelated that ~everyone co-moves at once — conformity can't
  separate a leader from a follower.
- **Lead-lag timing** (`spatial/leadlag`, on the 40-election 1868–2024 spine):
  the timing signal exists but is weak, spatially incoherent, and its extremes
  are tiny idiosyncratic counties, not influence hubs.

This is a result, not a failure: the *level* of the map (who's red, who's blue)
is highly predictable because it barely moves; the *change* — the only
interesting thing to forecast — is dominated by national mood, candidate effects,
and idiosyncratic human choice. A stable pattern carries little information about
what will change. *(Notebooks: `leadlag_node_roles`; see `BACKLOG.md` Module 2.)*

---

## 2. Party is a label; disposition is the signal

A century of "stable" electoral geography is an illusion of recency: over the
real span the South (Solid-Democratic for ~a century) and the Northeast
(Lincoln's Republican heartland) **swapped party labels** while their underlying
ideological dispositions stayed far more constant. The lesson for measurement:
track **disposition**, not party. The cleanest way to see disposition, stripped
of party label and candidate personality, is a **direct issue vote** — a ballot
measure.

---

## 3. False Bastions: where disposition diverges from party

A "False Bastion" is a place whose **issue vote runs ahead of its partisan lean**
— red on the party map, ahead of it on the question. We find them on two independent
axes:

### Social axis — abortion (Module 3, live on the map)
Kansas (Aug 2022), Kentucky (Nov 2022), and Ohio (Nov 2023) abortion measures,
each ingested from its state's certified canvass and validated to the vote. Every
county in these red/purple states voted more pro-choice than its presidential
Democratic share. *(Module 3; the live map's dissonance overlays.)*

### Counties ahead on one issue, the same day, tend to be ahead on a related one
Ohio's Nov-2023 ballot carried **two** questions — abortion *and* cannabis — on
the **same 88 counties, same day**. Controlling for partisanship (the rigorous
`dissonance.issue_resistance` residual), a county's abortion resistance and its
cannabis resistance correlate **r ≈ 0.62**, the first county-level structure the
project found that swing never could. **Corrected 2026-12-16:** this section first
called that a stable trait of a place across issues. Missouri's larger record does
not support it: across *different* general-election measures the median
correlation is 0.09, and between primary and general electorates it averages 0.06.
What does repeat is the *same* issue: minimum wage 2018 and 2024 (r = 0.68), and
abortion 2024 and 2026 (25 of the 27 leading red counties ahead again, Finding 7).
Running ahead describes how a county voted; whether a campaign can move it
further is untested. *(Notebooks: `issue_resistance_starter`, `issue_generality_ohio`.)*

### Economic axis — minimum wage (agrees with Bartels and Gelman et al., against "What's the Matter with Kansas?")
Across 10 verified statewide minimum-wage measures (2006–2020), every one passed
*above* its state's Democratic presidential share (mean **+15 points**), and the
gap is **largest where the state is reddest**: corr(partisan lean, economic
dissonance) = **−0.82**. Missouri (+31/+24), Arkansas (+27), Nebraska (+20) voted
for a raise 20–30 points beyond their presidential Democratic share; blue Colorado
(+2) and Washington (+1) sit on their partisan line. Put the economic question
*directly* on the ballot and red-state voters back it decisively — self-interest
crossing party, the opposite ideological direction from the abortion result, and
strong evidence the False-Bastion pattern is about *disposition vs. label*, not a
one-sided artifact. This is ballot evidence for an argument already made with
surveys (Bartels 2006; Gelman et al. 2007), not a new overturning of Frank; see
`docs/RELATED_WORK.md`. *Caveat:* N=10 verified subset, state-level/ecological,
selection bias (minimum wage is on the ballot mostly where it can win), and a
mechanical component: when a measure passes broadly, the raw gap above the
Democratic share grows almost automatically as that share falls, so the −0.82
overstates the effect. The partisanship-controlled residual
(`dissonance.issue_resistance`) is the honest version and is what the Missouri
work (Finding 6) uses; the raw gap is kept here as the historical headline
with this caveat attached (outside review, 2026-10-15).
*(Notebook: `minimum_wage_economic_bastions`.)*

**Why this matters together:** disposition is multi-dimensional. A place can be
socially one way and economically another; only direct issue votes expose that
cross-pressure. The prescriptive demo turns those places into a starting list.

---

## 4. How change moves: geography beats similarity, education is the secondary edge

Does political change diffuse along *borders* (queen adjacency) or along
*similarity* (metro-to-metro, college-town-to-college-town)? Built a
non-geographic network (`attribute_knn_adjacency`) and raced it against geography
on residual swing (2004–2024), controlling for the fact that urbanicity, income,
age, and education all travel together:

- **Geography wins decisively** (Moran's I 0.62 vs best similarity network 0.28).
  "Ideas hop metro-to-metro" is not the story for presidential swing.
- **Among demographic axes, education leads and survives the collinearity
  control** — urbanicity's raw signal was partly *education in disguise* (they
  correlate 0.48). So if you add one non-geographic edge to a hybrid model, the
  evidence says make it **education similarity**.

*(Notebook: `diffusion_network_horse_race`; see `BACKLOG.md` Hybrid W.)*

---

## 5. Realignments *flicker*, they don't ratchet

Measuring how strongly residual swing organizes along the education network
*per election* shows the education cleavage is **episodic**: Moran's I was
near-zero through 2012 (0.02), **spiked in 2016 (0.34) and held in 2020 (0.32)**
— the Trump diploma-divide elections — then **collapsed in 2024 (0.05)**, while
geography stayed the dominant organizer throughout (0.50–0.74). The "diploma
divide" was the defining axis of the 2016/2020 *swings* specifically, not a
permanent new map; 2024's broad rightward shift was not education-patterned.

A realignment that switches on and off is precisely the regime-change signal
**Module 5 (systemic phase transitions)** is meant to detect (its first gauge, how
closely abortion tracks party, is graded in Finding 7) — and a
caution against treating any single election's cleavage as the new permanent
structure. *(Notebook: `education_channel_over_time`.)*

---

## 6. Predicting a ballot measure: partisanship is the bar, and the same-issue residual clears it

The 2026 pre-registration experiment (`docs/MEASUREMENT_DESIGN.md` §7) forced
the question the earlier findings had circled: given every certified
statewide measure Missouri has voted on since 2018 - 21 contests on the same
116 jurisdictions, three electorate types - how well can a county's vote on a
NEW measure be predicted, and by what? A leave-one-out backtest (each past
measure predicted from the others, statewide level given, so the score is
about the county pattern) ranked three candidates by county error:

| model | county RMSE (pp) |
|---|---|
| partisanship only (logit-linear on the era's presidential two-party share) | 3.69 |
| pooled ideal point (mean standardized share across the other measures) | 3.80 |
| partisanship + 0.5 x the same-issue analog's partisanship residual | 3.39 (3.76 baseline on the same subset) |

- **Partisanship alone is very good** - within about 3.7 points on almost any
  issue. Anything sold as a targeting tool has to beat that, in writing.
- **The pooled ideal point did NOT beat it.** The design doc's favored
  construction helps on low-salience gambling and tax measures, where
  partisanship is loose, and hurts on hot-button ones, where partisanship
  already explains 90%+ of the variance.
- **The same-issue residual is where the skill is** - but only when the
  analog is a true sibling (minimum wage 2018 -> 2024, sports betting ->
  casino, minimum wage -> abortion, the cross-issue trait of Finding 3).
  Flavor-guess analogs (term limits -> court fees) made it worse. Half the
  residual is the shrinkage that wins on average: a county's personality
  repeats, but not in full.
- **The pattern survives the electorate change**; the level does not.
  County positions from 2018 midterm measures and from presidential-year
  measures correlate 0.90; the 2018 Senate vote and the 2024 presidential
  vote correlate 0.96; the Aug-2026 primary - a real 2026 electorate - still
  ordered counties by partisanship even in an 80-20 landslide. What moves
  between electorates is WHO shows up, not who the county is - so the
  statewide level is registered as a bracket and the county pattern as a
  point.

**The receipt, not the forecast, is the product.** The question a buyer
asks - "how do you KNOW St. Louis County is turnout ground and St. Charles is
persuasion ground?" - is answered by the county's own record laid next to
the state's (`targeting.history_buckets`): St. Louis County runs ahead of
the state on 12 of 13 general-election measures and its edge roughly doubles
in presidential years (its supporters skip midterms: a turnout problem,
measured); St. Charles tracks the state within half a point with the
tightest spread of any large county (whatever Missouri decides, it decides
by the same margin: persuasion ground by definition); Jefferson sits below
the state on abortion and 11 points above it against right-to-work (the
economic False Bastion of Finding 3, one county). Priced in votes, the
same record yields mirror-image plans for the two sides of a measure
(`targeting.build_playbook`): the side holding the turnout counties has a
turnout budget, the side behind on the map has nothing to spend on but
persuasion.

*Read with finding 10:* in this backtest each measure's party-line slope was
fitted on the measure itself, so the 3.69 assumes the slope is known. A real
forecast must guess it; finding 10 does, a full election ahead, and the gap
between party alone and the same-subject past vote grows.

*Limits:* one state; the level brackets are judgement, stated in advance and
scored as such; turnout composition is assumed (2018 county shares), not
modelled. The whole construction is registered before Nov 3 2026 and graded
in public afterward - see `data/predictions/README.md`.
*(Notebook: `mo_2026_predictions`.)*

---

## 7. The November receipt: graded in public

Finding 6's predictions were frozen on 2026-10-14 (tag
`registration-2026-11-03`), three weeks before the vote. Missouri certified on
2026-12-04 and the scorecard was run on the certified county counts. No
verdict moved between the election-night pass and the certified one.

**The calls.** Statewide, on the side we tracked:

| Measure | Called | Certified | Our range | Winner | Range |
|---|---|---|---|---|---|
| MO Amdt 3 (abortion repeal), NO | 55 | 55.5 | 48.5-59 | correct | held |
| MO Amdt 6 (initiative protection), YES | 62 | 60.0 | 50-70 | correct | held |
| MO Amdt 7 (prosperity fund), NO | 58 | 60.5 | 50-68 | correct | held |
| MO Prop A (congressional map), NO | 53 | 61.9 | 46-60 | correct | missed |
| MO Amdt 8 (elected sheriffs), NO | 36 | 49.0 | 28-45 | correct | missed |
| NV Q6 (abortion), YES | 63 | 63.6 | 58-68 | correct | held |
| MA Q8 (marijuana repeal), NO | 65 | 75.7 | 58-72 | correct | missed |

- **Winner called on all seven.** Not a registered grade (the brackets and
  the county map are), but checkable against the frozen files.
- **Four of seven ranges held.** All three misses were the margin, not the
  winner, and every Missouri miss leaned the same way: toward NO (0.5, 2.0,
  2.5, 8.9, 13.0 points). One direction, not scatter.
- **The county map beat party alone: the registered test passed.** Our
  county predictions missed by less than the partisanship-only baseline
  (paired Wilcoxon over 580 county-measure rows, z = -3.65, p = 0.00013; the
  county-blocked bootstrap agrees: misses 5.5% smaller, 95% interval
  1.8-9.0%). Strongest on abortion (Amdt 3: misses 23% smaller), then the
  prosperity fund (8%) and sheriffs (6%); about zero on initiative
  protection; worse than party alone on the map referendum (-6%).
- **Coupling held.** How tightly the abortion vote tracks party stayed where
  2024 put it (slope 0.77 vs 0.80), as registered.
- **The sealed playbooks were graded.** Unsealed 2026-12-07, all ten
  byte-for-byte equal to their 2026-10-14 fingerprints. Counties flagged as
  persuasion ground with headroom beat the party-only baseline in the plan's
  direction on 193 of 252 rows (77%). Against unflagged counties the edge is
  real on initiative protection (Amdt 6, +6.9 vs +1.2 points) and the
  prosperity fund (Amdt 7, +6.0 vs +3.9), and absent on abortion (Amdt 3)
  and the map.
- **False Bastions held as a group.** 25 of 27 red counties that crossed
  party on abortion in 2024 stayed ahead of their party peers in 2026,
  keeping about 79% of their gap; single counties still flipped.

**What we're improving next.**

- **County ranges need more room.** They held 75% of results as registered
  (66% once relevelled to the certified statewide share); the target was 90%.
- **The sheriffs measure was more partisan than we expected.** We had the
  winner, but the margin was our widest miss. The October reasoning
  called it "low-controversy" and leaned on a Kansas City police measure
  (no partisan pattern at all); the vote sorted by party almost as tightly
  as Clean Missouri's repeal (R² 0.76 with the 2024 presidential vote).
- **Neighbouring counties have more to tell us.** Our misses cluster on
  the map (Moran's I 0.33 on the Amendment 3 errors, p = 0.0001), so
  neighbours carry information the model does not use yet. Turnout
  composition was not the main source (r = -0.07 with the 2026/2018 turnout
  ratio).
- **The playbook should measure counties against their party, not the state.**
  Its persuasion flag used each county's gap to the STATE average, and on
  abortion the flagged counties showed no edge. Corrected 2026-12-16: this
  bullet first said the "extra lean beyond party did not carry into 2026". It
  did. With party held fixed, a county's same-issue record tracks how far it beat
  the party forecast in 2026 (partial r = 0.57 on abortion, 0.59 on Amendment 6,
  0.50 on Amendment 7; exploratory, not registered), in line with the 25 of 27
  above. Much of the raw edge on Amendments 6 and 7 was the measures splitting
  less by party than expected: all 83 counties flagged on Amendment 6 beat the
  party forecast, and with party held fixed the flag is worth about 2.5 points
  there, not 5.8.

**What it suggests (hypotheses, not findings).**

- **How partisan a measure is** (how closely its county results follow the
  party vote) sets how well we can call the county map.
- **How familiar the measure is to voters** (how much they had heard about
  it from ads, news and conversation before they reached the ballot) sets
  how well we can call the statewide result. Measures voters knew little
  about drifted toward NO, the common default of a voter unsure what a
  measure does.
- **Pocketbook measures** (taxes, money) are high-stakes for voters without
  sorting them by party.

Recorded before any test in `docs/RESEARCH_LOG.md` (2026-12-07), with the
backtest that would confirm or kill them.

*For the field:* on issues people vote as part of who they are, our county
map is as good as it gets: trust where it says your ground is. On measures
voters have heard little about, plan for a late slide toward NO, and spend
less time on which county and more on making sure voters know what the
measure does.

*For the decision-maker:* we called every winner correctly and beat the
party-only map where it was registered to, so the targeting is worth acting
on. Leave more room around our statewide ranges, especially on measures voters
have heard little about, and weight county-record targeting (persuade where
a county has run ahead of its party) toward measures that do not split cleanly by party.

*Side note:* On Point Politics' published county forecast was graded the
same way (registered 2026-11-02). Across all five Missouri measures, the two
are statistically indistinguishable (difference in misses 3%, 95% interval
-8% to +13%); where the two disagreed by five points or more on Amendment 3,
the result landed closer to ours in 36 of 39 counties.

*Limits:* one state, one cycle; Nevada's share is the state's final count,
not yet checked against its canvass document; the roll-off diagnostic used
the election-night State Auditor table (the certified portal serves none);
playbook comparisons are unweighted and descriptive, beyond the registered
question. *(Notebook: `mo_2026_scorecard`; runbook: `docs/RUNBOOK_2026.md`.)*

---

## 8. Deep time: the Populist reservoir discharged into the New Deal

The 1868–2024 spine lets us test whether today's "Second Gilded Age" rhyme has
county-level substance. Using the third-party lens (the 1892 People's Party ran
outside the two-party system, so `dem_share_2p` is blind to it):

- **1892 Populism did NOT become 1912 Progressivism** — the Bull Moose/Debs
  county map is uncorrelated with the Populist one (r ≈ −0.08 non-South). The
  *ideas* entered both parties while the *places* that first carried them sat
  out a generation. Ideas and geography decoupled.
- **1892 Populism DID become the New Deal's surprise reservoir** — Populist
  share predicts the 1932 break from a county's own forty-year trend at
  **r = +0.38 (non-South)**, still **+0.28** against a baseline that never sees
  the 1928 Al Smith religious anomaly. Structure waited forty years for a macro
  catalyst (the Depression) plus a party willing to bid — the same
  episodic-realignment picture Module 5 sees in the education channel.
- **The 2016 echo (+0.28 non-South) is real but treacherous to read**: it is
  partly carried by silver-mining counties that became resort-economy blue
  (Aspen was Free Silver country). The 1892 bundle — economically radical,
  culturally traditional (Bryan prosecuted the Scopes trial) — maps onto
  *neither* modern party; its modern address is the False Bastion combination
  our ballot measures unbundle (minimum wage far above partisan lean, social
  measures at or below it).

*Caveats:* the 1892 map was paired with four later elections, not searched
across all of them: 1912, 1932 (plus a 1928-free variant), 1936 and 2016; 1932 is
the one that held strongly; 1892 "other" includes small Prohibition-party totals; Southern
returns after 1890 are disenfranchisement-contaminated (reported separately,
weaker throughout, as they should be); counties are aggregates — persistence of
*places* is consistent with, but cannot prove, family transmission.
*(Notebook: `gilded_age_rhyme`.)*

---

## 9. Ideas travel neighbour to neighbour, when they burn slowly

Presidential elections photograph a wave once every four years, which is too
rarely to see it move (finding 1's "everyone co-moves"; tested below). So we went to things with a date on
every adoption, proved the method on waves everyone agrees exist, then pointed
it at politics. The test, in every case: does a county adopt sooner after its
**neighbours** did, once everything that hits the whole state in the same week
is taken out? And is that **learning** (the neighbours who went *before* matter
more than the ones who go *after*) or just **look-alike neighbours**?

| Idea | Data | Learning ratio (before ÷ after) |
|---|---|---|
| Rooftop solar | 3.6M installs, county by quarter, 2000-2025 | 2.6-3.1x |
| State laws | 563 laws x 50 states, 1691-2017 | ~1.6x (2.0 before 1960, 1.4 since) |
| Baby names | 837 names x 51 places (states and DC), 1910-2025 | ~10x |
| A new candidate's donors (2019 primary) | 18.1M ActBlue gifts by ZIP and day | ~1.3x [1.04, 1.51]; Buttigieg 1.7x, Biden and Yang ~1 |
| Giving after a news shock (Dobbs, 2022) | 28.8M ActBlue gifts by ZIP and day | none: 735 of 797 counties surged the same day |

- **Waves are real, and mostly learning.** In all four slow ideas, neighbours
  who went first matter more than neighbours who go later.
- **News shocks are broadcasts, not waves.** At daily resolution, giving
  after Dobbs or on Biden's launch lands everywhere at once. Waves belong to
  slow ideas: a product people see, a name people hear, a law states copy, a
  candidate people discover.
- **A four-year camera loses a wave we know is there.** Photograph solar on the
  presidential calendar and the pull of neighbours who went first is no better
  than on scrambled maps (71% of them score as high; 9-32% from the other three
  starting years). 68% of touching pairs look simultaneous. Photograph it every
  two years and the wave is plain (none of 500 scrambled maps match it). So
  presidential results could not have shown us a wave like this one, and
  midterms and ballot measures are the better record. It does not prove a
  political wave is there, and a faster idea would need a faster camera.
- **Solar follows places that touch, most of all where people also move between
  them** (before ÷ after 2.7-2.9x). Commuting partners that do not touch show a
  lead (1.9x [1.1, 3.3] at one year; the interval includes 1 at two years).
  Moving partners that do not touch show nothing.
- **Each idea has its own roads.** Which state goes first barely carries from
  one kind of idea to another (laws vs names ~0.3, against ~0.8-1.0 within a
  kind). Setting it up for a given idea is specialist work.
- **Knowing the usual leaders and where the wave is now predicts where an idea
  goes next.** Out of sample, five states picked each year: names, 56% of picks
  correct with both, 52% with the usual leaders alone, 41% at random. For laws
  the wave alone does best, 27% against 22%. (Corrected 2026-12-31: "at
  random" was first given as 36% and 20%, pooled over different decisions than the
  picks were graded on.)
- **It survives the obvious other explanations.** It is not luck (more
  hand-offs than chance), not a common shock (the state clock), not just
  look-alikes (before beats after), and, for candidate donors, not only local TV
  (it shows between different metros, 1.3x; pairs with a county outside any
  metro show none, and solar is not tested yet). The one thing it cannot separate is a cause that travels county
  by county in order, such as a salesman or a field office. Only an experiment
  can. See `docs/FAQ.md`.
- **Seen vs measured.** On a map, solar is a wave you can see (New York: 80
  hand-offs against 49 by chance). The political wave is real but too faint to
  see by eye; it has to be measured.

*Notebooks:* `solar_wave`, `names_and_laws_waves`, `candidate_donors_wave`.

*Caveats:* error bars come from resampling states or waves. Solar's intervals are wide (2.6x is [1.1, 5.9]):
there are only 24 states and DC to resample. The FEC bulk file omits donors
under $200, so the political runs use ActBlue's raw filings, which are
Democratic-side only. A metro area is a stand-in for a TV market. *(Research
log: fourth to ninth looks; wave player: `web/public/waves.html`.)*

---

## 10. Which forecasting method? A full election ahead, the same-subject vote wins

Finding 6 graded methods with each measure's party-line slope taken from the
measure itself. Here nothing from the target is used: Missouri's eight 2024
measures are forecast from the 14 statewide measures of 2018-2022 (the 2022
county canvass is new) and the 2020 presidential vote, then graded on the
real county results (statewide level given, so the grade is about where).
The plan and every setting were written down first (research log,
2026-12-18).

| Method | Typical county miss, 2024 (points) | Beat party alone |
|---|---|---|
| Partisanship only | 6.84 | |
| Single analog (most similar past measure) | 6.35 (7% better) | 6 of 8 |
| Flat average of all past measures | 6.83 | 6 of 8, by hairs |
| Similarity-weighted | 6.77 | 4 of 8 |
| County trendline, damped / pure | 6.92 / 7.08 | 4 of 8 |

- **The same-subject past vote is the edge.** All six wins came from an
  analog on the same subject: minimum wage 3.22 against 6.09, court fees
  3.76 against 8.00, the Kansas City police vote 8.36 against 10.73. Both
  losses came from 2020 term limits: for abortion (no same-subject vote,
  16.22 against 10.02) and the ranked-choice ban (same "governance" label,
  a different question to voters; 5.96 against 2.72).
- **Averaging or trending adds nothing.** A county's surprises belong to a
  subject; mixed across subjects they cancel, and three election years of
  drift are mostly noise.
- **The biggest miss is how party-line a new measure will be.** Abortion's
  slope was 0.80 against an average of 0.35 for the earlier measures. Given
  its own slope, party alone would have missed it by 2.84 points, not 10.02
  (an after-the-fact check, labelled so in the notebook).
- **Ranges sized from past misses hold on average and fail on the
  surprise.** Every method's 90% range held 87-89% of 2024 counties, but
  65% on abortion with party alone (28% with the wrong analog). The 2026
  registration's ranges held 66% on the same terms (statewide level given).

*What it changes:* use the same-subject past vote whenever one exists;
otherwise partisanship, with "how party-line will this be?" as its own
forecast. Part 2 (Jan 17) tests that rule, written down now, from 2024 to
2026. *Limits:* one state, eight targets, one origin: method selection, not
proof. *(Notebook: `method_comparison`.)*

## What it means for the product

The engine is a poor oracle and an excellent instrument. Its value is:

1. **Localization** — turning a known national force (the education cleavage, the
   abortion backlash) into a specific local action at the unit a human acts on (a
   county, a drive). *This is the prescriptive "art of the possible" demo.*
2. **Anomaly-finding** — surfacing the *residual*, the places the simple
   partisan model gets wrong (the False Bastions), because that's where the
   leverage and the surprise are.
3. **Honesty about limits** — knowing, with evidence, what spatial structure
   *can't* tell you (it can't forecast the realignment moment) is as valuable as
   what it can.

## Open questions (see `BACKLOG.md`)

- **Off-cluster generality — one pair says yes (2026-08-14), the wider record says mostly no (median r = 0.09 across measures, 2026-11-04):** across Missouri's
  eight-measure, 116-jurisdiction panel, the same-ballot 2024 abortion ×
  minimum-wage resistance correlation is **r = +0.52** — a social measure and
  an economic one, maximally off the personal-liberty cluster. The trait also
  holds within-issue across six years (minimum wage 2018×2024 **r = +0.68**),
  and is robust to baseline choice (era-matched vs 2024-only partisanship
  changes the headline numbers by <0.005). Sharpest new caveat: resistance
  coheres by ELECTORATE TYPE (general×general mean r ≈ +0.47 vs
  primary×general ≈ +0.06, while the two primary measures correlate +0.44
  with each other). We expected turnout to decide the 2026 prediction; it did
  not (r = -0.07 between our misses and turnout, Finding 7). *(Notebook: `mo_issue_space`.)*
- **Migration as the network:** people moving *is* the geospatial signal;
  county-to-county migration flows are a better-motivated diffusion network than
  borders or demographic similarity. First test, on solar (2026-12-16): moving ties
  matter where the counties also touch, and add nothing measurable where they do
  not. Untested on politics.
- **Module 5:** detect the realignment *event* — when the label rips loose from
  the disposition and reattaches. The deepest unsolved question here.
