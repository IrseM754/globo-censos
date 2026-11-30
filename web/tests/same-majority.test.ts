import { test } from "node:test";
import assert from "node:assert/strict";
import { majorityId, sameMajorityFeatures } from "../src/same-majority.ts";

test("regions of the same area with the same majority category in the same mode are highlighted", () => {
  const k = "culture__ancestry";
  const it = majorityId(k, "Italian");
  const layers = [
    { area: "us", majority: [it, majorityId(k, "German"), it, null] },
    { area: "us", majority: [majorityId(k, "Italian"), majorityId("other_mode", "Italian")] },
    { area: "europe", majority: [it] },
  ];
  const r = sameMajorityFeatures(layers, "us", it);
  assert.deepEqual([...r.entries()], [[0, [0, 2]], [1, [0]]]);
});

test("nothing is highlighted outside the listed areas or for regions without data", () => {
  assert.equal(sameMajorityFeatures([{ area: "europe", majority: ["k|Italian"] }], "europe", "k|Italian").size, 0);
  assert.equal(sameMajorityFeatures([{ area: "us", majority: [null] }], "us", null).size, 0);
  assert.equal(majorityId(null, "Italian"), null);
});
