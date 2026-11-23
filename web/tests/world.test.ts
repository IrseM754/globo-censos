import { test } from "node:test";
import assert from "node:assert/strict";
import { AREAS } from "../src/areas.ts";
import { MODE_KINDS } from "../src/modes.ts";
import { tMaybe } from "../src/i18n.ts";
import { WORLD_LEVELS, defaultWorldLevel, layersFor, modeForArea, worldModes } from "../src/world.ts";

test("one global detail selector; 'Regions' is every area's priority level", () => {
  assert.deepEqual(WORLD_LEVELS.map((l) => l.id), ["municipalities", "regions", "large_regions", "countries"]);
  assert.equal(defaultWorldLevel().id, "regions");
  for (const spec of layersFor(defaultWorldLevel())) {
    assert.ok(spec.level.priority || spec.level.always, `${spec.area} ${spec.level.id}`);
  }
  // "Always" levels (the only level of their countries) are drawn under every option.
  for (const l of WORLD_LEVELS) {
    for (const a of AREAS) for (const lv of a.levels.filter((x) => x.always)) assert.ok(l.layers[a.id].includes(lv.id), `${l.id} ${lv.id}`);
  }
  for (const l of WORLD_LEVELS) assert.ok(tMaybe(l.label), l.label);
});

test("every level of every area is reachable from the global selector (Q3)", () => {
  const reachable = new Set(WORLD_LEVELS.flatMap((l) => layersFor(l).map((s) => `${s.area}:${s.level.id}`)));
  for (const a of AREAS) for (const l of a.levels) assert.ok(reachable.has(`${a.id}:${l.id}`), `${a.id}:${l.id}`);
});

test("European municipalities are drawn on top of NUTS 3", () => {
  const europe = layersFor(WORLD_LEVELS[0]).filter((s) => s.area === "europe").map((s) => s.level.id);
  assert.deepEqual(europe, ["ADM1", "NUTS3", "LAU"]);
});

test("world modes: every area mode listed once, grouped by kind, with each area's own variable", () => {
  const modes = worldModes();
  const keys = modes.map((m) => m.key);
  assert.equal(new Set(keys).size, keys.length);
  for (const a of AREAS) for (const m of a.modes) assert.ok(keys.includes(m.key), m.key);
  const kinds = modes.map((m) => MODE_KINDS.indexOf(m.kind));
  assert.deepEqual(kinds, [...kinds].sort((x, y) => x - y));
  const religion = modes.find((m) => m.key === "religion__religion")!;
  assert.deepEqual(Object.keys(religion.byArea).sort(), ["canada", "europe", "uk"]);
  assert.equal(modeForArea(religion, "canada").variableLabel, "variable.ca.religion");
  assert.equal(modeForArea(religion, "uk").variableLabel, "variable.uk.religion");
  // An area without the mode gets a stand-in (its regions are drawn as "no data").
  assert.equal(modeForArea(religion, "us").key, "religion__religion");
  assert.equal(modeForArea(religion, "us").note, undefined);
  assert.equal(modes[0].key, "culture__country_of_birth");
});
