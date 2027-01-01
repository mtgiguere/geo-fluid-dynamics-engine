import { expect, test, type Page } from "@playwright/test";

// One smoke test per public static page, against the production build at
// the real deployment base path. Integration only (the Frontend Line): the
// numbers on these pages are tested in Python (geofluid.report and the
// golden tests) and in Vitest (calc.js, waves.js). What only a browser can
// prove is that each page loads where it is deployed, finds its data, runs
// its script and draws, with nothing failing along the way.

/** Every page error, console error and HTTP >= 400 response, with its URL. */
function collectErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`);
  });
  return errors;
}

test("demo: all 105 Kansas counties are drawn, console clean", async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto("./demo.html");

  await expect(page.locator("path.county")).toHaveCount(105);
  expect(errors).toEqual([]);
});

test("forecast: 115 Missouri counties are drawn and the measure switcher recolours them", async ({
  page,
}) => {
  const errors = collectErrors(page);
  await page.goto("./forecast.html");

  // Missouri's 114 counties plus St. Louis city; Kansas City reports
  // separately in the predictions but has no polygon of its own.
  await expect(page.locator("path.county")).toHaveCount(115);
  // Adair is 0.489 on Amendment 3 and 0.347 on Amendment 8: switching
  // measure must change its colour, which proves the embedded data and the
  // page script are wired together.
  // The map sits inside the folded original forecast.
  await page.locator("#original > summary").click();
  const adair = page.locator('path.county[data-fips="29001"]');
  const before = await adair.getAttribute("fill");
  await page.locator("#measure").selectOption("mo_20261103_amendment_8");
  await expect(adair).not.toHaveAttribute("fill", before ?? "");
  expect(errors).toEqual([]);
});

test("blueprint: all eight research figures decode, console clean", async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto("./blueprint.html");

  const figures = page.locator("img");
  await expect(figures).toHaveCount(8);
  // Embedded as data URIs from the executed notebooks; a figure that fails
  // to decode has naturalWidth 0.
  const widths = await figures.evaluateAll((imgs) =>
    imgs.map((i) => (i as HTMLImageElement).naturalWidth),
  );
  expect(widths.filter((w) => w === 0)).toEqual([]);
  expect(errors).toEqual([]);
});

test("waves: the player fetches its data at the deploy path and draws every county", async ({
  page,
}) => {
  const errors = collectErrors(page);
  await page.goto("./waves.html");

  // data/waves.json is fetched at runtime by a relative URL: the exact kind
  // of path a wrong base path breaks (Bug #8). 3,108 counties and 7 topics
  // are what scripts/build_wave_player.py writes.
  await expect(page.locator("#map > path")).toHaveCount(3108, { timeout: 30_000 });
  await expect(page.locator("#topic option")).toHaveCount(7);
  expect(errors).toEqual([]);
});

test("mexico: every municipality is drawn and the layer switch recolours them", async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto("./mexico.html");

  // data/mexico.json is fetched at runtime; 2,475 municipalities are what
  // scripts/build_mexico.py writes.
  await expect(page.locator("path.place")).toHaveCount(2475, { timeout: 30_000 });
  // San Pedro Garza Garcia is the largest gap on the map and 16 of 100 in
  // 2018, so the two layers must paint it differently.
  const place = page.locator('path.place[data-id="19019"]');
  const before = await place.getAttribute("fill");
  await page.locator('[data-layer="2"]').click();
  await expect(place).not.toHaveAttribute("fill", before ?? "");
  expect(errors).toEqual([]);
});

test("money: opens from the live map and the budget box moves the dollars", async ({ page }) => {
  // The numbers are checked against the locked plan in Python
  // (tests/unit/test_money_page.py). Here: the link works under the real
  // base path, and typing a budget reaches the lists.
  await page.route(/events\.mapbox\.com/, (route) => route.fulfill({ status: 204, body: "" }));
  const errors = collectErrors(page);
  await page.goto("./");
  // The first link is the pitch; it has to look like the other buttons.
  const amber = await page.locator("#demo-link").evaluate((a) => getComputedStyle(a).backgroundColor);
  await expect(page.locator("#money-link")).toHaveCSS("background-color", amber);
  await page.locator("#money-link").click();
  await expect(page).toHaveURL(/\/geo-fluid-dynamics-engine\/money\.html$/);

  // At the starting prices $250,000 is all mail; doors join once every county
  // in play has been mailed.
  await expect(page.locator("#mail-list li").first()).toContainText("St. Charles");
  await expect(page.locator("#doors-total")).toHaveText("$0");
  await page.locator("#budget").fill("1000000");
  await expect(page.locator("#doors-list li").first()).toContainText("St. Charles");
  // More money than one round of everything needs: the page says so.
  await page.locator("#budget").fill("5000000");
  await expect(page.locator("#left")).toContainText("to spare");
  // Clearing a price box keeps the last price instead of calling mail free.
  const mail = await page.locator("#price-mail").textContent();
  await page.locator("#mail").fill("");
  await expect(page.locator("#price-mail")).toHaveText(mail ?? "");
  const before = await page.locator("#price-persuade").textContent();
  await page.locator("#talk").fill("8");
  await expect(page.locator("#price-persuade")).not.toHaveText(before ?? "");
  expect(errors).toEqual([]);
});

test("money: nothing runs off the side of a phone", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 624 });
  await page.goto("./money.html");

  const extra = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(extra).toBeLessThanOrEqual(0);
});

test("waves: only states with data for the topic are offered", async ({ page }) => {
  await page.goto("./waves.html");
  const states = page.locator("#state option");
  await expect(states.filter({ hasText: "California" }).first()).toBeAttached({ timeout: 30_000 });
  // The solar file has no Missouri installs; Missouri has donors on other topics.
  await expect(states.filter({ hasText: "Missouri" })).toHaveCount(0);
  await page.locator("#topic").selectOption("1");
  await expect(states.filter({ hasText: "Missouri" })).toHaveCount(1);
});

// WCAG AA: text needs 4.5:1 against its background, 3:1 when it is large
// (24px, or 18.66px bold). Only a browser knows which background text lands on.
for (const name of ["money", "demo", "forecast", "blueprint", "waves", "mexico"]) {
  test(`${name}: every line of text is readable against its background`, async ({ page }) => {
    await page.goto(`./${name}.html`);
    await page.waitForLoadState("networkidle");
    const faint = await page.evaluate(() => {
      const parse = (css: string) => (css.match(/[\d.]+/g) ?? []).map(Number);
      const light = (rgb: number[]) => {
        const [r, g, b] = rgb.slice(0, 3).map((v) => {
          const c = v / 255;
          return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
      };
      const over = (top: number[], under: number[]) =>
        [0, 1, 2].map((i) => top[i]! * (top[3] ?? 1) + under[i]! * (1 - (top[3] ?? 1)));
      const backdrop = (el: Element | null): number[] => {
        if (!el) return [255, 255, 255];
        const own = parse(getComputedStyle(el).backgroundColor);
        return (own[3] ?? 1) === 1 ? own : over(own, backdrop(el.parentElement));
      };
      const found = new Set<string>();
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const text = walker.currentNode.textContent!.trim();
        const el = walker.currentNode.parentElement!;
        if (!text || el.closest("svg, script, style") || !el.checkVisibility()) continue;
        const style = getComputedStyle(el);
        const size = parseFloat(style.fontSize);
        const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
        const back = backdrop(el);
        const [hi, lo] = [light(over(parse(style.color), back)), light(back)].sort((a, b) => b - a);
        const ratio = (hi! + 0.05) / (lo! + 0.05);
        if (ratio < (large ? 3 : 4.5))
          found.add(`${ratio.toFixed(2)} ${style.color} on ${back.join(",")}: ${text.slice(0, 40)}`);
      }
      return [...found];
    });
    expect(faint).toEqual([]);
  });
}
