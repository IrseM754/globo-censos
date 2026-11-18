/** UI strings live in i18n/en.json; never hard-code visible text elsewhere. */
import en from "./i18n/en.json" with { type: "json" };

export type MessageKey = keyof typeof en;

export function t(key: MessageKey): string {
  return en[key];
}

/** Lookup of a key built at runtime (e.g. "sourcekind.<source_id>"); undefined when missing. */
export function tMaybe(key: string): string | undefined {
  return (en as Record<string, string>)[key];
}
