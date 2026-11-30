/**
 * Click panel model (pure): the COMPLETE breakdown exactly as the census publishes it,
 * plus year and source. Nothing is grouped or truncated here (rule 3).
 */
import { parsePayload } from "./modes.ts";
import { formatCount } from "./population.ts";

export interface PanelRow {
  category: string;
  /** Percentage string, e.g. "12.3 %". */
  share: string;
  /** Raw share (0-1), for the bar drawn behind the percentage (R7). */
  fraction: number;
  value: string;
  /** Share among the people the source counts, as published, when `share` is of the total population. */
  groupShare?: string;
  /** The people a foreign-only table does not cover: named first, never given a figure (see nonnative.ts). */
  rest?: boolean;
  /** The category as published (for its map colour); absent on the `rest` row. */
  raw?: string;
}

export interface PanelModel {
  year: number | null;
  sourceId: string | null;
  noData: boolean;
  rows: PanelRow[];
  /** True when `share` is relative to the region's total population (foreign-only sources, see sharesOfPopulation). */
  ofPopulation: boolean;
}

export function formatShare(share: number): string {
  return `${(share * 100).toFixed(1)} %`;
}

/**
 * `label` turns a published category into its display name (English, see categories.ts);
 * the order and the values are never changed.
 */
export function panelModel(
  raw: unknown,
  label: (sourceId: string, category: string) => string = (_s, c) => c,
  population: number | null = null,
  restName: string | null = null,
): PanelModel {
  const p = parsePayload(raw);
  if (!p || p.nodata || !p.cats) {
    // Every source pads the whole continent with "no data" rows, so the source of a no-data payload is
    // often another country's census: never show its year, source or notes.
    return { year: null, sourceId: null, noData: true, rows: [], ofPopulation: false };
  }
  return {
    year: p.year,
    sourceId: p.source_id,
    noData: false,
    ofPopulation: population !== null,
    rows: [
      ...(population !== null && restName ? [{ category: restName, share: "—", fraction: 0, value: "—", groupShare: "—", rest: true }] : []),
      // Categories with nobody in this region (e.g. a U.S. county with 0 Estonians) are left out (user request
      // 2026-11-30); a survey share without a count is left out only when the share itself is 0.
      ...p.cats.filter(([, share, value]) => (Number.isFinite(value) ? value !== 0 : share !== 0)).map(([category, share, value]) => {
      const of = population !== null ? value / population : share;
      return {
        category: label(p.source_id, category),
        raw: category,
        share: formatShare(of),
        fraction: of,
        // Survey sources (APS) publish some shares without a count: null travels as is.
        value: Number.isFinite(value) ? formatCount(Math.round(value)) : "—",
        ...(population !== null ? { groupShare: formatShare(share) } : {}),
      };
    }),
    ],
  };
}

/**
 * Denominator for the shares of a breakdown: the region's total population (official population statistic,
 * build_dev_geojson.py `population`) when the source only counts part of the people (foreign residents,
 * immigrants: natives.yaml `foreign_only`; user request 2026-11-26), otherwise null (shares as published).
 */
export function sharesOfPopulation(foreignOnly: boolean, population: number | null | undefined): number | null {
  return foreignOnly && typeof population === "number" && population > 0 ? population : null;
}
