import { test } from "node:test";
import assert from "node:assert/strict";
import { US_LEVELS, defaultLevel } from "../src/levels.ts";

test("US has county (priority) and state levels, both selectable", () => {
  assert.deepEqual(US_LEVELS.map((l) => l.id), ["county", "state", "nation"]);
  assert.equal(US_LEVELS.filter((l) => l.priority).length, 1);
  assert.equal(defaultLevel(US_LEVELS).id, "county");
});
