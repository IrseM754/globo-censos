import { test } from "node:test";
import assert from "node:assert/strict";
import { EMPTY_PAINT, PayloadCache, computePaint, decodeMode, paintDiff, splitCollection } from "../src/devdata.ts";

const feats = [
  { type: "Feature" as const, geometry: { type: "Point", coordinates: [0, 0] }, properties: { region_id: "A", boundary_version: "V1", m: '{"cats":[["x",1,10]]}' } },
  { type: "Feature" as const, geometry: { type: "Point", coordinates: [1, 1] }, properties: { region_id: "B", boundary_version: "V2", m: '{"cats":[["y",1,5]]}' } },
];

test("the slim copy for MapLibre has ids and paint only; breakdowns stay on the main thread", () => {
  const { slim, payloads } = splitCollection(feats);
  assert.deepEqual(slim.features.map((f) => f.id), [0, 1]);
  assert.deepEqual(slim.features[0].properties, EMPTY_PAINT);
  assert.equal(JSON.stringify(slim).includes("cats"), false);
  assert.equal(payloads[1].region_id, "B");
});

test("paint per boundary version and diff of changed properties only", () => {
  const { payloads, slim } = splitCollection(feats);
  const cache = new PayloadCache();
  const paint = (p: { cats?: unknown[][] } | null) => ({ fill: p?.cats?.[0][0] === "x" ? "#111" : "#222", pattern: "", hatchOpacity: 0 });
  const state = slim.features.map((f) => ({ ...f.properties }));
  const first = computePaint(payloads, cache, "m", "V1", paint as never);
  assert.deepEqual(first.map((p) => p.v), [1, 0]);
  const d1 = paintDiff(state, first);
  assert.deepEqual(d1, [{ id: 0, addOrUpdateProperties: [{ key: "fill", value: "#111" }, { key: "v", value: 1 }] }]);
  // Same paint again: nothing is sent.
  assert.deepEqual(paintDiff(state, computePaint(payloads, cache, "m", "V1", paint as never)), []);
  // Single-geometry collection (version null): every feature is drawn.
  const all = computePaint(payloads, cache, "m", null, paint as never);
  assert.deepEqual(paintDiff(state, all).map((d) => d.id), [1]);
});

test("each breakdown string is parsed once", () => {
  const cache = new PayloadCache();
  const a = cache.get(0, "m", '{"year":2021,"cats":[]}');
  assert.equal(cache.get(0, "m", "ignored"), a);
  assert.equal(cache.get(1, "m", undefined), null);
  assert.equal(cache.get(2, "m", "{bad"), null);
});

test("decodeMode restores the breakdown payloads written by the pipeline", () => {
  const out = decodeMode({
    names: ["X", "Y"],
    sources: ["s1", "s2"],
    rows: [[2021, 0, 0, [0, 0.75, 3, 1, 0.25, 1]], null, [2011, 1, 1, []]],
  });
  assert.deepEqual(out, [
    { year: 2021, source_id: "s1", cats: [["X", 0.75, 3], ["Y", 0.25, 1]] },
    null,
    { year: 2011, source_id: "s2", nodata: true },
  ]);
});
