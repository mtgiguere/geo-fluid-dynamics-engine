# Engineering Journal

**How a hunch became an instrument, including the part where it looked wrong.**

This is the story behind the project: what we believed, what we tried, what
broke, and what each failure taught us to do next. Read it to understand *why*
the engine looks the way it does.

| If you want... | Read |
|---|---|
| the story and the turning points | this file |
| every question we asked, with its numbers | [`RESEARCH_LOG.md`](RESEARCH_LOG.md) |
| the results we stand behind | [`FINDINGS.md`](FINDINGS.md) |
| the original brainstorm | `geo-fluid-dynamics-engine.docx` |

Dates come from the git history, so every step below can be checked.

---

## The short version

1. **We believed** ideas move across a map like weather, from neighbor to
   neighbor, and that we could forecast where they go next.
2. **We tested it on 150 years of elections, twice.** Both times the data said
   no: nearly every county moves at once.
3. **The hunch wouldn't go away.** Language, religion and fashion plainly
   spread from person to person. So we asked a different question: are ideas
   standing still, or are we looking too rarely to see them move?
4. **We proved the method on something known to spread,** rooftop solar. The
   wave was there. Viewed once every four years, the way we had been viewing
   elections, about 69% of neighboring pairs looked simultaneous.
5. **Then we went back to politics with finer data.** A new candidate's donors
   spread county to county over months.

**The idea was right. Our first way of looking at it was wrong.** We only found
that out because we believed the failed tests enough to ask what they were
really telling us.

---

## Where the hypothesis stands

The brainstorm made several claims at once. They did not all end in the same
place, and that is the most useful thing this journal records.

| What we believed at the start | Where it landed |
|---|---|
| Ideas spread from neighbor to neighbor | **Supported** for slow-building ideas: solar, state laws, baby names, a new candidate's donors |
| We can forecast where an idea goes next | **Supported** for baby names and state laws, on waves the model had never seen. Not yet tried for politics |
| Presidential swings roll across counties as a wave | **Not found, twice.** Four-year snapshots are too coarse to show one, so this stays open |
| A few "bellwether" counties tip the others | **Not found, twice.** Replaced by something more useful: counties that run ahead of their party, and do it again |
| News spreads like a wave too | **No.** News lands everywhere at once (735 of the 797 counties that surged after Dobbs did so the same day) |
| Neighbors *cause* each other to adopt | **Open.** We can show that neighbors go first. Showing cause takes an experiment |

---

## The journal

### 1. The brainstorm (before June 2026)

**We believed:** campaign tools take photographs, and we could build the
time-lapse. The original document imagined five modules: a Wave Predictor, a
Gravity Engine for influential places, a map of where messages hit a wall, an
early-warning sensor, and a detector for democratic breakdown.

**Worth noticing now:** the brainstorm already named the right tool for waves.
It called for "Spatiotemporal Event History (Survival Analysis)", which
estimates *when* each place adopts an idea. We built other things first and
came back to it five months later. It is the method that worked.

### 2. Foundations (June 11-15)

**We built** the data before the ideas: county returns, demographics, the map,
and the statistics for "are neighbors alike?", all test-first.

**What broke:** real data kept disproving our tidy test examples. Rows that
weren't candidates, totals listed beside their own parts, placeholder zeros.

**What we changed:** a data loader is not finished until it reproduces the
official certified totals. That rule has guarded every source since.

### 3. The first no (June 15)

**We tried** to sort counties into leaders and followers by how they swing.

**What happened:** nearly every county moved together, so a leader could not be
told from a follower.

**What we did:** recorded it as a failed test, kept the tested code, and asked
for more history.

### 4. The second no (June 18)

**We tried again** with 150 years of returns and a better question: does a
county move one election *before* its neighbors?

**What happened:** a faint signal with no sensible geography. Its extremes were
tiny counties. At this point the founding idea looked false.

**What we did:** moved the search away from elections and toward direct votes
on issues, where party labels get out of the way.

### 5. The detour that paid off (June 24 - August 14)

**We found** counties whose vote on an issue runs ahead of their party, first
in Kansas, Kentucky and Ohio, then across Missouri's ballot measures. We had
been looking for places that *lead*. We found places that *break away*, which a
campaign can use right now.

**What we got wrong:** in Ohio, counties ahead on abortion were also ahead on
marijuana the same day (0.62), and we called this a stable trait that holds
across issues. Missouri corrected us. Across different measures, the typical
link is close to zero (0.09). On the *same* issue, it holds.

**Also in this stretch:** the 1892 Populist vote lined up with which counties
broke from their own trend in 1932, forty years later. Old ground can stay
ready for a long time.

### 6. Putting it in writing (August 10 - October 15)

**We decided** that the only convincing test was a vote that hadn't happened.

**What we did:** raced our methods on past measures. Our favorite, the most
elaborate one, lost to plain party vote (3.80 points of error against 3.69).
A simpler idea, how the county voted last time on the same kind of question,
won wherever there was a last time (3.39 against party's 3.76). We used the winner, not the favorite, and froze every
prediction on October 14.

**What broke:** an outside review the next day showed our targeting called 81
of 104 Kansas counties "persuadable". A list of nearly everyone is not a plan.
We compared each county with its political peers instead, which cut it to 22.

### 7. The vote (November 3 - December 7)

**What happened:** 7 of 7 winners called correctly, and the county map beat
party alone, with misses 5.5% smaller overall and 23% smaller on abortion.

**What missed:** only 4 of 7 statewide results landed inside our ranges, and
75% of county results did against a target of 90%. The ranges were too narrow.
The misses also cluster on the map, so neighbors know something the model does
not use yet. That is the next build.

### 8. The question that cracked it (November 7-11)

**The hunch came back.** Everything we know about how people share ideas says
they travel. So either the hunch was wrong or the camera was.

**The question:** *can we find a wave somewhere everyone agrees there is one?*
If our method couldn't see that, its "no" on politics meant nothing.

**We tried** rooftop solar, with 3.6 million installations dated to the
quarter. The wave was there, and it survived removing everything that hit a
whole state at once.

**The turning point:** we then looked at solar once every four years, the way
we had been looking at elections. About 69% of neighboring pairs appeared to
move together. A wave we *knew* was real had nearly vanished. The failed tests
in June could not have found a wave like this one even if it was there.

### 9. Proving it wasn't a fluke (November 11-14)

**We tried to break our own result:**

- *Is it luck?* We scrambled the map. The effect disappeared, as it should.
- *Are neighbors just alike?* Then neighbors who adopt *after* you would
  predict you as well as those who went *before*. Before wins.
- *Is it one lucky topic?* We ran 563 state laws and more than 800 baby names.
  Both travel.
- *Can it forecast?* Trained on older waves and tested on newer ones: for baby
  names, 57% of its five-state picks adopted within three years, against 36%
  at random. For laws, 27% against 20%. (Both "at random" figures were too
  low; see entry 15.)

**Then politics, where we got two more noes first.** Committed donors after
the leaked Dobbs draft: no wave. Donors new that year, after the ruling: no
wave, even day by day. News reaches everyone at once.

Those noes told us where to look: a *slow* political idea. In the 2019
primary, new candidates' donors spread from county to county over months, most
clearly Pete Buttigieg's. Joe Biden, already known everywhere, showed no wave,
which is what the explanation predicts.

**What fooled us on the way:** a beautiful sweep of solar from Wisconsin into
Illinois turned out to be mostly one Illinois state program switching on.
Looking like a wave is not the same as being one.

### 10. Another country (December 15)

**We tried** the same gap measure on Mexico: 2,475 municipalities, matched to
the official national count to the last vote. The method was not a Missouri
special.

### 11. Reading our own pages like strangers (December 16)

**We tried** a cold read of the public Kansas page, pretending we had never
seen it.

**What broke:** the numbers were right and many of the sentences were not. The
page said stops were ordered by drive time (they weren't), described the
November vote as still to come, and still claimed the cross-issue trait that
August had already corrected. It also told a Kansas City volunteer to skip a
county 14 miles away that had already voted their way.

**Why:** we tested every number and no sentence. When a finding changed,
nothing told us which pages repeated it.

**What we changed:**

- Ten Kansas counties had been marked "hard ground" after voting majority No.
  They now have their own category, under test.
- A second cold read found two of our pages giving different advice: one ranked
  places by how far they ran ahead of their party, the other by what a point is
  worth in votes. The Kansas plan now uses the second rule, the one behind the
  November plans.
- A column on the November receipt said "lean beyond party" and measured distance
  from the state average. We fixed the label. It had also hidden a real result:
  the record against a county's own party is the better guide.
- We nearly advertised a 6.9-point edge for our plans. Checking it first showed
  most of it was the measure splitting less by party. It stayed off the page.
- The featured county, the counts and the headline result are filled in from
  the data, so the page changes when the method does.
- Weak claims were replaced with stronger true ones. "r = 0.62" became "25 of
  27 did it again".
- A new rule in `TDD_CONTRACT.md`: a public sentence is a claim.

### 12. How slow is too slow? (December 16)

**We believed** elections, two or four years apart, come too rarely to catch a
wave.

**We tried** photographing solar at four speeds and comparing each picture with
scrambled maps.

**What surprised us:** we were half right. On the four-year presidential
calendar the real map does no better than scrambled ones. Every two years, the
wave is plain. Our usual before-and-after comparison also misbehaves with slow
pictures (it looked strongest exactly where the wave was gone), so the
scrambled maps became the judge.

**What we changed:** "every two or four years is too rare" became "four years is
too rare". Midterms and ballot measures move up the list as the place to look for
a political wave.

**Evidence:** `notebooks/solar_wave.py`.

---

### 13. The slope was the forecast (December 18)

**We believed** partisanship alone misses the typical county by about 3.7
points, and that the method choice was about which past votes to learn from.

**We tried** forecasting Missouri's 2024 measures from votes through 2022 five
ways, with every setting written down before the run. We also fetched the 2022
county canvass, which the 2026 forecast never had.

**What surprised us:** the 3.7 had quietly assumed we knew how party-line each
new measure would be. Guessing that, as a real forecast must, party alone
misses by 6.8, and most of the miss is that guess: abortion split far harder
along party lines than anything before it. The same-subject past vote still
won 6 of the 7 times it existed. Mixing many votes, or drawing trendlines, did not.

**What we changed:** "how party-line will this be?" becomes its own forecast,
and the rule for part 2 (same-subject analog, else party) was frozen before
2026 is run.

**Evidence:** `notebooks/method_comparison.py`.

---

### 14. Where did Kansas City go? (December 31)

**We believed** the test suite would catch a wrong number on the map.

**We tried** a full review before showing the engine to a client.

**What broke:** the map had Jackson County, Missouri at 47.9% Democratic in 2024.
The certified count is 59.8%. The national file lists Kansas City apart from its
county, under a code we took for New York absentee ballots, and we dropped it. The
wrong belief was written into the test too, so the test agreed with the mistake.
Our own guide for adding a state warned about dropping Kansas City; the map had
been doing it since June. The November calls count the city separately and were
never affected.

The same review found the money page naming a share without saying what it was a
share of, and two pages splitting one budget two ways.

**What we changed because of it:** Kansas City's votes are in Jackson County, an
unknown code stops the build, and Missouri on the published map has to add up to
the certified statewide count. The results of the plan are now on the money page,
checked against that count. One page does the budget.

**Evidence:** `tests/unit/test_map_data.py`, `tests/unit/test_master_panel.py`,
`tests/unit/test_money_page.py`.

### 15. Our win was real, and smaller than we said (December 31)

**We believed:** for baby names, 57% of our five-state picks came true against 36%
at random. The runs behind names, laws and donors had never been saved.
**What happened:** rebuilt from the raw data, the wave results came back almost to the
decimal. The random benchmark did not.
**What broke or surprised us:** "at random" had pooled every waiting state in every
year, so early years, when many states wait and few move, counted most. Our picks
were graded year by year. On the same decisions random gets 41%, and we get 56%.
Laws: 27% against 22%, not 20%.
**What we changed because of it:** one tested function grades every ranking, random
included, on the same decisions (`spatial/nextplace`). A test now fails if a
notebook is not saved exactly as it ran. The blueprint reads the two numbers from the data.
**Evidence:** `notebooks/names_and_laws_waves.py`, `tests/unit/test_nextplace.py`,
`tests/unit/test_notebooks.py`.

---

## What this taught us about the process

1. **Check the instrument before you believe the "no".** Point it at something
   you know is there. If it can't see that, it can't rule anything out.
2. **Keep the failures.** The June noes told us what to fix in November. A
   deleted failure teaches nothing.
3. **Persistence means a new question, not the same test again.** We never
   re-ran the failed test hoping for a better answer. We changed the data, the
   time scale or the question, and said which.
4. **Try to break the good news too.** Every yes faced a scrambled map and a
   rival explanation before we kept it.
5. **Let the simple method win when it wins.**
6. **Write it down before the answer arrives.** It is the only way to know,
   later, that you really called it.
7. **Words need checking as much as numbers.**

---

## Adding an entry

Add one when something changes direction: a test fails, a surprise appears, a
method is replaced, or we find we were wrong. Routine work belongs in git. Keep
it short, and write it while you still remember what you expected.

```
### N. A plain title (date)

**We believed / We tried:**
**What happened:**
**What broke or surprised us:**
**What we changed because of it:**
**Evidence:** (commit, notebook, or research-log entry)
```
