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

test("religion modes paint one colour per religion (EU4 religion map)", () => {
  const a = colorFor("religion__religious_adherents", "Reform Judaism");
  const b = colorFor("religion__religious_adherents", "Orthodox Judaism");
  assert.equal(a, b);
  assert.equal(colorFor("religion__religion", "Katolici"), colorFor("religion__religion", "Catolică"));
  assert.ok(familiesFor("religion__religious_adherents").some(([label]) => label === "Jewish"));
});

test("culture groups: related groups differ, one group keeps its colour across census languages", () => {
  const key = "culture__ethnicity";
  assert.notEqual(colorFor(key, "Czechs"), colorFor(key, "Lenkai")); // Czechs vs Poles (Lithuanian census)
  assert.equal(colorFor(key, "Cehi"), colorFor(key, "Czechs"));
  assert.equal(colorFor(key, "Lietuviai"), colorFor(key, "Lithuanians"));
});

test("a country's own name is 'home' only in that country's sources", () => {
  const key = "culture__citizenship_country__national";
  const home = colorFor(key, "Estonia");
  // Finland's register: Estonia is a foreign country (natives.yaml lists only "Finland")
  const inFinland = colorFor(key, "Estonia", "suomi/statfi_vaerak");
  assert.notEqual(inFinland, home);
  // Ireland's census: Ireland is native, keeps the home colour
  assert.equal(colorFor(key, "Ireland", "eire/cso_saps2022"), colorFor(key, "Ireland"));
  assert.notEqual(colorFor(key, "Ireland", "suomi/statfi_vaerak"), colorFor(key, "Ireland"));
  // Sources without a native list keep the home colour
  assert.equal(colorFor(key, "Estonia", "no/such_source"), home);
  const raw = JSON.stringify({ year: 2025, source_id: "suomi/statfi_vaerak", cats: [["Finland", 0.9, 90], ["Estonia", 0.1, 10]] });
  assert.equal(paintFor(raw, 0.1, key).hatchColor, inFinland);
});
