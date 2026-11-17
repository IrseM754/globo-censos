import { test } from "node:test";
import assert from "node:assert/strict";
import { classifyRegion, hatchIntensity, type ModePayload } from "../src/styling.ts";

const p = (cats: [string, number, number][]): ModePayload => ({ year: 2024, source_id: "x/y", cats });

test("no data and missing payloads are nodata", () => {
  assert.equal(classifyRegion(null).kind, "nodata");
  assert.equal(classifyRegion({ year: 1, source_id: "a/b", nodata: true }).kind, "nodata");
});

test("below the threshold there is no hatch", () => {
  const r = classifyRegion(p([["A", 0.92, 92], ["B", 0.08, 8]]));
  assert.equal(r.kind, "fill");
  if (r.kind === "fill") assert.equal(r.hatch, null);
});

test("hatch starts at the threshold with minimum intensity", () => {
  const r = classifyRegion(p([["A", 0.9, 90], ["B", 0.1, 10]]));
  assert.ok(r.kind === "fill" && r.hatch);
  if (r.kind === "fill" && r.hatch) {
    assert.equal(r.hatch.category, "B");
    assert.equal(r.hatch.intensity, 0);
    assert.equal(r.hatch.level, 1);
    assert.equal(r.hatch.opacity, 0.3);
  }
});

test("intensity is progressive and monotonic", () => {
  const xs = [0.1, 0.15, 0.2, 0.3, 0.4, 0.5].map((s) => hatchIntensity(s));
  for (let i = 1; i < xs.length; i++) assert.ok(xs[i] > xs[i - 1]);
  assert.equal(xs[xs.length - 1], 1);
  assert.equal(hatchIntensity(0.05), 0);
});

test("a custom threshold applies", () => {
  const r = classifyRegion(p([["A", 0.8, 80], ["B", 0.2, 20]]), 0.25);
  assert.ok(r.kind === "fill" && r.hatch === null);
});

test("residual categories never paint or hatch", () => {
  const r = classifyRegion(
    p([["Other", 0.5, 50], ["A", 0.3, 30], ["B", 0.2, 20]]),
    0.1,
    (c) => c === "Other",
  );
  assert.ok(r.kind === "fill");
  if (r.kind === "fill") {
    assert.equal(r.primary, "A");
    assert.equal(r.hatch?.category, "B");
  }
});
