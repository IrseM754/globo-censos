/**
 * "Data years by country" table of the sources page (pure, Phase 0c F1, Q58.2).
 *
 * Rows come from src/generated/freshness.json, written by pipeline/freshness_report.py from the
 * processed data: for each country and map mode, the reference year(s) and kind of source of the
 * mode's main variable (several entries when sources differ by level).
 */

export interface FreshnessEntry {
  years: string;
  kind: string;
  variable: string;
  source_id: string;
  levels: string;
}

export interface FreshnessFile {
  countries: Record<string, Partial<Record<string, FreshnessEntry[]>>>;
}

// Region-code prefixes that are not ISO 3166 codes (NUTS uses EL for Greece and UK for the United Kingdom).
const ISO_ALIASES: Record<string, string> = { EL: "GR", UK: "GB" };

/** English country name of a region-code prefix (CLDR names via Intl; the code itself as a fallback). */
export function countryName(code: string): string {
  try {
    return new Intl.DisplayNames(["en"], { type: "region" }).of(ISO_ALIASES[code] ?? code) ?? code;
  } catch {
    return code;
  }
}

/** "2026 · population register, 1 Jan". */
export function freshnessCell(entry: FreshnessEntry): string {
  return entry.kind && entry.kind !== "?" ? `${entry.years} · ${entry.kind}` : entry.years;
}
