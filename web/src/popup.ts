// What a tapped county says: names, numbers and the card's HTML. Pure and
// tested here (popup.test.ts); main.ts only puts the card on the map.

import type { Measure, MeasureCounty } from "./measure";
import type { Metrics } from "./metrics";

// States where an independent city and a county share a name.
const CITY_AND_COUNTY_STATES = ["24", "29", "51"];

export function placeName(fips: string, name: string): string {
  const independentCity = Number(fips.slice(2)) >= 510;
  if (independentCity) return name.endsWith("City") ? name : `${name} City`;
  return CITY_AND_COUNTY_STATES.includes(fips.slice(0, 2)) ? `${name} County` : name;
}

const pct = (v: number | null): string => (v == null ? "–" : `${(v * 100).toFixed(1)}%`);
const num = (v: number | null): string => (v == null ? "–" : v.toLocaleString("en-US"));
const usd = (v: number | null): string => (v == null ? "–" : `$${num(v)}`);

// How far down to move the map so a card opens in full view, not half hidden
// under the control panel. The card hangs above its county, so the county has
// to sit one card's height (and a small gap) below the panel's edge.
const GAP = 10;
export function dropBelowPanel(
  card: { top: number; height: number },
  countyY: number,
  panelBottom: number,
): number {
  if (card.top >= panelBottom) return 0;
  return panelBottom + GAP + card.height - countyY;
}

// Everything about who won is in points of MARGIN: 52 to 48 is 4 points, and
// a share that moves 1 point moves the margin 2.
function lean(demShare: number): string {
  const margin = (demShare - 0.5) * 200;
  return margin >= 0 ? `D +${margin.toFixed(1)}` : `R +${(-margin).toFixed(1)}`;
}

function movement(swing: number | null): string {
  if (swing == null) return "–";
  const party = swing >= 0 ? "Democrats" : "Republicans";
  return `${Math.abs(swing * 200).toFixed(1)} points toward ${party}`;
}

const NEIGHBORS: Record<string, string> = {
  "high-high": "Moved toward Democrats together",
  "low-low": "Moved toward Republicans together",
  "high-low": "Toward Democrats, neighbors toward Republicans",
  "low-high": "Toward Republicans, neighbors toward Democrats",
};

const row = (label: string, value: string): string => `<tr><td>${label}</td><td>${value}</td></tr>`;

export function resultCard(place: string, m: Metrics): string {
  const quadrant = m.swing_lisa_quadrant;
  return `<strong>${place}</strong><table>${[
    row("Two-party result", `<b>${lean(m.dem_share_2p)}</b>`),
    row("Moved since last election", movement(m.swing_dem_2p)),
    row("With its neighbors", quadrant == null ? "–" : (NEIGHBORS[quadrant] ?? quadrant)),
    row("Total votes", num(m.total_votes)),
    row("Population", num(m.total_population)),
    row("Median age", num(m.median_age)),
    row("65 and over", pct(m.pct_65_plus)),
    row("Median income", usd(m.median_hh_income)),
    row("Median home value", usd(m.median_home_value)),
    row("Owner-occupied", pct(m.pct_owner_occupied)),
    row("Bachelor's or higher", pct(m.pct_bachelors_plus)),
  ].join("")}</table><small>Demographics: ACS 5-year ${m.acs_vintage}</small>`;
}

// The share for the issue's side is the party share plus the gap: which of yes
// or no that was differs by state, and the overlay has already settled it.
export function measureCard(place: string, measure: Measure, c: MeasureCounty | undefined): string {
  const title = `<strong>${place}</strong><br/>${measure.label}`;
  if (!c || c.partisan_share == null || c.dissonance == null) {
    return `${title}<br/><small>Did not vote on this one.</small>`;
  }
  return `${title}<table>${[
    row(`Voted ${measure.issue_label}`, `<b>${pct(c.partisan_share + c.dissonance)}</b>`),
    row(`Voted Democratic in ${measure.baseline_year}`, pct(c.partisan_share)),
    row(
      `Ran ${c.dissonance >= 0 ? "ahead of" : "behind"} its party by`,
      `${Math.abs(c.dissonance * 100).toFixed(1)} points`,
    ),
  ].join("")}</table>`;
}
