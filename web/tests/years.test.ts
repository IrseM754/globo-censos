import { test } from "node:test";
import assert from "node:assert/strict";
import { formatYearSpan, yearSpan } from "../src/years.ts";

test("yearSpan ignores missing years and counts distinct ones", () => {
  assert.equal(yearSpan([]), null);
  assert.equal(yearSpan([null, undefined]), null);
  assert.deepEqual(yearSpan([2021, 2026, null, 2021, 2024]), { min: 2021, max: 2026, count: 3 });
});

test("formatYearSpan shows one year or a range", () => {
  assert.equal(formatYearSpan({ min: 2021, max: 2021, count: 1 }), "2021");
  assert.equal(formatYearSpan({ min: 2001, max: 2026, count: 5 }), "2001–2026");
});
