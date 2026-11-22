/**
 * Data areas (country groups), each with its own geographic levels (Q3) and map modes (Q2).
 * Since R4 they are all drawn at once on a single Mercator world map (world.ts): an area is
 * a group of data files, not a view the user switches to.
 */
import type { MessageKey } from "./i18n";
import { CANADA_LEVELS, EUROPE_LEVELS, UK_LEVELS, US_LEVELS, type GeoLevel } from "./levels.ts";
import { CANADA_MODES, EUROPE_MODES, UK_MODES, US_MODES, type MapMode } from "./modes.ts";

export interface Area {
  id: "us" | "canada" | "europe" | "uk";
  label: MessageKey;
  levels: GeoLevel[];
  modes: MapMode[];
}

export const AREAS: Area[] = [
  { id: "us", label: "area.us", levels: US_LEVELS, modes: US_MODES },
  { id: "canada", label: "area.canada", levels: CANADA_LEVELS, modes: CANADA_MODES },
  { id: "europe", label: "area.europe", levels: EUROPE_LEVELS, modes: EUROPE_MODES },
  { id: "uk", label: "area.uk", levels: UK_LEVELS, modes: UK_MODES },
];
