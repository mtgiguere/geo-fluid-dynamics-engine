# Research Log: the Questions We Asked

`FINDINGS.md` holds the results we stand behind. This log keeps a record of the
brainstorms behind them: every question we asked, what we checked, what we found,
and what is still open. Some of these turned out minor. They are kept anyway, so
nobody has to ask the same question twice, and so a talk or paper can show the
alternatives we considered and ruled out.

Entries are dated, newest first. Numbers come from the data on the stated day.
Where a number came from a quick look rather than a tested module, the entry
says so.

---

## 2026-12-31: Names, laws and donors, rebuilt from the raw data

The fourth to ninth looks were scratch runs that were never saved. Rebuilt as
`notebooks/names_and_laws_waves.py` and `notebooks/candidate_donors_wave.py`, with the
settings written below on 2026-11-11.

| Result | November | Rebuilt |
|---|---|---|
| Laws, past ÷ next (5 years) | 1.56 [1.42, 1.72] | 1.56 [1.42, 1.73] |
| Laws, began before 1960 / since | 2.03 / 1.38 | 2.03 / 1.38 |
| Names, past ÷ next (5 years) | 10.3 [9.4, 11.2] | 10.2 [9.4, 11.2] |
| Roads: names with names, laws with laws, laws with names | 0.98, 0.81, 0.33 | 0.97, 0.80, 0.33 |
| Pairs called right, wave + usual leaders: names, laws | 66.8%, 56.3% | 66.8%, 56.3% |
| Five picks, names: both / at random | 56.9% / 35.8% | 55.8% / **41.5%** |
| Five picks, laws: the wave / at random | 27.3% / 20.1% | 27.0% / **22.0%** |
| Donors, all 15: past ÷ next (4 weeks) | 1.27 [1.06, 1.52] | 1.27 [1.04, 1.51] |
| Buttigieg / Sanders / Warren | 1.64 / 1.42 / 1.45 | 1.67 / 1.42 / 1.41 |
| Biden / Yang / Harris | 1.09 / 1.06 / 0.90 | 1.07 / 1.08 / 1.12 |
| Same metro / different metros / no metro | 2.13 / 1.30 / 0.44 | 2.13 / 1.30 / 0.45 |
| Surged the same day: Dobbs, leak | 735 of 797, 556 of 752 | 735 of 797, 556 of 752 |

**One correction.** "At random" in the sixth look pooled every waiting state over all
years. The picks were averaged year by year. Those are different decisions: the pool
is mostly early years, when many states wait and few are about to move. Graded on the
same decisions, the edge is 14 points for names (not 21) and 5 for laws (not 7). Years with
five or fewer states waiting are now left out, since there is nothing to choose.

**Two settings the November entry left unsaid.** A name's share is out of babies of its
own sex, not all babies. "Rare in 1910-14" means its share over those five years together.
With both, 837 names qualify (838 in November).

---

## 2026-12-31: Doors or ads, once each vote has a price

The October plans split a budget by where the votes were: 78% persuasion, 22%
turnout. That treats every vote as costing the same. Published field experiments
say it doesn't. Cost of gaining one vote on the other side, at our starting prices
($1 per voter mailed, $5 per conversation; both are planning guesses the buyer
replaces):

| Way | Votes of margin per 100 reached | Price of one |
|---|---|---|
| Mail in a close county (Rogers & Middleton, 12 measures) | 3.5 | $29 |
| A talk at that voter's door (Kalla & Broockman, Figure 3b, 3.2 switch, each counts twice) | 6.4 | $78 |
| TV, presidential (Spenkuch & Toniatti, 2008) | | $170 |
| A talk that gets a supporter out (Green, McGrath & Aronow, 71 experiments) | 2.5 | $200 |

**So:** money goes to mail in the close counties first, then paid door crews there
(`spendCheapestFirst` in `web/public/calc.js`). Volunteers take doors from the start.

*How firm.* Mail stays ahead of paid doors until mail costs $2.73 a voter or a
conversation costs $1.83. The mail figure is one program in one all-mail state.
The switching figure pools mail and doors, and its low end (1.4) would put a door
vote at $174. Only one of those studies was on abortion, and hot issues may be
harder to move. No price here has been tested on a campaign of ours. The effects
are taken as the same in every county, so the prices rank the ways to reach
people, not the counties. One voter in 4 reached at the door is a vendor's figure.

---

## 2026-12-29: The pendulum again, with the same question asked twice

The first pendulum test compared very different measures. Here each question is
compared only with itself: the same state voting on the same thing in another
year.

*Plan, written before any of these votes was set beside a mood.* The results of
many of these measures are well known, to the author too.

**The list** (`data/catalog/repeat_votes.csv`): 62 November votes, 1998 to 2022, in 28
state-and-question series, so 34 repeats. A series needs the same state and the same
question: legal marijuana for adults; medical marijuana; raising the minimum wage;
banning same-sex marriage; telling a minor's parents before an abortion; fetal
personhood; a near-total abortion ban; a tobacco tax for health. Medical and
recreational marijuana are different questions. The list was made from the texts.

**The fit.** Progressive share explained by the series (its own normal level), a
straight-line trend per topic, and the mood. State lean and the yes/no side drop out:
they hardly change within a series.

**The test.** As before: the same two gauges at 0.025 each, the actual House vote as
yardstick at 0.05, one-sided, 10,000 shuffles of the 13 moods among the years.

**Limits.** Repeats are not random: questions that narrowly lost come back, and a
loss in a bad year followed by a try in a better one can look like a pendulum. That
bias would *favour* the pendulum, so a miss here is informative. The dollar amount,
the drafting and the campaign change between tries.

**Results, same day (`notebooks/pendulum.py`): no gauge passes here either.**

| Mood | Points per point of mood | p | Bar | First test |
|---|---|---|---|---|
| Polls | +0.19 | 0.157 | 0.025 | +0.19 |
| Special elections | +0.28 | 0.052 | 0.025 | +0.28 |
| Actual House vote (yardstick) | +0.15 | 0.223 | 0.05 | +0.19 |

The numbers barely moved from the first test. That is not independent support: these 62
votes are among the 192. The test was a little sharper (luck reaches +/-0.36 rather
than +/-0.45), not much, because 13 moods remain 13 moods. Special elections came
closest both times; with the known bias in favour of a pendulum, that is not
enough. It is the one gauge worth reading again for 2024 and 2026, once the index
is extended.

## 2026-12-29: The pendulum: can the national mood be read before a measure is voted on?

**The question (Matt).** 2026 was a wave. Does a wave carry ballot measures with
it, and could we have read its size beforehand, to set the statewide level of a
forecast?

*Plan, written before any mood reading was set beside a ballot measure.* Seen
already: both gauges' values by year, and how the polls compared with the House
vote.

**The gauges.** Both known before election day, both positive toward Democrats.

1. *Polls.* "Which party would you vote for in Congress?" National polls from
   FiveThirtyEight's file, dated 1 to 21 days before the election, polls paid for by
   a party left out. Average within each pollster, then across pollsters.
2. *Special elections.* Daniel Donner's biennial index: how districts that voted
   early, in special elections, moved from their last vote. It stops before
   each even-year November.

*Yardstick, not a gauge:* the actual House vote that day. If even the real wave
does not move measures, no gauge of it can.

**The measures.** Every November measure of an even year, 1998 to 2022, in our
catalog with a known result: 195, on five topics. 13 elections.

**The fit.** Progressive share of the vote, explained by: topic; a straight-line
trend over time for each topic (marriage and cannabis moved for their own
reasons); the state's lean in the *previous* presidential election, relative to the
country; whether the progressive side was "yes" (people unsure tend to vote no);
and the mood. The number we want: points of measure vote per point of mood.

**The test.** 195 measures, but only 13 moods, so the years are what counts.
Shuffle the 13 moods among the years, refit, 10,000 times. One-sided (a mood
toward Democrats helps the progressive side). Two gauges, so the bar is 0.025
each. The yardstick is reported at 0.05.

**Does it help a forecast?** Leave one election out at a time, fit on the other 12,
forecast its measures with and without the mood. Average miss in points. A gauge
is *useful* only if it passes the test and lowers this miss.

**Limits.** Measures differ far more than years do; 13 years can only show a
large effect. States pick what goes on the ballot, and may do so with the mood in
mind. 2024 and 2026 are not in either file and stay out: they are the next
check, once the same gauges can be read for them.

**Results, same day (`notebooks/pendulum.py`): no gauge passes.** 192 measures; three
Alaska ones dropped (no 1996 county file for Alaska).

| Mood | Points per point of mood | p | Bar | Average miss |
|---|---|---|---|---|
| none | | | | 8.80 |
| Polls | +0.19 | 0.22 | 0.025 | 8.86 |
| Special elections | +0.28 | 0.09 | 0.025 | 8.87 |
| Actual House vote (yardstick) | +0.19 | 0.21 | 0.05 | 8.87 |

The yardstick fails too, so the gauges are not the problem: polls track the House
vote at r = 0.90, special elections at 0.67. All three signs are the expected one.
Luck alone reaches about +/-0.45, so an effect smaller than 4 points per 10 points
of mood cannot be seen with 13 elections.

**So:** the statewide level of a forecast should not be moved by the national mood.
Not shown: that the mood does nothing. A sharper test compares the same question in
the same state in different years, which removes most of the noise between
measures.

## 2026-12-29: Does a hot measure bring people out?

Matt's question. The plan, committed **before** any surprise was computed.

**The idea.** A driver should raise turnout itself, not only get answered by
people already voting. It should show most when nothing else draws a crowd.

**Turnout** is ballots cast out of everyone eligible to vote. November
elections: UF Election Lab, 1980-2022, every state (used from 1996, where our
catalog starts; older state-years with no ballot count are missing, not
filled in). Midterm primaries of 2010, 2014, 2018 and 2022: NCSL.

**The yardstick: turnout surprise.** Each state has its own habit and each
year its own mood. We fit both (state + year) on the elections *without* a hot
measure, then ask how far each hot-measure election lands above or below what
its state and year predict. Midterms, presidential years and primaries are
fitted apart.

**Hot elections, fixed now.**
- *November:* state-years with an abortion or marriage measure in the catalog,
  the two topics that score highest on identity.
- *Primaries:* the five catalog measures on a midterm primary ballot: Alaska
  2010 (abortion), Missouri 2010 (health insurance), Missouri 2018
  (right-to-work), Oklahoma 2018 (medical marijuana), Kansas 2022 (abortion).

**The tests.** Average surprise of the hot elections against 10,000 placebo
sets: the same number of states drawn at random in each of the same years from
those without a hot measure. One-sided, alpha 0.05.

1. **November midterms: the main test.** Nobody has looked at it.
2. *Presidential years:* the comparison. The president draws the crowd, so a
   smaller effect is expected.
3. *Primaries:* **not blind.** The NCSL table was read before this was
   written, and Kansas 2022, Missouri 2018 and Oklahoma 2018 stand out in it.
   Reported as description, whatever its p-value.

**Known weaknesses.** States choose when to put a hot measure on the ballot,
sometimes to raise turnout, so this is association. Other hot measures outside
our catalog sit among the comparison states, which pulls any effect toward
zero. A big Senate or governor's race the same day is not controlled for.

### Results, same day (`notebooks/hot_turnout.py`)

1. **November midterms, the main test: passes.** 26 hot elections, average
   surprise **+1.85 points** (placebo 95% range -1.54 to +1.55), p = 0.010; 16 of
   26 above expected.
2. Presidential years: +0.66 points, p = 0.09, 26 elections. Smaller, as
   expected.
3. Primaries (not blind): +8.7 points over five. Kansas 2022 +24.2, Oklahoma
   2018 +12.5, Missouri 2018 +8.1, Alaska 2010 +0.8, Missouri 2010 -2.0.

After the test, labelled so: without Hawaii 1998 (+13.1) the midterm average is
+1.40, p = 0.04; without Tennessee 2006, 0.03; without Michigan 2022, 0.02.

**So:** hot measures go with higher turnout, most where nothing else draws a
crowd. One to two points in a midterm is a fair reading. Next: control for a
Senate or governor's race on the same ballot.

*A bug worth remembering:* the first run matched no hot November election and
still printed p = 0.0001. The cause was a rounding cutoff in the fit that
only bites at real table sizes. The function now has a test for it, and the
notebook stops when no hot election has a surprise.

### Follow-up: is it the measure, or the big race above it?

Written before any race was linked to turnout. Some hot midterms also had a
major contest: Hawaii 1998 elected its governor by 1.3 points. If close races
bring people out and hot measures happen to share a ballot with them, the
measure would get credit that belongs to the race.

**What varies.** Whether a state elects a governor in a midterm hardly
changes: the governor file shows the same 35 states in every midterm from
1998 to 2018. The state's own habit already absorbs that. What changes is
whether a Senate seat is up, and how close the races are.

**The check.** The midterm test again, same elections, same placebo draws,
with three yes/no facts added to state and year: a Senate race on the ballot;
a Senate race decided by under 10 points; a governor's race decided by under
10 points. Their effects are learned from the ordinary elections only.

**The rule.** The hot-measure effect *survives* if its one-sided p stays under
0.05. Reported beside it, not deciding: the same with 5 points as the cutoff,
and without Hawaii 1998.

**Limits.** The final margin stands in for how close a race *looked*
beforehand, and says nothing of money or candidates. Sources: MIT Election Lab
(Senate, 1976-2024) and Wikipedia's lists of governor's races under 10 points,
checked against the Algara-Sharif governor returns.

**Result: it survives.** With the big races taken out, +1.87 points (placebo 95%
range -1.38 to +1.41), p = 0.004, 26 elections. Cutoff at 5 points: +1.97,
p = 0.003. Without Hawaii 1998: +1.48, p = 0.02. Senate races under 10 points:
23% of hot elections, 16% of ordinary ones; governor's races under 10: 23% and
30%. The big races were not concentrated on hot ballots.

**The caution.** The median fell from +1.28 to +0.55. The average rests on a few
large jumps (Hawaii 1998, Michigan 2022, South Dakota 2006, Alaska 1998, each
above 7), and 10 of 26 are below zero. "Hot measures can bring people out" holds;
"a hot measure adds two points" does not describe the typical one. Next question:
what do the big jumps share?

### Follow-up: what do the big jumps share?

**Not blind.** We already know which elections jumped. This looks for an idea to
test later; it cannot confirm one. Written before any fact below was lined up
with turnout.

**Question 0, first: are they jumps at all?** Ordinary midterms vary too. Compare
the share of hot and of ordinary elections more than 7 points above expected
(big races taken out). If ordinary ones do it as often, the "big jumps" are
normal noise and the rest is decoration.

**Three facts per election** (with two hot measures on a ballot, the one with the
higher value of that fact):

1. *Divided:* how close the measure's own vote was, |yes - 50|, smaller = closer.
2. *First time:* no earlier statewide vote on that topic in that state in our
   catalog, which starts in 1996. Older votes are missed.
3. *Stakes:* 0 to 2, how directly the result would change what people may legally
   do. Scored by two fresh raters from `data/catalog/hot_stakes_sheet.csv`, which
   shows no vote and no turnout; they are not told what the score is for.
   Average of the two. The author expects this one to matter, so the author
   does not score it.

**Test.** Rank correlation of each fact with the turnout surprise over the 26 hot
midterms, 10,000 shuffles, two-sided, and three facts means the bar is
0.05 / 3 = 0.017. Whatever leads is then checked once on the 26 hot elections in
presidential years: same direction, one-sided 0.05. Those surprises have been
printed before, but never set beside these facts.

**Limits.** 26 elections; several states appear more than once (Colorado four
times). Raters know history, even when the sheet does not mention it.

**Results, same day: nothing passes.**

0. Jumps above 7 points: 4 of 26 hot elections (15%), 16 of 296 ordinary ones
   (5%), p = 0.06. The spread is the same, 4.0 points, in both groups. Some of
   what looks like "big jumps" is ordinary noise.
1. Divided: rank r -0.25, p = 0.21. If anything, *lopsided* votes went with
   higher turnout. It led, so it got the check in presidential years, where the
   sign was reversed (+0.26). Failed.
2. First time: r +0.25, p = 0.23. First votes averaged +2.5 (19), repeats +0.1 (7).
3. Stakes: r +0.23, p = 0.24. The author's favourite; it did not pass. Raters
   agreed exactly on 78% of measures (r 0.78).

*Looked at afterwards:* the three largest jumps (Hawaii 1998, Michigan 2022, South
Dakota 2006) were all high-stakes first votes. The five elections with stakes of
1.5 or more averaged +6.4, the other 21 +0.8. In presidential years there was no
such gap (+0.8 against +0.6). Five elections, found by looking: a hunch. It can be
tested on the November 2026 midterm once state turnout is published, if the
list and the scores are fixed before anyone opens that file.

### Fixed in advance: the hunch meets November 2026

Written before the 2026 measures were scored and before any state-by-state 2026
turnout file was opened. The measures' results were already known.

**The hot measures.** Five in four states: Idaho Proposition One, Missouri
Amendment 3, Nevada Question 6, Virginia Question 1 (all abortion) and Virginia
Question 2 (marriage).

**Scoring.** Two fresh raters, the same 0 to 2 rule as before, from
`data/catalog/hot_stakes_2026_sheet.csv`: the five, shuffled among 15 measures
that already have scores. The 15 show whether these raters use the scale the
same way: if their average differs from the old one by more than 0.25 on those
15, that is reported and the 2026 scores stand as given.

**The hunch, made exact.** An election counts as a *high-stakes first vote* when
one of its measures averages 1.5 or more and is the state's first statewide vote
on that topic in our catalog. Among the five, only Idaho and Virginia Question 1
are first votes, so at most two states can qualify. If none does, there is no
test.

**The test.** Same yardstick as the big-race check: midterms 1998-2026, state
habit, year mood, a Senate race, a close Senate race, a close governor's race
(10 points), hot elections kept out of the fit. Average surprise of the
qualifying states against 10,000 random draws of as many 2026 states without a
hot measure. One-sided, 0.05.

**Data.** The first UF Election Lab release with 2026 rates, same definition as
now (total ballots counted over eligible voters). A state without that number
is missing; nothing is put in its place.

**What it can and cannot say.** One or two states against normal swings of 4
points. Even if the real effect were the +6.4 seen before, one state would
pass only about half the time. A pass is encouraging, not proof; a miss is weak
evidence against.

**Already seen, so not deciding.** Missouri's 2026 turnout by county lean, and
Nevada's total vote on Question 6. Neither can qualify. Both are reported beside
the test. Idaho also asked voters that day to pick an official state gun, an
advisory and ceremonial question. (Corrected before scoring: the first version of
this paragraph took it for a gun-policy question.)

**Scores, locked the same day** (`data/catalog/hot_stakes_2026_ratings.csv`): Idaho 2,
Missouri 2, Virginia Question 1 1, Virginia Question 2 0, Nevada 0. The raters gave
the same score on all 20 measures. Both are AI raters of the same kind, so that shows
the rule is clear, not that two independent minds agree. On the 15 known measures
they averaged 0.73 against 0.80 before, inside the 0.25 allowed.

**So the test is one state: Idaho.** The hunch predicts that Idaho's 2026 turnout
stands out above what its history, the year and its big races predict. With about 46
ordinary states to draw from, it has to rank first or second among them to
pass. Missouri has the stakes but voted on abortion in 2024, so the hunch says nothing
about it; Virginia and Nevada are expected to look ordinary.

---

## 2026-12-29: Driver or passenger? A hot-topic score

Direction set with Matt on 2026-12-29, building on Matt's idea of 2026-12-07.
The plan below was committed **before** any measure was scored.

**The idea.** People get up and go to the polls *for* some questions
(abortion, guns). Others are answered because the voter is already there. A
**driver** brings its own crowd; a **passenger** gets whoever came for
something else. Three forces, three jobs:

1. **How hot the topic is:** should tell us how party-line the vote will be,
   which decides *where* a measure runs strong. Not knowing it was most of our
   2024 abortion miss (FINDINGS 10).
2. **The pendulum** (the national mood): should move the *whole state*. 2026
   was a Democratic wave: about 14 points in the national House vote, with
   Texas electing a Democratic senator and governor. In Missouri, votes cast on
   Amendment 3 were 63% of the 2024 presidential vote in counties under 20%
   Democratic and 78% in those over 45%. That shift between counties makes
   the electorate about 1.6 points bluer than 2024; who turned out *within* a
   county cannot be seen in county totals. Needs a gauge readable before the
   vote (generic ballot, special elections). Not tested here.
3. **Exposure** (ads and news): whether voters know enough to answer. Money
   alone is a weak gauge of it (entry below).

**Amendment 6 is not evidence of a "when in doubt, vote No" habit.** It landed
at 60.0 against a call of 62, inside its range, on a question Missouri had not
voted on in our record (2018 on). The habit stays an open question.

**The score.** Five signs, each 0, 1 or 2, so 0 to 10. Judged from the
question and its date alone, as things stood before the vote:

| Sign | 0 | 1 | 2 |
|---|---|---|---|
| Draw: do people go to the polls *for* this? | Nobody | Some groups do | Many ordinary voters do |
| Identity or morals | None | Touches them | It is about them |
| Parties: do leaders take opposite sides? | No clear sides | Partly | Openly opposed |
| Simple: can a voter say it in one sentence? | No | Roughly | Yes |
| Personal: body, paycheck, children | No | Indirectly | Directly |

Advertising is **kept out of the score** on purpose, so that heat and exposure
can be told apart later.

**Who scores.** Two separate AI raters, given only the sheet
(`data/catalog/mo_hot_topic_sheet.csv`) and the table above, with no access to
results or to each other. The score is their average.

**The measures.** All 31 Missouri statewide measures with county results on
file, 2018 to 2026.

**The tests.** *Party slope* is how closely counties followed their
presidential vote (`forecast.partisan_fit`, each measure turned so that it
rises with the Democratic vote, as in FINDINGS 10).

1. *Does heat go with party-line voting?* Rank correlation of score and slope
   over the 31, with a one-sided shuffle test (alpha 0.05).
2. *Does it help a forecast?* The one that matters. Predict each slope from a
   straight line on the score, fitted only on earlier years: 2024 from
   2018-2022, then 2026 from 2018-2024. Compare the average miss with simply
   using the average past slope. It counts as help only if it wins **both**.
3. *Do drivers get answered more?* Same-ballot pairs: does the higher "Draw"
   sign also have more votes cast? Ties left out.

**Known weaknesses, stated first.** The raters are language models and may
remember how these votes went. The signs were chosen by people who know that
abortion was very party-line (slope 0.80, against an average of 0.35 before
it) and that Kansas City police and court fees were not. So a pass is a
reason to register the score for future measures, not proof. The frozen
method rule for January 17 does not change.

### Results, same day (`notebooks/hot_topics.py`)

Run as frozen. The raters agree closely (rank r 0.98, average gap 0.4 of 10).

1. **Heat goes with party-line voting: yes.** Rank r = 0.51, shuffle p = 0.003,
   n = 31. Of the signs alone, "draw" is strongest (0.62), "simple" weakest
   (0.11); looked at afterward, so not a reason to re-weight.
2. **It helps a forecast: no.** 2024: average slope miss 0.135 against 0.219
   for the past average, a clear win. 2026: 0.212 against 0.195, a loss. The
   rule was both, so it fails.
3. **Drivers get answered more: 35 of 41 same-ballot pairs.** Ballot order may
   be part of it.

**What the failure teaches** (after the fact). Hot is not the same as divided:
the income tax phase-out scored 7.5 and had almost no party line (0.04),
because both parties' voters rejected it. Next version to test: does the
question split *voters* or only leaders? That needs a gauge from before the
vote, such as a poll by party. Amendments 6 and 8 were more party-line than
their low scores suggested.

**So:** the score sets no forecast. The driver / passenger idea is the part to
keep. Next: control for ballot order, then the pendulum gauge.

### Follow-up: is it the topic or the place on the ballot?

Written before it was run. Questions further down a ballot tend to get fewer
answers whatever they ask. If drivers usually sit near the top, test 3 above
would pass for that reason alone.

**The check.** Split the same pairs in two. *With the order:* the
higher-draw question comes first, so topic and place push the same way.
*Against the order:* the higher-draw question comes later, so place pushes
against it. The idea survives only if the higher-draw question also has more
votes cast in **more than half of the against-the-order pairs**. For
comparison: how often does the earlier question win, whatever it asks?

**The order** is the state canvass's: amendments by number, then the
convention question, then propositions by letter. We take it to be the ballot's
order; printed ballots were not checked.

**Result, same day: it is the topic, and place matters too.** Against the
order the driver won 16 of 22 pairs; with the order, 19 of 19. The earlier
question won 33 of 53 pairs overall, and 8 of 12 where the draw was equal.
Three of the six exceptions are Prop A, the 2026 congressional map: listed
last, answered least, rated top draw by both raters. The idea survives.

**Where ads could be seen** (asked by Matt, 2026-12-29):
- *Billboards:* no free public database found. Commercial trackers
  (Vivvix) sell it. Campaign filings show some by vendor: $15,000 "billboards"
  and $13,504 to an outdoor-ad company in the 2024 abortion campaigns. A
  minimum, since large "media buy" lines do not say what was bought.
- *TV, radio, cable:* stations must post political ad orders in the FCC's
  public files. The best lead for *where* ads ran. Not yet tried.
- *Google and YouTube:* a public dataset with spending by state; whether it
  labels ballot measures is not confirmed.
- *News:* GDELT, as planned.

---

## 2026-12-29: Dollars to donuts: does campaign money rank measures the way voters do?

The plan, written **before** any comparison was computed. First piece of the
information-environment study (`BACKLOG.md`).

**The question.** Is campaign spending a usable gauge of how "hot" a measure
is, one that can be read before the vote?

**The data.** Spending per committee and side from John Reed's compilation of
Missouri Ethics Commission reports (final reports, data as of 2026-12-06).
Usable for nine measures: marijuana and Kansas City police 2022; abortion and
Kansas City police (August) 2024; Amendments 4 and 5 of August 2026; and
Amendments 3 and 6 and Prop A of November 2026. Amendments 7 and 8 of 2026
had no organized committee on either side (KOMU), entered as zero with that
source. Not loaded there yet, so **missing, not zero**: five measures of
November 2024 and the 2022 convention question.

**Heat** is how many voters answered the question: votes cast on the measure,
compared only with other measures on the **same ballot**, since every voter
that day saw them all.

**The test.** Take every pair of measures on the same ballot with spending
for both (12 pairs: ten in November 2026, one in November 2022, one in August
2026). Count the pairs where the measure with more money also drew more votes.
Coin-flipping gives half. The pairs overlap, so there is no p-value from the
count; for November 2026 alone, the exact chance of its ordering or better
over all 120 orderings of five is reported beside it.

**Money shared between measures.** One committee (Protect Freedom and
Democracy, $1.2 million) worked on three November measures and does not split
its spending. It is left out of each measure's total and shown beside it; the
ordering is checked both ways.

**Already seen before writing this.** The dollar totals, and that roll-off in
November 2026 ordered the measures like our level misses, with Amendment 8
and Prop A the quiet ones. Prop A drew about $16 million, so a perfect match
is already unlikely.

**Fixed before the run.** Amendments 7 and 8 are tied at zero, so that pair
cannot be ranked and is left out: 11 pairs, not 12.

### Results, same day (`notebooks/measure_money.py`)

- **8 of 11 pairs** ordered the same way, with or without the shared money.
  November 2026 alone: 6 of 9, and 38 of the 120 orderings do as well or
  better. A lead at most; luck explains it fine.
- The hottest measure fits: Amendment 3 had the most money ($36.7 million) and
  the most votes. **Prop A does not:** $15.8 million, second most, and the
  fewest votes of the five, below two measures with no campaign.
- The August pair is nearly a tie (593 votes in 1.4 million).
- After the test, labelled so: the side that spent more won 6 of 7. The
  exception is Amendment 5 (August 2026), which lost with 17%. Not causal.
- The page counts one committee's $468,588 under both August measures without
  saying so; the loader now catches that.

**So:** spending alone is not the heat gauge. Next: news coverage (GDELT) and
ballot wording, then the five missing 2024 measures, which would add ten or
more pairs.
Open: how much of each budget reached voters (ads, mail) rather than
signature drives and lawyers.

---

## 2026-12-18: Which forecasting method? Part 1, forecasting 2024 from 2022

The plan for `notebooks/method_comparison.py`, written down **before** any
method was run at this origin. Part 2 (Jan 17) repeats it from 2024 to 2026.

**The question.** Four ways to forecast a county's vote on a new measure.
Which one misses the typical county by least, and whose ranges hold? This is
method selection on a small sample, not proof.

**The data.** Every Missouri statewide measure through 2022, by county (116
places): 12 in November (5 in 2018, 2 in 2020, 5 in 2022 counting the
convention question) and 2 in August primaries (2018, 2020; August 2022 had
none). 14 in all. The 2022 county canvass is new: the 2026
forecast never had it. Its five measures reproduce the certified statewide
totals to the vote. Partisanship is the 2020 presidential vote, the last one
known before November 2024.

**The targets.** The 8 measures of 2024: 6 in November, 2 in the August
primary.

**What is graded: the county pattern.** Every forecast is shifted to the
real statewide result before it is scored (`scoring.relevel`), as in the
2026 scorecard, so the grade is about where, not how much. Error is
root-mean-square, in points, over the 116 places.

**Orientation.** Each measure is turned so that its share rises with the
Democratic vote. A rule, not a judgement, so no side is picked by hand.

**The methods.** Each is a weighted mix of past measures: the mix's
partisan slope, plus half (k = 0.5, the 2026 registered value, not re-tuned)
of the mix's county surprises (how far a county ran ahead of its partisan
peers).
1. Partisanship only: every past measure weighted equally, no surprises
   added. The baseline.
2. Single analog: all the weight on the most similar past measure.
3. Flat average: every past measure weighted equally.
4. Similarity-weighted: weight 1 + 2 if the topic matches + 1 if the
   electorate matches (presidential, midterm, primary).
5. Damped trendline: each county's surprise as a straight line over time,
   carried forward to 2024 at half its slope. The pure trendline (full
   slope) is reported beside it. The plan said electorates apart; through
   2022 only 2020 had a presidential electorate, one year, so there is no
   line to fit. All past measures are used, and this is a limit of the
   origin.

Similarity: the most similar measure has the highest score; ties go to the
most recent. Topics, by subject: governance, cannabis, gambling, labor, tax,
healthcare, policing, abortion. They are fixed in the notebook before any
run.

**Ranges from past misses.** Each method forecasts every past measure from
the others. Its typical miss there sets a 90% county range (1.645 times that
miss, on the logit scale). The grade is the share of 2024 counties inside it.

**Honest about what was already seen.** The 2026 notebook backtested
2024 measures with hand-picked analogs, so the size of those errors is
known. The rules above are mechanical so that knowledge cannot steer them.

### Results, same day (`notebooks/method_comparison.py`)

Run as planned, nothing changed after the first run except two sentences
of prose that overstated the result (corrected before commit).

- Typical county miss over the 8 targets: partisanship only 6.84, single
  analog 6.35 (better on 6 of 8), flat average 6.83, similarity-weighted
  6.77, trendline damped 6.92, pure 7.08.
- The single analog won 6 of the 7 times its analog shared the subject
  label. Both losses were 2020 term limits: for abortion, which had no
  same-subject vote, and for the ranked-choice ban, labelled "governance"
  like term limits.
- After the grade, labelled so: the party-line slope is most of the miss.
  Abortion 0.80 against a past average of 0.35; with its own slope, party
  alone misses 2.84 instead of 10.02.
- 90% ranges held 87-89% of counties for every method; 65% on abortion.
- Finding 6's 3.69 for party alone fitted each measure's own slope; here,
  with the slope guessed, party alone misses 6.84.

### Frozen for part 2 (Jan 17, 2024 → 2026), written before it is run

1. **Same-subject analog, else party:** the single analog when it shares
   the subject; partisanship only when none does. Ties to the most recent.
2. **Finer subjects** where "governance" lumped different questions:
   elections and voting rules (ranked choice, redistricting, Clean
   Missouri), the legislature's own powers (term limits, initiative rules),
   government structure (National Guard, convention). Fixed now, never
   moved after a run.
3. The five methods above, unchanged, as controls.
4. Open question, not yet a method: forecasting the party-line slope itself
   (salience, `BACKLOG.md`).

---

## 2026-12-16: The solar notebook: which roads, and can a four-year camera see it?

The plan for `notebooks/solar_wave.py`, written down **before** any road or
snapshot result was seen. The November runs (fourth and fifth looks) are
re-run first, so the published numbers come from a notebook.

**Settings, carried over from November, not tuned:** take-off at 10% of a
county's own final count; counties with at least 25 household installs; each
state's own clock; "just before" and "just after" windows of 4 and 8 quarters;
95% intervals from resampling whole states 1,000 times.

**Which roads?** A county's road partners are its 6 strongest ties (6 is about
the number of counties a county touches):
- commuting: workers going either way, Census 2016-2020
- moving: households going either way, IRS 2022-2023

Commuting and moving partners are mostly counties that also touch, so the three
roads overlap and comparing them one at a time cannot separate them. The
deciding test splits a county's partners into three groups and fits them
together: counties that touch AND trade commuters, counties that only touch,
and commuting partners that do not touch. Same again for moving.
- If only touching matters, ideas cross by sight and proximity.
- If non-touching partners matter too, ideas ride the daily or moving routes.

**The clock test.** Photograph the same wave every four years (October of
2004, 2008 ... 2024, the presidential calendar): a county's take-off is dated to
the first photograph that shows it. Then run the identical model. If learning
(before / after) disappears, the four-year camera hides a wave we know is
there. If it survives, our "elections are too far apart" explanation is
weaker than we thought, and we say so.

**Known limits going in.** Connecticut sits out the roads test (both flow files
use its new planning regions; the solar panel uses its old counties). The moving
data is one recent year, standing in for twenty-five. Missouri is not in the
solar file.

### Results, same day (`notebooks/solar_wave.py`)

- **Baseline reproduced.** Before / after 2.57 [1.08, 5.94] at one year and 3.14
  [1.40, 6.92] at two (November's scratch runs: 2.4 and 3.0). 724 counties, 24
  states and DC.
- **Roads, one at a time:** no difference (2.6-2.9 at one year, 3.1-3.8 at two).
  72% of commuting partners and 65% of moving partners also touch.
- **Roads, the deciding split (before / after):**

| Partners | Commuting, 1 yr | Commuting, 2 yr | Moving, 1 yr | Moving, 2 yr |
|---|---|---|---|---|
| Touch and tied | 2.55 [0.89, 6.62] | 1.98 [0.54, 6.31] | 2.68 [1.18, 5.60] | 2.90 [1.23, 5.95] |
| Touch only | 0.98 [0.45, 1.92] | 1.45 [0.77, 2.44] | 1.53 [0.97, 2.75] | 1.55 [1.03, 2.49] |
| Tied only | 1.89 [1.11, 3.28] | 1.58 [0.78, 2.67] | 1.32 [0.65, 2.50] | 1.22 [0.51, 2.33] |

  Clearest where counties touch and trade movers. A lead on commuting across a
  gap. No single winner.
- **The clock test needed a better yardstick than planned.** At four years the
  planned ratio (before / after) rises to 4.9 [0.7, 53] while "before" itself is
  0.74: the ratio is large only because "after" collapses to 0.15. Neighbours land
  in the same picture, so few are left to go after. A within-state shuffle was
  added, after seeing this, as the judge of "before":

| Camera | First picture | Before | Scrambled maps, 95% | Scrambled maps as high |
|---|---|---|---|---|
| Quarterly | | 9.7 | 0.6-2.1 | 0 of 200 |
| Yearly | 2004 | 10.4 | 0.4-2.6 | 0 of 500 |
| Two-year | 2004 | 10.5 | 0.4-3.1 | 0 of 500 |
| Two-year | 2003 | 4.8 | 0.4-3.2 | 1% |
| **Four-year, presidential** | **2004** | **0.74** | **0.2-7.4** | **71%** |
| Four-year | 2003, 2005, 2006 | 1.7, 2.9, 4.3 | | 32%, 16%, 9% |

- **What it settles:** presidential results could not have shown a wave at solar's
  speed. **What it does not:** whether a political wave is there.
- **Next question it raises:** the same test on two-year political records.

---

## 2026-12-15: When does an idea travel, and does seeded ground burn hotter?

Hypotheses from a conversation about what the engine can offer a
grassroots organization, one with no national media reach, and a third from
the Mexico data. Recorded
**before** any test. Nothing below is a result.

### Hypothesis 1: ideas travel under conditions we can name in advance

**Matt's point:** the wave does not have to work on every topic. It is enough
to show that it works under stated conditions, above all for groups that
cannot buy national attention.

The conditions, read off the looks of 2026-11-11 (below):

- **X, slow:** it builds over weeks or months, not from one news shock.
- **Y, person to person:** it is not already known to everyone, and does not
  spread mostly online.
- **Z, an act:** something people do (give, sign up, volunteer, install), not
  only something they believe.

**Why this is not yet evidence:** X, Y and Z were noticed after seeing the
answers (Buttigieg 1.64 and Sanders 1.42 against Biden 1.09 and Yang 1.06),
and those candidates' intervals overlap.

**The test:**
1. Choose a fresh set of campaigns or causes, none of them already analysed
   here, from both parties if the raw WinRed filings allow it.
2. Label each "should travel" or "should not", using only what was known
   before it launched. Write the reason beside each label.
3. Freeze the list, the labels and the model settings (50% take-off, 4-week
   windows, state clock, at least 20 donors per county) before any run.
4. For the "should travel" group, also predict the next counties, and score
   the picks against random and against "biggest counties first".

**Supported if** the "should travel" group's past ÷ next ratio is above 1 and
above the "should not" group's, with the 95% interval of the difference
excluding zero, **and** the next-county picks beat both yardsticks.
**Not supported if** the groups cannot be told apart. If the groups differ but
the picks do not beat the yardsticks, the conditions hold and the forecast
does not; say exactly that.

**Known limit:** the 2019 donor wave ran within and between metro areas. Rural
edges showed no learning, so a rural organization is a separate question.

### Hypothesis 2: seeded ground burns hotter when the news hits

**Matt's idea:** an organization could seed an idea in several places ahead of
time. When national news catches on, the response there is larger. In the
forest picture, local work lays the fuel and the news is the lightning.

**What we have that bears on it, neither of them proof:**
- After Dobbs, 735 of the 797 counties that surged did so on the same day.
  That is **when** they surged. **How large** each surge was, and whether
  earlier local growth predicts it, has not been looked at.
- The 1892 Populist vote predicted the 1932 New Deal break (r = +0.38):
  ground that looks ready long before the trigger (FINDINGS 8).

**First look, on data already in hand** (raw ActBlue filings, Jan-Aug 2022):
- **Seeding stand-in:** growth in a county's donors from Jan-Feb to Mar-Apr
  2022, before the leaked draft of 2022-05-02.
- **Outcome:** newcomers per 10,000 adults in the seven days from 2022-06-24.
- **Compared like with like:** counties matched on state, party lean,
  population, and the LEVEL of giving in Jan-Apr.
- **Placebo:** the same model on an ordinary week with no shock.

**Supported if** earlier growth predicts a larger surge, with a 95% interval
(resampling states) above zero and above the placebo week's effect.
**Not supported if** the interval includes zero, or the placebo week shows the
same effect (then it is only growing places continuing to grow).
**Reversed if** the effect is negative: seeding may use up the supporters who
would have surged.

**What even a good result cannot say:** growth in donors is a stand-in, not a
record that anyone seeded anything; it covers one party's platform and all
giving, not abortion alone. Only an experiment can show cause: seed counties
picked at random, leave similar ones alone, and compare them when news
arrives. That belongs in the first client engagement, with the plain caveat
that nobody can schedule the news.

### Hypothesis 3 (added the same day, from the Mexico data): violence is friction

**Matt's question:** how does heavy cartel presence influence a vote? Nobody
here knows. The guess, written down before any test: nationally it lowers
turnout more than it flips results; locally it can decide whether a vote is
held, who can run and who dares to come; and contested ground suffers more
than ground one group firmly holds.

**What prompted it (quick looks):** INE's 2022 recall file has no voting unit
at all in five Chiapas municipalities (Frontera Comalapa, Venustiano Carranza,
Oxchuc, Pantelho, Honduras de la Sierra), where about 91,000 candidate votes
were cast in 2018. The files do not say why, and local political disputes are
as possible as cartels. Of the 209 polling tables never counted in 2018, 74
were in Chiapas and 67 in Puebla, mostly "package not delivered".

**The test:** INEGI's homicide counts by municipality. Did participation fall
more from 2018 to 2022 where homicides rose, among municipalities matched on
state, size and 2018 vote? **Not supported if** the 95% interval (resampling
states) includes zero. **What it cannot say:** homicides are not a measure of
cartel control, a quiet town may be a firmly held one, and a link is not a
cause. Trigger: after MPSA, unless the talk needs it.

---

## 2026-12-07: Why some measures are easier to call (salience, partisanship, money)

Recorded on the day Missouri's certified results came in (Board of State
Canvassers, 2026-12-04), **before** any test. These are hypotheses; the
dated record is the point, so a later result cannot be read back into them.
All numbers are quick looks (scratch scripts on the tested parsers, plain
correlations, not vote-weighted, no intervals).

### What prompted it

The certified scorecard (`notebooks/mo_2026_scorecard.py`) called the winner
on all seven measures, but held only 4 of 7 statewide brackets. The misses
were not random: Amendment 3 (abortion) landed 0.5 points from our centre,
Amendment 8 (sheriffs) 13 points out. Every Missouri miss leaned toward NO
(0.5, 2.0, 2.5, 8.9, 13.0 points). Matt's question: people get up and get
dressed to vote pro-choice or pro-life; nobody goes to the polls *for* the
sheriffs question. Should a measure's stakes, and how much it was talked
about beforehand, tell us in advance how sure we can be?

### How partisan was each vote? (quick look)

R² of each measure's county result against the 2024 presidential vote,
116 jurisdictions, every Missouri statewide measure since 2018:

| Tier | Measures (R²) |
|---|---|
| Identity (0.8-0.9) | abortion 2024 0.91, abortion 2026 0.90, Medicaid 2020 0.89, minimum wage 2024 0.82 |
| Partisan (0.65-0.8) | Clean Missouri repeal 0.77, **sheriffs 2026 0.76**, RCV ban 0.69, minimum wage 2018 0.68, medical cannabis 0.66 |
| Mixed (0.4-0.55) | bingo 0.55, sports betting 0.50, **prosperity fund 2026 0.43**, casino 0.43, parks tax 0.40, gas tax 0.39 |
| Non-partisan (< 0.2) | right-to-work 0.18, initiative limits 0.18, term limits 0.17, childcare tax 0.09, Jackson assessor 0.05, court fees 0.01, income-tax phaseout 0.00, **KC police 2024 0.00** |

### The hypotheses, as stated today

1. **Partisanship sets how well we can call the county map.** Where party
   explains most of the county differences, the county pattern carries over
   and our edge is largest (Amendment 3: R² 0.90, misses 23% smaller than
   the party-only baseline, county ranges held 95%).
2. **Familiarity to voters (how much they knew about a measure before reaching the ballot) sets how well we can call the statewide level.** Measures
   voters arrive already decided on (months of ads and coverage) land near
   the call; unfamiliar ones drift toward NO, the status-quo default seen
   across direct democracy (Bowler & Donovan, *Demanding Choices*, 1998).
   Sheriffs is the test case: the county map sorted by party as usual
   (R² 0.76) while the whole state slid toward NO. Prop A shows the two
   are separate: very partisan (0.84), level still 8.9 points out.
3. **Pocketbook measures are high stakes without party sorting.** Amendment 7
   (Show-Me Prosperity Fund, a step toward replacing the income tax) is
   money in a cost-of-living year, so not low salience, yet party explains
   under half of it (0.43) and counties barely differ (spread 5.4 points).
   We called its level well because August's income-tax phaseout (lost
   83-17) was a loud, recent sibling. For a client: identity measures are a
   targeting game (which counties), pocketbook measures a message game.
4. **The topic label does not tell you how partisan a vote is.** Two
   policing measures: KC police funding 2024 R² 0.00, sheriffs 2026 0.76.
   Matt's reading (a guess, not a finding): policing has become partisan
   (the brutality debate, "defund", and some voters may see ICE as part of
   policing). The 2024 vote cannot test this: it was about Kansas City's own
   budget, so the state likely split KC against everyone else, not left
   against right.
5. **Sibling choice was our weak step.** In October we predicted sheriffs
   from KC police (flat) and the RCV ban, and called it "low-controversy."
   Rule to write down for 2028: a sibling must match on topic **and scope**
   (a statewide question about the whole state, not one city's issue).

### How we will test it (without hindsight)

- Score each measure only from what is known before Election Day: identity
  flag coded from the subject alone, campaign spending (Missouri Ethics
  Commission), news coverage (GDELT), citizen initiative vs legislative
  referral, ballot-wording length, sibling partisanship.
- Backtest on the catalog's certified Missouri measures 2018-2024: do our
  level misses grow as voter familiarity falls, and lean NO? Does county skill
  rise with partisanship?
- If it holds, register salience-scaled brackets (tight on identity
  measures, wide and NO-shifted on obscure ones, shift fixed in advance)
  for 2028.

### Open

- n = 7 measures in 2026, read after the answers: a story until the backtest.
- Amendment 7 is the counterexample to "obscure means a big miss"; is the
  recent loud sibling the reason, or was it never obscure?
- The roll-off diagnostic used the election-night State Auditor counts (the
  certified portal serves no auditor county table); revisit if the state
  publishes the certified canvass PDF.

---

## 2026-11-07 to 2026-11-11: Is there a wave? Proving it on a known one (rooftop solar)

### Where we stand (end of 2026-11-11)

Plain version: **ideas do travel from neighbour to neighbour, and we can
measure it, as long as the data is dated finely enough.** Elections photograph
the wave too rarely to see it move. All numbers below are quick looks (scratch
EDA, one run, no confidence intervals yet), built on tested modules.

| Wave | Data | Border effect | Learning ÷ alike | Over time |
|---|---|---|---|---|
| Rooftop solar | 3.6M installs, by county and quarter, ~2000-2025 | 4-7x after each state's own clock | ~2.4-3x | (25 years only) |
| State laws | 563 laws x 50 states, 1691-2017 | ~3.4x | ~1.3-2x | Learning fell from ~2.0 before 1960 to ~1.4 since (agrees with Mallinson 2021 and DellaVigna & Kim 2026; `docs/RELATED_WORK.md`) |
| Baby names | 838-1,350 names x 51 states, 1910-2025 | ~12x | ~6-10x | ~16x before 1950, ~8-10x since 2000 |
| Political giving after a news shock (ActBlue, WinRed, 2022) | 28.8M ActBlue gifts by ZIP and day; FEC bulk | ~1x (same as a shuffled map) | none | Almost every county surged the same day (Dobbs: 735 of 797) |
| A candidate's donor base (ActBlue, 2019 primary) | 18.1M gifts to 15 campaigns, by ZIP and day | past neighbours ~1.5x over a shuffled map | ~1.3 [1.06, 1.52] | Launch day is a broadcast; base-building is a wave (Buttigieg 1.6, Biden and Yang ~1) |

- **Border effect:** how much more likely a place is to adopt once its
  neighbours have. A shuffled map gives ~1 in every case.
- **Learning ÷ alike:** past neighbours against future neighbours, in one
  model. Future neighbours cannot be learned from, so their pull is the
  ceiling on "neighbours are alike".

What we have learned:

1. **Waves are real in all three**, and mostly forward in time (learning),
   not just look-alike neighbours.
2. **The wave is fast.** Solar neighbours are about 9 months apart, and a
   state is crossed in about 3 years. Sampling every 4 years makes about 69%
   of neighbour pairs look simultaneous. That alone explains why election
   swings looked like "everyone moves at once".
3. **Waves change over time.** They weaken but do not vanish as national media
   grows. The roads of the 1950s are not quite today's.
4. **Pushed ideas spread differently.** Model laws from a national drafting
   shop spread less along borders (2.3x against 3.6x). The salesperson and
   canvasser question has a measurable twin.

What is built (tested): `ingest.solar`, `ingest.zcta_county`, `ingest.spid`,
`ingest.names`, and the timing model `spatial.timing` (take-off, at-risk table
with yearly or quarterly steps and never-adopters, and a hazard fit with any
number of shares, a clock per wave, national or state).

Branches: `feat/solar-adoption` → `feat/spid-policy-diffusion` →
`feat/names-diffusion`, stacked, none merged. The merge waits for the
December certified pass.

Next:
- confidence intervals by resampling waves
- a within-state shuffle for solar
- the Dec 6 notebook (open list below)
- then the first political run: FEC donations, dated by day and ZIP

### The starting question

Our election data says a whole state moves at once. Ohio and Missouri counties
shift together; the neighbour-to-neighbour lead-lag was falsified twice (see
`FINDINGS.md` and BACKLOG). That makes no sense against everything we know about
ideas: language and religion have spread from person to person, and from place
to place, since the dawn of civilization. So either ideas do not travel the way
we think, or our measurements cannot see them travel.

Two reasons a measurement could miss a real wave:

- **The clock problem.** Elections are snapshots years apart. A wave that
  crosses a state between two snapshots shows up as everyone having moved at
  once (aliasing: you need to sample faster than the thing you are watching).
- **The road problem.** Ideas may travel along cities, commuting and media
  markets, not along county borders, which is the only "road" our spatial
  weights used.

### Q: Can we prove a wave on something that is not politics?

The thing that spreads is an idea, so any dated, located record of people
adopting an idea will do. Stand-ins discussed: rooftop solar, electric cars,
baby names, new technology. Matt picked **solar**. Home solar is known to spread
from neighbour to neighbour in the economics literature (Bollinger & Gillingham
2012, California; Graziano & Gillingham 2015, Connecticut). It is recorded
install by install with a date and a ZIP code, and the data is free. Facebook's
Social Connectedness Index was considered for the "roads" and dropped: no
Meta data in this project. Census commuting flows and IRS migration flows are
used instead.

**Data:** Berkeley Lab's Tracking the Sun / Distributed Solar file, 2026
edition. It has 3,995,665 installs, matching Berkeley Lab's "about 4.0
million", in 27 states plus DC. **Missouri is not in it.** A ZIP-to-county
bridge is built from the Census 2020 ZCTA-county file. Built TDD in
`ingest/solar.py` and `ingest/zcta_county.py`: 3,643,662 household installs,
1,119 counties x 112 quarters (1998-2025).

### Q: Does solar show a wave?

**Yes, and it holds up after taking out each state moving at once.**
Method (tested module `spatial/timing.py`):

1. Each county "takes off" in the first quarter it reaches a set share of its
   own final install count. Measuring a county against itself means thin data
   coverage (Texas and Maryland, about a quarter of installs with a usable ZIP)
   does not make it look late.
2. Every county is "at risk" each quarter until it takes off. We record what
   share of its neighbours took off in an earlier quarter.
3. A discrete-time hazard model (a logistic regression) estimates how much a
   neighbour having taken off raises a county's odds of taking off this
   quarter. Before that, a "clock" is taken out: one baseline per quarter
   (the national clock) or per state per quarter (the state clock).

| Clock taken out | Neighbour odds ratio (6 take-off definitions) |
|---|---|
| National only | 15-21x |
| Each state's own | **3.9-7.4x** |

About two-thirds of the raw effect is states moving at once (state programmes:
Illinois 2019, Maryland 2021). What survives is a county-to-county wave inside
states.

**Not yet tested:** whether it is more than chance (placebo shuffle), and the
alternative explanations below.

### Q: What else could make a wave, besides ideas spreading?

We should not claim we are right without ruling these out. Matt's first two
were incentive programmes moving from place to place, and installers or
salespeople moving from area to area. The full list:

1. **Policy and money below the state level.** Utility rebates and rules (a
   utility's territory is a block of neighbouring counties), city and county
   permitting, PACE loans, and electricity prices that neighbours share.
2. **Supply.** Installers opening branches; door-to-door sales and "$0 down"
   leases sold area by area; marketing bought by TV market. A salesperson is
   still a way an idea travels, but a paid one. The politics twin is the field
   office against the friend at the barbecue. We want to separate the two, not
   throw one away.
3. **Neighbours are alike.** Income, homeownership, age, sunshine and housing
   type all cluster. So does the new-construction edge: builders put solar on
   new subdivisions, and California required it on new homes from 2020.
4. **Measurement.** The file is assembled from utilities and state
   programmes. When a provider starts reporting, all its counties "appear" at
   once, which is a fake wave. Our own choices (take-off definition, ZIP to
   county) also matter.
5. **The reflection problem.** If take-off timing varies smoothly across the
   map for any reason, a county's neighbours on the early side will
   "go first" automatically.

The raw file carries the columns needed to test most of these:
`installer_name`, `self_installed`, `utility_service_territory`,
`data_provider_1`, `new_construction`, `third_party_owned`, plus price,
rebate and income.

| Explanation | Test |
|---|---|
| Utility programmes | Baseline per utility per quarter instead of per state |
| Provider starting to report | Baseline per provider; drop each provider's first quarters |
| Installers expanding | Self-installs and installers already present; does installer arrival come before take-off? |
| Door-to-door leasing | Owner-owned systems only |
| Building frontier | Drop new construction |
| Neighbours are alike | Neighbours vs lookalike counties (the 0.62 vs 0.28 test from politics) |
| Smooth gradient | **Future-neighbour placebo**: neighbours taking off LATER should not predict you |
| Chance | Shuffle take-off dates within states |
| Which road | Borders vs commuting (Census) vs migration (IRS) |

What would count as "ideas move": the wave survives the utility and provider
baselines, survives dropping leases and new builds, beats lookalikes, passes
the future-neighbour placebo, and travels commuting lines more than borders.
Every test it fails tells us what kind of wave it is, which is still a result.

### Q: How fast does the wave move?

A quick measurement (scratch EDA, 2026-11-11; to be redone in the Dec 6 solar
notebook). Take-off is at 10% of a county's final count, for 724 counties with
at least 25 installs. The 491-county version (at least 100) agrees.

- **Neighbour to neighbour: a median of ~9 months** between adjacent counties
  in the same state. Any two counties in the same state are a median of 12
  months apart.
- **A whole state: a median of ~3 years**, from its earliest-taking-off tenth
  of counties to its latest tenth.
- **Ground speed: a median of ~100-120 miles a year**, measured as the slope of
  take-off date on distance from the state's first county. Two kinds of state:
  - slow fronts: Colorado, New Jersey, Wisconsin and Maine at 20-50 miles a
    year, where distance predicts take-off strongly (r 0.5-0.9);
  - near-instant: Illinois, Maryland, Washington and Pennsylvania, which go
    within about a year, like a state programme flipping a switch.

### Q: Could the wave be real, and our political model miss it because years are too long to see the "fire burning"?

**Solar says yes, it can.** Here is the share of neighbouring pairs whose
take-offs fall between the same two snapshots, so they look simultaneous:

| How often you look | Neighbour pairs that look simultaneous |
|---|---|
| Every quarter | 11% |
| Every year | 35% |
| Every 2 years (each November election) | 53% |
| **Every 4 years (presidential)** | **~69%** |

A wave we know is there looks about 70% "everyone moves at once" through
presidential-year snapshots. Solar is a slow idea (a $20,000 decision), and
political ideas likely move faster, which would blur them even more.

The caveat: blurring explains why we cannot see a wave in election data; it
does not prove one is there. A national shock that hits everyone at once looks
the same through coarse snapshots. Telling them apart needs dated political
"adoptions".

### Q: How long does it take for panels to show up on a house? Does that change the "idea" story?

Matt's point: a neighbour may SEE the panels and ask, rather than be told.

- The file has one date per install: when the panels went up. For some
  providers it is a proxy (inspection or incentive-claim date; user guide).
  It is not the decision date, so the decision-to-roof delay cannot be
  measured from our file.
- National figures: contract to switch-on is a median of ~93 business days
  (~4-5 months) for home PV in 2024 (NREL SolarTRACE, via a secondary
  summary; the primary report is not yet checked). An older 2015 NREL study
  found a median of 53 business days from utility application to permission
  to operate. Construction itself is ~2 days; the wait is permits, inspection
  and the utility.

What follows:

- Of the ~9-month neighbour gap, roughly 4-5 months is the hardware pipeline.
  **The idea itself crosses faster than the panels show.**
- The recorded date is the moment panels become visible, which is exactly the
  right start for a "seeing" mechanism.
- **The delay-pattern test:** which delay after a neighbour's take-off predicts
  best (1, 2, 3, 4, 6 quarters)? A peak around 2-3 quarters fits
  see → decide → pipeline. A peak in the same quarter points to a shared
  shock (rebate deadline, sales blitz), not seeing.
- **Seeing vs being told:** seeing is street-scale and fades with distance;
  being told travels along social ties (commuting, migration). The roads test
  partly separates them. A ZIP-level panel gets closer to seeing distance
  (ZCTA borders are free from Census, and we already have every install's ZIP).

### Q: Is there a way to tell if a salesperson (like a political canvasser) speeds up the process?

Yes. The file names the installer on most installs (`installer_name`) and
whether the system is a lease (`third_party_owned`). The big "$0 down" lease
firms (SolarCity/Tesla, Vivint, Sunrun) sold door to door. Four tests:

1. **Arrival event study.** Date the quarter a door-to-door firm first installs
   in each county. Then ask: does adoption speed up after it arrives, compared
   with similar counties it reached later (staggered timing)?
2. **The reverse-causation check.** Firms go where demand is already growing.
   If adoption was already speeding up BEFORE the firm arrived, the firm
   followed the wave; it did not cause it. Look at the quarters before
   arrival.
3. **Selling plus seeing.** Is a sale more likely on a street, ZIP or county
   that already has panels? If salespeople work hardest where neighbours
   have already adopted, the two mechanisms add up.
4. **Wave speed by channel.** Run the neighbour hazard separately on leased
   (sold) and owned (mostly self-sought) systems. Then compare front speed
   where door-to-door firms operate with where they do not.

The politics twin is well studied. In randomized field experiments,
door-to-door canvassing raises turnout (Gerber & Green 2000), while
persuasion effects in general elections average close to zero (Kalla &
Broockman 2018). Campaign field-office placement has also been studied for
its effect on the vote. So "a salesperson speeds up turning out people who
already agree, more than changing minds" is a hypothesis solar can test
with dated, located sales.

### Q: Do waves themselves change over time? Is there an older parallel to check?

Matt's point: solar is recent. Suppose we show waves running east from Kansas
City and west from St. Louis, meeting in the middle. That might hold now and
for a few years, maybe a decade, but people and places change, so the roads
waves travel may change too. Is there an older wave (the 80s, the 90s: cable,
DirecTV, the internet) to check whether a wave pattern repeats closely, or
not at all?

**What we already have:** FINDINGS #8, where the 1892 Populist map predicts
1932. Some geographic structure lasted 40 years. Whether the ROADS (direction,
leaders, followers) last is a separate question.

**The test:** many waves over the same ground across decades. For each wave,
build a "who goes early" map (each county's take-off relative to its state),
then correlate the maps across eras. High correlation means the roads are
stable. Correlation that decays with time means the roads drift; measure how
fast, and that is the shelf life of a targeting map ("good for about N
years"). No correlation means each wave makes its own roads.

**Candidate historical waves** (availability from memory, not yet checked
except where noted):

| Era | Wave | Geography / timing | Free? |
|---|---|---|---|
| 1690s-2017 | State policy adoptions, ~700 policies (SPID, Boehmke et al.) | State, year | Yes (Harvard Dataverse) |
| 1910-now | Baby names: thousands of separate dated waves | State, year | Yes (Social Security) |
| 1952-2020 | Religion: congregations and members by denomination (RCMS) | County, ~10 yrs | Yes (ARDA) |
| 1869-2004 | Newspapers opening and closing (Gentzkow-Shapiro-Sinkinson) | County, year | Yes (ICPSR, free account) |
| 1920s-60s | Farm electrification, tractors, radios (1930), TV sets (1950/60) | County, 5-10 yr censuses | Yes (Haines county data, ICPSR) |
| 1940s-50s | TV stations arriving (Gentzkow's TV and turnout paper) | Market, dated | Replication data, likely |
| 1962-2006 | Walmart store openings (Holmes): a company wave | Store, month | Believed yes; to verify |
| 1999-2008 | Broadband: FCC high-speed providers per ZIP | ZIP, every 6 months | Likely; archive to verify |
| 1980s-90s | Cable / DirecTV | Cable launch dates in the TV & Cable Factbook | Not free as far as we know; DirecTV never published subscriber geography |

Notes:

- Baby names and state policies answer "do waves change?" most directly:
  hundreds to thousands of waves across a century.
- Religion and newspapers give county-level detail over 50+ years.
- Broadband and Walmart are mostly supply (a company arriving): twins of
  the salesperson question rather than of ideas.

**Literature head start:** Desmarais, Harden & Boehmke (2015, "Persistent
Policy Pathways") estimated which states follow which, era by era. They found
the pathways fairly persistent but changing over time, which supports the
scepticism.

### First look, 2026-11-11: state policies (SPID v1.2, scratch EDA)

Matt picked state policies to stay close to the political theme. Ingest is
tested (`ingest/spid.py`), and acceptance equals the codebook (17,823
adoptions, 724 policies). This is a quick look, not the hazard model. Each
policy's adoption order is turned into a timing percentile per state (a
non-adopter counts as last). Policies adopted by at least 10 states. Eras by
the policy's first adoption year.

**1. The border wave is real in every era, and it fades.** Bordering states
adopt closer together in time than non-bordering states:

| Era (policy first adopted) | Policies | Neighbours closer in timing by |
|---|---|---|
| 1691-1929 | 74 | 17.5% |
| 1930-1959 | 68 | 14.6% |
| 1960-1979 | 113 | 10.5% |
| 1980-1999 | 175 | 8.8% |
| 2000-2017 | 28 | 15.1% (few policies; noisy) |

(Alaska and Hawaii dropped: they were not states before 1959. Uniform Law
model acts excluded, see 3.) This matches the 2026 "From Borders to Networks"
paper: borders mattered more a century ago.

**2. The leaders persist, but they drift.** Each state's average timing per
era, correlated across eras:

| | 1691-1929 | 1930-59 | 1960-79 | 1980-99 | 2000-17 |
|---|---|---|---|---|---|
| 1691-1929 | 1 | 0.75 | 0.66 | 0.51 | 0.38 |
| 1930-59 | | 1 | 0.69 | 0.50 | 0.39 |
| 1960-79 | | | 1 | 0.66 | 0.42 |
| 1980-99 | | | | 1 | 0.59 |

Neighbouring eras (~25-30 years apart) correlate ~0.6-0.75; eras ~90 years
apart, ~0.4. **Matt's hunch holds: the map of who goes first changes, slowly.**
It never fully resets. California and New York are early in almost every
era; Mississippi and Wyoming are late in almost every era. A rough shelf
life: a "who goes early" map keeps most of its value for a generation, and
about half after a lifetime.

**3. Pushed policies spread less along borders.** Uniform Law Commission
model acts are neighbours-closer by 7.4%, the rest by 12.5% (all eras,
first run, AK/HI included). A model-law shop sends the same text to every
legislature, a network rather than a border. This is the salesperson twin
again.

Caveats, to fix in the real analysis:
- Timing percentiles, not the hazard model with a clock.
- Era is set by each policy's first year.
- The mix of policies changes by era: 75 of the ~120 policies first adopted
  after 2000 are Uniform Law acts. With them included, the 2000-17 leaders
  look unrelated to the early eras (r near 0). That is a composition
  artefact, which is why the table above excludes them.
- Policy direction (liberal vs conservative laws) changes who "leads", and
  is not yet separated.
- States not yet admitted (Arizona 1912 and others) count as late.

Next: the hazard model on SPID, with each policy's own clock and right
censoring (states not adopting by 2017). Compare against the researchers'
yearly diffusion ties, 1960-2017 (doi:10.7910/DVN/1QJCDJ).

### Second look, 2026-11-11: state policies through the hazard model

The timing model was extended for laws (tested): yearly steps; states that
never adopt stay in as "not yet" through 2017; and each law has its own
clock (baselines per law per year). The table covers 563 laws adopted by at
least 10 states: 686,126 state-years, 16,660 adoptions. Alaska and Hawaii
drop out automatically, having no land border. Scratch EDA, one run, no
confidence intervals yet.

**Odds ratio for "a bordering state has already adopted":**

| | All | 1691-1929 | 1930-59 | 1960-79 | 1980-99 | 2000-17 |
|---|---|---|---|---|---|---|
| Real borders (any time before) | 3.36 | 4.30 | 3.83 | 2.76 | 3.07 | 3.48 |
| Organic laws only | 3.57 | 4.37 | 4.03 | 2.94 | 3.29 | 4.06 |
| Uniform Law model acts only | 2.27 | 1.78 | 1.90 | 1.71 | 2.19 | 3.13 |
| Placebo: shuffled map (5 runs) | 0.94-1.10 | | | | | |

**Placebo, the fair fight:** neighbours adopting in the PAST k years (could
be learned from) against the NEXT k years (cannot be):

| Window | All | 1691-1929 | 1930-59 | 1960-79 | 1980-99 | 2000-17 |
|---|---|---|---|---|---|---|
| Past 5 years | 3.05 | 4.01 | 3.58 | 2.35 | 2.94 | 3.32 |
| Next 5 years (placebo) | 1.81 | 1.70 | 1.63 | 1.83 | 1.89 | 1.97 |
| Past 2 years | 2.84 | 4.45 | 3.15 | 2.32 | 2.59 | 2.75 |
| Next 2 years (placebo) | 2.08 | 2.26 | 1.54 | 2.18 | 2.07 | 2.44 |

What it says:

1. **Geography is real.** A shuffled map gives ~1. Real borders give ~3.
2. **The border effect has two parts.**
   - A **"neighbours are alike"** part: the future-neighbour placebo is
     ~1.6-2.4, not 1. It is steady across all eras.
   - A **forward-in-time** part, consistent with learning from neighbours:
     past beats next in every era.
3. **The forward part is what faded.** Past-to-next ratio at 5 years:
   ~2.4 before 1930, ~2.2 in 1930-59, ~1.3 in 1960-79, ~1.6 in 1980-99,
   ~1.7 in 2000-17. At 2 years: ~2.0, ~2.0, ~1.1, ~1.3, ~1.1. States
   learned from their neighbours far more before 1960; since then the
   border signal is mostly shared regional character. This fits "From
   Borders to Networks", and Matt's hunch that waves change over time.
4. **Pushed laws (model acts) spread less along borders**, confirmed in the
   hazard model: 2.27 against 3.57.

Caveats: no confidence intervals yet (bootstrap by law next); the clock is
per law per year, but not per region; statehood dates not yet handled; and
the policy mix still changes by era.

### Third look, 2026-11-11: baby names, a mass behaviour (SSA, scratch EDA)

**Q (Matt): should we try baby names too?** Yes. A law is chosen by a few
hundred legislators; a name by millions of parents copying what they see and
hear. That is closer to how a vote moves.

Ingest `geofluid.ingest.names` (tested). Acceptance: 6,696,687 rows, 51 files
(50 states + DC), 1910-2025, no duplicates, no count under 5. The state counts
summed give SSA's published #1 names: Mary/John 1910, Linda/James 1950,
Emily/Jacob 2000, Olivia/Liam 2024.

**Set-up:**
- **Wave:** each name and sex counts as one wave. The name must have been rare
  in 1910-14 (under 2% of its later peak), so we see it arrive. It must also
  peak in 1925 or later, and reach a national peak share of at least 0.1%
  (run 1) or 0.05% (run 2).
- **Take-off:** the first year the name's share of a state's births reaches
  25% (run 1) or 50% (run 2) of its national peak share. States that never
  reach that bar stay in as "not yet" through 2025.
- **Model:** same state borders, same per-wave clock, same placebos as the
  laws.

| | Run 1 (838 names) | Run 2 (1,350 names) |
|---|---|---|
| Years from the 10th to 90th percentile state reaching the bar (median name) | 10 | 10 |
| Mean gap between neighbours / any two states | 4.30 / 6.13 yrs | 4.31 / 6.02 yrs |
| Real borders, all eras | **12.7** | **11.8** |
| 1910-49 / 1950-79 / 1980-99 / 2000-25 | 15.6 / 14.1 / 10.4 / 8.0 | 16.6 / 12.1 / 10.2 / 9.6 |
| Shuffled map (3 runs) | 0.68-1.48 | 0.79-1.42 |
| Past 5 years | 12.8 | 12.5 |
| Next 5 years (placebo) | 0.60 | 0.96 |
| Past 2 / next 2 years | 11.7 / 1.36 | not run |

What it says:

1. **Names travel by border far more strongly than laws:** ~12x against
   ~3.4x. A shuffled map gives ~1.
2. **The forward part dominates.** Neighbours in the next 5 years predict
   nothing (0.6-1.0), against ~1.8 for laws. Once each name's clock is taken
   out, the border effect for names is almost all "a neighbour went first".
   It is not "neighbours are alike".
3. **It has weakened, but it is still strong:** ~16x before 1950, ~8-10x
   since 2000. National media (radio, TV, then the internet) plausibly
   flattened it without erasing it. This matches Matt's hunch: waves change
   over time.
4. **The bridge to politics:** a choice made by millions of ordinary people
   still crosses state lines like a wave in the 2000s. A wave in mass political
   behaviour is plausible. We just need dated data fine enough to see it (the
   aliasing problem).

**Caveat on the placebo (applies to the laws too).** A state adopts only once.
So a neighbour that adopts in the NEXT k years is, by construction, one that
has not adopted yet. That pushes the future-neighbour odds ratio below 1
mechanically, so the placebo understates "alike".

- For laws, the ~1.8 is therefore a floor on "alike". The reading stands, and
  if anything the "alike" share is larger.
- For names, the 0.6-1.0 means little "alike" beyond that pull. The clean
  split needs past and future shares fitted together in one model. The fitter
  takes one covariate today, so that is a tested extension (open item 13).

Other caveats: one run per setting, no confidence intervals; national clock
per name, not per region; the take-off is defined on the share of births
listed (names under 5 are suppressed, which affects small states most).

### Fourth look, 2026-11-11: learning vs alike in ONE model (solar, laws, names)

`fit_hazard` (tested: a noise-free world returns odds ratios 4 and 2
exactly) fits several neighbour shares together.

Each row is a unit at risk in one period. Three shares go in, all counted
among its known neighbours:
- **past k:** share that took off in the k periods before. These could be
  learned from.
- **next k:** share that will take off in the k periods after. These cannot
  be learned from.
- **past any:** share that took off at any time before.

Rows are kept only up to the end minus k, so every "next k" window is fully
observed. Scratch EDA, one run each, no confidence intervals.

The table compares the shares fitted alone with past k and next k fitted
together:

| Wave | Clock | Past k alone | Next k alone | Joint: past k | Joint: next k | Past ÷ next (joint) |
|---|---|---|---|---|---|---|
| Solar, k = 1 yr | state | 6.26 | 2.30 | 9.70 | 3.97 | 2.4 |
| Solar, k = 2 yr | state | 5.12 | 1.29 | 8.03 | 2.69 | 3.0 |
| Laws, k = 2 yr | per law | 2.85 | 2.08 | 3.18 | 2.38 | 1.3 |
| Laws, k = 5 yr | per law | 3.01 | 1.80 | 3.60 | 2.30 | 1.6 |
| Laws first adopted before 1960, k = 5 | per law | 3.81 | 1.66 | 4.48 | 2.20 | 2.0 |
| Laws first adopted 1960+, k = 5 | per law | 2.69 | 1.87 | 3.24 | 2.35 | 1.4 |
| Names, k = 2 yr | per name | 11.78 | 1.37 | 14.16 | 2.19 | 6.5 |
| Names, k = 5 yr | per name | 13.19 | 0.60 | 16.68 | 1.62 | 10 |
| Names first before 1960, k = 5 | per name | 18.19 | 0.75 | 24.99 | 2.06 | 12 |
| Names first 1960+, k = 5 | per name | 10.59 | 0.51 | 12.29 | 1.34 | 9 |

(For solar, the national clock gives 30-57x past. That is the "everyone at
once" inflation the state clock exists to remove, so the state clock is the
one to read.)

What it says:

1. **The drag was real.** Fitted together, every "next" odds ratio rises
   (names at 5 years: 0.60 alone → 1.62 jointly), and every "past" rises
   too. The single-share placebos understated both parts.
2. **"Next" is also not pure "alike".** If I adopt now and my neighbour then
   copies me, my neighbour's future adoption is contagion running the other
   way. So the joint "next" is an upper bound on "alike". The learning part
   is at least past ÷ next.
3. **Learning wins in all three.**
   - Names: past beats next ~6-12x.
   - Solar: ~2.4-3x, after each state's own clock.
   - Laws: ~1.3-2x. Laws are the most "alike" and the least "learned".
4. **The fade over time, corrected.**
   - Laws: the learning ratio falls from ~2.0 (before 1960) to ~1.4 (1960+).
     The direction is the same as the second look, but the fade is smaller
     than the single-share placebo suggested (that read 2.4 → 1.3-1.7).
   - Names: ~12 → ~9. Weaker, still large.
5. **For the political run:** the forward-in-time signal survives the
   fairest test we have, in a market product, a law, and a mass cultural
   choice. The question for politics is now just whether dated data is fine
   enough to see it.

### Fifth look, 2026-11-11: error bars, hot-topic laws, and shared roads

**95% intervals for the joint model**, from resampling whole waves (laws,
names; 200 reps) or whole states (solar, 1,000 reps). Windows are 5 years for
laws and names, and 1 or 2 years for solar.

| Wave | Past | Next | Past ÷ next |
|---|---|---|---|
| Solar, 1 yr, state clock | 9.7 [4.6, 25] | 4.0 [2.1, 8.8] | 2.4 [1.1, 5.9] |
| Solar, 2 yr, state clock | 8.0 [3.2, 25] | 2.7 [1.5, 5.4] | 3.0 [1.4, 6.5] |
| Laws, all | 3.60 [3.17, 4.14] | 2.30 [2.05, 2.62] | 1.56 [1.42, 1.72] |
| Laws first adopted before 1960 | 4.48 [3.43, 5.99] | 2.20 [1.75, 2.94] | 2.03 [1.66, 2.37] |
| Laws first adopted 1960+ | 3.24 [2.73, 3.83] | 2.35 [2.00, 2.72] | 1.38 [1.24, 1.54] |
| Names, all | 16.7 [14.9, 18.2] | 1.62 [1.47, 1.80] | 10.3 [9.4, 11.2] |
| Names first before 1960 | 25.0 [21.1, 29.7] | 2.06 [1.75, 2.41] | 12.2 [10.4, 14.0] |
| Names first 1960+ | 12.3 [10.7, 13.8] | 1.34 [1.16, 1.52] | 9.2 [8.2, 10.2] |

- **Learning beats alike everywhere.** Every past ÷ next interval is above 1.
  Solar's lower bound at 1 year is close to 1, because there are only ~48
  states to resample.
- **The fade in laws is real:** the before-1960 and 1960+ intervals do not
  overlap. The fade in names only just clears that bar.
- **Within-state shuffle for solar** (borders kept, counties scrambled inside
  each state, 10 runs): ~1x (0.6-1.5), against 4-7x on the real map. The wave
  runs along real neighbours, not just shared state membership.

**Q (Matt): how does "catching" solar compare with "catching" a hot-topic
idea?** The first cut is the hot-topic laws in SPID (one run, no CIs):

| Group | Laws | Past | Next | Past ÷ next |
|---|---|---|---|---|
| Abortion laws | 33 | 4.88 | 3.85 | 1.27 |
| Culture-war laws (abortion, LGBT, drugs, guns, death penalty) | 50 | 4.04 | 3.42 | 1.18 |
| All other laws | 509 | 3.56 | 2.24 | 1.59 |

Hot-topic laws cluster by region more strongly than other laws, but mostly
because neighbours are alike, not because one learns from the other. This
fits the ballot-measure findings: a broad, even offset, and a stable county
trait. Working hypothesis: **beliefs sort; actions spread.** The dated acts
that express a belief should travel like a wave: registering, giving,
volunteering, yard signs. The test is FEC donations to abortion-rights
committees from Dobbs (2022-06-24) to the Kansas vote (2022-08-02).

**Q (Matt): if solar moves St. Louis → I-70 → west, does ANY idea move the
same way?** In other words, do the roads belong to the land, or to the idea?

Test: for each pair of bordering states, the share of waves in which A went
before B. Then check whether that direction agrees across families of ideas.
Spearman correlations, 107 border pairs:

| Comparison | Agreement |
|---|---|
| Names vs names (split half: the ceiling) | 0.98 |
| Laws vs laws (split half) | 0.81 |
| Laws vs names, all years | 0.33 |
| Laws vs names, since 1960 | 0.15 |
| Names before 1960 vs after | 0.60 |
| Laws before 1960 vs after | 0.49 |
| Law topics, within one topic (split half; 6 topics with 30+ laws) | 0.25-0.52 |
| Law topics, between topics | mean 0.30 (-0.06 to 0.46) |

Who goes early differs too:
- Names: OR, WA, UT, KS, CO, ID.
- Laws: CA, MN, CT, WA, OR, IL.
- Earliness rank, laws vs names: 0.36.

What it says:

1. **Each kind of idea has very steady roads of its own.**
2. **A weak road is shared by all ideas (~0.3), and it has weakened since
   1960.**
3. **Similar ideas share roads modestly more than different ones.**
4. **Roads drift over time**, even within one family.

So solar proves the method can see a wave, but it is not the map for
politics. The best guide to how a political idea will travel is how recent
ideas of the same kind travelled.

Limits:
- This is at state level only. County roads (I-70, commuting, media
  markets) may be shared more, being physical.
- Solar could not take part. Only ~25 states have enough timed counties, and
  its take-off is relative to each county's own final count, so it is not
  comparable at state level.
- The county-level version is the next test: in Missouri, lay solar
  alongside FEC donations by ZIP.

### Sixth look, 2026-11-11: can we predict where a wave goes next?

**Q (Matt): for MPSA we need to show this can be used by an organization.**
An organization does not ask "is there a wave?". It asks: "it has caught
here and here, so where next, and where should we send people?"

**Set-up: out-of-sample.**
- Train on waves that began before 1980; test on waves that began in 1980
  or later. Nothing about a test wave is used except what was known that
  year.
- Each test wave, each year: rank the states still waiting.
- **Score 1 (pairs):** pick one waiting state that adopted that year and one
  that did not. How often is the adopter ranked higher? 50% is a coin flip.
  95% intervals come from resampling test waves.
- **Score 2 (send people to 5 states):** of the top 5 waiting states, the
  share that adopt within the next 3 years, against all waiting states
  (counted only in years the wave is moving).

Contenders:
- **Usual leaders:** how early each state went in the training waves.
- **Biggest first:** births 1980-2025, as a stand-in for population.
- **The wave:** the share of neighbours already adopted.
- **Combined:** wave + usual leaders, weighted by a hazard model fitted on
  the training waves only.

| Ranking by | Names: pairs | Names: top 5 hit | Laws: pairs | Laws: top 5 hit |
|---|---|---|---|---|
| Coin flip / random | 50.0% | 35.8% | 50.0% | 20.1% |
| Biggest first | 50.0% [48.6, 51.6] | 43.3% | 52.2% [51.2, 53.3] | 24.0% |
| Usual leaders | 60.3% [59.2, 61.6] | 53.9% | 54.0% [52.6, 55.3] | 23.9% |
| The wave | 64.0% [63.4, 64.7] | 54.7% | 54.6% [53.8, 55.3] | **27.3%** |
| Wave + usual leaders | **66.8%** [65.9, 67.8] | **56.9%** | **56.3%** [55.0, 57.6] | 26.3% |
| Adding size | 67.0% | | 56.4% | |

What it says:

1. **Waves can be forecast, out of sample.**
   - Names: picking 5 states with the model, 57% adopt within 3 years,
     against 36% at random (1.6x).
   - Laws: 27% against 20% (1.35x).
2. **The wave adds to "the usual leaders"**: +6.5 points for names [+5.8,
   +7.2] and +2.3 points for laws [+1.8, +2.8]. Knowing where the idea
   already is beats knowing only who usually goes first.
3. **Size barely matters**, once the wave and the usual leaders are known.
4. **Laws are much harder to call than names**: about 56% against 67%. That
   matches the earlier finding that laws travel less by learning and more by
   "alike". An idea that is mostly regional character is harder to call from
   its neighbours. How much a topic's wave can be trusted is itself something
   to measure, and that measurement is the specialist's job.

Caveats:
- Scratch EDA; the pick-5 score is one run.
- "Usual leaders" uses the same family's training waves (names for names,
  laws for laws), which is the "each idea has its own roads" lesson applied.
- A single 1980 split.
- When this goes on the public page, the scoring moves into the tested
  library.

### Seventh look, 2026-11-11: the first political run (FEC giving, 2022)

**Q: do political actions spread from neighbour to neighbour, even if
beliefs only sort?**

Data: FEC individual contributions, 2021-22 cycle (ingest
`geofluid.ingest.fec`, tested). Two surprises came before any analysis:

1. **The main file in FEC's zip is truncated.** `itcont.txt` (4.5 GB) stops
   mid-row and is missing most of 2022, including June-July, the Dobbs
   window. The `by_date/` files in the same zip are complete: 63.9M rows.
2. **The bulk file leaves out small, one-off donors.** FEC's own file
   description: since 2015 a gift is included only once that donor's total
   to the committee passes $200 (cycle-to-date for candidates, year-to-date
   for PACs and parties). That is why our sums fall short of FEC's
   published totals: ActBlue $1.14B of $2.19B, WinRed $0.87B of $1.10B.
   ActBlue reports no unitemized money, so every gift is in its raw filings.
   The bulk file therefore shows **committed donors**, not newcomers.

Abortion-specific giving is thin in FEC. Of 87 committees chosen by a name
rule (`data/catalog/fec_abortion_committees_2022.csv`), EMILY's List took
76,001 of 78,682 gifts in the truncated file; anti-abortion PACs took 833.
Ballot committees (Kansas 2022) file with the state, not FEC.

**The test: the activation wave after the leaked Dobbs draft (2022-05-02).**
- **Take-off:** the first week from 2022-05-02 on in which a county's
  ActBlue (or WinRed) gifts reach 2x (or 3x) its own weekly average for
  Jan-Apr 2022.
- **Units:** counties averaging at least 5 gifts a week: 695 for ActBlue,
  1,866 for WinRed.
- **Window:** past and next 2 weeks.

| | Bar | Counties | Took off the leak week | Any-past (state clock) | Joint past / next (state clock) | Within-state shuffle (past / next) |
|---|---|---|---|---|---|---|
| ActBlue | 2x | 695 | 327 | 0.79 | 0.96 / 2.10 | 0.74-1.31 / 1.55-1.67 |
| ActBlue | 3x | 695 | | 0.84 | 0.66 / 1.07 | 0.86-1.57 / 1.12-1.67 |
| WinRed | 2x | 1,866 | 212 | 1.23 | 1.39 / 1.44 | 0.99-1.18 / 0.93-1.29 |
| WinRed | 3x | 1,866 | | 0.95 | 1.10 / 1.40 | 0.75-0.87 / 0.92-1.03 |

What it says:

1. **No neighbour wave among committed donors.** It jumped everywhere at
   once: half the ActBlue counties surged in the leak week itself. The
   neighbour odds ratio is ~1, indistinguishable from a scrambled map, on
   both sides and at both bars.
2. **That fits "broadcast, not contagion" for people who are already
   engaged.** A $200+ donor hears the news directly; they do not need a
   neighbour to show them.
3. **What it does not test is the newcomers**, the people who "catch" the
   idea, who are exactly the ones the bulk file hides. That needs the raw
   ActBlue / WinRed filings, which itemize every gift (open item 18).

Caveats:
- WinRed refunds (type 22Y, ~6% of its rows) are counted in the weekly
  totals.
- Counties under 5 gifts a week (mostly rural) are left out.
- The FEC end-of-quarter deadline (June 30) is a national spike; the clocks
  absorb it.

### Eighth look, 2026-11-11: newcomers, from the raw ActBlue filings

The bulk file hides donors under $200, so we read ActBlue's raw electronic
filings instead: 8 monthly reports, Jan-Aug 2022, 12 GB, every gift of any
size. They hold **28.8M gifts from 2.9M donors** in eight months, against
14M rows in the bulk file for the whole cycle.

A **newcomer** is a name + ZIP whose first gift in the data comes on or
after 2022-05-02. That means "new this year", not new ever: ActBlue leaves
the aggregate field blank, so 2021 givers who came back count as new. Names
are used in memory only, to match repeat gifts; only counts per ZIP and
day were written.

Nationally, newcomers jump in the leak week (128k, against 45-70k in a
normal week) and in the Dobbs week (117k).

**Weekly**, take-off = first week at 2x or 3x the county's own Mar-Apr
average, state clock:

| Bar, minimum baseline | Counties | Past 2 wks | Next 2 wks | Past ÷ next (95%, resampling states) |
|---|---|---|---|---|
| 2x, 1/wk | 1,981 | 2.89 [1.53, 5.45] | 2.44 [1.08, 4.74] | 1.19 [0.68, 2.23] |
| 2x, 3/wk | 1,270 | 2.95 [0.80, 7.37] | 1.33 [0.26, 6.45] | 2.22 [0.19, 9.17] |
| 3x, 3/wk | 1,270 (138 surge) | 8.24 | 1.16 | unbounded (128 events; shuffles reach 4.8) |

The strict-bar surges cluster by state and week, around known events:
- NC and PA primaries (May 17)
- the WI primary (Aug 9)
- the Dobbs week

Kansas barely registers: 1 of 12 measurable counties surged before its
Aug 2 vote. That money went through the state ballot committee.

**Daily**, to rule out aliasing (does a fast wave hide inside a week?):

| Event | Counties | Surged on day one |
|---|---|---|
| Leak (2022-05-02, evening) | 752 took off at 3x | **556 on May 3** |
| Dobbs (2022-06-24) | 797 took off at 3x | **735 on June 24** |

The neighbour estimates are unstable (bootstrap intervals from ~0 to
~100x) and look like shuffled maps.

What it says:

1. **Political action set off by national news is a broadcast, not a wave.**
   It is not aliasing: at daily resolution, almost every county moves on
   the same day, newcomers included. There is nothing left for neighbours to
   pass on.
2. **Waves are for slow-burning ideas**: a product you can see (solar), a
   name you hear (names), a policy one state copies from another (laws).
   They are not for news everyone hears at once.
3. **For an organization:**
   - When a shock hits, geography does not set the order; readiness does.
     Have the ask ready everywhere on day one.
   - Sequencing by neighbour matters for slow ideas (a new candidate, a
     local fight, a union drive), where people learn from people.
4. **The next political test should be a slow-burning idea**, not a news
   shock. Best candidate: a new candidate's donor base spreading county by
   county over months. For example the 2019 Democratic primary newcomers
   (Buttigieg, Yang), from raw ActBlue filings. That is the political twin
   of a new baby name (open item 20).

### Ninth look, 2026-11-11: a slow-burning political idea (2019 primary donors)

**Q: does a candidate's donor base spread county to county over months,
the way solar did?** This is the political twin of a new baby name: an idea
(this candidate) that people pick up over months, from people around them
or from the news.

Data: ActBlue's raw filings for Jan 2019 to Jan 2020: the 2019 midyear
report (amended, 5.8 GB), the year-end report (10.5 GB) and Jan 2020
(2.3 GB). These were streamed through the extractor, not stored.
- **18.1M gifts** earmarked for 15 Democratic presidential campaigns
  (memo field 43: "Earmarked for PETE FOR AMERICA, INC (C00697441)").
- One donor = one name + ZIP + candidate, dated by their first gift to
  that candidate.
- Donors per candidate: Sanders 2.36M, Warren 1.34M, Buttigieg 0.96M,
  Biden 0.63M, Yang 0.50M, Harris 0.45M, and down to Bennet 0.08M.

**Take-off rule:** the week a county reaches a share of the donors it will
have for that candidate by Jan 2020 (the solar rule). Counties with at
least 20 donors only. Each candidate is one wave with its own clock.
Neighbour windows are 4 weeks.

The share matters:
- **At 10%, take-off is mostly launch day.** Sanders, Biden, O'Rourke and
  Harris hit 10% in nearly every county in the same week (a broadcast
  again: the campaign announcement).
- **At 50%, take-off is the base being built.** It is spread over months
  (Buttigieg late July to early September, Klobuchar August to November).

State clock, past 4 weeks vs next 4 weeks, 15 candidates together:

| Take-off at | Past 4 wks | Next 4 wks | Past ÷ next | Within-state shuffle, past ÷ next |
|---|---|---|---|---|
| 25% | 1.61 | 1.48 | 1.09 | ~0.75 (3 shuffles) |
| **50%** | **1.76 [1.48, 2.07]** | 1.39 [1.19, 1.67] | **1.27 [1.06, 1.52]** | **0.74-0.80 (3 shuffles)** |

95% intervals are from resampling states (400 copies). On a shuffled map,
the past share is ~1.1 and the next share ~1.45. That "next" pull is
mechanical: it comes from the state clock, not from geography. So the real
map adds a **past-neighbour pull of ~1.5x over the shuffle and no extra
"alike" pull**.

By candidate (50%, state clock, 300 copies):

| Candidate | Past ÷ next | 95% |
|---|---|---|
| Buttigieg | 1.64 | [1.13, 2.26] |
| Sanders | 1.42 | [1.09, 1.88] |
| Warren | 1.45 | [0.95, 2.13] |
| Biden | 1.09 | [0.79, 1.47] |
| Yang | 1.06 | [0.64, 1.82] |
| Harris | 0.90 | [0.23, 3.31] (take-offs bunched at the June debate) |

What it says:

1. **A slow-burning political idea does travel as a wave.** It is modest,
   a learning ratio of ~1.3 (laws ~1.6, solar ~2.4-3, names ~10), but it
   is above 1 and well above the shuffled map. That makes this the first
   political wave the method has found, and it shows up exactly where the
   eighth look predicted it would: the slow idea, not the news shock.
2. **Who spreads, and who does not.** Buttigieg, the newcomer who built a
   base person to person, spreads most clearly, and Sanders' movement
   spreads too. Biden, a name everyone already knew, does not: his base
   arrived by broadcast. Yang, the internet candidate (podcasts, online
   fans), also shows no county wave; his "neighbours" were online, not
   next door.
3. **Launch day is a broadcast; the base-building months are a wave.** The
   same campaign is both, at different times. That matches the eighth
   look.
4. **For an organization:** for a new or little-known candidate, where the
   base forms next is predictable from where it formed in the last month.
   Field and events can follow the wave and go one county ahead of it. For
   a famous candidate, or after a news shock, the geography of timing
   carries little; readiness everywhere matters more.
5. **Caveat: media is still inside the clock.** Debates, town halls and
   podcasts hit everyone at once; the clock absorbs national shocks, but
   local media coverage could look like neighbour spread. Next is to add
   GDELT (national and local attention per candidate per day) as measured
   covariates (open item 21).

#### Ninth look, part 2 (2026-11-12): is it the news?

**National TV (GDELT TV API, 2019, the nine national networks, per candidate
per day, full names).** National TV attention tracks each candidate's new
donors closely: weekly correlation 0.7-0.9 for most, 0.52 for Warren. The
biggest donor days are broadcasts of two kinds:
- debate nights (June 27-28, July 31-Aug 1, Sept 12, Oct 16, Nov 20)
- **quarter-end fundraising deadlines** (June 30, Sept 30, Dec 31), the
  campaigns' own email blasts. Warren's donors follow the deadlines more
  than TV.

All of this hits every county the same week, so the clock absorbs it. The
model's state clock also absorbs anything that hits a whole state in a
week, statewide news included. Adding GDELT at the national or state level
would therefore explain the clock, not change the wave.

**Local TV is what is left.** A local station covers several neighbouring
counties at once, which looks like neighbours. GDELT's local TV for 2019
covers only San Francisco and DC, too few to use. Nielsen's TV markets
(DMAs) are licensed, not public. The free stand-in is the Census metro area
(CSA if any, else CBSA; NBER's 2023 crosswalk). Each county's neighbours
were split into same metro, different metro, and pairs involving a county
in no metro. All three were fitted together (past and next 4 weeks, state
clock, 50% take-off, 300 copies resampling states).

| Neighbour pair | Pairs | Past 4 wks | Next 4 wks | Past ÷ next [95%] |
|---|---|---|---|---|
| Same metro | 2,475 | 2.60 | 1.22 | **2.13 [1.60, 2.81]** |
| Different metros | 1,388 | 1.77 | 1.36 | **1.30 [1.04, 1.59]** |
| A county in no metro | 5,445 | 0.86 | 1.94 | 0.44 [0.34, 0.54] |

(The whole-map shuffle gave ~0.77 for past ÷ next.)

What it says:
1. **The wave crosses metro lines.** Between counties in different metros
   (different commuting areas, mostly different TV stations), the learning
   ratio is still 1.3, above 1 and well above the shuffle. That part is
   not one local station covering both sides.
2. **It is strongest inside a metro** (2.1). That could be local TV or
   people who live and work together; metro areas are drawn by commuting,
   so this proxy cannot separate the two. The real Nielsen markets are
   larger (about 210 against about 900 metros). Pairs in the same TV market
   but different metros would split them. The free 2003 county-to-DMA file
   (ICPSR 22720) needs an ICPSR account (open item 22).
3. **Rural edges show no learning.** Where a county outside any metro is
   involved, the past pull is ~0.9 and the next pull ~1.9. Small rural
   counties reach their 50% mark at about the same time as, or just before,
   their neighbours. This may be the noise of a 20-donor county, not a real
   pattern; untested.
4. **For an organization:** the base spreads metro to metro and, most
   strongly, within a metro. For a new candidate, the next places are the
   rest of the metros that are already warm, then the metros next door.
   Rural spread is not predictable from neighbours here.

#### Ninth look, part 3 (2026-11-14): can you SEE the wave on a map?

Matt, on the wave player (`web/public/waves.html`): "it's very difficult to
see a wave, even though statistically it's there. Is there a state that shows
it cleanly?" We added a state zoom and arrows. When a county crosses its
mark, an arrow comes from each neighbour that crossed in the few frames
before.

**The arrows lie in a broadcast.** In Biden's Iowa, nearly every county
crosses within two weeks, so nearly every county has a neighbour that
crossed "recently", and the map fills with arrows anyway. The yardstick
(`geofluid.map.waves.chance_handoffs`) is the arrows chance alone would draw
if each state's crossing times were shuffled among its counties. It is
computed exactly, with no random draws. A wave you can see beats chance; a
broadcast lands near 1x.

Same-state hand-offs against chance, all counties (scan of marks 20% and 50%,
windows 1, 2 and 4 frames):

| Idea | Nation, hand-offs ÷ chance | Clearest states |
|---|---|---|
| Rooftop solar | 1.14-1.19x at every setting | **New York 1.63x (80 vs 49)**, Wisconsin ~1.5x, Virginia 1.3-1.4x, Minnesota ~1.4x |
| Candidates (Buttigieg, Sanders, Warren, Yang) | 0.97-1.09x | best states 1.3-1.6x on 20-40 arrows |
| Biden | 0.99-1.08x | none |
| Dobbs newcomers | 0.96-1.09x | none |

What it says:
1. **Solar is a wave you can see.** In New York the hand-offs run 1.6x
   chance, from the Capital Region and central New York outward
   (2015-2021). That is featured on the page.
2. **The candidates' waves are real but too small to see.** The hazard
   model finds a learning ratio of up to 1.6 (ninth look). Drawn as
   arrows, though, the hand-offs are indistinguishable from chance. The odd
   state at 1.3-1.6x rests on 20-40 arrows; picking the best of ~50 states
   turns that up by luck, so none is featured.
3. **The "ripple" was a trap.** Our first pick of the clearest states
   ranked by distance from the first counties to cross (Colorado for solar,
   Georgia for Yang). A ripple out of a city is city first, countryside
   later; it is not neighbours passing it on. The hand-off count is the
   honest test.
4. **For the MPSA talk:** show solar in New York to make "a wave" concrete.
   Show Biden in Iowa (the map lights up, the hand-offs are at chance) for
   "a broadcast". Then say plainly that the political wave is statistical,
   not visual: it is measured, not seen. That is the consultant's job.

#### Ninth look, part 4 (2026-11-14): "a definite wave from Wisconsin into southern Illinois"

Matt, watching solar on the wave player: "the Great Lakes area from like
Wisconsin to Southern IL is a DEFINITE wave starting north and flowing
south." The data agrees that the south goes later: in WI + IL, crossing time
against how far south a county is gives r = +0.72. The typical Wisconsin
county crossed 50% in 2022 Q2, the typical Illinois county in 2024 Q1. It is
not a ripple out of Chicago (counties nearer Chicago went later, r = -0.38).

**Mostly it is two states on different clocks, not neighbours:**
- **The north-south gradient is weak within Illinois** (r = 0.13); it is
  0.42 within Wisconsin. The sweep is mainly a jump at the state line.
- **Hand-offs across the two states are at chance** (262 against 254, 1.03x).
- **Illinois switches on all at once.** Installs per year in Illinois: 51
  (2018), then 2,540 (2019), 9,945 (2020), and 19,348 (2023). Illinois Shines
  (the Adjustable Block Program, created by the Future Energy Jobs Act) first
  opened for applications on 2019-01-30. It reopened, much larger, on
  2021-12-14, after the Climate and Equitable Jobs Act (effective
  2021-09-15). Wisconsin grew steadily instead: 802, 1,222, 1,927, 2,276,
  2,936 (2018-2022).
- Caveat: part of Illinois' pre-2019 thinness may be reporting. LBNL's
  coverage of a state often comes from its incentive program. Either way it
  is a statewide event, not a hand-off.

**The real part is inside Wisconsin:** a north-to-south gradient of 0.42,
and hand-offs above chance (~1.2-1.5x by setting).

What it says:
1. **A state program looks like a wave on a map.** This is the "state
   programmes" explanation from the solar section, live. It is why the model
   takes out each state's own clock first. Without that, the map shows a
   big north-to-south wave that is really one state's law.
2. **The political twin:** a state party, a ballot campaign or a new state
   law switching on everywhere at once. To an organization it looks the same
   as momentum. Telling the two apart is the expertise.
3. **For the story page (Nov 28):** a "looks like a wave, isn't quite"
   chapter. Wisconsin-Illinois as the trap, Wisconsin alone as the real part
   (open item 23).

### Political twins, and the bridge back to politics

Each alternative explanation has a political twin: state programmes ↔ state
parties and ballot campaigns; installers ↔ field offices and canvassers; TV
markets ↔ ad buys; data providers ↔ reporting changes. Panels have a twin too:
**yard signs and bumper stickers**, a visible sign that a neighbour adopted an
idea.

Elections have the most extreme pipeline there is: every decision is
"installed" on the same day. So even a perfect person-to-person wave in
opinions is recorded as simultaneous. That is a second reason the data says
"the whole state moves at once", on top of the 4-year gap.

Candidate dated political "adoptions", to run through the solar pipeline:

- **FEC individual contributions:** a date and a ZIP per donation, free bulk
  data. Conduit reporting (ActBlue, WinRed) may itemize small donations; to be
  verified.
- **Monthly party registration** by county, in states that register by party.
- **GDELT daily news** at county level, for the information side (planned for
  Dec 13).

### Side questions from the same sessions

- **GDELT is not statewide only.** An earlier claim of ours was wrong. Events
  carry ADM1 and ADM2 (US county) codes plus latitude and longitude. Raw files
  are free every 15 minutes. BigQuery has a free monthly allowance (about 1 TB
  per month, from general knowledge, not checked) and costs about $6.25/TB
  after that. The GKG is the expensive part (2015 alone is over 2.5 TB). A
  cost and density pilot runs early in the Dec 13 work.
- **Speed of work.** Downloads and ingests take a day, not a week. Schedules
  were compressed accordingly (see `docs/TODO_2027.md`).

### Open, in rough order (Dec 6 solar notebook)

1. Placebo shuffle within states: DONE 2026-11-11 (~1x against 4-7x real; fifth look)
2. Future-neighbour placebo: DONE 2026-11-11 (fourth look; past ÷ next ~2.4-3x on the state clock). Next: within-state shuffle, bootstrap
3. Provider and utility baselines
4. Delay-pattern test (which lag predicts best)
5. Drop leases / new construction; self-installs
6. Salesperson tests: arrival event study, pre-arrival trend, selling plus seeing, leased vs owned
7. Neighbours vs lookalikes
8. Roads: borders vs commuting vs migration
9. The clock test: rerun the hazard model with solar sampled every 4 years
10. ZIP-level panel
11. First political run: FEC donations through the same pipeline
12. Do waves change over time? "Who goes early" maps correlated across eras: baby names / SPID first (many waves), then RCMS religion and newspapers (county level)
13. Joint past + future neighbour model: DONE 2026-11-11 (`fit_hazard`, fourth look). The window shares are computed in scratch code; promote them into `at_risk_table` (tested) when the Dec 6 notebook needs them
14. Bootstrap intervals by wave (law, name) for the era tables: DONE 2026-11-11 (fifth look)
15. County-level shared roads in Missouri: solar vs FEC donations by ZIP (does I-70 carry both?)
16. Hot-topic actions vs beliefs: FEC abortion-rights giving, Dobbs to the Kansas vote, through the joint model
17. Wave prediction test (Nov 25 TODO): DONE 2026-11-11 (sixth look). Next: other split years; move the scoring into the tested library for the public page
18. DONE 2026-11-11 (eighth look: broadcast, not a wave; same-day surge at daily resolution). Newcomer donors: the raw ActBlue / WinRed filings (every gift, any size), May-Nov 2022. Does the wave show among people giving for the first time?
19. Kansas 2022 ballot-committee giving (state ethics commission), if a bulk export exists
20. DONE 2026-11-11 (ninth look: a modest real wave, learning ratio ~1.3; Buttigieg clearest, Biden and Yang none). A slow-burning political idea: a new candidate's donor base spreading county by county over months (2019 primary, raw ActBlue filings); the political twin of a new baby name
21. GDELT media attention per candidate per day (national TV via the TV API; online news national and local via the raw GKG files or BigQuery) as measured covariates in the ninth-look model: does the wave survive measured media? PARTLY DONE 2026-11-12 (ninth look, part 2): national TV pulled and explains the clock; local TV for 2019 is too thin, so the metro split stood in. The wave crosses metro lines (1.30 [1.04, 1.59])
22. Same TV market, different metro: the free 2003 county-to-DMA crosswalk (ICPSR 22720, needs a free ICPSR account; Matt) separates local TV from living and working together
23. Story-page chapter "looks like a wave, isn't quite": Wisconsin into Illinois solar is mostly Illinois Shines (opened 2019-01-30, expanded after CEJA 2021); the real neighbour part is inside Wisconsin (ninth look, part 4)
