/**
 * Development GeoJSON on the map without re-sending it on every repaint (Phase 0b, R6). Pure module.
 *
 * Before: every repaint (mode change, threshold drag, level switch) called `setData` with the whole
 * collection: geometry plus one JSON string per mode and region (the full census breakdown), so tens
 * of MB were structured-cloned to the MapLibre worker and re-tiled each time.
 *
 * Now:
 *  - `splitCollection` keeps the breakdowns on the main thread (`payloads[i]`) and gives MapLibre a
 *    slim copy once per level: geometry, a numeric feature id and only the paint properties.
 *  - `paintDiff` compares the new paint of every feature with what the worker already has and returns
 *    only the changed features as a `GeoJSONSource.updateData` diff (no geometry).
 *  - Overlapping boundary versions (European NUTS 2021/2024, versions.ts) are all in the slim copy;
 *    the property `v` (1 = drawn in the current mode) is part of the paint and the layers filter on it.
 *  - `PayloadCache` parses each breakdown string at most once.
 */
import type { CategoryRow, ModePayload } from "./styling.ts";

export interface FeaturePaint {
  fill: string;
  pattern: string;
  hatchOpacity: number;
  /** 1 when the feature is drawn in the current mode (its boundary version), else 0. */
  v: number;
}

export interface SlimFeature {
  type: "Feature";
  id: number;
  geometry: unknown;
  properties: FeaturePaint;
}

export interface SourceFeature {
  type: "Feature";
  geometry: unknown;
  properties: Record<string, unknown>;
}

export interface SplitCollection {
  /** What MapLibre gets (sent once per level). */
  slim: { type: "FeatureCollection"; features: SlimFeature[] };
  /** Full properties (names, ids, mode breakdowns) by feature id, kept on the main thread. */
  payloads: Record<string, unknown>[];
}

export const EMPTY_PAINT: FeaturePaint = { fill: "rgba(0,0,0,0)", pattern: "", hatchOpacity: 0, v: 0 };

export function splitCollection(features: SourceFeature[]): SplitCollection {
  const slim: SlimFeature[] = [];
  const payloads: Record<string, unknown>[] = [];
  features.forEach((f, i) => {
    slim.push({ type: "Feature", id: i, geometry: f.geometry, properties: { ...EMPTY_PAINT } });
    payloads.push(f.properties);
  });
  return { slim: { type: "FeatureCollection", features: slim }, payloads };
}

export interface PropertyDiff {
  id: number;
  addOrUpdateProperties: { key: keyof FeaturePaint; value: string | number }[];
}

const KEYS: (keyof FeaturePaint)[] = ["fill", "pattern", "hatchOpacity", "v"];

/**
 * Changed properties of every feature whose paint differs from `current`; updates `current` in place
 * so it keeps mirroring what the worker holds.
 */
export function paintDiff(current: FeaturePaint[], next: FeaturePaint[]): PropertyDiff[] {
  const out: PropertyDiff[] = [];
  for (let i = 0; i < next.length; i++) {
    const a = current[i];
    const b = next[i];
    const changed = KEYS.filter((k) => a[k] !== b[k]).map((k) => ({ key: k, value: b[k] }));
    if (changed.length) {
      out.push({ id: i, addOrUpdateProperties: changed });
      current[i] = { ...b };
    }
  }
  return out;
}

/**
 * One mode's breakdowns as written by pipeline/build_dev_geojson.py (`<file>/<mode>.json`): names and source ids
 * once, then one row per feature.
 *  - v1: null or [year, source index, nodata flag, [name, share, value, ...]]
 *  - v2 (encode_mode, 2026-11-28): null | [year, source] ("no data") | [year, source, [name, count, ...]] (shares
 *    derived from the counts, in millionths) | [year, source, [name, millionths, count, ...], 1] (shares as published)
 */
export interface EncodedMode {
  v?: number;
  names: string[];
  sources: string[];
  rows: (unknown[] | null)[];
}

/** Older years of a mode (pipeline write_mode_files): the encoded payloads with the feature index of each. */
export interface EncodedHistory extends EncodedMode {
  features: number[];
}

/** Per feature id, its older payloads in file order (newest first), from a `.history.json` file. */
export function decodeHistory(enc: EncodedHistory): (ModePayload[] | undefined)[] {
  const out: (ModePayload[] | undefined)[] = [];
  decodeMode(enc).forEach((p, k) => {
    if (!p) return;
    const i = enc.features[k];
    (out[i] ??= []).push(p);
  });
  return out;
}

/** Shares travel as integer millionths (pipeline SHARE_SCALE). */
const SHARE_SCALE = 1_000_000;

/**
 * A breakdown kept in its encoded form (one flat number array per region): `cats` is decoded on each read and
 * never stored. Decoding every prefetched mode up front made millions of [name, share, value] arrays (over
 * 500 MB of JS heap with the municipalities, long GC pauses while panning); readers take what they need from
 * the rows they get and drop them.
 */
class EncodedPayload implements ModePayload {
  readonly year: number;
  readonly source_id: string;
  private readonly flat: number[];
  private readonly names: string[];
  /** 3: [name, share, value] triples (share as a fraction, v1; in millionths, v2); 2: [name, count] pairs (v2). */
  private readonly stride: 2 | 3;
  private readonly millionths: boolean;

  constructor(year: number, sourceId: string, flat: number[], names: string[], stride: 2 | 3 = 3, millionths = false) {
    this.year = year;
    this.source_id = sourceId;
    this.flat = flat;
    this.names = names;
    this.stride = stride;
    this.millionths = millionths;
  }

  get cats(): CategoryRow[] {
    const { flat, names } = this;
    if (this.stride === 2) {
      // Shares re-derived from the counts exactly as the pipeline checked them (Math.round of millionths).
      let total = 0;
      for (let i = 1; i < flat.length; i += 2) total += flat[i];
      const out = new Array<CategoryRow>(flat.length / 2);
      for (let i = 0, j = 0; i < flat.length; i += 2, j++) {
        out[j] = [names[flat[i]], Math.round((flat[i + 1] / total) * SHARE_SCALE) / SHARE_SCALE, flat[i + 1]];
      }
      return out;
    }
    const scale = this.millionths ? SHARE_SCALE : 1;
    const out = new Array<CategoryRow>(flat.length / 3);
    for (let i = 0, j = 0; i < flat.length; i += 3, j++) out[j] = [names[flat[i]], flat[i + 1] / scale, flat[i + 2]];
    return out;
  }

  toJSON(): ModePayload {
    return { year: this.year, source_id: this.source_id, cats: this.cats };
  }
}

/** Back to one ModePayload (or null) per feature, the same shape the breakdown strings had. */
export function decodeMode(enc: EncodedMode): (ModePayload | null)[] {
  const sources = enc.sources;
  const v2 = enc.v === 2;
  return enc.rows.map((row) => {
    if (!row) return null;
    const year = row[0] as number;
    const source = sources[row[1] as number];
    if (v2) {
      if (row.length === 2) return { year, source_id: source, nodata: true };
      const published = row.length > 3 && row[3] === 1;
      return new EncodedPayload(year, source, row[2] as number[], enc.names, published ? 3 : 2, published);
    }
    if (row[2]) return { year, source_id: source, nodata: true };
    return new EncodedPayload(year, source, row[3] as number[], enc.names);
  });
}

/** Parsed mode breakdowns, one parse per (feature, mode). */
export class PayloadCache {
  // One array per mode, indexed by feature id (no string key per lookup: R6, 78k municipalities per repaint).
  private cache = new Map<string, (ModePayload | null | undefined)[]>();

  get(featureId: number, modeKey: string, raw: unknown): ModePayload | null {
    // Breakdowns of the per-mode files are already objects (decodeMode): nothing to parse or remember.
    if (raw == null) return null;
    if (typeof raw !== "string") return raw as ModePayload;
    let byFeature = this.cache.get(modeKey);
    if (!byFeature) this.cache.set(modeKey, (byFeature = []));
    let hit = byFeature[featureId];
    if (hit === undefined) {
      hit = parse(raw);
      byFeature[featureId] = hit;
    }
    return hit;
  }
}

/**
 * Paint of every feature of a collection for one mode. `version` = boundary version drawn in this
 * mode (null when the collection has a single geometry); `paint` turns a parsed breakdown (or null)
 * into fill / pattern / hatch opacity.
 */
export function computePaint(
  payloads: Record<string, unknown>[],
  cache: PayloadCache,
  modeKey: string,
  version: string | null,
  paint: (payload: ModePayload | null) => Omit<FeaturePaint, "v">,
): FeaturePaint[] {
  return payloads.map((props, i) => {
    if (version !== null && props.boundary_version != null && props.boundary_version !== version) return { ...EMPTY_PAINT };
    return { ...paint(cache.get(i, modeKey, props[modeKey])), v: 1 };
  });
}

function parse(raw: unknown): ModePayload | null {
  if (raw == null) return null;
  if (typeof raw !== "string") return raw as ModePayload;
  try {
    return JSON.parse(raw) as ModePayload;
  } catch {
    return null;
  }
}

/**
 * Region properties of a tiled level (pipeline/build_dev_tiles.py, `<file>.props.json`): version info, mode list
 * and every feature's properties in columns; feature i is the tile feature with id i.
 */
export interface PropsFile {
  default_version?: string;
  mode_versions?: Record<string, string>;
  modes?: string[];
  /** Modes with older years in `<file>/<mode>.history.json` (timeline, Q84). */
  history?: string[];
  count: number;
  /** v1: rows of cells; v2 (pipeline/build_dev_tiles.py encode_props): one encoded column per property. */
  properties: { columns: string[]; rows: unknown[][] } | { v: 2; columns: Record<string, EncodedColumn> };
}

/** One property column of a v2 props file (pipeline/build_dev_tiles.py, encode_column). */
export type EncodedColumn =
  | { k: "const"; value: unknown }
  | { k: "sparse"; idx: number[]; of: EncodedColumn }
  | { k: "tuple"; fields: EncodedColumn[] }
  | { k: "dict"; values: unknown[]; codes: (number | null)[] }
  | { k: "plain"; values: unknown[] };

/** The cells of one encoded column (null = absent). */
export function decodeColumn(col: EncodedColumn, count: number): unknown[] {
  switch (col.k) {
    case "const":
      return new Array(count).fill(col.value);
    case "plain":
      return col.values;
    case "dict":
      return col.codes.map((c) => (c === null ? null : col.values[c]));
    case "sparse": {
      const out = new Array<unknown>(count).fill(null);
      const cells = decodeColumn(col.of, col.idx.length);
      col.idx.forEach((i, j) => void (out[i] = cells[j]));
      return out;
    }
    case "tuple": {
      const fields = col.fields.map((f) => decodeColumn(f, count));
      const out = new Array<unknown>(count);
      for (let i = 0; i < count; i++) {
        const cell = fields.map((f) => f[i] ?? null);
        out[i] = cell.every((x) => x === null) ? null : cell;
      }
      return out;
    }
  }
}

/** One properties object per feature (absent properties left out), in tile id order. */
export function propsFromColumns(file: PropsFile): Record<string, unknown>[] {
  const p = file.properties;
  if ("rows" in p) {
    return p.rows.map((row) => {
      const out: Record<string, unknown> = {};
      row.forEach((v, c) => {
        if (v !== null && v !== undefined) out[p.columns[c]] = v;
      });
      return out;
    });
  }
  const out: Record<string, unknown>[] = Array.from({ length: file.count }, () => ({}));
  for (const [name, col] of Object.entries(p.columns)) {
    decodeColumn(col, file.count).forEach((v, i) => {
      if (v !== null && v !== undefined) out[i][name] = v;
    });
  }
  return out;
}

/**
 * Tiled levels (R6 performance): the geometry comes from vector tiles and the paint lives in MapLibre
 * feature-state (fill colour, drawn flag, hatch opacity), which changes without re-parsing the tiles. The hatch
 * pattern cannot read feature-state, so the hatch layer gets a filter and pattern as expressions on the feature
 * id, rebuilt only when the hatched features or their patterns change.
 */
export interface TileLayerExpressions {
  /** Filter of the hatch layer: drawn features with a pattern. */
  hatched: unknown;
  /** `fill-pattern` value: pattern id per feature id. */
  pattern: unknown;
  /** Drawn features (0: the layers can be hidden, so their tiles are not even fetched) and hatched ones. */
  count: number;
  hatchCount: number;
  /** Identity of the hatch expressions, to skip re-sending them (and re-parsing the tiles) when unchanged. */
  signature: string;
}

const NONE: unknown = ["==", ["id"], -1];

export function tileLayerExpressions(paint: FeaturePaint[]): TileLayerExpressions {
  let count = 0;
  const byPattern = new Map<string, number[]>();
  paint.forEach((p, i) => {
    if (p.v !== 1) return;
    count++;
    if (!p.pattern) return;
    const list = byPattern.get(p.pattern);
    if (list) list.push(i);
    else byPattern.set(p.pattern, [i]);
  });
  const groups = [...byPattern.entries()];
  const hatchedIds = groups.flatMap(([, ids]) => ids).sort((a, b) => a - b);
  let pattern: unknown = "";
  if (groups.length === 1) pattern = groups[0][0];
  else if (groups.length > 1) pattern = ["match", ["id"], ...groups.flatMap(([id, ids]) => [ids, id]), groups[0][0]];
  return {
    hatched: hatchedIds.length ? ["match", ["id"], hatchedIds, true, false] : NONE,
    pattern,
    count,
    hatchCount: hatchedIds.length,
    signature: JSON.stringify(groups),
  };
}

/** Features whose feature-state (fill, hatch opacity) must change; updates `current` in place. */
export function stateChanges(current: FeaturePaint[], next: FeaturePaint[]): number[] {
  const out: number[] = [];
  for (let i = 0; i < next.length; i++) {
    const a = current[i];
    const b = next[i];
    if (!a || a.fill !== b.fill || a.hatchOpacity !== b.hatchOpacity || a.pattern !== b.pattern || a.v !== b.v) {
      out.push(i);
      current[i] = { ...b };
    }
  }
  return out;
}
