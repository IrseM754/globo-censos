import { test } from "node:test";
import assert from "node:assert/strict";
import { fill, linkify, sourceLink, variableLabel } from "../src/sources-model.ts";

test("linkify keeps trailing punctuation out of links", () => {
  const parts = linkify("See https://example.org/terms). Then more.");
  assert.deepEqual(parts, [
    { text: "See " },
    { text: "https://example.org/terms", href: "https://example.org/terms" },
    { text: "). Then more." },
  ]);
});

test("linkify on plain text returns one part", () => {
  assert.deepEqual(linkify("CC BY 4.0"), [{ text: "CC BY 4.0" }]);
});

test("template URLs are not offered as links", () => {
  assert.equal(sourceLink({ source_id: "a/b", title: "x", url: "https://x.org/api/{en|et}/t" }), undefined);
  assert.equal(sourceLink({ source_id: "a/b", title: "x", url: "https://x.org/data.csv" }), "https://x.org/data.csv");
});

test("variable labels drop the layer and underscores", () => {
  assert.equal(variableLabel("culture/country_of_birth"), "country of birth");
  assert.equal(fill("{n} sources", { n: "3" }), "3 sources");
});
