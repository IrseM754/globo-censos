/** R7: pure helpers of the floating interface (kept DOM-free so they can be tested in Node). */

/** Modes grouped by their variable kind, in the given kind order (kinds without modes get an empty list). */
export function groupByKind<K extends string, M extends { kind: K }>(modes: readonly M[], kinds: readonly K[]): Map<K, M[]> {
  const out = new Map<K, M[]>();
  for (const k of kinds) out.set(k, []);
  for (const m of modes) out.get(m.kind)?.push(m);
  return out;
}

/** Bottom-sheet positions of the region panel on small screens. */
export type SheetState = "closed" | "peek" | "full";

/** Drag distance (px) that moves the sheet one step. */
export const SHEET_DRAG_STEP = 60;

/**
 * Where the bottom sheet settles after a vertical drag of `dy` pixels on its handle
 * (positive = downwards). Small drags keep the current state; a tap (|dy| < 6) toggles
 * between peek and full.
 */
export function sheetAfterDrag(state: SheetState, dy: number): SheetState {
  if (state === "closed") return "closed";
  if (Math.abs(dy) < 6) return state === "peek" ? "full" : "peek";
  if (dy >= SHEET_DRAG_STEP) return state === "full" && dy < SHEET_DRAG_STEP * 3 ? "peek" : "closed";
  if (dy <= -SHEET_DRAG_STEP) return "full";
  return state;
}
