// The wave player's frame logic (public/waves.js): which colour each county
// is at a given frame. Pure logic, so it is tested here, not left inline on
// the page (rule 7). The Python side (geofluid.map.waves) ships one string
// per county, one character per frame: "0"-"9" = 0-90% of the county's own
// final total so far, "A" = all of it.
import { describe, expect, it } from "vitest";

import {
  EMPTY,
  FULL,
  EARLY,
  LATE,
  MID,
  arrivalColor,
  crossFrame,
  frameDelay,
  isFront,
  levelAt,
  levelColor,
  markCurve,
  openingFrame,
  statesWithData,
  tally,
  zoomBox,
} from "../public/waves.js";

describe("levelAt", () => {
  it("reads the county's level at a frame from its string", () => {
    // Derivation: "114A" is 10%, 10%, 40%, 100% -> 1, 1, 4, 10.
    expect([0, 1, 2, 3].map((f) => levelAt("114A", f))).toEqual([1, 1, 4, 10]);
  });
});

describe("levelColor", () => {
  it("runs from EMPTY (nothing yet) to FULL (all of it), evenly by channel", () => {
    // Derivation: EMPTY #ece8df = (236, 232, 223), FULL #0b5563 = (11, 85, 99).
    // Level 5 is halfway: (123.5, 158.5, 161) -> rounded (124, 159, 161) = #7c9fa1.
    expect(EMPTY).toBe("#ece8df");
    expect(FULL).toBe("#0b5563");
    expect(levelColor(0)).toBe(EMPTY);
    expect(levelColor(10)).toBe(FULL);
    expect(levelColor(5)).toBe("#7c9fa1");
  });
});

describe("isFront", () => {
  it("flags the frame a county crosses the topic's mark (the take-off rule)", () => {
    // Derivation: "0247A" is 0, 20, 40, 70, 100%. Mark 5 (50%): crossed at
    // frame 3 only. Mark 2 (20%): crossed at frame 1 only.
    expect([0, 1, 2, 3, 4].map((f) => isFront("0247A", f, 5))).toEqual([false, false, false, true, false]);
    expect([0, 1, 2, 3, 4].map((f) => isFront("0247A", f, 2))).toEqual([false, true, false, false, false]);
  });

  it("flags frame 0 when a county is already past the mark (arrived at once)", () => {
    // Derivation: "6AAA": 60% in the first frame, nothing before it to cross from.
    expect(isFront("6AAA", 0, 5)).toBe(true);
  });
});

describe("markCurve", () => {
  it("gives, per frame, the share of counties at or past the mark (an S-curve for a wave, a cliff for a broadcast)", () => {
    // Derivation: three counties, three frames, mark 5 (50%).
    //   "05A": 0, 50, 100%   -> at or past the mark at frames 1, 2
    //   "16A": 10, 60, 100%  -> frames 1, 2
    //   "AAA": 100% from the start -> frames 0, 1, 2
    // Frame 0: 1 of 3; frames 1 and 2: 3 of 3. At mark 1 (10%), "16A" is
    // past it from frame 0 too: 2 of 3, then 3 of 3.
    expect(markCurve(["05A", "16A", "AAA"], 5)).toEqual([1 / 3, 1, 1]);
    expect(markCurve(["05A", "16A", "AAA"], 1)).toEqual([2 / 3, 1, 1]);
  });
});

describe("zoomBox", () => {
  it("frames a state: the box around its counties, padded on each side", () => {
    // Derivation: counties at (0,0,10,10) and (20,5,10,10) span x 0-30,
    // y 0-15 -> 30 x 15. Padding 10% of each side: 3 left and right,
    // 1.5 top and bottom -> x -3, y -1.5, width 36, height 18.
    const box = zoomBox(
      [
        { x: 0, y: 0, width: 10, height: 10 },
        { x: 20, y: 5, width: 10, height: 10 },
      ],
      0.1,
    );
    expect(box).toEqual({ x: -3, y: -1.5, width: 36, height: 18 });
  });
});

describe("tally", () => {
  it("counts in-state hand-offs so far against the number chance alone would draw", () => {
    // Derivation (the A - B - C line of geofluid.map.waves' tests): crossings at
    // frames 1, 2, 3; hand-offs A->B (frame 2) and B->C (frame 3); chance 1.0
    // into B and 0.5 into C. By frame 2: 1 real, 1.0 by chance. By frame 3:
    // 2 real, 1.5 by chance. A hand-off from another state ("20001" -> C) is
    // drawn but not counted: chance only shuffles within a state.
    const topic = {
      mark: 5,
      series: { "29001": "0555", "29003": "0055", "29005": "0005" },
      handoffs: [
        ["29001", "29003", 2],
        ["29003", "29005", 3],
        ["20001", "29005", 3],
      ] as [string, string, number][],
      chance: { "29003": 1.0, "29005": 0.5 },
    };
    const all = () => true;
    expect(tally(topic, 2, all)).toEqual({ real: 1, chance: 1.0 });
    expect(tally(topic, 3, all)).toEqual({ real: 2, chance: 1.5 });
  });
});

describe("frameDelay", () => {
  it("spreads a whole run over about 9 s (16 s zoomed in), within 60-250 ms (450 zoomed) a frame, then divides by speed", () => {
    // Derivation: 57 weekly frames, whole country: 9000 / 57 = 157.9 ms, inside
    // 60-250 -> 157.9 at 1x, 315.8 at 0.5x (half speed = twice as long).
    // 104 solar quarters zoomed in: 16000 / 104 = 153.8 ms. 20 frames, whole
    // country: 9000 / 20 = 450 -> capped at 250. 400 frames: 22.5 -> floor 60.
    expect(frameDelay(57, false, 1)).toBeCloseTo(157.89, 2);
    expect(frameDelay(57, false, 0.5)).toBeCloseTo(315.79, 2);
    expect(frameDelay(104, true, 1)).toBeCloseTo(153.85, 2);
    expect(frameDelay(20, false, 1)).toBe(250);
    expect(frameDelay(400, false, 1)).toBe(60);
  });
});

describe("crossFrame", () => {
  it("gives the frame a county first reaches the mark, or null if it never does", () => {
    // Derivation: "0247A" is 0, 20, 40, 70, 100% -> first at or past 50% at
    // frame 3; past 20% at frame 1. "0124" never reaches 50%.
    expect(crossFrame("0247A", 5)).toBe(3);
    expect(crossFrame("0247A", 2)).toBe(1);
    expect(crossFrame("0124", 5)).toBeNull();
  });
});

describe("arrivalColor", () => {
  it("runs EARLY (dark) -> MID -> LATE (pale) across the earliest-to-latest arrival in view", () => {
    // Derivation: EARLY #24135f = (36, 19, 95), MID #c4407a = (196, 64, 122),
    // LATE #f6e3a1. Arrivals from frame 0 to 4: frame 0 EARLY, 2 MID, 4 LATE.
    // Frame 1 is halfway EARLY -> MID: (116, 41.5, 108.5) -> rounded
    // (116, 42, 109) = #742a6d. With one arrival frame only (lo = hi), EARLY.
    expect([EARLY, MID, LATE]).toEqual(["#24135f", "#c4407a", "#f6e3a1"]);
    expect(arrivalColor(0, 0, 4)).toBe(EARLY);
    expect(arrivalColor(2, 0, 4)).toBe(MID);
    expect(arrivalColor(4, 0, 4)).toBe(LATE);
    expect(arrivalColor(1, 0, 4)).toBe("#742a6d");
    expect(arrivalColor(7, 7, 7)).toBe(EARLY);
  });
});

describe("openingFrame: where the page starts playing", () => {
  it("starts a few frames before the first county crosses, never before the beginning", () => {
    // The curve is the share of counties past the mark. It first leaves zero
    // at frame 5, so with a lead of 2 the show opens on frame 3. When the
    // first crossing is at frame 1 the lead would reach back to -1: open on 0.
    // A curve that never leaves zero has nothing to skip to: open on 0.
    expect(openingFrame([0, 0, 0, 0, 0, 0.1, 0.4], 2)).toBe(3);
    expect(openingFrame([0, 0.2, 0.5], 2)).toBe(0);
    expect(openingFrame([0, 0, 0], 2)).toBe(0);
  });
});

describe("statesWithData", () => {
  it("offers only the states the topic has counties for, by name", () => {
    const states = { "29": "Missouri", "06": "California", "04": "Arizona" };
    expect(statesWithData(states, { "06001": "0A", "04013": "0A", "04019": "00" })).toEqual([
      ["04", "Arizona"],
      ["06", "California"],
    ]);
  });
});
