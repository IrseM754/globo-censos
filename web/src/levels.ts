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
  /** Development GeoJSON URL (replaced by PMTiles once tippecanoe works). */
  devUrl: string;
}

export const US_LEVELS: GeoLevel[] = [
  { id: "county", label: "level.us.county", priority: true, devUrl: "/dev/us_county.geojson" },
  { id: "state", label: "level.us.state", priority: false, devUrl: "/dev/us_state.geojson" },
];

/** Europe (Eurostat Census 2021 hub): NUTS3 is the priority level, NUTS2 and country are selectable. */
export const EUROPE_LEVELS: GeoLevel[] = [
  { id: "NUTS3", label: "level.eu.nuts3", priority: true, devUrl: "/dev/europe_NUTS3.geojson" },
  { id: "NUTS2", label: "level.eu.nuts2", priority: false, devUrl: "/dev/europe_NUTS2.geojson" },
  { id: "NUTS0", label: "level.eu.nuts0", priority: false, devUrl: "/dev/europe_NUTS0.geojson" },
];

export function defaultLevel(levels: GeoLevel[]): GeoLevel {
  return levels.find((l) => l.priority) ?? levels[0];
}
