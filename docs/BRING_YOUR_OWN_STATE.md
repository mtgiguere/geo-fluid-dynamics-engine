# Bring Your Own State (and Your Own Issue)

*A plain-language guide to what it actually takes. No computer skills assumed.
Outside the United States? See [`BRING_YOUR_OWN_COUNTRY.md`](BRING_YOUR_OWN_COUNTRY.md).*

You've seen the Missouri demo: a map that finds the counties where people
vote differently on an **issue** than their **party label** predicts — the
places where minds are actually reachable. Now suppose you live in Georgia,
Arizona, or Idaho, and your issue is something else entirely — say, the
death penalty. What has to happen?

Short version: **five ingredients, and only one of them needs a programmer.**

---

## Ingredient 1: Your state must have actually voted on the issue

This tool doesn't read minds and it doesn't use polls. It reads **real
ballots** — those questions at the bottom of your ballot ("Amendment 3,"
"Proposition A") where you vote on an *issue* directly, with no candidate
attached. That direct vote is the only place a county's true position shows
up separated from its party habit.

So the first step costs nothing and takes ten minutes: check whether your
state has voted on your issue. Ballotpedia (a free encyclopedia of every
ballot measure) is the place to look, and this project keeps a research
catalog of 271 measures across five topics as a starting point.

**The death penalty, checked for real:** there IS ballot history —

- **Nebraska 2016**: the legislature *abolished* the death penalty; citizens
  petitioned it onto the ballot, and 61% voted to bring it back.
- **California 2016**: two competing measures on the *same day* — one to
  repeal the death penalty (failed), one to speed up executions (passed).
- **Oklahoma 2016**: 66% voted to write the death penalty into the state
  constitution.

**The catch, checked for real:** only about half the states let citizens put
questions on the ballot. **Arizona and Idaho do. Georgia does not** — Georgia
only votes on questions its legislature chooses to refer, and it has never
referred the death penalty. So the Arizonan can't map death-penalty
sentiment *in Arizona* either (no Arizona vote exists), but Oklahoma and
Nebraska — similar red-leaning states — offer the nearest real evidence. The
Georgian's honest answer is harder: for that issue, in that state, the
direct-vote signal simply doesn't exist yet. **No vote, no signal — the tool
refuses to guess, and that refusal is a feature.** A tool that "estimated"
Georgia's county-level death-penalty map from demographics would be exactly
the kind of confident fiction this project was built to replace.

## Ingredient 2: The county-by-county results file

Every state's election office (usually the Secretary of State) publishes
official results broken down by county. Finding that file is citizen work,
not programmer work: go to the state election website, find the election,
download whatever they offer. PDF is fine — Missouri only offered PDFs, and
they turned out to be the cleanest data any state has given this project.

Time: an afternoon, most of it spent navigating a government website.

## Ingredient 3: The party baseline (already done — for every county in America)

To measure "this county votes differently on the issue than its party label
predicts," you need the party label part. That's presidential election
results by county, and the project already carries them — every county,
every election, 2000–2024 (and back to 1868 for the historical work). If
your state has counties, this ingredient is already on the shelf.

## Ingredient 4: The translator (the one technical step)

Here's the honest part: every state formats its results file differently.
Kansas publishes a spreadsheet with quirks, Kentucky a text file, Ohio a
workbook with the header on the third row, Missouri a PDF. Someone technical
has to write a small "translator" (we call it a loader) that reads your
state's format into the standard form the engine understands.

Two things a lay person should know about this step:

- **It's days, not months.** The Missouri translator — including the
  discovery that Kansas City reports separately from its four counties —
  was built and verified in a day.
- **It has a built-in lie detector.** Every translator must reproduce the
  state's own certified statewide totals exactly before its output is used
  for anything. Missouri's reproduced all eight measures to the decimal.
  If the translation is off by even one county, it fails loudly and no map
  gets made. You don't have to trust the programmer; you can check the
  one number yourself.

If you are the programmer, or are hiring one: the step-by-step with the
schema, the test pattern, and the lie detector is `docs/ADD_A_STATE.md`.
Where every existing raw file came from is `docs/DATA_SOURCES.md`.

## Ingredient 5: A human decision — which side is which

The engine is politics-agnostic; it needs to be told which side of your
measure is which, and this is trickier than it sounds. In Kansas 2022, voting
**NO** was the pro-choice vote. In Ohio 2023, voting **YES** was. And the
death penalty is the trap in its purest form: in Nebraska 2016, the ballot
asked whether to **repeal the repeal** — a voter *against* the death penalty
had to vote "Retain." Get this one human judgment wrong and every map is
perfectly, silently backwards. It's the one step that demands someone who
understands the measure, not the software.

---

## Then what do you get?

Once those five ingredients exist, the rest is automatic — the same products
you saw in the Missouri demo:

- **The dissonance map**: every county colored by how far its issue vote ran
  ahead of (or behind) its party label. The surprising counties — red places
  well ahead of their label — are the **False Bastions**: written off by the
  party map, reachable in reality.
- **The itinerary**: given a home base, a ranked plan — which counties are
  TARGETs (ahead of their party), which are MAJORITY (red, but the issue already
  won there), which are BASE (turn out, don't persuade), which are HARD (skip),
  with distances. The **playbook** (`build_playbook`) then ranks them by what one
  point is worth in votes; the public Kansas page shows that plan.

And if your state voted on *several* issues (like Missouri's eight), the
engine uses the closest match: Missouri counties that ran ahead of their party
on the minimum wage in 2018 tended to do it again in 2024, and 25 of the 27
furthest ahead on abortion in 2024 were ahead again in 2026. A past vote on the
same issue is the best guide you can have.

## How to read what you're looking at (a guided walk)

The map is showing one thing: **the gap between how a county votes on the
issue and how its party label says it "should" vote.** Not who won. The gap.

Walk one real county with us. Ray County, Missouri, just outside Kansas
City, gave the Democratic presidential candidate **25%** in 2024. The party map
writes it off: one neighbor in four. On the same day, on the same ballots,
**44% of Ray County voted pro-choice**. That 19-point gap is what the map
colors. Nothing about Ray County's yard signs, church marquees, or bumper
stickers would have told you. The *only* place that second number exists is the
ballot measure, and now the map.

Then the question came back. In November 2026 abortion was on the Missouri
ballot again, and **48% of Ray County voted pro-choice**.

Now the crucial correction, because almost everyone misreads this at first:

> **Ray County still voted 52% against.** The map is NOT saying "you can
> win Ray County." For a statewide ballot measure you don't need to win
> counties: every vote counts the same statewide. The map is saying there are
> far more people on your side here than the label claims: about 3,750 of them
> in 2026, and little attention paid to them by anyone, because everyone read
> the label. You're not flipping a county; you're harvesting where the orchard
> is secretly twice as full.

Contrast Bollinger County: 12% Democratic, 21% pro-choice in 2024 and 25% in
2026. Also "ahead of its label", but by less than equally red counties were, so
the engine scores it *behind* expectations, both times. Two red counties on the
party map, opposite verdicts. That's the whole point: **the label can't tell
you which is which. The ballot can.**

One county is an illustration; the group is the evidence. Of the 27 Missouri red
counties furthest ahead of their party on abortion in 2024, 25 were ahead again in
2026. Two were not: Clark, which had led the whole list, and Atchison. Plan around a group of
counties, never a single one.

## "So what do I actually DO?" — the three buckets, in action words

The itinerary sorts every county into three buckets. Here's each one
translated from map-language into Tuesday-afternoon language:

- **TARGET (red label, big gap)** — *persuasion country.* Your scarce
  door-knocking, town-halls, and visibility money go here. And know what
  job you're doing: you are usually not converting anyone. In Ray County
  nearly half already agree, in a place where everyone assumes it's one in four,
  *including the agreers*. Your job is to make agreement visible and
  ordinary: a yard sign where "nobody like us" has one, a neighbor saying
  it out loud first. You're building a permission structure, not winning
  arguments.
- **BASE (blue label, votes its label)** — *turnout country.* Don't spend
  persuasion effort where people already agree; spend logistics. Rides,
  registration, reminders, volunteers to export to TARGET counties. The
  itinerary deliberately ranks these below targets for visits — they need
  your operation, not your speech.
- **HARD (red label, no gap — or behind its peers)** — *walk away, for
  now, for this issue.* Bollinger County earned its color honestly. Effort
  here costs the most per vote gained. "Skip" feels wrong to people who
  believe every mind is reachable — the data doesn't say minds here are
  unreachable, it says your hundred hours buy more votes almost anywhere
  else.

## So-what-now, by who you are

- **A volunteer with free weekends:** open the itinerary, find the nearest
  TARGET county to your home, and give your hours there instead of where
  your side already congregates. That single substitution — working the
  quiet county instead of the comfortable one — is most of what this tool
  changes about your weekend.
- **An organizer with a small budget:** the itinerary *is* your route,
  ranked and distance-annotated. Book the church hall or diner in the top
  three TARGETs. Measure success in contacts made where no one else is
  making them.
- **A campaign deciding what to put on a ballot:** two lessons from the
  data, bluntly. *Ask for what the electorate can say yes to* — measures
  written past the voters' comfort point lose twice (South Dakota asked for
  a near-total ban twice; lost twice). And *the calendar is a weapon*:
  Oklahoma's minimum wage measure — the kind that had won in every red
  state for a decade — died in June 2026 because it was scheduled onto a
  sleepy standalone ballot. WHO shows up decides close measures; our
  Missouri data shows primary-day electorates behave like a different
  state.
- **A journalist or researcher:** the anomalies are your leads. "Why did
  this 25%-Democratic county vote 44% pro-choice?" is a story with a
  dateline; the map hands you the dateline.

## Five questions to ask standing in front of the map

1. Which is the nearest TARGET county to me, and have I ever done anything
   there?
2. Is my mental map of "hopeless" counties contradicted anywhere? (That
   contradiction is the tool's whole product.)
3. Am I about to spend persuasion effort in a BASE county because it's
   comfortable?
4. Is the gap I'm looking at from an electorate like the one that votes
   next time? (A primary-day gap may not survive a general-day crowd.)
5. Has this county voted on the *same* issue before? (Missouri showed
   the record repeats on the same issue. That's your best evidence.)

## See it done, and graded

The whole path, run end to end on Missouri's November 2026 ballot and
frozen before the vote, is on the public site: the blueprint (how we got
here), the November receipt (the predictions and the plan, priced in votes),
and the art of the possible (one volunteer's weekend). The receipt carries the
grade: 7 of 7 winners called correctly.

## What it will never tell you

- **Individuals.** Everything is county-level. "This county is reachable" is
  a statement about a place, never about your neighbor.
- **Issues nobody voted on.** No measure, no signal (see Georgia, above).
- **The future, unaccountably.** The project's rule for predictions is that
  they get written down *in public, before* the election, and scored after.
  Missouri's November 2026 ballot was the first, and its grade is public.

## The whole thing on one napkin

| Step | Who | Effort |
|---|---|---|
| 1. Has your state voted on your issue? | You, on Ballotpedia | minutes |
| 2. Download the county results file | You, on your state's election site | an afternoon |
| 3. Party baseline | Already on the shelf | none |
| 4. The translator + its lie detector | A programmer | days |
| 5. Which side is which | A human who understands the measure | one careful decision |
| The map and the itinerary | The engine | automatic |
| Reading it and deciding what to do | You, with the guided walk above | 30 minutes |
