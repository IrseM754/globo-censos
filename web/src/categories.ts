/**
 * English display names of census categories (rule 3: the data keep the name exactly as
 * published; the translation is applied only when showing it). Generated from
 * config/categories.yaml by pipeline/build_category_labels.py.
 */
import labels from "./generated/category_labels.json" with { type: "json" };

const LABELS = labels as Record<string, Record<string, Record<string, string>>>;

/** Census variable of a mode key "<layer>__<variable>[__national]". */
export function modeVariable(modeKey: string): string {
  return modeKey.split("__")[1] ?? modeKey;
}

/** English name of a category of a source and variable; the published name when there is none. */
export function categoryLabel(sourceId: string | null | undefined, variable: string, category: string): string {
  if (!sourceId) return category;
  return LABELS[sourceId]?.[variable]?.[category] ?? category;
}
