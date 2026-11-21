import { test } from "node:test";
import assert from "node:assert/strict";
import { hasNonNativeView, mix, nonNativePaint, rampPosition, summarize } from "../src/nonnative.ts";
import { colorFor, familyColorFor, NON_NATIVE_RAMP } from "../src/palette.ts";
import { NODATA_PATTERN_ID } from "../src/hatch.ts";

const COB = "culture__country_of_birth";
const eurostat = (cats: [string, number, number][]) =>
  JSON.stringify({ year: 2021, source_id: "europa/eurostat_cens_21cob_r3", cats });

test("only place-of-birth and citizenship modes have the non-native view", () => {
  assert.equal(hasNonNativeView({ kind: "birthplace" }), true);
  assert.equal(hasNonNativeView({ kind: "nationality" }), true);
  assert.equal(hasNonNativeView({ kind: "religion" }), false);
});

test("natives are left out: colour = family of the largest foreign group, shade = foreign share", () => {
  const raw = eurostat([["Reporting country", 0.88, 880], ["Romania", 0.06, 60], ["Morocco", 0.04, 40], ["Unknown", 0.02, 20]]);
  const s = summarize(raw, COB)!;
  assert.ok(Math.abs(s.foreignShare - 0.1 / 0.98) < 1e-9); // residual "Unknown" excluded
  assert.deepEqual(s.groups.map((g) => g[0]), ["Romania", "Morocco"]);
  const p = nonNativePaint(raw, 0.1, COB)!;
  assert.equal(p.fill, mix(NON_NATIVE_RAMP.low_color, familyColorFor(COB, "Romania"), rampPosition(0.1 / 0.98)));
  // Morocco is 40 % of the non-natives (>= 10 %): hatched with its colour.
  assert.equal(p.hatchColor, colorFor(COB, "Morocco"));
  assert.ok(p.pattern.startsWith("hatch:"));
});

test("hatch threshold is computed over the non-natives", () => {
  const raw = eurostat([["Reporting country", 0.5, 500], ["Romania", 0.47, 470], ["Morocco", 0.03, 30]]);
  // Morocco = 6 % of the non-natives: below a 10 % threshold even though…
  assert.equal(nonNativePaint(raw, 0.1, COB)!.pattern, "");
  // …and above a 5 % one.
  assert.notEqual(nonNativePaint(raw, 0.05, COB)!.pattern, "");
});

test("shade grows with the non-native share and saturates at full_share", () => {
  assert.equal(rampPosition(0), 0);
  assert.ok(rampPosition(0.05) < rampPosition(0.2));
  assert.equal(rampPosition(NON_NATIVE_RAMP.full_share), 1);
  assert.equal(rampPosition(0.9), 1);
  assert.equal(mix("#000000", "#ffffff", 0.5), "#808080");
});

test("all-native regions, no data, and sources without a native list", () => {
  assert.equal(nonNativePaint(eurostat([["Reporting country", 1, 10]]), 0.1, COB)!.fill, NON_NATIVE_RAMP.all_native_color);
  assert.equal(nonNativePaint(JSON.stringify({ year: 2021, source_id: "x", nodata: true }), 0.1, COB)!.pattern, NODATA_PATTERN_ID);
  assert.equal(nonNativePaint(JSON.stringify({ year: 2021, source_id: "unknown/source", cats: [["A", 1, 1]] }), 0.1, COB), null);
});

test("foreign-only tables (US foreign-born) are drawn at full strength", () => {
  const key = "culture__foreign_born_place_of_birth";
  const cat = "Americas: Latin America: Central America: Mexico";
  const raw = JSON.stringify({ year: 2024, source_id: "eeuu/acs5_2024", cats: [[cat, 0.7, 70], ["Asia: Eastern Asia: Korea", 0.3, 30]] });
  assert.equal(summarize(raw, key)!.foreignShare, 1);
  assert.equal(nonNativePaint(raw, 0.1, key)!.fill, mix(NON_NATIVE_RAMP.low_color, familyColorFor(key, cat), 1));
});

test("dual citizens count as nationals, stateless people as non-nationals", () => {
  const raw = JSON.stringify({ year: 2022, source_id: "srbija/rzs_census2022", cats: [
    ["Држављанство Републике Србије", 0.97, 97], ["Држављанство Републике Србије и друге државе", 0.02, 2],
    ["Без држављанства", 0.01, 1]] });
  const s = summarize(raw, "culture__citizenship")!;
  assert.ok(Math.abs(s.foreignShare - 0.01) < 1e-9);
  assert.deepEqual(s.groups.map((g) => g[0]), ["Без држављанства"]);
});
