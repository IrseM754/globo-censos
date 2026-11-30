import { test } from "node:test";
import assert from "node:assert/strict";
import { readState, writeState } from "../src/urlstate.ts";

const valid = {
  modes: ["birthplace", "religion"],
  variants: (m: string) => (m === "religion" ? ["religion__religion"] : []),
  levels: ["newest", "countries"],
};
const defaults = { mode: "birthplace", level: "newest" };

test("valid values are read, invalid ones ignored", () => {
  assert.deepEqual(readState("#mode=religion&var=religion__religion&level=countries&region=us_county:06037&map=4/40/-100", valid), {
    mode: "religion", variant: "religion__religion", level: "countries", region: { file: "us_county", id: "06037" },
  });
  assert.deepEqual(readState("#mode=wealth&var=x&level=planet&region=nonsense", valid), {});
  assert.deepEqual(readState("#mode=birthplace&var=religion__religion", valid), { mode: "birthplace" });
  assert.deepEqual(readState("", valid), {});
});

test("writing keeps MapLibre's map parameter and leaves defaults out", () => {
  assert.equal(writeState("#map=4/40/-100", { mode: "religion", level: "countries" }, defaults),
    "#map=4/40/-100&mode=religion&level=countries");
  assert.equal(writeState("#map=4/40/-100&mode=religion", { mode: "birthplace", level: "newest" }, defaults), "#map=4/40/-100");
  assert.equal(writeState("", { mode: "birthplace" }, defaults), "");
});

test("a region id with a colon or slash survives the round trip", () => {
  const h = writeState("", { region: { file: "europe_LAU", id: "DEAZR-09162:09184" } }, defaults);
  assert.deepEqual(readState(h, valid).region, { file: "europe_LAU", id: "DEAZR-09162:09184" });
});
