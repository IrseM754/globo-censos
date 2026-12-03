/**
 * Single Mercator world map (Phase 0b, R4; CLAUDE.md "Cobertura geográfica y tipo de mapa").
 *
 * Every covered area (United States, Canada, Europe, United Kingdom) is drawn at the same time,
 * with no area selector. Pure module (no MapLibre / DOM):
 *
 *  - WORLD_LEVELS: the global "Detail" selector. Each option applies to every area its equivalent
 *    level(s), drawn bottom to top (Europe's municipalities sit on top of NUTS 3, which shows
 *    through where a country has no municipal data; the first-level regions of countries outside NUTS, such
 *    as the Belarus and Ukraine oblasts, the Moldova raioane, the Georgia regions and the Armenia marzes, are their only level and are drawn under every option). Every official level stays reachable by hand
 *    (Q3). The default option is "Countries" (every country as a whole, user review 2026-12-03); "Newest data"
 *    (F3, Q58.4) draws each country at the level of its newest figures in the current mode (newest.ts).
 *  - worldModes(): every map mode of every area, listed once per mode key. A key shared by several
 *    areas (e.g. "religion__religion") is one button: each region keeps its own census variable,
 *    which the tooltip and the panel always name (as the European national modes already do).
 *    Areas without that key show their regions as "no data".
 */
import type { MessageKey } from "./i18n";
import { AREAS, type Area } from "./areas.ts";
import type { GeoLevel } from "./levels.ts";
import { MODE_KINDS, type MapMode } from "./modes.ts";

export type AreaId = "us" | "canada" | "europe" | "uk";

export interface WorldLevel {
  id: string;
  label: MessageKey;
  priority: boolean;
  /** Area -> level ids of that area, bottom to top. */
  layers: Record<AreaId, string[]>;
  /**
   * F3 (Q58.4): draw each country only at the one of these levels that holds its newest data in the
   * current mode (newest.ts); ties go to NEWEST_TIE_ORDER.
   */
  newest?: boolean;
}

/**
 * Tie order of the "Newest data" level (and level of countries without data in the mode): each area's
 * priority level first, then the finer levels, then the coarser ones. Design decision, easy to change.
 */
export const NEWEST_TIE_ORDER: Record<AreaId, string[]> = {
  us: ["county", "state", "nation"],
  canada: ["census_division", "province", "country"],
  europe: ["ADM1", "NUTS3", "LAU", "NUTS2", "NUTS0"],
  uk: ["local_authority", "ITL1", "nation"],
};

/**
 * Order of the Detail selector, coarse to fine (user review 2026-12-03): the default view shows every country as a
 * whole, the same unit everywhere, and the user drills down by hand to large regions, regions and municipalities.
 * "Newest data" (each country at the level of its newest figures, F3) stays available as the last option.
 */
export const WORLD_LEVELS: WorldLevel[] = [
  {
    id: "countries",
    label: "level.world.countries",
    priority: true,
    layers: { us: ["nation"], canada: ["country"], europe: ["ADM1", "NUTS0"], uk: ["nation"] },
  },
  {
    id: "large_regions",
    label: "level.world.large_regions",
    priority: false,
    layers: { us: ["state"], canada: ["province"], europe: ["ADM1", "NUTS2"], uk: ["ITL1"] },
  },
  {
    id: "regions",
    label: "level.world.regions",
    priority: false,
    layers: { us: ["county"], canada: ["census_division"], europe: ["ADM1", "NUTS3"], uk: ["local_authority"] },
  },
  {
    id: "municipalities",
    label: "level.world.municipalities",
    priority: false,
    layers: { us: ["county"], canada: ["census_division"], europe: ["ADM1", "NUTS3", "LAU"], uk: ["local_authority"] },
  },
  {
    id: "newest",
    label: "level.world.newest",
    priority: false,
    newest: true,
    layers: {
      us: ["nation", "state", "county"],
      canada: ["country", "province", "census_division"],
      europe: ["ADM1", "NUTS0", "NUTS2", "NUTS3", "LAU"],
      uk: ["nation", "ITL1", "local_authority"],
    },
  },
];

/**
 * Initial view on wider screens: everything covered at once, fitted to the window (review with the user 2026-11-30:
 * the fixed North Atlantic view left most of the United States off a narrower window). West = mainland Alaska,
 * east = the Urals, south = Puerto Rico and Hawaii, north = the populated Arctic (the far Arctic islands of Canada
 * and Greenland would make everything else small in Mercator). Design decision, revisable.
 */
export const COVERED_BOUNDS: [[number, number], [number, number]] = [[-168, 17], [62, 72]];
/** Fallback centre and zoom before the window is measured (also the constructor's view). */
export const INITIAL_VIEW = { center: [-40, 50] as [number, number], zoom: 1.8 };
/** Initial view on phone-sized screens (<= 640 px wide): the North Atlantic view leaves mostly ocean in the middle
 * of a portrait screen, so it opens on Europe; North America is a pan away. Design decision, revisable. */
export const SMALL_SCREEN_VIEW = { center: [14, 53] as [number, number], zoom: 2.2 };

/** Order of the areas when listing modes and naming a shared mode (first area wins the label). */
export const MODE_AREA_ORDER: AreaId[] = ["europe", "uk", "canada", "us"];

export interface WorldMode {
  key: string;
  kind: MapMode["kind"];
  /** Button label: the label of the first area (MODE_AREA_ORDER) that has the mode. */
  label: MessageKey;
  /** The mode as defined by each area that publishes it (variable label, note). */
  byArea: Partial<Record<AreaId, MapMode>>;
}

function area(id: AreaId): Area {
  const a = AREAS.find((x) => x.id === id);
  if (!a) throw new Error(`unknown area ${id}`);
  return a;
}

/** One layer to draw: an area's level. */
export interface LayerSpec {
  area: AreaId;
  level: GeoLevel;
}

/** Layers of a world level, bottom to top (areas never overlap, so their order is irrelevant). */
export function layersFor(level: WorldLevel): LayerSpec[] {
  const out: LayerSpec[] = [];
  for (const id of MODE_AREA_ORDER) {
    for (const levelId of level.layers[id]) {
      const l = area(id).levels.find((x) => x.id === levelId);
      if (!l) throw new Error(`area ${id} has no level ${levelId}`);
      out.push({ area: id, level: l });
    }
  }
  return out;
}

export function defaultWorldLevel(): WorldLevel {
  return WORLD_LEVELS.find((l) => l.priority) ?? WORLD_LEVELS[0];
}

/** Every mode of every area, once per key, grouped by kind (MODE_KINDS order). */
export function worldModes(): WorldMode[] {
  const byKey = new Map<string, WorldMode>();
  for (const id of MODE_AREA_ORDER) {
    for (const m of area(id).modes) {
      const w = byKey.get(m.key);
      if (w) {
        if (w.kind !== m.kind) throw new Error(`mode ${m.key} has two kinds`);
        w.byArea[id] = m;
      } else {
        byKey.set(m.key, { key: m.key, kind: m.kind, label: m.label, byArea: { [id]: m } });
      }
    }
  }
  const all = [...byKey.values()];
  return MODE_KINDS.flatMap((k) => all.filter((m) => m.kind === k));
}

/** The mode as an area defines it, or a stand-in (button label, first area's variable) when the area lacks it. */
export function modeForArea(mode: WorldMode, areaId: AreaId): MapMode {
  const own = mode.byArea[areaId];
  if (own) return own;
  const first = Object.values(mode.byArea)[0]!;
  return { ...first, note: undefined };
}
