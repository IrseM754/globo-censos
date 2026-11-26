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
 * ties (and countries without data in the mode) go to the first level of the area's tie order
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
}

/** Level chosen for each group, and the per-feature mask (true = keep drawing it). */
export interface NewestResult {
  /** "<area>:<country>" -> level id. */
  chosen: Map<string, string>;
  keep: boolean[][];
}

const groupOf = (area: string, country: string | null | undefined): string => `${area}:${country ?? ""}`;

export function pickNewestLevels(layers: NewestLayerInput[], tieOrder: Record<string, string[]>): NewestResult {
  // group -> level -> {drawn, year}
  const stats = new Map<string, Map<string, { drawn: boolean; year: number | null }>>();
  for (const l of layers) {
    l.keys.forEach((key, i) => {
      if (key === null) return;
      const g = groupOf(l.area, l.countries[i]);
      let byLevel = stats.get(g);
      if (!byLevel) stats.set(g, (byLevel = new Map()));
      const s = byLevel.get(l.levelId) ?? { drawn: true, year: null };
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
    let best: string | null = null;
    let bestYear: number | null = null;
    for (const [levelId, s] of byLevel) {
      const better =
        best === null ||
        (s.year !== null && (bestYear === null || s.year > bestYear)) ||
        (s.year === bestYear && rank(levelId) < rank(best));
      if (better) {
        best = levelId;
        bestYear = s.year;
      }
    }
    if (best !== null) chosen.set(g, best);
  }
  const keep = layers.map((l) =>
    l.keys.map((key, i) => key !== null && chosen.get(groupOf(l.area, l.countries[i])) === l.levelId),
  );
  return { chosen, keep };
}
