/**
 * Reproducible measurement of the development data path (Phase 0b, R6). Runs in Node, no browser:
 *
 *   node scripts/measure-dev-data.ts            (from web/, after pipeline/build_dev_geojson.py)
 *
 * For every development GeoJSON of a world level (world.ts) it reports:
 *  - file size and JSON.parse time;
 *  - bytes sent to the MapLibre worker per repaint BEFORE R6 (setData with the visible features,
 *    geometry + every mode's breakdown string; measured as JSON length, a proxy for the
 *    structured clone) and AFTER R6 (the slim copy once per level, then an updateData diff);
 *  - paint computation time for a mode change and a threshold change, and the diff size of each.
 *
 * In-browser load time and frames per second are measured with `?perf` in the URL (console output and
 * `await measureFps()` in the console; see main.ts).
 */
import { readFileSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { PayloadCache, computePaint, paintDiff, splitCollection } from "../src/devdata.ts";
import { paintFor } from "../src/modes.ts";
import { versionFor, visibleFeatures } from "../src/versions.ts";
import { WORLD_LEVELS, layersFor, worldModes } from "../src/world.ts";

const DEV = join(dirname(fileURLToPath(import.meta.url)), "..", "public", "dev");
const mb = (n: number): string => (n / 1e6).toFixed(1);
const ms = (t: number): string => t.toFixed(0);

const files = [...new Set(WORLD_LEVELS.flatMap((l) => layersFor(l).map((s) => s.level.file)))];
const modes = worldModes().map((m) => m.key);

console.log("file | MB | parse ms | before: MB per repaint | after: MB once | mode change: diff MB, ms | threshold 10→20 %: diff MB, ms");
for (const file of files) {
  const path = join(DEV, `${file}.geojson`);
  let size: number;
  try {
    size = statSync(path).size;
  } catch {
    console.log(`${file} | missing (run pipeline/build_dev_geojson.py ${file})`);
    continue;
  }
  const text = readFileSync(path, "utf-8");
  let t = performance.now();
  const col = JSON.parse(text);
  const parseMs = performance.now() - t;
  const keys = modes.filter((k) => col.features.some((f: { properties: Record<string, unknown> }) => k in f.properties));
  const [m1, m2] = [keys[0] ?? modes[0], keys[1] ?? keys[0] ?? modes[0]];
  const before = JSON.stringify({ type: "FeatureCollection", features: visibleFeatures(col, m1) }).length;

  const split = splitCollection(col.features);
  const once = JSON.stringify(split.slim).length;
  const cache = new PayloadCache();
  const state = split.slim.features.map((f) => ({ ...f.properties }));
  const paint = (th: number) => (p: unknown) => {
    const r = paintFor(p, th, m1);
    return { fill: r.fill, pattern: r.pattern, hatchOpacity: r.hatchOpacity };
  };
  paintDiff(state, computePaint(split.payloads, cache, m1, versionFor(col, m1), paint(0.1)));
  t = performance.now();
  const modeDiff = paintDiff(state, computePaint(split.payloads, cache, m2, versionFor(col, m2), (p) => {
    const r = paintFor(p, 0.1, m2);
    return { fill: r.fill, pattern: r.pattern, hatchOpacity: r.hatchOpacity };
  }));
  const modeMs = performance.now() - t;
  t = performance.now();
  const thDiff = paintDiff(state, computePaint(split.payloads, cache, m2, versionFor(col, m2), (p) => {
    const r = paintFor(p, 0.2, m2);
    return { fill: r.fill, pattern: r.pattern, hatchOpacity: r.hatchOpacity };
  }));
  const thMs = performance.now() - t;
  console.log(
    [file, mb(size), ms(parseMs), mb(before), mb(once),
      `${mb(JSON.stringify(modeDiff).length)}, ${ms(modeMs)}`,
      `${mb(JSON.stringify(thDiff).length)}, ${ms(thMs)}`].join(" | "),
  );
}
