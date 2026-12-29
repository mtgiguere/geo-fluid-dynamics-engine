# Paper outline, first draft

> **Parked 2026-12-29:** we are not presenting at MPSA. Kept because its table of what
> holds and what needed correcting is a good fact-check for the pitch.

Draft of 2026-12-29, for Matt to mark up before January 10. Every number is from
`docs/FINDINGS.md` or `docs/RESEARCH_LOG.md`; the section is named beside it. Citations are
in `docs/RELATED_WORK.md`.

## The paper in three sentences

Where a county departs from its party on an issue, it tends to do so again on the
same issue. That record, sealed in public before the November 2026 vote,
forecast Missouri's county map better than party alone. Several more ambitious ideas
(counties that lead the nation, a trait that spans all issues, a national mood that
carries measures) failed their tests, and we report them.

## What the submitted abstract promised, and where it stands

| Promise | Today | How to present it |
|---|---|---|
| No first domino | Holds: two searches for leading counties found none (Finding 1) | As promised |
| Neighbours beat look-alikes, 0.62 vs 0.28 | Holds for presidential swing, 2004-2024 (Finding 4) | As promised. It shows co-movement along borders, not spread |
| A stable issue trait: 0.62 Ohio, 0.68 Missouri | **Needs correcting.** 0.68 is the same issue, six years apart. 0.62 is two *different* issues on one day, and across issues Missouri's median is 0.09 (Finding 3) | "Counties repeat on the same issue, not across issues" |
| 1892 predicts 1932 | Holds outside the South: r = 0.38, or 0.28 against a baseline that leaves out 1928 (Finding 8) | One of four later elections tried; say so |
| The registered 2026 test | Passed, with misses (Finding 7) | The centre of the paper |

## 1. Introduction

- Puzzle: red states pass progressive measures, and party alone cannot say where.
- Claim: the useful signal is a county's own record on the same issue.
- Contribution: a county-level measure forecast, sealed before the vote and graded
  after. We found no earlier example; the literature check says "new as far as found".

## 2. What is already known

- Issue votes part from party votes: Amos & Middlewood 2024; Casey & Strunc 2026;
  Gardner, McCrary & Spencer. "False Bastion" is our name, not our discovery.
- Places can be scaled from many ballot votes: Gerber & Lewis 2004; Snyder 2005;
  Leemann, Emmenegger & Walter 2025.
- Diffusion and its critics: Walker 1969; Berry & Berry 1990; Shalizi & Thomas 2011.
- Registration: Monogan 2013. Why not demographics: Calvo, Pons & Shapiro.

## 3. Data and measures

- County presidential returns 1868-2024; ballot-measure county results; a catalog of 271
  statewide measures, 1996-2025.
- The issue gap: a county's measure vote minus what its party vote predicts.
- The rule for the whole paper: plans are written down before runs, and misses are kept.

## 4. Before the forecast: what did and did not hold

1. No first domino (Finding 1).
2. Borders beat similarity for presidential swing (Finding 4).
3. The gap repeats on the same issue: minimum wage 0.68; abortion, 25 of 27 leading red
   counties ahead again (Findings 3 and 7). It does not carry across issues.
4. The long view: 1892 and 1932 (Finding 8). Could move to an appendix.

## 5. The registered test, November 2026

- What was frozen, when, and how anyone can check it.
- **Primary result:** over 580 county-measure rows our misses were 5.5% smaller than
  party alone (95% interval 1.8% to 9.0%). Abortion: 23% smaller. Map referendum: 6% worse.
- Winners: 7 of 7. Not a registered grade; say so in the same sentence.
- **Misses:** four of seven statewide ranges held. County ranges held 75% against a
  target of 90%. Every Missouri miss leaned toward No.
- Our errors cluster on the map (Moran's I 0.33 on Amendment 3), so neighbours hold
  information the model leaves out.

## 6. Which method, and why

- Forecasting 2024 from earlier votes: the same-subject vote misses by 6.35 points,
  party alone by 6.84 (Finding 10). All six wins came from a same-subject vote.
- Part 2, forecasting 2026, is due January 17. Leave a slot. The rule is already fixed.

## 7. What moves a measure besides place

Three forces, each with a plan written first (research log, 2026-12-29).

- **Heat.** Hot measures go with +1.9 points of midterm turnout, with big races taken
  out (p = 0.004). The median is only +0.6: a few large jumps. Idaho 2026 is the next test,
  fixed in advance.
- **The national mood.** Neither polls nor special elections predict measures, and
  neither does the actual House vote (192 measures; then 34 repeats of the same question).
- **Money.** A weak sign of which measures people answer. News and ads: untested.

## 8. Limits

- The forecast is one state and one election. Counties are not voters (ecological fallacy).
- Heat and turnout: association, not cause. The stakes and heat scores come from AI raters.
- The county record says where a gap repeats. Whether a campaign can widen it is untested.

## 9. What it is good for

- Where to work, not who will win. The next test is whether using it moves votes.

## Tables and figures

1. The registered scorecard: call, range, result, held or missed.
2. County map: our misses against party alone, Amendment 3.
3. The same issue twice: 2024 against 2026 abortion gap by county.
4. Promised against found (the table above).
5. Turnout surprise, hot against ordinary midterms, every election a dot.

## Left out on purpose

- Waves in solar, laws and baby names (Finding 9). It is a second paper: another
  question, other data. One paragraph and a pointer at most.
- Mexico: one sentence, as proof the measure works elsewhere.
- Other forecasters: a footnote at most.

## For Matt to decide

1. **The lead.** This draft leads with the registered test. The abstract's order starts with
   "no first domino". Recommended: lead with the test.
2. **Waves in or out.** Recommended: out, as above.
3. **1892.** Main text or appendix? Recommended: main text but short, since the abstract
   promised it.
4. **The abstract itself** is not in this repository. The first table was built from the
   summary in `docs/TODO_2027.md`; please check it against what was submitted.
