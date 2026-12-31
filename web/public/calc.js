// The receipt page's budget calculator: pure arithmetic, loaded by the page
// as a module and unit-tested in src/calc.test.ts. Dollars follow the
// registered persuasion/turnout split, then within each bucket follow the
// county weights (votes per point) the page embeds.
export function allocate(budget, costPerVote, plan) {
  const b = Math.max(0, Number(budget) || 0);
  const cpv = Math.max(1, Number(costPerVote) || 1);
  const bucket = (share, rows) => {
    const total = b * share;
    const weight = rows.reduce((a, r) => a + r[1], 0);
    return {
      total,
      rows: rows.map((r) => ({ name: r[0], dollars: weight ? (total * r[1]) / weight : 0 })),
    };
  };
  return {
    votes: b / cpv,
    persuasion: bucket(plan.persuasion_share, plan.persuade),
    turnout: bucket(plan.turnout_share, plan.turnout),
  };
}

// Votes of margin gained per person reached, from published field experiments
// on real campaigns (sources in docs/RELATED_WORK.md, Targeting).
const PER_MAILED_VOTER = 0.035; // Rogers & Middleton 2015, average of 12 measures
const PER_DOOR_SWITCH = 0.064; // Kalla & Broockman 2018: 3.2 in 100 switch, each counts twice
const PER_DOOR_TURNOUT = 0.025; // Green, McGrath & Aronow 2013, 71 experiments

// What one vote of margin costs each way, given what one contact costs you.
export function votePrices(cost) {
  return {
    mail: cost.mail / PER_MAILED_VOTER,
    persuade: cost.talk / PER_DOOR_SWITCH,
    turnout: cost.talk / PER_DOOR_TURNOUT,
  };
}

const ANSWER_RATE = 0.25; // about 1 voter in 4 is reached at the door

// Cheapest votes first: cover the in-play counties, largest first, with
// whichever contact buys a vote for less, then with the other. Every county
// has the same price per vote, so finishing one before starting the next costs
// nothing and keeps the plan short.
export function spendCheapestFirst(budget, cost, counties) {
  let left = Math.max(0, Number(budget) || 0);
  const cover = (perVoter) => {
    const rows = [];
    for (const [name, votesPerPoint] of counties) {
      const dollars = Math.min(left, votesPerPoint * 100 * perVoter);
      if (dollars > 0) rows.push({ name, dollars });
      left -= dollars;
    }
    return { total: rows.reduce((a, r) => a + r.dollars, 0), rows };
  };
  const price = votePrices(cost);
  const byMail = () => cover(cost.mail);
  const byDoor = () => cover(cost.talk * ANSWER_RATE);
  if (price.mail <= price.persuade) {
    const mail = byMail();
    return { mail, doors: byDoor(), left };
  }
  const doors = byDoor();
  return { mail: byMail(), doors, left };
}
