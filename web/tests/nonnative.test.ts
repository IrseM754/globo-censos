import { test } from "node:test";
import assert from "node:assert/strict";
import { rankedOverPopulation, restLabel, wholePopulationPayload } from "../src/nonnative.ts";
import { panelModel } from "../src/panel.ts";
import { paintFor, parsePayload } from "../src/modes.ts";
import { colorFor, homeNationColor, REST_CATEGORY } from "../src/palette.ts";
import { tooltipModel } from "../src/tooltip.ts";
import { US_MODES } from "../src/modes.ts";

const COB = "culture__country_of_birth";

test("tables with natives: the largest group of the whole population, natives included (Germans/Spaniards first)", () => {
  const raw = JSON.stringify({ year: 2021, source_id: "europa/eurostat_cens_21cob_r3", cats: [
    ["Reporting country", 0.88, 880], ["Romania", 0.06, 60], ["Morocco", 0.04, 40], ["Unknown", 0.02, 20]] });
  assert.equal(wholePopulationPayload(raw, COB, 1000), raw); // nothing to rank: natives are in the table
  const p = paintFor(raw, 0.1, COB, "ES300");
  assert.equal(p.fill, colorFor(COB, "Spain")); // Spain's colour, not Romania's
  // 12 % outside the majority (Romania 6 %, Morocco 4 %, Unknown 2 %): hatched in Romania's colour (rule of 2026-11-30)
  assert.ok(p.pattern.startsWith(`hatch:${colorFor(COB, "Romania")}:`));
});

test("foreign-only tables (Germany): the people the table does not cover rank first, in the country's colour", () => {
  const key = "culture__foreign_citizenship_country";
  const sid = "deutschland/destatis_azr2025";
  // Poland 1.8 % and Turkey 1.5 % of a region of 1 000 000 people
  const raw = JSON.stringify({ year: 2025, source_id: sid, cats: [["Polen", 0.55, 18000], ["Türkei", 0.45, 15000]] });
  const payload = parsePayload(raw)!;
  assert.equal(rankedOverPopulation(payload, key, 1_000_000), true);
  const ranked = parsePayload(wholePopulationPayload(raw, key, 1_000_000))!;
  assert.equal(ranked.cats![0][0], REST_CATEGORY);
  assert.ok(Math.abs(ranked.cats![1][1] - 0.018) < 1e-12); // Poland: share of the whole population
  const p = paintFor(ranked, 0.1, key);
  assert.equal(p.fill, homeNationColor(sid)); // Germany's colour
  assert.equal(p.pattern, "");
  // without a known population the table is drawn as published
  assert.equal(wholePopulationPayload(raw, key, null), raw);
});

test("foreign-only tables: a foreign group of the whole population above the threshold hatches", () => {
  const key = "culture__foreign_citizenship_country";
  const raw = JSON.stringify({ year: 2025, source_id: "deutschland/destatis_azr2025", cats: [["Polen", 0.8, 120], ["Türkei", 0.2, 30]] });
  const p = paintFor(wholePopulationPayload(raw, key, 1000), 0.1, key);
  assert.equal(p.fill, homeNationColor("deutschland/destatis_azr2025"));
  assert.ok(p.pattern.startsWith("hatch:")); // Poland = 12 % of the population
});

test("tooltip: the rest of the population is named, without a computed figure", () => {
  const mode = US_MODES.find((m) => m.key === "culture__foreign_born_place_of_birth")!;
  const props = {
    name: "Somewhere", region_id: "99999", population: [1000, 2025, "eeuu/pep_2025"],
    [mode.key]: JSON.stringify({ year: 2024, source_id: "eeuu/acs5_2024", cats: [["Asia: Eastern Asia: Korea", 0.6, 60], ["Europe: Northern Europe: Ireland", 0.4, 40]] }),
  };
  const m = tooltipModel(props, mode);
  assert.match(m.detail, /People born in the United States/);
  assert.doesNotMatch(m.detail, /\d/);
});

test("panel: foreign-only tables list the nationals first, named and without a figure (Germans in Germany)", () => {
  const raw = JSON.stringify({ year: 2025, source_id: "deutschland/destatis_azr2025", cats: [["Polen", 0.55, 18000], ["Türkei", 0.45, 15000]] });
  const m = panelModel(raw, (_s, c) => c, 1_000_000, restLabel("deutschland/destatis_azr2025"));
  assert.equal(m.rows[0].rest, true);
  assert.match(m.rows[0].category, /German citizens/);
  assert.doesNotMatch(`${m.rows[0].share}${m.rows[0].value}`, /\d/);
  assert.equal(m.rows[1].category, "Polen");
  assert.equal(m.rows[1].share, "1.8 %");
  // tables that include the nationals get no extra row
  assert.equal(panelModel(raw, (_s, c) => c, null, restLabel("x")).rows.length, 2);
});
