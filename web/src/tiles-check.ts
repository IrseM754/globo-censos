/**
 * Development-only check page (tiles-check.html, not part of any build): renders one PMTiles file
 * produced by pipeline/build_tiles.py or pipeline/e2e_smoke.py from public/dev/<file>.pmtiles with
 * MapLibre and the same pmtiles:// protocol as main.ts, colouring each region by whether it has a
 * breakdown for the chosen mode. The result is exposed as `window.tilesCheck` for automated checks:
 * { header, rendered: [region_id, ...], withMode: n, mode }.
 * Query: ?file=si_NUTS3&mode=culture__ethnicity
 */
import { Map as MapLibreMap, addProtocol, setWorkerUrl } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import { PMTiles, Protocol } from "pmtiles";

setWorkerUrl(workerUrl);
const params = new URLSearchParams(location.search);
const file = params.get("file") ?? "si_NUTS3";
const mode = params.get("mode") ?? "culture__ethnicity";
const url = `${location.origin}/dev/${file}.pmtiles`;

const protocol = new Protocol();
addProtocol("pmtiles", protocol.tile);
const pm = new PMTiles(url);
protocol.add(pm);
const h = await pm.getHeader();

const map = new MapLibreMap({
  container: "map",
  style: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#dde3ea" } }] },
  bounds: [h.minLon, h.minLat, h.maxLon, h.maxLat],
  fitBoundsOptions: { padding: 20 },
});
map.on("load", () => {
  map.addSource("t", { type: "vector", url: `pmtiles://${url}` });
  map.addLayer({
    id: "fill", type: "fill", source: "t", "source-layer": "regions",
    paint: { "fill-color": ["case", ["has", mode], "#3b7dd8", "#bbbbbb"], "fill-opacity": 0.8 },
  });
  map.addLayer({ id: "line", type: "line", source: "t", "source-layer": "regions", paint: { "line-color": "#222", "line-width": 1 } });
  map.once("idle", () => {
    const feats = map.querySourceFeatures("t", { sourceLayer: "regions" });
    const rendered = [...new Set(feats.map((f) => String(f.properties.region_id)))].sort();
    const withMode = new Set(feats.filter((f) => f.properties[mode] !== undefined).map((f) => f.properties.region_id)).size;
    (window as unknown as { tilesCheck: unknown }).tilesCheck = { header: h, rendered, withMode, mode };
    console.log("tiles-check", JSON.stringify({ rendered, withMode, mode }));
  });
});
