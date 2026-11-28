/**
 * Category colours by family (generated from config/palette.yaml by pipeline/build_palette.py).
 * Design decision, easy to change: edit the YAML and regenerate palette.json.
 */
import palette from "./palette.json" with { type: "json" };
import natives from "./natives.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { isResidualDefault, provisionalColor } from "./styling.ts";

interface ModePalette {
  colors: Record<string, string>;
  family: Record<string, string>;
  residual: string[];
  /** Colour of a "home" category (a country's own name, e.g. "Estonia") where it is a foreign country. */
  abroad_colors?: Record<string, string>;
  abroad_family?: Record<string, string>;
}

export interface NonNativeRamp {
  low_color: string;
  full_share: number;
  gamma: number;
  all_native_color: string;
  /** Minimum mix towards the category colour once a region has any non-natives (keeps the hue readable). */
  min_mix?: number;
}

interface Palette {
  families: Record<string, { color: string; label: string }>;
  modes: Record<string, ModePalette>;
  non_native: NonNativeRamp;
}

const PALETTE = palette as Palette;
/** {source_id: {variable: {native, partly_native, ...}}} (config/natives.yaml). */
const NATIVES = natives as Record<string, Record<string, { native: string[]; partly_native?: string[] }>>;

/**
 * Whether a "home" category is a foreign country for this source: the source has a native list
 * (config/natives.yaml) and the category is not on it (e.g. "Estonia" in Finland's register).
 * Without a source or a native list the category keeps its home colour.
 */
function isAbroad(modeKey: string, category: string, sourceId: string | undefined): boolean {
  if (!sourceId || !PALETTE.modes[modeKey]?.abroad_colors?.[category]) return false;
  const spec = NATIVES[sourceId]?.[modeVariable(modeKey)];
  if (!spec) return false;
  return !spec.native.includes(category) && !(spec.partly_native ?? []).includes(category);
}
const residualSets = new Map<string, Set<string>>(
  Object.entries(PALETTE.modes).map(([k, m]) => [k, new Set(m.residual)]),
);

/**
 * Colour of a category in a mode; categories missing from the palette get a stable fallback hue.
 * With `sourceId`, a country's own name is painted "home" only where that source counts it as native.
 */
export function colorFor(modeKey: string | undefined, category: string, sourceId?: string): string {
  if (modeKey && isAbroad(modeKey, category, sourceId)) return PALETTE.modes[modeKey].abroad_colors![category];
  const c = modeKey ? PALETTE.modes[modeKey]?.colors[category] : undefined;
  return c ?? provisionalColor(category);
}

/** Predicate of the categories that never paint or hatch a region in this mode. */
export function residualFor(modeKey: string | undefined): (category: string) => boolean {
  const set = modeKey ? residualSets.get(modeKey) : undefined;
  return (category) => isResidualDefault(category) || (set?.has(category) ?? false);
}

/** Families used by a mode, in display order, for the legend: [label, colour]. */
export function familiesFor(modeKey: string | undefined): [string, string][] {
  const m = modeKey ? PALETTE.modes[modeKey] : undefined;
  if (!m) return [];
  const ids = [...new Set(Object.values(m.family))].sort();
  return ids.map((id) => [PALETTE.families[id].label, PALETTE.families[id].color]);
}

/** Family colour of a category (the base hue of its family); category colour when it has no family. */
export function familyColorFor(modeKey: string | undefined, category: string, sourceId?: string): string {
  const m = modeKey ? PALETTE.modes[modeKey] : undefined;
  const fam = modeKey && isAbroad(modeKey, category, sourceId) ? m?.abroad_family?.[category] : m?.family[category];
  return fam ? PALETTE.families[fam].color : colorFor(modeKey, category, sourceId);
}

/** Shade ramp of the non-native view (config/palette.yaml `non_native`). */
export const NON_NATIVE_RAMP: NonNativeRamp = PALETTE.non_native;

/** Sample colours for the legend's ramp and hatching swatches (families "europe" and "home" of config/palette.yaml). */
export const LEGEND_SAMPLE = { fill: PALETTE.families.europe.color, hatch: PALETTE.families.home.color };
