export interface Plan {
  persuasion_share: number;
  turnout_share: number;
  persuade: [string, number][];
  turnout: [string, number][];
}
export interface Bucket {
  total: number;
  rows: { name: string; dollars: number }[];
}
export function allocate(
  budget: number,
  costPerVote: number,
  plan: Plan,
): { votes: number; persuasion: Bucket; turnout: Bucket };

/** What one contact costs: mail per voter, talk per conversation at the door. */
export interface ContactCost {
  mail: number;
  talk: number;
}

export function votePrices(cost: ContactCost): { mail: number; persuade: number; turnout: number };

export interface Spend {
  total: number;
  rows: { name: string; dollars: number }[];
}

export function spendCheapestFirst(
  budget: number | string,
  cost: ContactCost,
  counties: [string, number][],
): { mail: Spend; doors: Spend; left: number };
