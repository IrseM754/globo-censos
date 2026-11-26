import { test } from "node:test";
import assert from "node:assert/strict";
import { versionFor, visibleFeatures } from "../src/versions.ts";

const f = (id: string, bv: string) => ({ properties: { region_id: id, boundary_version: bv } });
const col = {
  features: [f("PT191", "NUTS2021"), f("PT191", "NUTS2024"), f("PT1C1", "NUTS2024")],
  default_version: "NUTS2024",
  mode_versions: { culture__country_of_birth: "NUTS2021", culture__ethnicity: "NUTS2024" },
};

test("each mode draws only its own boundary version", () => {
  assert.deepEqual(visibleFeatures(col, "culture__country_of_birth").map((x) => x.properties.region_id), ["PT191"]);
  assert.equal(visibleFeatures(col, "culture__ethnicity").length, 2);
});

test("a mode without data anywhere falls back to the default version", () => {
  assert.equal(versionFor(col, "religion__religion"), "NUTS2024");
  assert.equal(visibleFeatures(col, "religion__religion").length, 2);
});

test("a single-geometry collection is drawn whole", () => {
  const single = { features: [f("06001", "CB2024")] };
  assert.equal(versionFor(single, "culture__ethnicity"), null);
  assert.equal(visibleFeatures(single, "x").length, 1);
});

test("features without a boundary version complete every version", () => {
  const withFo = { ...col, features: [...col.features, { properties: { region_id: "FO" } }] };
  assert.deepEqual(visibleFeatures(withFo, "culture__country_of_birth").map((x) => x.properties.region_id), ["PT191", "FO"]);
  assert.equal(visibleFeatures(withFo, "culture__ethnicity").length, 3);
});
