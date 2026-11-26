/**
 * Category colours by family (generated from config/palette.yaml by pipeline/build_palette.py).
 * Design decision, easy to change: edit the YAML and regenerate palette.json.
 */
import palette from "./palette.json" with { type: "json" };
import { isResidualDefault, provisionalColor } from "./styling.ts";

interface ModePalette {
  colors: Record<string, string>;
  family: Record<string, string>;
  residual: string[];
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
const residualSets = new Map<string, Set<string>>(
  Object.entries(PALETTE.modes).map(([k, m]) => [k, new Set(m.residual)]),
);

/** Colour of a category in a mode; categories missing from the palette get a stable fallback hue. */
export function colorFor(modeKey: string | undefined, category: string): string {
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
export function familyColorFor(modeKey: string | undefined, category: string): string {
  const fam = modeKey ? PALETTE.modes[modeKey]?.family[category] : undefined;
  return fam ? PALETTE.families[fam].color : colorFor(modeKey, category);
}

/** Shade ramp of the non-native view (config/palette.yaml `non_native`). */
export const NON_NATIVE_RAMP: NonNativeRamp = PALETTE.non_native;
