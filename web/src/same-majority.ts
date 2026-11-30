/**
 * Hover highlight of the regions that share the hovered region's majority group (user request 2026-11-30: hovering
 * Long Island, mostly Italian, outlines every other mostly Italian U.S. county in the current mode). Pure module.
 *
 * Only in the areas listed in SAME_MAJORITY_AREAS (the user asked for the United States, not the whole world; design
 * decision, easy to change). Two regions match when they draw the same mode key and the same majority category as
 * published (the category that colours the region, residual categories excluded: styling.ts classifyRegion).
 */
export const SAME_MAJORITY_AREAS: ReadonlySet<string> = new Set(["us"]);
/** Opacity of the other regions of the area while a group is highlighted (design decision, easy to change). */
export const SAME_MAJORITY_FADE = 0.2;

/** Majority identity of a drawn feature: "<mode key>|<category>" (null = not drawn or no data). */
export function majorityId(modeKey: string | null, category: string | null | undefined): string | null {
  return modeKey !== null && category ? `${modeKey}|${category}` : null;
}

export interface MajorityLayer {
  area: string;
  /** Majority identity of each feature in the current mode (majorityId). */
  majority: (string | null)[];
}

/** Features to highlight, per layer index (the hovered feature included), or an empty map. */
export function sameMajorityFeatures(layers: MajorityLayer[], area: string, target: string | null): Map<number, number[]> {
  const out = new Map<number, number[]>();
  if (target === null || !SAME_MAJORITY_AREAS.has(area)) return out;
  layers.forEach((l, j) => {
    if (l.area !== area) return;
    const ids: number[] = [];
    l.majority.forEach((m, i) => {
      if (m === target) ids.push(i);
    });
    if (ids.length) out.set(j, ids);
  });
  return out;
}
