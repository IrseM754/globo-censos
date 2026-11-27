import { test } from "node:test";
import assert from "node:assert/strict";
import { dataConfig, devGeojsonUrl, devModeUrl, devPropsUrl, devTilesUrl, tilesUrl, tilesUrlProblem } from "../src/data-urls.ts";
import { EUROPE_LEVELS, US_LEVELS } from "../src/levels.ts";

test("without VITE_TILES_URL there is no tiles URL and dev GeoJSON uses the base path", () => {
  const cfg = dataConfig({ BASE_URL: "/" });
  assert.equal(cfg.tilesBase, null);
  assert.equal(tilesUrl("us_county", cfg), null);
  assert.equal(devGeojsonUrl("us_county", cfg), "/dev/us_county.geojson");
  assert.equal(devGeojsonUrl("us_state", dataConfig({ BASE_URL: "/globe" })), "/globe/dev/us_state.geojson");
  assert.equal(dataConfig({}).appBase, "/");
});

test("tiles base is trimmed of trailing slashes and gives pmtiles:// URLs", () => {
  const cfg = dataConfig({ VITE_TILES_URL: " https://tiles.example.org/v1/// " });
  assert.equal(cfg.tilesBase, "https://tiles.example.org/v1");
  assert.equal(tilesUrl("europe_NUTS3", cfg), "pmtiles://https://tiles.example.org/v1/europe_NUTS3.pmtiles");
});

test("tiles URL validation", () => {
  assert.match(tilesUrlProblem(undefined), /not set/);
  assert.match(tilesUrlProblem("  "), /not set/);
  assert.match(tilesUrlProblem("tiles/"), /absolute/);
  assert.match(tilesUrlProblem("http://tiles.example.org"), /https/);
  assert.match(tilesUrlProblem("https://tiles.example.org/?v=1"), /query/);
  assert.equal(tilesUrlProblem("https://tiles.example.org/v1"), "");
  assert.equal(tilesUrlProblem("http://localhost:8080/tiles"), "");
});

test("every level has a distinct file stem", () => {
  const files = [...US_LEVELS, ...EUROPE_LEVELS].map((l) => l.file);
  assert.equal(new Set(files).size, files.length);
  for (const f of files) assert.match(f, /^[a-z]+_[A-Za-z0-9]+$/);
});

test("each mode of a level has its own breakdown file next to the GeoJSON", () => {
  assert.equal(devModeUrl("us_county", "culture__ancestry", dataConfig({})), "/dev/us_county/culture__ancestry.json");
});

test("tiled development levels: properties JSON and absolute pmtiles:// URL under the base path", () => {
  const cfg = dataConfig({ BASE_URL: "/globe/" });
  assert.equal(devPropsUrl("europe_LAU", cfg), "/globe/dev/europe_LAU.props.json");
  assert.equal(devTilesUrl("europe_LAU", cfg, "http://localhost:5173"), "pmtiles://http://localhost:5173/globe/dev/europe_LAU.pmtiles");
});
