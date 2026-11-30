/**
 * Runtime hatch pattern images for MapLibre `fill-pattern` (diagonal stripes).
 * Density grows with `level` (1..HATCH_LEVELS): thicker stripes, tighter spacing.
 */
import { HATCH_LEVELS } from "./styling.ts";

export const PATTERN_SIZE = 16;

export interface PatternSpec {
  /** Stripe width in px for the given level. */
  lineWidth: number;
  /** Stripe colour (CSS), or null for "transparent background, grey" no-data hatch. */
  color: string;
}

export function lineWidthForLevel(level: number): number {
  const l = Math.min(HATCH_LEVELS, Math.max(1, level));
  return 1.6 + (l - 1) * 1.3;
}

/** Thin dark edge under each data stripe, so the stripes stand out over relief and light fills (2026-11-30). */
export const STRIPE_EDGE = "rgba(8, 12, 18, 0.55)";
export const STRIPE_EDGE_WIDTH = 1.4;

// One reusable CPU-backed canvas (R6): a new GPU canvas per pattern made every getImageData a GPU read-back,
// about 10 ms each, so the first visit to a mode with many hatch colours froze the page for a second.
let shared: CanvasRenderingContext2D | null = null;

/** Draw a transparent tile with diagonal stripes of `color`. */
export function drawHatch(color: string, level: number, size = PATTERN_SIZE, edge = true): ImageData {
  if (!shared) {
    shared = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    if (!shared) throw new Error("2D canvas not available");
  }
  const ctx = shared;
  if (ctx.canvas.width !== size) ctx.canvas.width = ctx.canvas.height = size;
  ctx.clearRect(0, 0, size, size);
  const stripes = (): void => {
    ctx.beginPath();
    // Three segments so the diagonal tiles seamlessly.
    for (const o of [-size, 0, size]) {
      ctx.moveTo(o, size);
      ctx.lineTo(o + size, 0);
    }
    ctx.stroke();
  };
  if (edge) {
    ctx.strokeStyle = STRIPE_EDGE;
    ctx.lineWidth = lineWidthForLevel(level) + STRIPE_EDGE_WIDTH;
    stripes();
  }
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidthForLevel(level);
  stripes();
  return ctx.getImageData(0, 0, size, size);
}

/** "No data" regions: grey base with grey diagonal hatching (never estimated). */
export const NODATA_BASE_COLOR = "#4a4f55";
// Toned down in the 2026-11-24 visual review: brighter stripes drew the eye more than the data.
export const NODATA_HATCH_COLOR = "#7c8288";
export const NODATA_HATCH_LEVEL = 2;

export function drawNoDataHatch(size = PATTERN_SIZE): ImageData {
  return drawHatch(NODATA_HATCH_COLOR, NODATA_HATCH_LEVEL, size, false);
}

export const NODATA_PATTERN_ID = patternId(NODATA_HATCH_COLOR, NODATA_HATCH_LEVEL);

/** Image id used for `fill-pattern`. */
export function patternId(color: string, level: number): string {
  return `hatch:${color}:${level}`;
}

/**
 * "Not covered" (outside the United States, Canada and Europe, R4): a darker grey with finer,
 * fainter stripes, so it never reads as the "no data" of a covered region.
 */
export const NOT_COVERED_BASE_COLOR = "#232830";
export const NOT_COVERED_HATCH_COLOR = "#363c45";
export const NOT_COVERED_HATCH_LEVEL = 1;
export const NOT_COVERED_PATTERN_ID = patternId(NOT_COVERED_HATCH_COLOR, NOT_COVERED_HATCH_LEVEL);

export function drawNotCoveredHatch(size = PATTERN_SIZE): ImageData {
  return drawHatch(NOT_COVERED_HATCH_COLOR, NOT_COVERED_HATCH_LEVEL, size, false);
}
