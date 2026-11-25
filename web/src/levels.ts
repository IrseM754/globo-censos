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
  /**
   * The only level of the countries it covers (first-level regions outside NUTS, e.g. Belarus and Ukraine oblasts, Moldova raioane, Georgia regions, Armenia marzes): drawn
   * under every option of the global Detail selector, and never the area's priority level.
   */
  always?: boolean;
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
  /** Municipalities (LAU 2024, merged-municipality boundaries, Kosovo and Georgia municipalities, Cyprus districts) of the national sources. */
  { id: "LAU", label: "level.eu.lau", priority: false, file: "europe_LAU" },
  /** First-level regions of countries outside NUTS (Belarus and Ukraine oblasts, Moldova raioane, Georgia regions, Armenia marzes, Greenland municipalities): drawn under every Detail option. */
  { id: "ADM1", label: "level.eu.adm1", priority: false, file: "europe_ADM1", always: true },
];

/** Canada: census divisions (the Census Profile used has no province rows). */
export const CANADA_LEVELS: GeoLevel[] = [
  { id: "census_division", label: "level.ca.census_division", priority: true, file: "canada_census_division" },
];

/** United Kingdom (Q25 = A): local authorities (April 2023) as priority, ITL1 regions. */
export const UK_LEVELS: GeoLevel[] = [
  { id: "local_authority", label: "level.uk.local_authority", priority: true, file: "uk_local_authority" },
  { id: "ITL1", label: "level.uk.itl1", priority: false, file: "uk_ITL1" },
];

export function defaultLevel(levels: GeoLevel[]): GeoLevel {
  return levels.find((l) => l.priority) ?? levels[0];
}
