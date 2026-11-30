/**
 * Group search (user request 2026-11-30: "look up ethnicities and country of birth"): every category any census
 * publishes, by its short English display name (categories.ts shortLabel: "El Salvador", "Italian"), with the map
 * modes that have it. Picking one paints each region by that group's share (main.ts focus). Pure module.
 */
import { fold, score } from "./search.ts";

export interface GroupEntry {
  /** Display name, the same in every source (categories.ts). */
  label: string;
  kind: string;
  /** Census variables of this mode kind that publish the group. */
  variables: Set<string>;
  folded: string;
}

/** Catch-all and status rows are not groups to look up ("Other Asia", "Not stated", "Total"...). */
const GENERIC = /^(other|others|not |total|unknown|no |none|rest |remaining|all |born in the reporting|non-|foreign\b)/i;

export function buildGroups(
  labels: Map<string, Map<string, Set<string>>>,
  kindsOfVariable: (variable: string) => string[],
): GroupEntry[] {
  const byKey = new Map<string, GroupEntry>();
  for (const [variable, bySource] of labels) {
    const kinds = kindsOfVariable(variable);
    if (!kinds.length) continue;
    for (const names of bySource.values()) {
      for (const label of names) {
        if (!label || GENERIC.test(label) || label.includes(": ")) continue;
        for (const kind of kinds) {
          const key = `${kind}|${label}`;
          let g = byKey.get(key);
          if (!g) byKey.set(key, (g = { label, kind, variables: new Set(), folded: fold(label) }));
          g.variables.add(variable);
        }
      }
    }
  }
  return [...byKey.values()];
}

/** Best group matches of `query` (same ranking as the place search), at most `limit`. */
export function searchGroups(groups: GroupEntry[], query: string, limit = 4, kindOrder: string[] = []): GroupEntry[] {
  const q = fold(query.split(",")[0]);
  if (q.length < 2) return [];
  const rank = (k: string): number => (kindOrder.includes(k) ? kindOrder.indexOf(k) : kindOrder.length);
  return groups
    .map((g) => [score(g.folded, q), g] as const)
    .filter(([s]) => s >= 0)
    .sort((a, b) => a[0] - b[0] || a[1].label.length - b[1].label.length || rank(a[1].kind) - rank(b[1].kind))
    .slice(0, limit)
    .map(([, g]) => g);
}

/**
 * Share of a group in one breakdown: the sum over the categories shown with that name (null = the source does not
 * publish the group at all, so its absence says nothing; never painted as 0 %).
 */
export function groupShare(
  cats: [string, number, number | null][],
  nameOf: (category: string) => string,
  group: string,
  listed: boolean,
): { share: number; category: string | null } | null {
  let share = 0;
  let category: string | null = null;
  for (const [c, s] of cats) {
    if (nameOf(c) !== group) continue;
    share += s;
    category ??= c;
  }
  if (category === null && !listed) return null;
  return { share, category };
}

/** Colour of a region in a group view: from a dark neutral (0 %) to the group's colour (the largest share drawn). */
export const FOCUS_ZERO = "#2b3138";
export function focusColor(color: string, share: number, max: number): string {
  if (!(share > 0) || !(max > 0)) return FOCUS_ZERO;
  const t = 0.18 + 0.82 * Math.sqrt(Math.min(1, share / max));
  const hex = (c: string): number[] => {
    const h = c.replace("#", "");
    const f = h.length === 3 ? [...h].map((x) => x + x).join("") : h.slice(0, 6);
    return [0, 2, 4].map((i) => parseInt(f.slice(i, i + 2), 16));
  };
  const [a, b] = [hex(FOCUS_ZERO), hex(/^#[0-9a-f]{3,6}$/i.test(color) ? color : "#8fa3b8")];
  return `#${a.map((x, i) => Math.round(x + (b[i] - x) * t).toString(16).padStart(2, "0")).join("")}`;
}
