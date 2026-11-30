import { test } from "node:test";
import assert from "node:assert/strict";
import { FOCUS_ZERO, buildGroups, focusColor, groupShare, searchGroups } from "../src/groups.ts";

const labels = new Map([
  ["foreign_born_place_of_birth", new Map([["eeuu/acs", new Set(["El Salvador", "Mexico", "Other Central America"])]])],
  ["country_of_birth", new Map([["espana/ine", new Set(["El Salvador", "Spain"])]])],
  ["ancestry", new Map([["eeuu/acs", new Set(["Italian", "Asian: Other"])]])],
]);
const kinds = (v: string): string[] => (v === "ancestry" ? ["ethnicity"] : ["birthplace"]);

test("groups are indexed once per kind with every variable that publishes them, without catch-all rows", () => {
  const g = buildGroups(labels, kinds);
  const salvador = g.filter((x) => x.label === "El Salvador");
  assert.equal(salvador.length, 1);
  assert.deepEqual([...salvador[0].variables].sort(), ["country_of_birth", "foreign_born_place_of_birth"]);
  assert.ok(!g.some((x) => x.label.startsWith("Other") || x.label.includes(": ")));
  assert.deepEqual(searchGroups(g, "salv").map((x) => x.label), ["El Salvador"]);
  assert.deepEqual(searchGroups(g, "ital").map((x) => `${x.label}/${x.kind}`), ["Italian/ethnicity"]);
});

test("a group's share sums its categories; a source that does not publish it gives null, not 0", () => {
  const cats: [string, number, number | null][] = [["A: El Salvador", 0.1, 10], ["Mexico", 0.3, 30]];
  const name = (c: string): string => c.split(": ").at(-1)!;
  assert.deepEqual(groupShare(cats, name, "El Salvador", true), { share: 0.1, category: "A: El Salvador" });
  assert.deepEqual(groupShare(cats, name, "Honduras", true), { share: 0, category: null });
  assert.equal(groupShare(cats, name, "Honduras", false), null);
  assert.equal(focusColor("#ff0000", 0, 1), FOCUS_ZERO);
  assert.equal(focusColor("#ff0000", 1, 1), "#ff0000");
});
