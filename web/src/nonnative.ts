/**
 * Non-native view of the place-of-birth and citizenship modes (task R2; pure, no MapLibre / DOM).
 *
 * In most European regions the largest group is the native population (median 88 %), so the
 * majority rule paints everything the same colour. In these modes, by default:
 *   fill  = family colour of the largest non-native category, mixed with a light neutral by the
 *           share of non-natives (sequential ramp, config/palette.yaml `non_native`);
 *   hatch = second non-native category, once it reaches the threshold *of the whole population* (as in every
 *           other mode; 2026-11-28, user report: a county with 2.3 % foreign-born was striped because its second
 *           group was 10 % of the foreigners, while a 4.1 % one was flat).
 * Native / neutral categories of each source: config/natives.yaml (-> natives.json). Sources whose
 * table only covers the foreign-born population (`foreign_only`) are shaded by their people's share of the
 * region's total population (official population statistic) when it is known, otherwise at full strength.
 * `partly_native` categories are native only for the part given, per region, by a published cross-table
 * (generated/native_fractions.json; e.g. Irish passports held by people born in Northern Ireland, Q31).
 * Colouring only: the detail panel still lists every category as published.
 */
import natives from "./natives.json" with { type: "json" };
import nativeFractions from "./generated/native_fractions.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { colorFor, residualFor, NON_NATIVE_RAMP, type NonNativeRamp } from "./palette.ts";
import { HATCH_LEVELS, hatchIntensity, type CategoryRow, type ModePayload } from "./styling.ts";
import { parsePayload, type MapMode, type PaintProps } from "./modes.ts";
import { NODATA_BASE_COLOR, NODATA_PATTERN_ID, patternId } from "./hatch.ts";

interface NativeSpec {
  native: string[];
  neutral: string[];
  foreign_only: boolean;
  partly_native?: string[];
  /** Non-native categories without a country: in the non-native share, never ranked (colour / hatch). */
  unranked?: string[];
}

const NATIVES = natives as Record<string, Record<string, NativeSpec>>;

/** A NativeSpec's lists as sets, built once per spec (summarize runs for every region on each repaint). */
interface NativeSets {
  native: Set<string>;
  neutral: Set<string>;
  partly: Set<string>;
  unranked: Set<string>;
}
const SETS = new WeakMap<NativeSpec, NativeSets>();
function setsOf(spec: NativeSpec): NativeSets {
  let s = SETS.get(spec);
  if (!s) {
    s = {
      native: new Set(spec.native),
      neutral: new Set(spec.neutral),
      partly: new Set(spec.partly_native ?? []),
      unranked: new Set(spec.unranked ?? []),
    };
    SETS.set(spec, s);
  }
  return s;
}
/** {source_id: {variable: {region_id: {category: native fraction}}}} (pipeline/build_native_fractions.py). */
const FRACTIONS = nativeFractions as Record<string, Record<string, Record<string, Record<string, number>>>>;

/** Native fraction of a partly-native category in a region (0 when the cross-table has no figure). */
export function nativeFraction(sourceId: string, modeKey: string, regionId: string | undefined, category: string): number {
  if (!regionId) return 0;
  return FRACTIONS[sourceId]?.[modeVariable(modeKey)]?.[regionId]?.[category] ?? 0;
}

/** Mode kinds that have a non-native view. */
export function hasNonNativeView(mode: Pick<MapMode, "kind">): boolean {
  return mode.kind === "birthplace" || mode.kind === "nationality";
}

export function nativeSpec(sourceId: string | undefined, modeKey: string): NativeSpec | undefined {
  return sourceId ? NATIVES[sourceId]?.[modeVariable(modeKey)] : undefined;
}

export interface NonNativeSummary {
  /** Share of non-natives among the classified population (foreign-only tables: of the total population when
   * it is given, else 1). */
  foreignShare: number;
  /** Non-native categories by descending share: [category, share of all, share of non-natives]. */
  groups: [string, number, number][];
  foreignOnly: boolean;
}

/**
 * Split a payload into natives and non-natives; null when the source has no native list. `regionId` is needed only
 * for sources with partly-native categories (their native part is looked up per region).
 */
export function summarize(raw: unknown, modeKey: string, regionId?: string, population?: number | null): NonNativeSummary | null {
  const payload = parsePayload(raw);
  // `cats` may be decoded on each read (devdata.ts EncodedPayload): read it once.
  const cats = payload && !payload.nodata ? payload.cats : undefined;
  if (!payload || !cats?.length) return null;
  return summarizeCats(payload, cats, modeKey, regionId, population);
}

function summarizeCats(
  payload: ModePayload,
  cats: CategoryRow[],
  modeKey: string,
  regionId?: string,
  population?: number | null,
): NonNativeSummary | null {
  const spec = nativeSpec(payload.source_id, modeKey);
  if (!spec) return null;
  const isResidual = residualFor(modeKey);
  const { native, neutral, partly, unranked } = setsOf(spec);
  let total = 0;
  let foreign = 0;
  let counted = 0;   // people of the table (foreign-only sources: share of the total population)
  const groups: [string, number][] = [];
  for (const [cat, share, value] of cats) {
    counted += value;
    if (isResidual(cat) || neutral.has(cat)) continue;
    total += share;
    if (native.has(cat)) continue;
    const part = partly.has(cat) ? share * (1 - nativeFraction(payload.source_id, modeKey, regionId, cat)) : share;
    foreign += part;
    if (part > 0 && !unranked.has(cat)) groups.push([cat, part]);
  }
  if (total <= 0) return null;
  groups.sort((a, b) => b[1] - a[1]);
  return {
    foreignShare: spec.foreign_only
      ? (typeof population === "number" && population > 0 ? Math.min(1, counted / population) : 1)
      : foreign / total,
    groups: groups.map(([c, s]) => [c, s, foreign > 0 ? s / foreign : 0]),
    foreignOnly: spec.foreign_only,
  };
}

// Non-native summary of a region for painting (its two largest groups only), per payload object: it does not depend
// on the threshold, so a threshold drag or a return to the mode reuses it instead of re-reading the breakdown.
// NO_CATS marks a payload without any category (painted as "no data").
const NO_CATS = "no-cats";
type CachedSummary = NonNativeSummary | null | typeof NO_CATS;
const SUMMARIES = new WeakMap<object, Map<string, CachedSummary>>();
function cachedSummary(payload: ModePayload, modeKey: string, regionId?: string, population?: number | null): CachedSummary {
  let byKey = SUMMARIES.get(payload);
  if (!byKey) SUMMARIES.set(payload, (byKey = new Map()));
  const k = `${modeKey}|${regionId ?? ""}|${population ?? ""}`;
  let s = byKey.get(k);
  if (s === undefined) {
    const cats = payload.cats; // decoded only on the first paint of this region in this mode
    if (!cats?.length) s = NO_CATS;
    else {
      s = summarizeCats(payload, cats, modeKey, regionId, population);
      if (s) s = { ...s, groups: s.groups.slice(0, 2) };
    }
    byKey.set(k, s);
  }
  return s;
}

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1, 7), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/** Linear mix of two #rrggbb colours (t = 0 -> a, 1 -> b). */
export function mix(a: string, b: string, t: number): string {
  const [ra, ga, ba] = hexToRgb(a);
  const [rb, gb, bb] = hexToRgb(b);
  const c = (x: number, y: number) => Math.round(x + (y - x) * t).toString(16).padStart(2, "0");
  return `#${c(ra, rb)}${c(ga, gb)}${c(ba, bb)}`;
}

/** Ramp position 0..1 of a non-native share. */
export function rampPosition(foreignShare: number, ramp: NonNativeRamp = NON_NATIVE_RAMP): number {
  const x = Math.min(1, Math.max(0, foreignShare / ramp.full_share));
  if (x === 0) return 0;
  const min = ramp.min_mix ?? 0;
  return min + (1 - min) * Math.pow(x, ramp.gamma);
}

/** Paint of a region in the non-native view; null -> use the majority rule (no native list). */
export function nonNativePaint(
  raw: unknown,
  threshold: number,
  modeKey: string,
  regionId?: string,
  population?: number | null,
): PaintProps | null {
  const payload = parsePayload(raw);
  const s = payload && !payload.nodata ? cachedSummary(payload, modeKey, regionId, population) : NO_CATS;
  if (s === NO_CATS) {
    return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, hatchColor: "", hatchLevel: 0 };
  }
  if (!s) return null;
  if (!payload) return null;
  if (s.groups.length === 0) {
    return { fill: NON_NATIVE_RAMP.all_native_color, pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
  }
  // The category's own shade, not the family base: neighbours whose largest group is another country
  // of the same continent (e.g. United Kingdom vs Italy) must look different (user request 2026-11-26).
  const base = colorFor(modeKey, s.groups[0][0], payload.source_id, regionId);
  const fill = mix(NON_NATIVE_RAMP.low_color, base, rampPosition(s.foreignShare));
  const second = s.groups[1];
  // Share of the population: share of the non-natives x non-native share (foreign-only tables without a known
  // population have foreignShare 1, i.e. their table share).
  const popShare = second ? second[2] * s.foreignShare : 0;
  if (!second || popShare < threshold) {
    return { fill, pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
  }
  const intensity = hatchIntensity(popShare, threshold);
  const level = Math.min(HATCH_LEVELS, 1 + Math.floor(intensity * HATCH_LEVELS));
  const hatchColor = colorFor(modeKey, second[0], payload.source_id, regionId);
  return { fill, pattern: patternId(hatchColor, level), hatchOpacity: 0.3 + 0.7 * intensity, hatchColor, hatchLevel: level };
}
