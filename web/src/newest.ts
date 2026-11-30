/**
 * "Newest data" detail level (Phase 0c F3, QUESTIONS.md Q58.4; pure module, no MapLibre / DOM).
 *
 * Every level keeps showing its own newest figures, and the default view draws each country at the
 * level that holds its newest data in the current mode: Denmark's citizenship by municipality
 * (1 Oct 2026) instead of its 2021 census regions, a country whose newest register is national as a
 * whole country, and so on. Figures are never split or moved between levels: a country is simply drawn
 * with the geometry and data of one of its levels.
 *
 * For each (area, country) the level with the latest reference year among its drawn features wins;
 * ties go to a level that subdivides the country over one that draws it as a single region, then (and countries
 * without data in the mode) to the first level of the area's tie order
 * (world.ts NEWEST_TIE_ORDER: the area's priority level first).
 */

export interface NewestLayerInput {
  area: string;
  levelId: string;
  /** Country code of each feature (null/undefined: the whole area is one group, e.g. U.S. counties and states). */
  countries: (string | null | undefined)[];
  /** Mode key drawn by each feature (null = not drawn: another boundary version or no candidate key). */
  keys: (string | null)[];
  /** Reference year drawn by each feature (null = not drawn or "no data"). */
  years: (number | null)[];
  /** Official code of each feature (hierarchical codes such as NUTS: a parent's code is a prefix of its units'). */
  regionIds?: (string | null | undefined)[];
}

/**
 * Gaps of the chosen level filled by the parent region (user request 2026-11-29, "there is no data in certain parts
 * of Germany"): a unit without figures in the mode (e.g. the Saarland districts, published by Germany's register of
 * foreigners only for the whole Land) is not drawn and its parent of the listed level shows through, with the
 * parent's own name and figures (never split). Area -> child level -> parent levels, nearest first. The parent
 * layers are drawn below the finer ones (world.ts), so the parent is visible only where its units have no data.
 */
export const GAP_PARENTS: Record<string, Record<string, string[]>> = {
  europe: { NUTS3: ["NUTS2"] },
};

/** Level chosen for each group, and the per-feature mask (true = keep drawing it). */
export interface NewestResult {
  /** "<area>:<country>" -> level id. */
  chosen: Map<string, string>;
  keep: boolean[][];
}

const groupOf = (area: string, country: string | null | undefined): string => `${area}:${country ?? ""}`;

// Group key of every feature, per countries array and area (callers that keep the array get it built once).
const GROUP_KEYS = new WeakMap<(string | null | undefined)[], Map<string, string[]>>();
function groupKeys(area: string, countries: (string | null | undefined)[]): string[] {
  let byArea = GROUP_KEYS.get(countries);
  if (!byArea) GROUP_KEYS.set(countries, (byArea = new Map()));
  let keys = byArea.get(area);
  if (!keys) byArea.set(area, (keys = countries.map((c) => groupOf(area, c))));
  return keys;
}

export function pickNewestLevels(
  layers: NewestLayerInput[],
  tieOrder: Record<string, string[]>,
  gapParents: Record<string, Record<string, string[]>> = GAP_PARENTS,
): NewestResult {
  // group -> level -> {drawn, year}
  const stats = new Map<string, Map<string, { drawn: boolean; year: number | null; features: number }>>();
  for (const l of layers) {
    const groups = groupKeys(l.area, l.countries);
    l.keys.forEach((key, i) => {
      if (key === null) return;
      const g = groups[i];
      let byLevel = stats.get(g);
      if (!byLevel) stats.set(g, (byLevel = new Map()));
      const s = byLevel.get(l.levelId) ?? { drawn: true, year: null, features: 0 };
      s.features++;
      const y = l.years[i];
      if (typeof y === "number" && (s.year === null || y > s.year)) s.year = y;
      byLevel.set(l.levelId, s);
    });
  }
  const chosen = new Map<string, string>();
  for (const [g, byLevel] of stats) {
    const area = g.slice(0, g.indexOf(":"));
    const order = tieOrder[area] ?? [];
    const rank = (id: string): number => {
      const r = order.indexOf(id);
      return r === -1 ? order.length : r;
    };
    // A tied level that draws the country as one single region (e.g. Liechtenstein's only NUTS 3 region) loses to a
    // tied level that subdivides it (its 11 municipalities): same year, more detail.
    const single = (n: number): number => (n === 1 ? 1 : 0);
    let best: string | null = null;
    let bestYear: number | null = null;
    let bestData = 0;
    for (const [levelId, s] of byLevel) {
      const tieBetter =
        s.year === bestYear &&
        (single(s.features) < single(bestData) ||
          (single(s.features) === single(bestData) && best !== null && rank(levelId) < rank(best)));
      const better = best === null || (s.year !== null && (bestYear === null || s.year > bestYear)) || tieBetter;
      if (better) {
        best = levelId;
        bestYear = s.year;
        bestData = s.features;
      }
    }
    if (best !== null) chosen.set(g, best);
  }
  const keep = layers.map((l) => {
    const groups = groupKeys(l.area, l.countries);
    return l.keys.map((key, i) => key !== null && chosen.get(groups[i]) === l.levelId);
  });
  fillGaps(layers, keep, gapParents);
  return { chosen, keep };
}

function fillGaps(layers: NewestLayerInput[], keep: boolean[][], gapParents: Record<string, Record<string, string[]>>): void {
  layers.forEach((child, c) => {
    const parentLevels = gapParents[child.area]?.[child.levelId];
    if (!parentLevels || !child.regionIds) return;
    // Parent features with figures in the mode, by code, nearest level first.
    const parents = parentLevels.flatMap((levelId) => {
      const j = layers.findIndex((l) => l.area === child.area && l.levelId === levelId);
      if (j === -1 || !layers[j].regionIds) return [];
      const byId = new Map<string, number>();
      layers[j].regionIds!.forEach((id, i) => {
        if (id && layers[j].keys[i] !== null && layers[j].years[i] !== null) byId.set(id, i);
      });
      return [{ j, byId }];
    });
    child.keys.forEach((key, i) => {
      const id = child.regionIds![i];
      if (!keep[c][i] || key === null || child.years[i] !== null || !id) return;
      for (const { j, byId } of parents) {
        for (let n = id.length - 1; n >= 2; n--) {
          const p = byId.get(id.slice(0, n));
          if (p === undefined) continue;
          keep[c][i] = false;
          keep[j][p] = true;
          return;
        }
      }
    });
  });
}
