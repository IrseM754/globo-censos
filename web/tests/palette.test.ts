import { test } from "node:test";
import assert from "node:assert/strict";
import { colorFor, familiesFor, residualFor } from "../src/palette.ts";
import { paintFor } from "../src/modes.ts";

test("configured category gets its palette colour", () => {
  assert.equal(colorFor("culture__race_hispanic_origin", "Hispanic or Latino"), "#c8372d");
});

test("unknown category falls back to a stable colour", () => {
  assert.equal(colorFor("culture__ancestry", "Zzz"), colorFor("culture__ancestry", "Zzz"));
  assert.match(colorFor(undefined, "Zzz"), /^#[0-9a-f]{6}$/);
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

test("EU4-style nations: one colour per nation in every mode, source and country", () => {
  // User examples (2026-11-29): US light blue, Canada light red, Spain yellow, England red, Ireland green, Germany grey
  const usa = colorFor("culture__ancestry", "American");
  assert.equal(colorFor("culture__ethnic_origin", "American"), usa); // "American" in Canada = in the US
  assert.equal(colorFor("culture__ancestry", "Irish"), colorFor("culture__ethnic_origin", "Irish")); // Irish, US = Canada
  assert.equal(colorFor("culture__ethnic_origin", "Canadian"), colorFor("culture__foreign_born_place_of_birth",
    "Americas: Northern America: Canada"));
  assert.equal(colorFor("culture__ethnicity", "Lietuviai"), colorFor("culture__country_of_birth", "Lithuania"));
  assert.equal(colorFor("culture__ancestry", "English"), colorFor("language__main_language", "English"));
  assert.notEqual(colorFor("culture__ancestry", "German"), colorFor("culture__ancestry", "Irish"));
  // A country's own name keeps its nation colour at home and abroad
  const key = "culture__citizenship_country__national";
  assert.equal(colorFor(key, "Estonia", "suomi/statfi_vaerak"), colorFor(key, "Estonia", "estonia/stat_register"));
  // Not every mention is the nation: Balkan Egyptians, "Asian or Asian Irish", "American Indian"
  assert.notEqual(colorFor("culture__ethnicity", "Egyptians"), colorFor("culture__country_of_birth", "Egypt"));
  assert.notEqual(colorFor("culture__race_hispanic_origin", "American Indian and Alaska Native alone"), usa);
});

test("home categories without a nation name take the source country's colour", () => {
  const usa = colorFor("culture__ancestry", "American");
  assert.equal(colorFor("culture__nativity_place_of_birth", "Native", "eeuu/acs5_2024"), usa);
  // Eurostat covers many countries: the country comes from the NUTS code
  const spain = colorFor("culture__country_of_birth", "Spain");
  assert.equal(colorFor("culture__country_of_birth", "Reporting country", "europa/eurostat_cens_21cob_r3", "ES300"), spain);
  const raw = JSON.stringify({ year: 2021, source_id: "europa/eurostat_cens_21cob_r3", cats: [["Reporting country", 0.9, 90], ["Morocco", 0.1, 10]] });
  assert.equal(paintFor(raw, 0.1, "culture__country_of_birth", "ES300").fill, spain);
});
