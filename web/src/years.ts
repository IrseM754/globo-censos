/**
 * Reference years drawn in the current mode and level (pure, Phase 0c F1, Q58.2).
 *
 * Countries publish their figures at different dates (registers at 1 January 2026, censuses of 2021,
 * ACS 5-year estimates...). The legend shows the span of years actually drawn so the reader knows the
 * map mixes dates; every region keeps its own year and source kind in the tooltip and panel.
 */

export interface YearSpan {
  min: number;
  max: number;
  /** Distinct years drawn. */
  count: number;
}

/** Span of the given years (null when nothing with data is drawn). */
export function yearSpan(years: Iterable<number | null | undefined>): YearSpan | null {
  const set = new Set<number>();
  for (const y of years) if (typeof y === "number" && Number.isFinite(y)) set.add(y);
  if (set.size === 0) return null;
  const list = [...set];
  return { min: Math.min(...list), max: Math.max(...list), count: set.size };
}

/** "2021" or "2001–2026". */
export function formatYearSpan(span: YearSpan): string {
  return span.min === span.max ? String(span.min) : `${span.min}–${span.max}`;
}
