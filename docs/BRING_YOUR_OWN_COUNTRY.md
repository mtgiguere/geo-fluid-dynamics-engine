# Bring Your Own Country

*What it took to point the engine at Mexico, written down the same week, so
the next country starts further along. The first half is plain language; the
second half is for whoever writes the code.*

See the result: [the Mexico page](https://mtgiguere.github.io/geo-fluid-dynamics-engine/mexico.html).
For a US state, use [`BRING_YOUR_OWN_STATE.md`](BRING_YOUR_OWN_STATE.md)
instead. It is simpler, because the party baseline is already on the shelf.

## The short version

**The measurement moved without a single change.** The function that found
Missouri's False Bastions (`issue_resistance`) compared Mexico's 2022
presidential recall with its 2018 presidential election across 2,161
municipalities, and never knew it had left the United States.

**The work was in the paperwork.** Everything new was about reading another
country's files and drawing another country's map. Once the files were
downloaded, the code was written and checked in one working day, by one person
working with an AI coding assistant. A country with messier records will take
longer.

## What you need

| | Ingredient | In Mexico it was | Who |
|---|---|---|---|
| 1 | A direct vote on a question | the April 2022 presidential recall | you |
| 2 | An ordinary election to compare it with | the July 2018 presidential election | you |
| 3 | Official results by small area, with a published national total | INE's polling-table files | you |
| 4 | A map of the local areas | INEGI's municipal boundaries | you |
| 5 | **A table linking voting areas to the map** | Eric Magar's open section table | you, and start here |
| 6 | Someone who knows the politics | who turned out, who stayed home, and why | a local |
| 7 | The translator | `geofluid.ingest.mexico` | a programmer |

**Start with number 5.** It is the one nobody thinks of, and the only one that
stopped us. Mexico's election results name a voting section but not the town
it is in. The official lookup site would not load, and the older official page
offers the list on CD or DVD. A political scientist had already built the
table and shared it freely. Look for that person in your country: they
usually exist, and they deserve the citation.

**Do not skip number 6.** In Mexico 93 of every 100 valid recall votes were to
keep the president, largely because many opponents stayed home. So the map
shows who came out at least as much as what people think. The numbers cannot
tell you that. Someone who was there can.

## What just worked

- **The gap measure**, unchanged.
- **The standard results table.** Put the local area code in the `fips` column
  and everything downstream accepts it. Mexico's codes also have five digits.
- **The lie detector.** The same rule as every US state: reproduce the official
  total exactly or stop. 16,502,636 ballots in 2022 and 56,611,027 in 2018,
  both to the last vote.

## What got in the way, and what we did

| What we ran into | What we did | Expect it elsewhere? |
|---|---|---|
| Results had no municipality column | joined through the section table | yes |
| The election office and the map office number the same towns differently | used the map office's codes, through the same table | yes |
| Some towns are newer than the map | folded each into the town it was split from, found through shared sections | yes |
| Candidates ran for coalitions, so one candidate's votes sat in seven columns | added them up from the election office's own candidate list | wherever coalitions share a ballot |
| 209 polling tables were never counted, marked "-" | kept "never counted" apart from zero | yes |
| Votes from abroad belong to no town | counted in the national check, left off the map | yes |
| 309 towns voted at a table in a neighboring town | gave them their own color and label | where polling places are shared |
| 5 towns have no recall vote recorded at all | labeled "no vote recorded", and said the files do not explain why | possible |
| Two files from one office, two formats: different separators, accents that break, summary lines on top, zips inside zips | one small reader for both | yes |
| The map was enormous, and shrinking each town alone opens cracks between neighbors | snapped every border to one shared grid (`grid_paths`) | yes |
| Very small towns can swing on one polling table | showed the vote count beside every percentage | yes |

**The lesson under most of these: a blank is not a zero.** Not counted, voted
next door, and no vote held are three different facts. Give each its own label.

## What Mexico shows, and what comes next

It shows that the reading, the checking, the gap measure and the map all
travel. These have **not** been tried outside the United States yet:

- predicting a vote before it happens;
- the neighbor analysis and wave timing;
- the itinerary and the playbook.

None of them is known to need US data, only a local version of the inputs. They
are open, and a good place to help.

## For the programmer

Read [`ADD_A_STATE.md`](ADD_A_STATE.md) first; the rules are the same. What
differs, with Mexico as the worked example:

1. **Write down the official totals before any code.** They are the target.
2. **Check the link table first.** Count the votes whose section has no
   municipality. Mexico's answer was zero. If yours is not, stop there.
3. **Parse to one row per polling table** (`parse_rm2022`, `parse_pres2018`)
   and refuse a file that disagrees with its own header.
4. **Map areas to the boundary file's codes** (`section_municipios`). Raise an
   error on any area with no clear parent. Never drop one quietly.
5. **Add up to the standard table** (`municipio_panel`, `municipio_votes`).
   Votes with no home raise an error.
6. **Label the gaps in coverage** (`recall_coverage`).
7. **Choose the baseline.** There is no Democrat and Republican to lean on.
   Mexico uses the winner's 2018 share among candidates, because the recall
   was about that winner. With many parties this is a judgment: write it down.
8. **Call `issue_resistance(answer_share, baseline_share)`.** It counts every
   municipality equally, large or small, exactly as it does for counties.
9. **Draw it** (`grid_paths`, with `scripts/build_mexico.py` as the pattern).
   `grid_paths` expects flat coordinates in metres. If your boundaries are in
   latitude and longitude, use `project_rings`.
10. **Record every source** in [`DATA_SOURCES.md`](DATA_SOURCES.md), with the
    license and the citation.

Before choosing a country, ask whether its count can be trusted. The lie
detector proves that we copied the official numbers faithfully. It cannot
prove that the official numbers are true.
