import { test } from "node:test";
import assert from "node:assert/strict";
import { countryName, freshnessCell } from "../src/freshness.ts";
import data from "../src/generated/freshness.json" with { type: "json" };
import { MODE_KINDS } from "../src/modes.ts";

test("countryName maps NUTS prefixes to English names", () => {
  assert.equal(countryName("EL"), "Greece");
  assert.equal(countryName("UK"), "United Kingdom");
  assert.equal(countryName("ES"), "Spain");
});

test("freshnessCell shows year and kind of source", () => {
  const e = { years: "2026", kind: "population register, 1 Jan", variable: "v", source_id: "s", levels: "" };
  assert.equal(freshnessCell(e), "2026 · population register, 1 Jan");
  assert.equal(freshnessCell({ ...e, kind: "?" }), "2026");
});

test("generated freshness.json only uses the five map modes", () => {
  for (const modes of Object.values(data.countries)) {
    for (const kind of Object.keys(modes)) assert.ok((MODE_KINDS as readonly string[]).includes(kind), kind);
  }
});
