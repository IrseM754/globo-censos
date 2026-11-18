/**
 * Map modes (Paradox style): every (layer, variable) pair is its own independent mode,
 * selectable by hand. There is no automatic hierarchy or fallback between modes.
 * Modes are grouped under the five base kinds only for display.
 */
import type { MessageKey } from "./i18n";
import { classifyRegion, type ModePayload } from "./styling.ts";
import { colorFor, residualFor } from "./palette.ts";
import { NODATA_BASE_COLOR, NODATA_PATTERN_ID, patternId } from "./hatch.ts";

export type ModeKind = "birthplace" | "ethnicity" | "nationality" | "language" | "religion";

export const MODE_KINDS: ModeKind[] = ["birthplace", "ethnicity", "nationality", "language", "religion"];

export interface MapMode {
  /** Property name in the features: "<layer>__<variable>" (see build_tiles.py). */
  key: string;
  kind: ModeKind;
  /** i18n key of the button label. */
  label: MessageKey;
  /** Exact census variable shown to the user (i18n key). */
  variableLabel: MessageKey;
  /** Optional caveat shown in the detail panel (i18n key). */
  note?: MessageKey;
}

/** Modes available for the United States (ACS 5-year). Other countries add theirs here. */
export const US_MODES: MapMode[] = [
  { key: "culture__foreign_born_place_of_birth", kind: "birthplace", label: "mode.us.birthplace", variableLabel: "variable.B05006" },
  { key: "culture__race_hispanic_origin", kind: "ethnicity", label: "mode.us.race", variableLabel: "variable.B03002" },
  { key: "culture__ancestry", kind: "ethnicity", label: "mode.us.ancestry", variableLabel: "variable.B04006" },
  { key: "culture__citizenship", kind: "nationality", label: "mode.us.citizenship", variableLabel: "variable.B05001" },
  { key: "language__language_at_home", kind: "language", label: "mode.us.language", variableLabel: "variable.C16001" },
  { key: "religion__religious_adherents", kind: "religion", label: "mode.us.religion", variableLabel: "variable.usrc2020", note: "note.usrc2020" },
];

/** Modes available for Europe (Eurostat Census 2021 hub, NUTS regions). */
export const EUROPE_MODES: MapMode[] = [
  { key: "culture__country_of_birth", kind: "birthplace", label: "mode.eu.birthplace", variableLabel: "variable.cens_21cob_r3" },
  { key: "culture__citizenship_country", kind: "nationality", label: "mode.eu.citizenship", variableLabel: "variable.cens_21ctz_r3" },
];

export interface PaintProps {
  fill: string;
  /** Hatch image id, or "" when the region is not hatched. */
  pattern: string;
  hatchOpacity: number;
  /** Colour/level needed to create the pattern image (empty when no hatch). */
  hatchColor: string;
  hatchLevel: number;
}

export function parsePayload(raw: unknown): ModePayload | null {
  if (typeof raw === "string") {
    try {
      return JSON.parse(raw) as ModePayload;
    } catch {
      return null;
    }
  }
  return (raw as ModePayload) ?? null;
}

/** Paint properties of one region for one mode (pure; colours from config/palette.yaml). */
export function paintFor(raw: unknown, threshold: number, modeKey?: string): PaintProps {
  const style = classifyRegion(parsePayload(raw), threshold, residualFor(modeKey));
  const color = (category: string): string => colorFor(modeKey, category);
  if (style.kind === "nodata") {
    return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, hatchColor: "", hatchLevel: 0 };
  }
  if (!style.hatch) {
    return { fill: color(style.primary), pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
  }
  const hatchColor = color(style.hatch.category);
  return {
    fill: color(style.primary),
    pattern: patternId(hatchColor, style.hatch.level),
    hatchOpacity: style.hatch.opacity,
    hatchColor,
    hatchLevel: style.hatch.level,
  };
}
