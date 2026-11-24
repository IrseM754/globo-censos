import { test } from "node:test";
import assert from "node:assert/strict";
import { panelModel, formatShare } from "../src/panel.ts";

test("panel keeps every category in published order", () => {
  const raw = JSON.stringify({
    year: 2024,
    source_id: "eeuu/acs5_B03002",
    cats: [["A", 0.6, 600], ["B", 0.3, 300], ["Other", 0.1, 100]],
  });
  const m = panelModel(raw);
  assert.equal(m.noData, false);
  assert.equal(m.year, 2024);
  assert.equal(m.sourceId, "eeuu/acs5_B03002");
  assert.deepEqual(m.rows.map((r) => r.category), ["A", "B", "Other"]);
  assert.equal(m.rows[0].share, "60.0 %");
});

test("no data and missing payloads give an empty no-data model", () => {
  assert.equal(panelModel(undefined).noData, true);
  assert.equal(panelModel(JSON.stringify({ year: 2024, source_id: "x/y", nodata: true })).noData, true);
});

test("formatShare", () => {
  assert.equal(formatShare(0.1234), "12.3 %");
});

test("a no-data region shows no year or source (it may come from another country's padding)", () => {
  const m = panelModel(JSON.stringify({ year: 2021, source_id: "balgariya/nsi_census2021", nodata: true }));
  assert.deepEqual([m.noData, m.year, m.sourceId], [true, null, null]);
});
