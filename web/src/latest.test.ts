import { describe, expect, it } from "vitest";

import { latestOnly } from "./latest";

describe("latestOnly", () => {
  it("lets only the newest request act on its answer", () => {
    // Two requests go out, the first is slow. When its answer finally lands,
    // the reader has already moved on, so it must not be drawn.
    const begin = latestOnly();
    const first = begin();
    expect(first()).toBe(true);
    const second = begin();
    expect(first()).toBe(false);
    expect(second()).toBe(true);
  });
});
