/**
 * Hover tooltip model (pure). Always shows the reference year and the kind of source
 * (census, survey, population register...) in brackets next to the mode, e.g.
 * "Ethnicity: Race and Hispanic origin (ACS 5-year estimates, 2020–2024)" (rule Q11).
 * Source kinds are UI text: keys "sourcekind.<source_id>" in i18n/en.json, with "{year}".
 */
import { t, tMaybe } from "./i18n.ts";
import { classifyRegion } from "./styling.ts";
import { parsePayload, type MapMode } from "./modes.ts";
import { colorFor, homeNationColor, residualFor, REST_CATEGORY } from "./palette.ts";
import { formatShare } from "./panel.ts";
import { populationOf } from "./population.ts";
import { rankedOverPopulation, restLabel, wholePopulationPayload } from "./nonnative.ts";
import { categoryLabel, modeVariable } from "./categories.ts";
import { baseSource } from "./source-alias.ts";

/** "census 2021", "population register, 1 Jan 2026"... for a source and year. */
export function sourceKind(sourceId: string | null | undefined, year: number | null | undefined): string {
  const y = year == null ? "" : String(year);
  // An older-years source (timeline) may have its own reference date, else the one of its base source.
  const template = (sourceId && (tMaybe(`sourcekind.${sourceId}`) || tMaybe(`sourcekind.${baseSource(sourceId)}`)))
    || t("sourcekind.default");
  return template.replace("{year}", y);
}

export interface TooltipModel {
  region: string;
  /** "<base kind>: <mode> (<source kind with year>)". */
  mode: string;
  /** "Largest group: <category> <share>" or the no-data message. */
  detail: string;
  /** Map colour of the largest group (chip next to `detail`), absent for "no data". */
  color?: string;
}

export function tooltipModel(props: Record<string, unknown>, mode: MapMode): TooltipModel {
  const region = String(props.name_en || props.name || props.region_id || "");
  const payload = parsePayload(props[mode.key]);
  const kind = t(`kind.${mode.kind}` as const);
  // No year for "no data": its source is often just another country's padding (see panelModel).
  const when = payload && !payload.nodata ? ` (${sourceKind(payload.source_id, payload.year)})` : "";
  // Whole population (user decision 2026-11-29): foreign-only tables are ranked over the region's total population,
  // with the people they do not cover as one group (named, never given a figure: see nonnative.ts).
  const population = populationOf(props)?.value;
  const overPopulation = rankedOverPopulation(payload, mode.key, population);
  const ranked = parsePayload(wholePopulationPayload(payload, mode.key, population));
  const style = classifyRegion(ranked, 0.1, residualFor(mode.key));
  let detail = t("legend.nodata");
  let color: string | undefined;
  if (style.kind !== "nodata") {
    const regionId = typeof props.region_id === "string" ? props.region_id : undefined;
    color = style.primary === REST_CATEGORY
      ? homeNationColor(payload?.source_id, regionId) ?? undefined
      : colorFor(mode.key, style.primary, payload?.source_id, regionId);
    if (style.primary === REST_CATEGORY) detail = `${t("tooltip.largest")}: ${restLabel(payload?.source_id)}`;
    else {
      const share = overPopulation ? `${formatShare(style.primaryShare)} ${t("tooltip.ofpopulation")}` : formatShare(style.primaryShare);
      detail = `${t("tooltip.largest")}: ${categoryLabel(payload?.source_id, modeVariable(mode.key), style.primary)} ${share}`;
    }
  }
  return { region, mode: `${kind}: ${t(mode.label)}${when}`, detail, ...(color ? { color } : {}) };
}
