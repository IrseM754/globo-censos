import { test } from "node:test";
import assert from "node:assert/strict";
import { colorFor, familiesFor, residualFor } from "../src/palette.ts";
import { paintFor } from "../src/modes.ts";

test("configured category gets its palette colour", () => {
  assert.equal(colorFor("culture__race_hispanic_origin", "Hispanic or Latino"), "#c8372d");
});

test("unknown category falls back to a stable colour", () => {
  assert.equal(colorFor("culture__ancestry", "Zzz"), colorFor("culture__ancestry", "Zzz"));
  assert.match(colorFor(undefined, "Zzz"), /^hsl/);
});

test("residual categories never paint or hatch", () => {
  const isRes = residualFor("culture__ancestry");
  assert.ok(isRes("Unclassified or not reported"));
  assert.ok(isRes("no data"));
  assert.ok(!isRes("German"));
  const raw = JSON.stringify({ year: 2024, source_id: "x", cats: [["Unclassified or not reported", 0.5, 5], ["German", 0.3, 3], ["Irish", 0.2, 2]] });
  const p = paintFor(raw, 0.1, "culture__ancestry");
  assert.equal(p.fill, colorFor("culture__ancestry", "German"));
  assert.equal(p.hatchColor, colorFor("culture__ancestry", "Irish"));
});

test("members of one family share the hue but not the exact colour", () => {
  const a = colorFor("religion__religious_adherents", "Reform Judaism");
  const b = colorFor("religion__religious_adherents", "Orthodox Judaism");
  assert.notEqual(a, b);
  assert.ok(familiesFor("religion__religious_adherents").some(([label]) => label === "Jewish"));
});
