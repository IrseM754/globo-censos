/**
 * Hover tooltip model (pure). Always shows the reference year and the kind of source
 * (census, survey, population register...) in brackets next to the mode, e.g.
 * "Ethnicity: Race and Hispanic origin (ACS 5-year estimates, 2020–2024)" (rule Q11).
 * Source kinds are UI text: keys "sourcekind.<source_id>" in i18n/en.json, with "{year}".
 */
import { t, tMaybe } from "./i18n.ts";
import { classifyRegion } from "./styling.ts";
import { parsePayload, type MapMode } from "./modes.ts";
import { residualFor } from "./palette.ts";
import { formatShare, sharesOfPopulation } from "./panel.ts";
import { populationOf } from "./population.ts";
import { nativeSpec } from "./nonnative.ts";
import { categoryLabel, modeVariable } from "./categories.ts";

/** "census 2021", "population register, 1 Jan 2026"... for a source and year. */
export function sourceKind(sourceId: string | null | undefined, year: number | null | undefined): string {
  const y = year == null ? "" : String(year);
  const template = (sourceId && tMaybe(`sourcekind.${sourceId}`)) || t("sourcekind.default");
  return template.replace("{year}", y);
}

export interface TooltipModel {
  region: string;
  /** "<base kind>: <mode> (<source kind with year>)". */
  mode: string;
  /** "Largest group: <category> <share>" or the no-data message. */
  detail: string;
}

export function tooltipModel(props: Record<string, unknown>, mode: MapMode): TooltipModel {
  const region = String(props.name_en || props.name || props.region_id || "");
  const payload = parsePayload(props[mode.key]);
  const kind = t(`kind.${mode.kind}` as const);
  // No year for "no data": its source is often just another country's padding (see panelModel).
  const when = payload && !payload.nodata ? ` (${sourceKind(payload.source_id, payload.year)})` : "";
  const style = classifyRegion(payload, 0.1, residualFor(mode.key));
  let detail = t("legend.nodata");
  if (style.kind !== "nodata") {
    // Foreign-only sources: share of the region's total population when it is known (user request 2026-11-26).
    const denominator = sharesOfPopulation(!!nativeSpec(payload?.source_id, mode.key)?.foreign_only, populationOf(props)?.value);
    const value = payload?.cats?.find(([c]) => c === style.primary)?.[2];
    const share = denominator !== null && typeof value === "number"
      ? `${formatShare(value / denominator)} ${t("tooltip.ofpopulation")}`
      : formatShare(style.primaryShare);
    detail = `${t("tooltip.largest")}: ${categoryLabel(payload?.source_id, modeVariable(mode.key), style.primary)} ${share}`;
  }
  return { region, mode: `${kind}: ${t(mode.label)}${when}`, detail };
}
