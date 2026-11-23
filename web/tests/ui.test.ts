import { test } from "node:test";
import assert from "node:assert/strict";
import { groupByKind, sheetAfterDrag, SHEET_DRAG_STEP } from "../src/ui.ts";
import { MODE_KINDS } from "../src/modes.ts";
import { worldModes } from "../src/world.ts";

test("groupByKind keeps kind order, empty kinds and every mode once", () => {
  const g = groupByKind([{ kind: "b", id: 1 }, { kind: "a", id: 2 }, { kind: "b", id: 3 }], ["a", "b", "c"]);
  assert.deepEqual([...g.keys()], ["a", "b", "c"]);
  assert.deepEqual(g.get("b")!.map((m) => m.id), [1, 3]);
  assert.deepEqual(g.get("c"), []);
});

test("every world mode lands in one of the five rail groups", () => {
  const modes = worldModes();
  const g = groupByKind(modes, MODE_KINDS);
  const total = [...g.values()].reduce((n, l) => n + l.length, 0);
  assert.equal(total, modes.length);
});

test("bottom sheet: taps toggle, drags step, closed stays closed", () => {
  assert.equal(sheetAfterDrag("peek", 2), "full");
  assert.equal(sheetAfterDrag("full", -3), "peek");
  assert.equal(sheetAfterDrag("peek", -SHEET_DRAG_STEP), "full");
  assert.equal(sheetAfterDrag("full", SHEET_DRAG_STEP), "peek");
  assert.equal(sheetAfterDrag("full", SHEET_DRAG_STEP * 4), "closed");
  assert.equal(sheetAfterDrag("peek", SHEET_DRAG_STEP), "closed");
  assert.equal(sheetAfterDrag("peek", 30), "peek");
  assert.equal(sheetAfterDrag("closed", -200), "closed");
});
