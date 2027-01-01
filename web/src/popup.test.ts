import { describe, expect, it } from "vitest";

import { dropBelowPanel, measureCard, placeName, resultCard } from "./popup";

describe("placeName", () => {
  it("tells a city from the county that shares its name", () => {
    // Census codes of 510 and up are independent cities. In Maryland, Missouri
    // and Virginia some share a name with a county, so both get a full name.
    expect(placeName("29510", "St. Louis")).toBe("St. Louis City");
    expect(placeName("29189", "St. Louis")).toBe("St. Louis County");
    expect(placeName("51036", "Charles City")).toBe("Charles City County");
    expect(placeName("32510", "Carson City")).toBe("Carson City");
    // Elsewhere the name stands: Louisiana has parishes, not counties.
    expect(placeName("22071", "Orleans")).toBe("Orleans");
  });
});

describe("resultCard", () => {
  const metrics = {
    dem_votes: 480,
    rep_votes: 520,
    other_votes: 10,
    total_votes: 1010,
    dem_share_2p: 0.48,
    swing_dem_2p: -0.05,
    swing_lisa_quadrant: null,
    acs_vintage: 2023,
    total_population: 2500,
    median_age: 40.1,
    pct_65_plus: 0.2,
    median_hh_income: 61000,
    median_home_value: null,
    pct_owner_occupied: 0.7,
    pct_bachelors_plus: 0.25,
  };

  it("gives the result and the change in the same points", () => {
    // Derivation: 48 to 52 is a margin of R +4. A share that fell 5 points
    // moved the margin 10, from D +6 to R +4, so the change must read 10.
    // It used to read "R +5.0" beside "R +4.0", two different units.
    const card = resultCard("Ray County", metrics);
    expect(card).toContain("<strong>Ray County</strong>");
    expect(card).toContain("R +4.0");
    expect(card).toContain("10.0 points toward Republicans");
  });

  it("shows a dash when there is nothing to compare with", () => {
    expect(resultCard("Ray County", { ...metrics, swing_dem_2p: null })).toContain(
      "<tr><td>Moved since last election</td><td>–</td></tr>",
    );
  });
});

describe("measureCard", () => {
  const measure = {
    id: "ks_abortion_2022",
    label: "Kansas: Abortion rights (Aug 2022)",
    scope: "20",
    baseline_year: 2020,
    issue_label: "pro-choice",
  };

  it("answers with the vote on the measure, not the presidential result", () => {
    // Allen County, Kansas: 27.1% Democratic in 2020, 22.7 points ahead of
    // that on the measure, so 27.1 + 22.7 = 49.8% voted pro-choice.
    const card = measureCard("Allen", measure, {
      no_share: 0.498,
      partisan_share: 0.271,
      dissonance: 0.227,
    });
    expect(card).toContain("Kansas: Abortion rights (Aug 2022)");
    expect(card).toContain("<tr><td>Voted pro-choice</td><td><b>49.8%</b></td></tr>");
    expect(card).toContain("<tr><td>Voted Democratic in 2020</td><td>27.1%</td></tr>");
    expect(card).toContain("<tr><td>Ran ahead of its party by</td><td>22.7 points</td></tr>");
  });

  it("says behind when the issue trailed the party", () => {
    const card = measureCard("X", measure, {
      no_share: 0.4,
      partisan_share: 0.45,
      dissonance: -0.05,
    });
    expect(card).toContain("<tr><td>Ran behind its party by</td><td>5.0 points</td></tr>");
  });

  it("says a county outside the measure did not vote on it", () => {
    expect(measureCard("Clay County", measure, undefined)).toContain("Did not vote on this one.");
  });
});

describe("dropBelowPanel", () => {
  it("moves the map down just enough to clear the panel", () => {
    // Derivation: the panel ends at 228. A card 330 tall with a 10 gap above it
    // points at 228 + 10 + 330 = 568. The county is at 400, so the map moves 168.
    expect(dropBelowPanel({ top: 70, height: 330 }, 400, 228)).toBe(168);
    // A card that already starts below the panel stays where it is.
    expect(dropBelowPanel({ top: 300, height: 330 }, 290, 228)).toBe(0);
  });
});
