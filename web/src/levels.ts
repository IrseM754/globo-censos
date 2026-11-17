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

export function defaultLevel(levels: GeoLevel[]): GeoLevel {
  return levels.find((l) => l.priority) ?? levels[0];
}
