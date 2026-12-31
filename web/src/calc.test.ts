// The budget calculator on the public receipt page. Pure arithmetic that was
// inline, untested JavaScript on the page; it now lives in public/calc.js
// (loaded by the page as a module) and is tested here.
import { describe, expect, it } from "vitest";

import { allocate, spendCheapestFirst, votePrices } from "../public/calc.js";

const plan = {
  persuasion_share: 0.75,
  turnout_share: 0.25,
  persuade: [
    ["St. Charles", 3],
    ["Jefferson", 1],
  ] as [string, number][],
  turnout: [["St. Louis County", 1]] as [string, number][],
};

describe("allocate", () => {
  it("splits the budget by the registered shares and within each bucket by weight", () => {
    // Derivation: $1,000 at $10 per vote buys 100 votes. 75% persuasion =
    // $750, split 3:1 -> St. Charles $562.50, Jefferson $187.50; 25% turnout
    // = $250, one county gets all of it.
    const out = allocate(1000, 10, plan);
    expect(out.votes).toBe(100);
    expect(out.persuasion.total).toBe(750);
    expect(out.persuasion.rows).toEqual([
      { name: "St. Charles", dollars: 562.5 },
      { name: "Jefferson", dollars: 187.5 },
    ]);
    expect(out.turnout.total).toBe(250);
    expect(out.turnout.rows).toEqual([{ name: "St. Louis County", dollars: 250 }]);
  });

  it("clamps nonsense inputs: a negative budget allocates nothing, cost per vote floors at 1", () => {
    const nothing = allocate(-5, 10, plan);
    expect(nothing.votes).toBe(0);
    expect(nothing.persuasion.total).toBe(0);
    const cheap = allocate(100, 0, plan);
    expect(cheap.votes).toBe(100);
  });
});

describe("votePrices", () => {
  it("turns what contact costs into what one vote of margin costs", () => {
    // Derivation, per 100 people: mail moves the margin 3.5 votes (Rogers and
    // Middleton), so $1 a voter is $100 / 3.5 = $28.57. A talk at the door
    // switches 3.2 votes on a ballot measure (Kalla and Broockman), and a
    // switched vote counts twice, once off their side and once on yours:
    // $500 / 6.4 = $78.125. A talk that gets supporters out adds 2.5 votes
    // (Green, McGrath and Aronow): $500 / 2.5 = $200.
    const prices = votePrices({ mail: 1, talk: 5 });
    expect(prices.mail).toBeCloseTo(28.571, 3);
    expect(prices.persuade).toBeCloseTo(78.125, 6);
    expect(prices.turnout).toBeCloseTo(200, 6);
  });
});

describe("spendCheapestFirst", () => {
  // Votes one point is worth: 300 voters in the first county, 100 in the second.
  const counties = [
    ["St. Charles", 3],
    ["Jefferson", 1],
  ] as [string, number][];

  it("mails the biggest county in full, then the next, then pays for doors", () => {
    // Derivation: at $1 a voter mail is the cheaper vote ($28.57 against
    // $78.13), so it goes first: $300 + $100. Doors come next: about 1 voter
    // in 4 answers, so 75 talks x $5 = $375 in the first county and 25 x $5 =
    // $125 in the second. $600 pays for all the mail and $200 of doors.
    const out = spendCheapestFirst(600, { mail: 1, talk: 5 }, counties);
    expect(out.mail).toEqual({
      total: 400,
      rows: [
        { name: "St. Charles", dollars: 300 },
        { name: "Jefferson", dollars: 100 },
      ],
    });
    expect(out.doors).toEqual({ total: 200, rows: [{ name: "St. Charles", dollars: 200 }] });
    expect(out.left).toBe(0);
  });

  it("puts doors first when a talk is the cheaper vote", () => {
    // Derivation: at $1 a talk a switched vote costs $15.63, under mail's
    // $28.57. Doors take 75 x $1 first; the last $25 goes on to Jefferson.
    const out = spendCheapestFirst(100, { mail: 1, talk: 1 }, counties);
    expect(out.doors.total).toBe(100);
    expect(out.mail).toEqual({ total: 0, rows: [] });
  });

  it("hands back what is left once every county is covered", () => {
    // Derivation: mail $400 + doors $500 = $900, so $1,000 leaves $100.
    expect(spendCheapestFirst(1000, { mail: 1, talk: 5 }, counties).left).toBe(100);
  });

  it("spends nothing on a negative budget", () => {
    expect(spendCheapestFirst(-5, { mail: 1, talk: 5 }, counties)).toEqual({
      mail: { total: 0, rows: [] },
      doors: { total: 0, rows: [] },
      left: 0,
    });
  });
});
