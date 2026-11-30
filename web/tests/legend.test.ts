import { test } from "node:test";
import assert from "node:assert/strict";
import { clampThreshold, formatPercent, hatchSteps } from "../src/legend.ts";
import { HATCH_LEVELS } from "../src/styling.ts";

test("threshold is clamped to 5-30 %", () => {
  assert.equal(clampThreshold(0.01), 0.05);
  assert.equal(clampThreshold(0.5), 0.3);
  assert.equal(clampThreshold(0.1), 0.1);
  assert.equal(clampThreshold(NaN), 0.05);
});

test("hatch steps start at the threshold and grow", () => {
  const steps = hatchSteps(0.1);
  assert.equal(steps.length, HATCH_LEVELS);
  assert.equal(steps[0].fromShare, 0.1);
  assert.ok(Math.abs(steps[0].opacity - 1) < 1e-9);
  for (let i = 1; i < steps.length; i++) {
    assert.ok(steps[i].fromShare > steps[i - 1].fromShare);
    assert.ok(steps[i].level > steps[i - 1].level && steps[i].opacity >= steps[i - 1].opacity);
  }
});

test("formatPercent rounds", () => {
  assert.equal(formatPercent(0.105), "11%");
});
