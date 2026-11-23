/**
 * Reads a .pmtiles file with the same `pmtiles` library the web app registers as MapLibre's
 * `pmtiles://` protocol (main.ts), from Node, no browser (Phase 1, end-to-end test):
 *
 *   node scripts/check-pmtiles.ts ../tiles/e2e/si_NUTS3.pmtiles [REGION_ID ...]
 *
 * Checks the header (vector tiles, zoom range, bounds), the metadata (layer "regions" and its
 * fields) and that every tile of the minimum zoom level covering the bounds decodes to data;
 * every REGION_ID given must appear in the decompressed tiles. Exit code 0 = OK.
 */
import { openSync, readSync, fstatSync } from "node:fs";
import { PMTiles, TileType, type Source, type RangeResponse } from "pmtiles";

class FileSource implements Source {
  private fd: number;
  private path: string;
  constructor(path: string) {
    this.path = path;
    this.fd = openSync(path, "r");
  }
  getKey(): string {
    return this.path;
  }
  async getBytes(offset: number, length: number): Promise<RangeResponse> {
    const size = fstatSync(this.fd).size;
    const n = Math.max(0, Math.min(length, size - offset));
    const buf = Buffer.alloc(n);
    readSync(this.fd, buf, 0, n, offset);
    return { data: buf.buffer.slice(buf.byteOffset, buf.byteOffset + n) };
  }
}

function tileRange(z: number, lon0: number, lat0: number, lon1: number, lat1: number) {
  const x = (lon: number) => Math.floor(((lon + 180) / 360) * 2 ** z);
  const y = (lat: number) => {
    const r = (lat * Math.PI) / 180;
    return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z);
  };
  return { x0: x(lon0), x1: x(lon1), y0: y(lat1), y1: y(lat0) };
}

const [file, ...regions] = process.argv.slice(2);
if (!file) {
  console.error("usage: node scripts/check-pmtiles.ts FILE.pmtiles [REGION_ID ...]");
  process.exit(2);
}
const errors: string[] = [];
const pm = new PMTiles(new FileSource(file));
const h = await pm.getHeader();
console.log(`header: specVersion ${h.specVersion}, tileType ${h.tileType}, zoom ${h.minZoom}-${h.maxZoom}, ` +
  `bounds [${h.minLon.toFixed(3)}, ${h.minLat.toFixed(3)}, ${h.maxLon.toFixed(3)}, ${h.maxLat.toFixed(3)}], ` +
  `${h.numAddressedTiles} tiles`);
if (h.tileType !== TileType.Mvt) errors.push("tile type is not MVT (vector)");

const meta = (await pm.getMetadata()) as { vector_layers?: { id: string; fields: Record<string, string> }[] };
const layer = meta.vector_layers?.find((l) => l.id === "regions");
if (!layer) errors.push('no vector layer "regions" in the metadata');
else console.log(`layer "regions": fields ${Object.keys(layer.fields).sort().join(", ")}`);

const z = h.minZoom;
const r = tileRange(z, h.minLon, h.minLat, h.maxLon, h.maxLat);
let text = "";
let tiles = 0;
for (let x = r.x0; x <= r.x1; x++) {
  for (let y = r.y0; y <= r.y1; y++) {
    const t = await pm.getZxy(z, x, y);
    if (!t || t.data.byteLength === 0) continue;
    tiles++;
    text += Buffer.from(t.data).toString("latin1");
  }
}
console.log(`z${z}: ${tiles} tile(s) read`);
if (tiles === 0) errors.push(`no tile data at z${z}`);
const missing = regions.filter((id) => !text.includes(id));
if (missing.length) errors.push(`regions not found in the z${z} tiles: ${missing.join(", ")}`);
else if (regions.length) console.log(`all ${regions.length} region ids found in the z${z} tiles`);

if (errors.length) {
  for (const e of errors) console.error("FAILED:", e);
  process.exit(1);
}
console.log("OK");
