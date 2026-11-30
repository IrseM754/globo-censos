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

/**
 * Pixel ratio of the pattern images: drawn at the screen's resolution and registered with it (addImage
 * `pixelRatio`), so the stripes stay sharp on high-density screens instead of being scaled up (review 2026-11-30).
 */
export const PATTERN_RATIO = Math.min(3, Math.max(1, Math.round(globalThis.devicePixelRatio ?? 1)));

function rgb(color: string): [number, number, number] {
  const h = color.replace("#", "");
  const full = h.length === 3 ? [...h].map((c) => c + c).join("") : h.slice(0, 6);
  const n = parseInt(full, 16);
  if (!/^[0-9a-f]{6}$/i.test(full) || Number.isNaN(n)) throw new Error(`hatch colour must be #rgb or #rrggbb: ${color}`);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/**
 * A transparent tile with one diagonal stripe of `color`, `size` CSS px wide, at `ratio` image pixels per CSS px.
 * Drawn pixel by pixel from the distance to the stripe's centre line, measured modulo the tile: the stripe continues
 * exactly across every tile edge (no broken dashes at the seams) and its edges get one pixel of anti-aliasing, so
 * they are crisp without looking blurred (review 2026-11-30, replacing canvas strokes with a dark edge underneath).
 */
export function drawHatch(color: string, level: number, size = PATTERN_SIZE, ratio = PATTERN_RATIO): ImageData {
  const n = Math.round(size * ratio);
  const [r, g, b] = rgb(color);
  const half = (lineWidthForLevel(level) * ratio) / 2;
  const data = new Uint8ClampedArray(n * n * 4);
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      // Stripe centre lines: x + y = 0 (mod n), through the pixel centres (x + 0.5, y + 0.5).
      let d = (x + y + 1) % n;
      if (d > n / 2) d = n - d;
      const alpha = Math.min(1, Math.max(0, half + 0.5 - d / Math.SQRT2));
      if (alpha <= 0) continue;
      const k = (y * n + x) * 4;
      data[k] = r;
      data[k + 1] = g;
      data[k + 2] = b;
      data[k + 3] = Math.round(alpha * 255);
    }
  }
  return typeof ImageData === "function"
    ? new ImageData(data, n, n)
    : ({ width: n, height: n, data, colorSpace: "srgb" } as unknown as ImageData);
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
export const NOT_COVERED_BASE_COLOR = "#232830";
export const NOT_COVERED_HATCH_COLOR = "#363c45";
export const NOT_COVERED_HATCH_LEVEL = 1;
export const NOT_COVERED_PATTERN_ID = patternId(NOT_COVERED_HATCH_COLOR, NOT_COVERED_HATCH_LEVEL);

export function drawNotCoveredHatch(size = PATTERN_SIZE): ImageData {
  return drawHatch(NOT_COVERED_HATCH_COLOR, NOT_COVERED_HATCH_LEVEL, size);
}
