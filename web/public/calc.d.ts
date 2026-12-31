/** What one contact costs: mail per voter, talk per conversation at the door. */
export interface ContactCost {
  mail: number;
  talk: number;
}

export function votePrices(cost: ContactCost): { mail: number; persuade: number; turnout: number };

export function readPrice(text: string, last: number): number;

export interface Spend {
  total: number;
  rows: { name: string; dollars: number }[];
}

export function spendCheapestFirst(
  budget: number | string,
  cost: ContactCost,
  counties: [string, number][],
): { mail: Spend; doors: Spend; left: number };
