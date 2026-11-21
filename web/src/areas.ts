/**
 * Areas (country groups) the user can switch between. Each area has its own set of
 * geographic levels (Q3) and map modes (Q2); modes without data stay disabled.
 */
import type { MessageKey } from "./i18n";
import { CANADA_LEVELS, EUROPE_LEVELS, UK_LEVELS, US_LEVELS, type GeoLevel } from "./levels.ts";
import { CANADA_MODES, EUROPE_MODES, UK_MODES, US_MODES, type MapMode } from "./modes.ts";

export interface Area {
  id: string;
  label: MessageKey;
  center: [number, number];
  zoom: number;
  levels: GeoLevel[];
  modes: MapMode[];
}

export const AREAS: Area[] = [
  { id: "us", label: "area.us", center: [-98, 38], zoom: 1.5, levels: US_LEVELS, modes: US_MODES },
  { id: "canada", label: "area.canada", center: [-96, 58], zoom: 1.5, levels: CANADA_LEVELS, modes: CANADA_MODES },
  { id: "europe", label: "area.europe", center: [12, 50], zoom: 2.5, levels: EUROPE_LEVELS, modes: EUROPE_MODES },
  { id: "uk", label: "area.uk", center: [-3, 54.5], zoom: 4, levels: UK_LEVELS, modes: UK_MODES },
];
