import { test } from "node:test";
import assert from "node:assert/strict";
import { EMPTY_PAINT, PayloadCache, computePaint, decodeMode, paintDiff, propsFromColumns, splitCollection, stateChanges, tileLayerExpressions } from "../src/devdata.ts";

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
  assert.deepEqual(JSON.parse(JSON.stringify(out)), [
    { year: 2021, source_id: "s1", cats: [["X", 0.75, 3], ["Y", 0.25, 1]] },
    null,
    { year: 2011, source_id: "s2", nodata: true },
  ]);
  const p = out[0]!;
  assert.equal(p.year, 2021);
  assert.equal(p.source_id, "s1");
  assert.equal(p.nodata, undefined);
  assert.deepEqual(p.cats, [["X", 0.75, 3], ["Y", 0.25, 1]]);
  assert.notEqual(p.cats, p.cats, "rows are decoded on each read, never stored");
});

test("decodeMode v2: no-data rows, shares derived from counts, published shares in millionths", () => {
  const out = decodeMode({
    v: 2,
    names: ["X", "Y"],
    sources: ["s1", "s2"],
    rows: [[2024, 0, [0, 2, 1, 1]], null, [2011, 1], [2025, 1, [0, 600000, 59, 1, 400000, 40], 1]],
  });
  assert.deepEqual(JSON.parse(JSON.stringify(out)), [
    { year: 2024, source_id: "s1", cats: [["X", 0.666667, 2], ["Y", 0.333333, 1]] },
    null,
    { year: 2011, source_id: "s2", nodata: true },
    { year: 2025, source_id: "s2", cats: [["X", 0.6, 59], ["Y", 0.4, 40]] },
  ]);
});

test("v2 region properties: const, dict, sparse and tuple columns", () => {
  const payloads = propsFromColumns({
    count: 3,
    properties: {
      v: 2,
      columns: {
        region_id: { k: "plain", values: ["A", "B", "C"] },
        level: { k: "const", value: "LAU" },
        country: { k: "dict", values: ["DE", "AT"], codes: [0, 1, null] },
        derived: { k: "sparse", idx: [2], of: { k: "plain", values: [true] } },
        population: {
          k: "tuple",
          fields: [
            { k: "plain", values: [5, null, 7] },
            { k: "dict", values: [2026], codes: [0, null, 0] },
            { k: "dict", values: ["s"], codes: [0, null, 0] },
          ],
        },
      },
    },
  });
  assert.deepEqual(payloads, [
    { region_id: "A", level: "LAU", country: "DE", population: [5, 2026, "s"] },
    { region_id: "B", level: "LAU", country: "AT" },
    { region_id: "C", level: "LAU", derived: true, population: [7, 2026, "s"] },
  ]);
});

test("columnar region properties come back as one object per tile feature id", () => {
  const payloads = propsFromColumns({
    count: 2,
    properties: { columns: ["region_id", "country"], rows: [["A", "DE"], ["B", null]] },
  });
  assert.deepEqual(payloads, [{ region_id: "A", country: "DE" }, { region_id: "B" }]);
});

test("tiled layers: id filters and hatch pattern from the drawn features, feature-state changes only", () => {
  const p = (fill: string, pattern = "", v = 1) => ({ fill, pattern, hatchOpacity: pattern ? 0.5 : 0, v });
  const paint = [p("#111", "h1"), { ...EMPTY_PAINT }, p("#222", "h2"), p("#333", "h1"), p("#444")];
  const ex = tileLayerExpressions(paint);
  assert.equal(ex.count, 4);
  assert.equal(ex.hatchCount, 3);
  assert.deepEqual(ex.hatched, ["match", ["id"], [0, 2, 3], true, false]);
  assert.deepEqual(ex.pattern, ["match", ["id"], [0, 3], "h1", [2], "h2", "h1"]);
  // One pattern: a constant; nothing drawn: a filter that matches no feature.
  assert.equal(tileLayerExpressions([p("#111", "h1")]).pattern, "h1");
  const none = tileLayerExpressions([{ ...EMPTY_PAINT }]);
  assert.equal(none.count, 0);
  assert.deepEqual(none.hatched, ["==", ["id"], -1]);
  assert.equal(tileLayerExpressions(paint).signature, ex.signature);
  const state: ReturnType<typeof p>[] = [];
  assert.deepEqual(stateChanges(state, paint), [0, 1, 2, 3, 4]);
  assert.deepEqual(stateChanges(state, paint), []);
  assert.deepEqual(stateChanges(state, [...paint.slice(0, 4), p("#555")]), [4]);
});
