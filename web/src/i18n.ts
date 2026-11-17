/** UI strings live in i18n/en.json; never hard-code visible text elsewhere. */
import en from "./i18n/en.json";

export type MessageKey = keyof typeof en;

export function t(key: MessageKey): string {
  return en[key];
}
