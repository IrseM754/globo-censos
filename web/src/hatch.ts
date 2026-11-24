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
  return 1 + (l - 1) * 1.5;
}

/** Draw a transparent tile with diagonal stripes of `color`. */
export function drawHatch(color: string, level: number, size = PATTERN_SIZE): ImageData {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("2D canvas not available");
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidthForLevel(level);
  ctx.beginPath();
  // Three segments so the diagonal tiles seamlessly.
  for (const o of [-size, 0, size]) {
    ctx.moveTo(o, size);
    ctx.lineTo(o + size, 0);
  }
  ctx.stroke();
  return ctx.getImageData(0, 0, size, size);
}

/** "No data" regions: grey base with grey diagonal hatching (never estimated). */
export const NODATA_BASE_COLOR = "#4a4f55";
// Toned down in the 2026-11-24 visual review: brighter stripes drew the eye more than the data.
export const NODATA_HATCH_COLOR = "#7c8288";
export const NODATA_HATCH_LEVEL = 2;

export function drawNoDataHatch(size = PATTERN_SIZE): ImageData {
  return drawHatch(NODATA_HATCH_COLOR, NODATA_HATCH_LEVEL, size);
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
export const NOT_COVERED_BASE_COLOR = "#262b31";
export const NOT_COVERED_HATCH_COLOR = "#4a5058";
export const NOT_COVERED_HATCH_LEVEL = 1;
export const NOT_COVERED_PATTERN_ID = patternId(NOT_COVERED_HATCH_COLOR, NOT_COVERED_HATCH_LEVEL);

export function drawNotCoveredHatch(size = PATTERN_SIZE): ImageData {
  return drawHatch(NOT_COVERED_HATCH_COLOR, NOT_COVERED_HATCH_LEVEL, size);
}
