import { expect, test, type Page } from "@playwright/test";

// The map page on a phone. Integration only (the Frontend Line): how much of
// the screen the map really gets, and whether a thumb can reach everything,
// are facts about the laid-out page that only a browser can report.

// What an iPhone X shows between Safari's bars, measured from a real
// screenshot (2026-12-17): 375 CSS pixels wide, about 624 tall.
const IPHONE_X = { width: 375, height: 624 };

test.use({ viewport: IPHONE_X, hasTouch: true, isMobile: true });

test.beforeEach(async ({ page }) => {
  // Third-party telemetry, stubbed for the reason given in map.spec.ts.
  await page.route(/events\.mapbox\.com/, (route) => route.fulfill({ status: 204, body: "" }));
});

async function openMap(page: Page): Promise<void> {
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("counties", { timeout: 30_000 });
}

/** The share of the window where a finger would land on the map itself. */
async function uncoveredMapShare(page: Page): Promise<number> {
  return page.evaluate(() => {
    const steps = 40;
    let onMap = 0;
    for (let row = 0; row < steps; row++) {
      for (let col = 0; col < steps; col++) {
        const x = ((col + 0.5) / steps) * window.innerWidth;
        const y = ((row + 0.5) / steps) * window.innerHeight;
        if (document.elementFromPoint(x, y)?.closest("#map")) onMap++;
      }
    }
    return onMap / (steps * steps);
  });
}

test("the map gets most of the screen", async ({ page }) => {
  // Derivation: sample a 40 x 40 grid of points and ask what a finger would
  // touch at each. On the real iPhone the old panel covered about 70% of the
  // page (1,140 of 1,597 screenshot pixels), leaving the map about 30%.
  // The new layout's share depends on the font, because a wider one wraps the
  // pitch and the storyline onto a third line each. Measured 2026-12-18:
  // Segoe UI 62.5%, Verdana 57.5%, the Linux CI runner 57.5%. A bar of 60%
  // set on one font failed the deploy gate on the other, so the claim is
  // "clearly more than half": 55%, below the widest font we know of.
  await openMap(page);
  expect(await uncoveredMapShare(page)).toBeGreaterThanOrEqual(0.55);
});

test("Explore opens the other pages, each one big enough for a thumb", async ({ page }) => {
  // A button past the edge is a page nobody finds, and a hidden one is worse.
  // Derivation: after one tap all five links must lie inside the 375 x 624
  // window, each at least 44 pixels tall (Apple's minimum touch target).
  await openMap(page);
  const links = page.locator("#links a");
  await expect(links.first()).toBeHidden();

  await page.locator("#explore").tap();

  await expect(links).toHaveCount(5);
  for (const link of await links.all()) {
    await expect(link).toBeInViewport({ ratio: 1 });
    expect((await link.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  }
  await expect(page.locator("#explore")).toHaveAttribute("aria-expanded", "true");
  await page.locator("#explore").tap();
  await expect(links.first()).toBeHidden();
});

test("tapping a county opens a card at the bottom and leaves the map in view", async ({ page }) => {
  // Derivation: the card must span the map's full width, rest on its bottom
  // edge and take at most half its height, so the county just tapped is not
  // buried by its own answer. The result is the first row, so it shows
  // without scrolling; the rest of the table scrolls inside the card.
  await openMap(page);
  await page.waitForTimeout(3_000); // let the counties paint before tapping
  const map = (await page.locator("#map").boundingBox())!;
  await page.touchscreen.tap(map.x + map.width / 2, map.y + map.height / 2);

  const card = page.locator(".mapboxgl-popup-content");
  await expect(card).toContainText("Two-party result", { timeout: 15_000 });
  const box = (await card.boundingBox())!;
  expect(box.width).toBeCloseTo(map.width, 0);
  expect(box.y + box.height).toBeCloseTo(map.y + map.height, 0);
  expect(box.height).toBeLessThanOrEqual(map.height / 2);
  await expect(card.getByText("Two-party result")).toBeInViewport({ ratio: 1 });
});

test("a county tapped low on the map slides up clear of its card", async ({ page }) => {
  // Derivation: tap just below 55% of the map's height, inside the strip the card is
  // about to cover (its lower 45%). Mapbox keeps writing the tapped point's
  // position, in map pixels, into the popup's inline transform (our style
  // sheet overrides where the card is drawn, not what is written). Once the
  // map has moved, that point must be above the card's top edge.
  await openMap(page);
  await page.locator("#scope").selectOption("20"); // Kansas: counties at every height
  await page.waitForTimeout(3_000);
  const map = (await page.locator("#map").boundingBox())!;
  await page.touchscreen.tap(map.x + map.width / 2, map.y + map.height * 0.55 + 12);

  const card = page.locator(".mapboxgl-popup-content");
  await expect(card).toContainText("Two-party result", { timeout: 15_000 });
  await expect
    .poll(async () => {
      const point = await page
        .locator(".mapboxgl-popup")
        .evaluate((el) => (el as HTMLElement).style.transform);
      const y = Number(/translate\([-\d.]+px, ?([-\d.]+)px\)/.exec(point)![1]);
      const top = (await card.boundingBox())!.y - map.y;
      return top - y;
    })
    .toBeGreaterThan(20);
});

test("choosing another state closes the last county's card", async ({ page }) => {
  // The card no longer points at its county, so one left open over another
  // state's map would read as that state's answer.
  await openMap(page);
  await page.waitForTimeout(3_000);
  const map = (await page.locator("#map").boundingBox())!;
  await page.touchscreen.tap(map.x + map.width / 2, map.y + map.height / 2);
  const card = page.locator(".mapboxgl-popup-content");
  await expect(card).toBeVisible({ timeout: 15_000 });

  await page.locator("#scope").selectOption("20");

  await expect(card).toHaveCount(0);
});

test("turned sideways, the map still gets most of the screen", async ({ page }) => {
  // Derivation: an iPhone X on its side shows about 724 x 325. A 300-pixel
  // column for the controls leaves 424 / 724 = 59% to the map; the bar is
  // set at half. Every control must fit the short side without scrolling.
  await page.setViewportSize({ width: 724, height: 325 });
  await openMap(page);
  expect(await uncoveredMapShare(page)).toBeGreaterThanOrEqual(0.5);
  await expect(page.locator("#storyline")).toBeInViewport({ ratio: 1 });
  await page.locator("#explore").tap();
  for (const link of await page.locator("#links a").all()) {
    await expect(link).toBeInViewport({ ratio: 1 });
  }
  await page.locator("#explore").tap(); // still reachable, not under the sheet
  await expect(page.locator("#links a").first()).toBeHidden();
});
