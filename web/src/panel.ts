/**
 * Click panel model (pure): the COMPLETE breakdown exactly as the census publishes it,
 * plus year and source. Nothing is grouped or truncated here (rule 3).
 */
import { parsePayload } from "./modes.ts";

export interface PanelRow {
  category: string;
  /** Percentage string, e.g. "12.3 %". */
  share: string;
  /** Raw share (0-1), for the bar drawn behind the percentage (R7). */
  fraction: number;
  value: string;
}

export interface PanelModel {
  year: number | null;
  sourceId: string | null;
  noData: boolean;
  rows: PanelRow[];
}

export function formatShare(share: number): string {
  return `${(share * 100).toFixed(1)} %`;
}

/**
 * `label` turns a published category into its display name (English, see categories.ts);
 * the order and the values are never changed.
 */
export function panelModel(raw: unknown, label: (sourceId: string, category: string) => string = (_s, c) => c): PanelModel {
  const p = parsePayload(raw);
  if (!p || p.nodata || !p.cats) {
    // Every source pads the whole continent with "no data" rows, so the source of a no-data payload is
    // often another country's census: never show its year, source or notes.
    return { year: null, sourceId: null, noData: true, rows: [] };
  }
  return {
    year: p.year,
    sourceId: p.source_id,
    noData: false,
    rows: p.cats.map(([category, share, value]) => ({
      category: label(p.source_id, category),
      share: formatShare(share),
      fraction: share,
      value: Math.round(value).toLocaleString("en-US"),
    })),
  };
}
