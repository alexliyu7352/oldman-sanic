// The texts of the homepage, the header and footer, the 404 page and the search dialog.
// A language is added here, in ../../astro.config.ts and in ../../stage.py.

import en from "./en.json" with { type: "json" };

export type Key = keyof typeof en;

/** The languages other than the default one, by the first part of their addresses. */
const STRINGS: Record<string, Record<Key, string>> = {};

/** What Starlight does not translate (the search dialog) or words differently, handed to it by language tag. */
export const STARLIGHT_STRINGS = Object.fromEntries(
  Object.entries({ en }).map(([tag, strings]) => [
    tag,
    Object.fromEntries(Object.entries(strings).filter(([key]) => /^(pagefind|page)\./.test(key))),
  ]),
);

/** The strings of one language. `locale` is its address prefix, undefined for English. */
export const translator =
  (locale: string | undefined) =>
  (key: Key): string =>
    (locale ? STRINGS[locale] : en)[key];

/** The address of a page of this site in one language. */
export const localized = (locale: string | undefined, path: string): string =>
  locale ? `/${locale}${path === "/" ? "" : path}` : path;
