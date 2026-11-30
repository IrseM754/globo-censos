import { test } from "node:test";
import assert from "node:assert/strict";
import { pickNewestLevels, type NewestLayerInput } from "../src/newest.ts";

const TIE = { europe: ["ADM1", "NUTS3", "LAU", "NUTS2", "NUTS0"], us: ["county", "state"] };

function layer(area: string, levelId: string, rows: [string | null, string | null, number | null][]): NewestLayerInput {
  return { area, levelId, countries: rows.map((r) => r[0]), keys: rows.map((r) => r[1]), years: rows.map((r) => r[2]) };
}

test("each country is drawn at the level with its newest year", () => {
  const nuts3 = layer("europe", "NUTS3", [["DK", "k", 2021], ["DK", "k", 2021], ["ES", "k", 2021]]);
  const lau = layer("europe", "LAU", [["DK", "k", 2026], ["DK", "k", 2026]]);
  const nuts0 = layer("europe", "NUTS0", [["DK", "k", 2025], ["ES", "k", 2026]]);
  const r = pickNewestLevels([nuts3, lau, nuts0], TIE);
  assert.equal(r.chosen.get("europe:DK"), "LAU");
  assert.equal(r.chosen.get("europe:ES"), "NUTS0");
  assert.deepEqual(r.keep, [[false, false, false], [true, true], [false, true]]);
});

test("ties and countries without data go to the area's tie order", () => {
  const nuts3 = layer("europe", "NUTS3", [["AT", "k", 2026], ["PT", "k", null]]);
  const nuts2 = layer("europe", "NUTS2", [["AT", "k", 2026], ["PT", "k", null]]);
  const lau = layer("europe", "LAU", [["AT", "k", 2026]]);
  const r = pickNewestLevels([nuts2, lau, nuts3], TIE);
  assert.equal(r.chosen.get("europe:AT"), "NUTS3");
  assert.equal(r.chosen.get("europe:PT"), "NUTS3");
  // A level with data beats one with "no data" only.
  const r2 = pickNewestLevels([layer("europe", "NUTS3", [["PT", "k", null]]), layer("europe", "NUTS0", [["PT", "k", 2025]])], TIE);
  assert.equal(r2.chosen.get("europe:PT"), "NUTS0");
});

test("features not drawn (other boundary version) never count, and areas without country codes are one group", () => {
  const nuts3 = layer("europe", "NUTS3", [["DE", null, null], ["DE", "k", 2021]]);
  const nuts0 = layer("europe", "NUTS0", [["DE", null, null]]);
  const r = pickNewestLevels([nuts3, nuts0], TIE);
  assert.equal(r.chosen.get("europe:DE"), "NUTS3");
  assert.deepEqual(r.keep, [[false, true], [false]]);
  const county = layer("us", "county", [[null, "k", 2024], [null, "k", 2024]]);
  const state = layer("us", "state", [[null, "k", 2025]]);
  const us = pickNewestLevels([county, state], TIE);
  assert.equal(us.chosen.get("us:"), "state");
  const tie = pickNewestLevels([state, layer("us", "county", [[null, "k", 2025]])], TIE);
  assert.equal(tie.chosen.get("us:"), "county");
});

test("gaps of the chosen level show their parent region (Saarland districts published only for the whole Land)", () => {
  const k = "culture__foreign_citizenship_country";
  const nuts2: NewestLayerInput = {
    area: "europe", levelId: "NUTS2", countries: ["DE", "DE"], keys: [k, k], years: [2025, 2025], regionIds: ["DEC0", "DE73"],
  };
  const nuts3: NewestLayerInput = {
    area: "europe", levelId: "NUTS3", countries: ["DE", "DE", "DE"], keys: [k, k, k], years: [null, null, 2025],
    regionIds: ["DEC01", "DEC02", "DE732"],
  };
  const { keep } = pickNewestLevels([nuts2, nuts3], { europe: ["NUTS3", "NUTS2"] });
  assert.deepEqual(keep[1], [false, false, true]); // the districts without figures are not drawn...
  assert.deepEqual(keep[0], [true, false]); // ...and Saarland shows through; Kassel (fully covered) is not drawn
});

test("a tied level that draws the country as a single region loses to one that subdivides it", () => {
  const nuts3 = layer("europe", "NUTS3", [["LI", "k", 2020]]);
  const lau = layer("europe", "LAU", [["LI", "k", 2020], ["LI", "k", 2020], ["LI", "k", 2020]]);
  const nuts0 = layer("europe", "NUTS0", [["LI", "k", 2020]]);
  const r = pickNewestLevels([nuts0, nuts3, lau], TIE);
  assert.equal(r.chosen.get("europe:LI"), "LAU");
  // A newer single region still wins.
  const r2 = pickNewestLevels([layer("europe", "NUTS0", [["LI", "k", 2025]]), lau], TIE);
  assert.equal(r2.chosen.get("europe:LI"), "NUTS0");
});
