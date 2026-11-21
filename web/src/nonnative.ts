/**
 * Non-native view of the place-of-birth and citizenship modes (task R2; pure, no MapLibre / DOM).
 *
 * In most European regions the largest group is the native population (median 88 %), so the
 * majority rule paints everything the same colour. In these modes, by default:
 *   fill  = family colour of the largest non-native category, mixed with a light neutral by the
 *           share of non-natives (sequential ramp, config/palette.yaml `non_native`);
 *   hatch = second non-native category, once it reaches the threshold *of the non-natives*.
 * Native / neutral categories of each source: config/natives.yaml (-> natives.json). Sources whose
 * table only covers the foreign-born population (`foreign_only`) are drawn at full strength.
 * Colouring only: the detail panel still lists every category as published.
 */
import natives from "./natives.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { familyColorFor, colorFor, residualFor, NON_NATIVE_RAMP, type NonNativeRamp } from "./palette.ts";
import { HATCH_LEVELS, hatchIntensity } from "./styling.ts";
import { parsePayload, type MapMode, type PaintProps } from "./modes.ts";
import { NODATA_BASE_COLOR, NODATA_PATTERN_ID, patternId } from "./hatch.ts";

interface NativeSpec {
  native: string[];
  neutral: string[];
  foreign_only: boolean;
}

const NATIVES = natives as Record<string, Record<string, NativeSpec>>;

/** Mode kinds that have a non-native view. */
export function hasNonNativeView(mode: Pick<MapMode, "kind">): boolean {
  return mode.kind === "birthplace" || mode.kind === "nationality";
}

export function nativeSpec(sourceId: string | undefined, modeKey: string): NativeSpec | undefined {
  return sourceId ? NATIVES[sourceId]?.[modeVariable(modeKey)] : undefined;
}

export interface NonNativeSummary {
  /** Share of non-natives among the classified population (1 for foreign-only tables). */
  foreignShare: number;
  /** Non-native categories by descending share: [category, share of all, share of non-natives]. */
  groups: [string, number, number][];
  foreignOnly: boolean;
}

/** Split a payload into natives and non-natives; null when the source has no native list. */
export function summarize(raw: unknown, modeKey: string): NonNativeSummary | null {
  const payload = parsePayload(raw);
  if (!payload || payload.nodata || !payload.cats?.length) return null;
  const spec = nativeSpec(payload.source_id, modeKey);
  if (!spec) return null;
  const isResidual = residualFor(modeKey);
  const native = new Set(spec.native);
  const neutral = new Set(spec.neutral);
  let total = 0;
  let foreign = 0;
  const groups: [string, number][] = [];
  for (const [cat, share] of payload.cats) {
    if (isResidual(cat) || neutral.has(cat)) continue;
    total += share;
    if (native.has(cat)) continue;
    foreign += share;
    if (share > 0) groups.push([cat, share]);
  }
  if (total <= 0) return null;
  groups.sort((a, b) => b[1] - a[1]);
  return {
    foreignShare: spec.foreign_only ? 1 : foreign / total,
    groups: groups.map(([c, s]) => [c, s, foreign > 0 ? s / foreign : 0]),
    foreignOnly: spec.foreign_only,
  };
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
  return Math.pow(x, ramp.gamma);
}

/** Paint of a region in the non-native view; null -> use the majority rule (no native list). */
export function nonNativePaint(raw: unknown, threshold: number, modeKey: string): PaintProps | null {
  const payload = parsePayload(raw);
  if (!payload || payload.nodata || !payload.cats?.length) {
    return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, hatchColor: "", hatchLevel: 0 };
  }
  const s = summarize(payload, modeKey);
  if (!s) return null;
  if (s.groups.length === 0) {
    return { fill: NON_NATIVE_RAMP.all_native_color, pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
  }
  const base = familyColorFor(modeKey, s.groups[0][0]);
  const fill = mix(NON_NATIVE_RAMP.low_color, base, rampPosition(s.foreignShare));
  const second = s.groups[1];
  if (!second || second[2] < threshold) {
    return { fill, pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
  }
  const intensity = hatchIntensity(second[2], threshold);
  const level = Math.min(HATCH_LEVELS, 1 + Math.floor(intensity * HATCH_LEVELS));
  const hatchColor = colorFor(modeKey, second[0]);
  return { fill, pattern: patternId(hatchColor, level), hatchOpacity: 0.3 + 0.7 * intensity, hatchColor, hatchLevel: level };
}
