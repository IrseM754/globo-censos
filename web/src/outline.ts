/**
 * Region and country outlines (design decision, easy to change: PROGRESS.md R7).
 *
 * At continent zoom the many small regions (NUTS 3, U.S. counties, municipalities) would be drawn as a
 * dark mesh that hides the fill colours, so outlines start thin and faint and reach full strength
 * only when zoomed in. Country borders of the world background stay a little stronger.
 */
import type { ExpressionSpecification } from "maplibre-gl";

export const OUTLINE_COLOR = "#0a1a2a";

/** [zoom, width px, opacity] stops for region outlines. */
export const REGION_OUTLINE_STOPS: [number, number, number][] = [
  [2, 0.1, 0.35],
  [4, 0.3, 0.6],
  [7, 0.6, 0.9],
];

/** [zoom, width px] stops for the world background's country borders. */
export const WORLD_OUTLINE_STOPS: [number, number][] = [
  [2, 0.4],
  [6, 0.8],
];

function interpolate(stops: [number, number][]): ExpressionSpecification {
  return ["interpolate", ["linear"], ["zoom"], ...stops.flat()] as ExpressionSpecification;
}

/**
 * Region outline paint. `stateGated`: the opacity is multiplied by the feature-state `v` (1 = drawn in the current
 * mode), for tiled levels whose undrawn features stay in the tiles (R6).
 */
export function regionOutlinePaint(stateGated = false): { "line-color": string; "line-width": ExpressionSpecification; "line-opacity": ExpressionSpecification } {
  const opacity = (o: number): unknown => (stateGated ? ["*", o, ["number", ["coalesce", ["feature-state", "v"], 0]]] : o);
  return {
    "line-color": OUTLINE_COLOR,
    "line-width": interpolate(REGION_OUTLINE_STOPS.map(([z, w]) => [z, w])),
    "line-opacity": ["interpolate", ["linear"], ["zoom"], ...REGION_OUTLINE_STOPS.flatMap(([z, , o]) => [z, opacity(o)])] as ExpressionSpecification,
  };
}

export function worldOutlinePaint(): { "line-color": string; "line-width": ExpressionSpecification } {
  return { "line-color": OUTLINE_COLOR, "line-width": interpolate(WORLD_OUTLINE_STOPS) };
}
