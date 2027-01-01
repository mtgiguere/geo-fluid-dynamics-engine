import { expect, test } from "@playwright/test";

// Golden-path E2E: the production build, served at the real deployment
// sub-path, in a real browser, mocking nothing. Each test covers the most
// important thing a user does. If these pass, the deployed app works; if
// the base path, the data files, the token wiring, or the render pipeline
// break, they fail here — before any human opens the URL.

test.beforeEach(async ({ page }) => {
  // Stub Mapbox telemetry. events.mapbox.com 403s from CI runners (and the
  // GL library then logs minified errors), flooding the console with noise
  // that has nothing to do with OUR app's health. Fulfilling with 204 keeps
  // the clean-console assertion strict about everything that matters while
  // removing a third-party analytics endpoint from the deploy gate.
  await page.route(/events\.mapbox\.com/, (route) => route.fulfill({ status: 204, body: "" }));
});

test("map renders every county at the deployed base path, console clean", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  // Console "Failed to load resource" messages omit the URL, which cost two
  // blind debugging rounds (the real culprit was a Mapbox token missing the
  // TILES:READ scope — 403 on api.mapbox.com/v4 only). Capture every >=400
  // response WITH its URL so the assertion diff names the failing resource.
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`);
  });

  await page.goto("./");

  // 3,112 is the master panel's county count — a number, not a vibe.
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });
  await expect(page.locator("#status")).toContainText("3,112");
  await expect(page.locator("#map canvas")).toBeVisible();
  expect(errors).toEqual([]);
});

test("clicking a county opens its data popup", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });
  await page.waitForTimeout(3_000); // let tiles paint before clicking

  // Viewport center at this map center/zoom lands in the central plains —
  // any county works; the assertion is on the popup contract, not the county.
  await page.mouse.click(640, 400);

  const popup = page.locator(".mapboxgl-popup");
  await expect(popup).toBeVisible({ timeout: 15_000 });
  await expect(popup).toContainText("Two-party result");
  await expect(popup).toContainText("Bachelor's or higher");

  // The card opens in full view, not half hidden under the control panel.
  const panelBottom = await page
    .locator("#bar")
    .evaluate((bar) => bar.getBoundingClientRect().bottom);
  await expect.poll(async () => (await popup.boundingBox())!.y).toBeGreaterThanOrEqual(panelBottom);
});

test("metric switcher recolors the map and relabels the legend", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });

  // Every view carries an always-visible explainer line — the default
  // "Who won" must say what gray means, not just show color labels.
  await expect(page.locator("#legend")).toContainText("Gray = no county-level data");

  await page.locator("#metric").selectOption("swing_dem_2p");
  await expect(page.locator("#legend-left")).toHaveText("Swung Republican");
  await expect(page.locator("#legend")).toContainText("not who won"); // swing explainer

  await page.locator("#metric").selectOption("median_hh_income");
  await expect(page.locator("#legend-left")).toHaveText("$40k");
  await expect(page.locator("#legend-right")).toHaveText("$120k+");

  // The categorical wave-anchors layer: labeled chips plus the
  // plain-language caption (the Chicago-misreading lesson).
  await page.locator("#metric").selectOption("swing_lisa_quadrant");
  await expect(page.locator("#legend")).toContainText("Swung R together");
  await expect(page.locator("#legend")).toContainText("not partisan lean");
});

test("scoping to a state focuses the map and recounts the storyline", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });
  await page.waitForTimeout(2_000);

  // Nationwide, the storyline counts thousands of counties.
  const national = await page.locator("#storyline").textContent();
  expect(national).toMatch(/[0-9],[0-9]{3}/); // a comma-grouped thousands count

  // Scope to Kansas (105 counties): the storyline must recount to a small
  // number, proving the scope filters the data, not just the camera.
  await page.locator("#scope").selectOption("20");
  await expect
    .poll(async () => page.locator("#storyline").textContent())
    .not.toEqual(national);
  const kansas = await page.locator("#storyline").textContent();
  expect(kansas).not.toMatch(/[0-9],[0-9]{3}/); // no thousands — Kansas is 105
  // The status recounts to the scope too (105 KS counties, not national 3,112).
  await expect(page.locator("#status")).toContainText("105 counties");

  // The cross-border metro preset exists and is selectable.
  await expect(page.locator("#scope option", { hasText: "St. Louis" })).toHaveCount(1);
});

test("selecting the Kansas ballot measure shows dissonance, scoped and captioned", async ({
  page,
}) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });
  await page.waitForTimeout(2_000);

  await page.locator("#metric").selectOption("measure:ks_abortion_2022");

  // Auto-scopes to Kansas (105 counties), explains the comparison, and the
  // storyline states the False-Bastion count; the year slider is disabled
  // because a ballot measure is a single fixed point in time.
  await expect(page.locator("#status")).toContainText("105 counties", { timeout: 15_000 });
  await expect(page.locator("#legend")).toContainText("False Bastion");
  await expect(page.locator("#legend")).toContainText("year slider does not apply");
  await expect(page.locator("#storyline")).toContainText("leaned more pro-choice");
  await expect(page.locator("#year")).toBeDisabled();

  // Switching back to a per-year metric re-enables the year controls.
  await page.locator("#metric").selectOption("dem_share_2p");
  await expect(page.locator("#year")).toBeEnabled();
});

test("play button runs the elections like a movie with a narrated storyline", async ({
  page,
}) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });

  // Default view ends at 2024, so play restarts from 2000 and rolls forward.
  await page.locator("#play").click();
  await expect(page.locator("#year-label")).toHaveText("2000");
  await expect(page.locator("#play")).toHaveText("⏸ Pause");
  await expect(page.locator("#year-label")).toHaveText("2008", { timeout: 15_000 });
  await expect(page.locator("#storyline")).toContainText("counties");

  // Pausing stops the clock.
  await page.locator("#play").click();
  await expect(page.locator("#play")).toHaveText("▶ Play");
  const frozen = await page.locator("#year-label").textContent();
  await page.waitForTimeout(2_000);
  await expect(page.locator("#year-label")).toHaveText(frozen!);
});

test("year slider scrubs to another election", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });

  await page.locator("#year").fill("0");

  await expect(page.locator("#year-label")).toHaveText("2000");
  await expect(page.locator("#status")).toContainText("2000", { timeout: 15_000 });
});

test("the Demo button opens the public prescriptive demo page", async ({ page }) => {
  // The demo is a self-contained static page in the deployed site — PUBLIC
  // (no login, unlike a private artifact) and dependency-free (inline SVG/CSS/
  // JS, zero runtime fetches). This verifies the button links into it and the
  // page renders its real content at the deployment base path, console clean.
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`);
  });

  await page.goto("./");
  // The button resolves to demo.html under the real sub-path, not the domain
  // root (the Bug #8 lesson) — assert the resolved href, then follow it.
  const demo = page.locator("#demo-link");
  await expect(demo).toHaveText(/art of the possible/i);
  await expect(demo).toHaveAttribute("href", /(^|\/)demo\.html$/);
  await demo.click();

  await expect(page).toHaveURL(/\/geo-fluid-dynamics-engine\/demo\.html$/);
  await expect(page.getByRole("heading", { name: /Tell me where to drive/ })).toBeVisible();
  // The prescriptive payoff is real data through the tested engine: the ranked
  // itinerary names actual nearby Kansas targets and the inline map renders.
  // (Scope to the itinerary list — the county name also appears in an invisible
  // SVG <title> tooltip earlier in the DOM.)
  await expect(page.locator("ol.itin")).toContainText("Osage County");
  await expect(page.locator("svg.map path.county").first()).toBeVisible();
  // The back-link returns to the live map.
  await expect(page.locator("a.backlink").first()).toHaveAttribute("href", "./");
  expect(errors).toEqual([]);
});

test("the Receipt button opens the public pre-registration page", async ({ page }) => {
  // The November receipt is the public face of the 2026 pre-registration: a
  // self-contained static page (inline SVG/CSS/JS, zero runtime fetches) built
  // from the prediction files. Integration only: the button links into it at
  // the deployment base path, the measure switcher and the Missouri map render,
  // console clean. The numbers themselves are the tested library's business.
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`);
  });

  await page.goto("./");
  const link = page.locator("#forecast-link");
  await expect(link).toHaveText(/November receipt/i);
  await expect(link).toHaveAttribute("href", /(^|\/)forecast\.html$/);
  await link.click();

  await expect(page).toHaveURL(/\/geo-fluid-dynamics-engine\/forecast\.html$/);
  await expect(page.getByRole("heading", { name: /before Missouri voted/ })).toBeVisible();
  // Five Missouri measures in the switcher; the map renders a county for each
  // of the 115 county polygons (Kansas City reports separately, no polygon).
  await expect(page.locator("#measure option")).toHaveCount(5);
  await expect(page.locator("svg.map path.county")).toHaveCount(115);
  // The original forecast is folded under the result; open it to reach the map.
  await page.locator("#original > summary").click();
  // Switching the measure recolors without error and the readout responds to hover.
  await page.selectOption("#measure", "mo_20261103_amendment_8");
  await page.locator('svg.map path.county[data-fips="29019"]').hover();
  await expect(page.locator("#readout")).toContainText("Boone County");
  // The worked plan renders from the public record file, and the budget box
  // hands over to the money page, the one place that spends a budget.
  await expect(page.locator("table.plan", { hasText: "Votes per point" }).first()).toContainText(
    "St. Charles",
  );
  await expect(page.locator("#calc a")).toHaveAttribute("href", "money.html");
  await expect(page.locator("a.backlink").first()).toHaveAttribute("href", "./");
  expect(errors).toEqual([]);
});

test("the Blueprint button opens the public deep-dive page", async ({ page }) => {
  // The blueprint is the companion to the receipt: the whole research arc with
  // the notebooks' own figures embedded inline. Integration only: the link
  // resolves at the base path, the figures and the module cards render, the
  // registration date is shown, console clean.
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`);
  });

  await page.goto("./");
  const link = page.locator("#blueprint-link");
  await expect(link).toHaveText(/blueprint/i);
  await expect(link).toHaveAttribute("href", /(^|\/)blueprint\.html$/);
  await link.click();

  await expect(page).toHaveURL(/\/geo-fluid-dynamics-engine\/blueprint\.html$/);
  await expect(page.getByRole("heading", { name: /the way forests do/ })).toBeVisible();
  await expect(page.locator("figure img")).toHaveCount(8);
  await expect(page.locator(".mod")).toHaveCount(5);
  await expect(page.locator("section.locked")).toContainText(/Registered 20\d\d-\d\d-\d\d/);
  await expect(page.locator("a.backlink").first()).toHaveAttribute("href", "./");
  expect(errors).toEqual([]);
});

test("the Mexico button opens the portability page", async ({ page }) => {
  // Integration only: the link resolves at the base path and the page draws
  // its map. What the map says is pages.spec.ts's and the library's business.
  await page.goto("./");
  const link = page.locator("#mexico-link");
  await expect(link).toHaveText(/Mexico/);
  await expect(link).toHaveAttribute("href", /(^|\/)mexico\.html$/);
  await link.click();

  await expect(page).toHaveURL(/\/geo-fluid-dynamics-engine\/mexico\.html$/);
  await expect(page.locator("path.place").first()).toBeAttached();
  await expect(page.locator("a.backlink").first()).toHaveAttribute("href", "./");
});

test("the wave player opens from the map and leads back", async ({ page }) => {
  // Integration only: the link resolves at the base path, the player draws,
  // and a visitor can return to the map.
  await page.goto("./");
  const link = page.locator("#waves-link");
  await expect(link).toHaveAttribute("href", /(^|\/)waves\.html$/);
  await link.click();

  await expect(page).toHaveURL(/\/geo-fluid-dynamics-engine\/waves\.html$/);
  await expect(page.locator("#map > path").first()).toBeAttached({ timeout: 30_000 });
  await expect(page.locator("a.backlink").first()).toHaveAttribute("href", "./");
});

test("the Receipt button says the vote has been graded", async ({ page }) => {
  // The result is in, so the way in must not still read as a forecast.
  await page.goto("./");
  await expect(page.locator("#forecast-link")).toHaveAttribute("title", /7 of 7 winners/);
});

test("every way in fits on a laptop screen", async ({ page }) => {
  // A button past the edge is a page nobody finds. Derivation: in one row the
  // controls are wider than 1280 px, so they must wrap to fit; each link's
  // right edge must then be inside the window. On a phone the links moved
  // behind the Explore button (2026-12-17), which phone.spec.ts checks.
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("./");
  const links = page.locator("#controls a");
  await expect(links).toHaveCount(6);
  const edges = await links.evaluateAll((all) => all.map((a) => a.getBoundingClientRect().right));
  expect(Math.max(...edges)).toBeLessThanOrEqual(1280);
});

test("on a ballot measure, a county answers with its vote on that measure", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });
  await page.locator("#metric").selectOption("measure:ks_abortion_2022");
  await expect(page.locator("#storyline")).toContainText("leaned more pro-choice");
  // The vote was in 2022: the slider's year has nothing to do with it.
  await expect(page.locator("#status")).toHaveText("105 counties");
  await page.waitForTimeout(3_000); // the camera flies to Kansas, then tiles paint

  await page.mouse.click(640, 480);

  const popup = page.locator(".mapboxgl-popup");
  await expect(popup).toContainText("Voted pro-choice");
  await expect(popup).not.toContainText("Two-party result");

  // Back on a yearly view, the card from the measure is brought up to date.
  await page.locator("#metric").selectOption("dem_share_2p");
  await expect(popup).toContainText("Two-party result");
});

test("a slow answer for an old choice never overwrites the newer one", async ({ page }) => {
  // 2000 is held back until after the reader has returned to 2024.
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route(/metrics_2000\.json/, async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("2024", { timeout: 30_000 });

  const asked = page.waitForRequest(/metrics_2000\.json/);
  await page.locator("#year").fill("0");
  await asked;
  await page.locator("#year").fill("6");
  const arrived = page.waitForResponse(/metrics_2000\.json/);
  release();
  await (await arrived).finished();
  await page.waitForTimeout(1_000); // time for a late answer to do its damage

  await expect(page.locator("#year-label")).toHaveText("2024");
});
