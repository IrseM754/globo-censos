/**
 * Geographic levels per country (decision Q3): every level with official data is
 * selectable by hand, not just by zoom, and one level is marked as the priority one.
 */
import type { MessageKey } from "./i18n";

export interface GeoLevel {
  id: string;
  label: MessageKey;
  /** The priority level is the default one and is flagged in the selector. */
  priority: boolean;
  /**
   * File stem of the level's data: `dev/<file>.geojson` in development and `<file>.pmtiles` under
   * VITE_TILES_URL in a deployment build (see data-urls.ts).
   */
  file: string;
}

export const US_LEVELS: GeoLevel[] = [
  { id: "county", label: "level.us.county", priority: true, file: "us_county" },
  { id: "state", label: "level.us.state", priority: false, file: "us_state" },
];

/** Europe (Eurostat Census 2021 hub): NUTS3 is the priority level, NUTS2 and country are selectable. */
export const EUROPE_LEVELS: GeoLevel[] = [
  { id: "NUTS3", label: "level.eu.nuts3", priority: true, file: "europe_NUTS3" },
  { id: "NUTS2", label: "level.eu.nuts2", priority: false, file: "europe_NUTS2" },
  { id: "NUTS0", label: "level.eu.nuts0", priority: false, file: "europe_NUTS0" },
];

export function defaultLevel(levels: GeoLevel[]): GeoLevel {
  return levels.find((l) => l.priority) ?? levels[0];
}
