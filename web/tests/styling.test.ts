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
    assert.equal(r.hatch.opacity, 0.85);
  }
});

test("the hatch counts everyone outside the majority, in the runner-up's colour", () => {
  // Amsterdam-like: 67 % native, the rest spread over origins that are each under 10 %.
  const r = classifyRegion(p([["NL", 0.67, 67], ["Suriname", 0.08, 8], ["Morocco", 0.07, 7], ["Turkey", 0.05, 5], ["Other", 0.13, 13]]));
  assert.ok(r.kind === "fill" && r.hatch);
  if (r.kind === "fill" && r.hatch) {
    assert.equal(r.hatch.category, "Suriname");
    assert.ok(Math.abs(r.hatch.minority - 0.33) < 1e-9);
    assert.ok(r.hatch.intensity > 0.5);
  }
  // 92 % in the majority: the other 8 % stay unhatched.
  const q = classifyRegion(p([["A", 0.92, 92], ["B", 0.05, 5], ["C", 0.03, 3]]));
  assert.ok(q.kind === "fill" && q.hatch === null);
});

test("residual categories do not count toward the hatch", () => {
  const r = classifyRegion(p([["A", 0.85, 85], ["Not published (confidential)", 0.1, 10], ["B", 0.05, 5]]));
  assert.ok(r.kind === "fill" && r.hatch === null);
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

test("hatch tiles continue seamlessly across their edges", async () => {
  const { drawHatch } = await import("../src/hatch.ts");
  const img = drawHatch("#ff0000", 3, 16, 2);
  const n = img.width;
  const a = (x: number, y: number): number => img.data[(y * n + x) * 4 + 3];
  // The pixel after the right edge is the first column of the next tile: alpha must continue the diagonal.
  for (let y = 1; y < n; y++) assert.equal(a(n - 1, y), a(0, y - 1));
  assert.ok(img.data.some((v, i) => i % 4 === 3 && v === 255));
});
