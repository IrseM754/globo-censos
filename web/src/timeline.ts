/**
 * Timeline (QUESTIONS.md Q84, pure module).
 *
 * The slider picks a year Y: every country draws, in each mode, its newest official figures with a reference year up
 * to Y ("valid as of Y"; unified.ts resolveKeys). Countries publish in different years, so each keeps its own year;
 * figures far older than Y (more than `stale_years`) are faded on the map and their year is shown in red, so the
 * reader takes them with a grain of salt. Nothing is ever interpolated or carried forward under another year.
 */
import config from "./timeline.json" with { type: "json" };

export const STALE_YEARS: number = config.stale_years;

/** True when figures of `year` count as data at the timeline year `asOf` (null = today's view: always). */
export function validAt(year: number | null | undefined, asOf: number | null): boolean {
  return asOf === null || (typeof year === "number" && year <= asOf);
}

/** Years by which figures of `year` predate the reference year, when that is more than STALE_YEARS (else 0). */
export function staleBy(year: number | null | undefined, ref: number | null, staleYears = STALE_YEARS): number {
  if (ref === null || typeof year !== "number") return 0;
  const gap = ref - year;
  return gap > staleYears ? gap : 0;
}

function parseHex(hex: string): [number, number, number] | null {
  const m = /^#([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return null;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/** `color` moved `amount` of the way towards the neutral fade colour (stale figures); other formats unchanged. */
export function fadeColor(color: string, amount: number = config.fade_amount, to: string = config.fade_to): string {
  const a = parseHex(color);
  const b = parseHex(to);
  if (!a || !b) return color;
  const mix = a.map((c, k) => Math.round(c + (b[k] - c) * amount));
  return `#${mix.map((c) => c.toString(16).padStart(2, "0")).join("")}`;
}

export interface CoverageYear {
  year: number;
  /** Countries with figures valid at this year. */
  covered: number;
  /** Of those, the ones whose newest valid figures are at most STALE_YEARS old. */
  recent: number;
}

/**
 * Coverage strip above the slider: for each year of [min, max], how many countries have figures valid then, and how
 * many of those are recent. `groups` = the reference years each country has in the current mode (any order).
 */
export function coverageByYear(groups: Iterable<number>[], min: number, max: number, staleYears = STALE_YEARS): CoverageYear[] {
  const sorted = [...groups].map((g) => [...new Set(g)].sort((a, b) => a - b)).filter((g) => g.length > 0);
  const out: CoverageYear[] = [];
  for (let year = min; year <= max; year++) {
    let covered = 0;
    let recent = 0;
    for (const g of sorted) {
      let newest: number | null = null;
      for (const y of g) if (y <= year) newest = y;
      if (newest === null) continue;
      covered++;
      if (year - newest <= staleYears) recent++;
    }
    out.push({ year, covered, recent });
  }
  return out;
}

export const START_YEAR: number = config.start_year;

/**
 * Slider bounds from every reference year in the current mode, or null when there are none. The slider starts at
 * `start` (user decision 2026-12-03) whenever the mode reaches it: figures older than that (the last census or register
 * before it) are what a country shows at the first position, with their own year; a mode whose first figures are
 * later still starts there, empty, so every mode has the same first year.
 */
export function sliderRange(years: Iterable<number>, start: number = START_YEAR): { min: number; max: number } | null {
  let min = Infinity;
  let max = -Infinity;
  for (const y of years) {
    if (y < min) min = y;
    if (y > max) max = y;
  }
  if (!Number.isFinite(min)) return null;
  return { min: max >= start ? start : min, max };
}

/** Distinct reference years a region has in a mode, newest first, from its payloads per key. */
export function regionYears(payloads: ({ year?: unknown; nodata?: unknown } | null | undefined)[]): number[] {
  const set = new Set<number>();
  for (const p of payloads) if (p && !p.nodata && typeof p.year === "number") set.add(p.year);
  return [...set].sort((a, b) => b - a);
}

/**
 * Figures of one region and variable drawn at the timeline year: the newest of the current payload and its older
 * years (`history`) with a reference year up to `asOf`; the current payload when none is (drawn as "no data yet"
 * by the caller) or when the timeline is at today (null).
 */
export function payloadAsOf<P extends { year?: unknown; nodata?: unknown }>(current: P | null, history: P[] | undefined,
  asOf: number | null): P | null {
  if (asOf === null || !history?.length) return current;
  let best: P | null = null;
  let bestYear = -Infinity;
  for (const p of [current, ...history]) {
    if (!p || p.nodata || typeof p.year !== "number" || p.year > asOf) continue;
    if (p.year > bestYear) {
      best = p;
      bestYear = p.year;
    }
  }
  return best ?? current;
}

