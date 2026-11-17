import { test } from "node:test";
import assert from "node:assert/strict";
import { US_MODES, MODE_KINDS, paintFor } from "../src/modes.ts";

const json = (cats: [string, number, number][]) => JSON.stringify({ year: 2024, source_id: "x/y", cats });

test("each mode key is unique and kinds are the five base ones", () => {
  const keys = US_MODES.map((m) => m.key);
  assert.equal(new Set(keys).size, keys.length);
  for (const m of US_MODES) assert.ok(MODE_KINDS.includes(m.kind));
});

test("two ethnicity modes coexist as independent modes", () => {
  assert.equal(US_MODES.filter((m) => m.kind === "ethnicity").length, 2);
});

test("missing payload paints the grey no-data hatch", () => {
  const p = paintFor(undefined, 0.1);
  assert.ok(p.pattern.length > 0);
  assert.equal(p.hatchOpacity, 1);
});

test("region without a runner-up above the threshold is not hatched", () => {
  const p = paintFor(json([["A", 0.95, 95], ["B", 0.05, 5]]), 0.1);
  assert.equal(p.pattern, "");
});

test("hatch opacity grows with the runner-up share", () => {
  const low = paintFor(json([["A", 0.85, 1], ["B", 0.15, 1]]), 0.1);
  const high = paintFor(json([["A", 0.6, 1], ["B", 0.4, 1]]), 0.1);
  assert.ok(low.pattern !== "" && high.hatchOpacity > low.hatchOpacity);
});
