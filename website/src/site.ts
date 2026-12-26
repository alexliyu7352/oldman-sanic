// The name, the addresses and the navigation of this site. src/components/ takes them from here only.

import type { Key } from "./i18n/index.ts";

export const NAME = "oldman-sanic";
export const SITE = "https://oldman-sanic.go5.si";
export const REPOSITORY = "https://github.com/alexliyu7352/oldman-sanic";
export const README = `${REPOSITORY}/blob/main/README.md`;
/** The server under it has pages of its own. */
export const DIFFERENCES = "https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md";
export const BENCHMARKS = "https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/benchmarks.md";

/** Header links. A `path` is a page of this site, an `href` another site. */
export const NAVIGATION: ({ path: string; label: Key } | { href: string; label: Key })[] = [
  { path: "/docs", label: "nav.docs" },
  { href: DIFFERENCES, label: "nav.differences" },
];

/** Footer columns on the homepage. */
export const FOOTER: { title: Key; links: ({ path: string; label: Key } | { href: string; label: Key | string })[] }[] = [
  {
    title: "footer.docs",
    links: [
      { path: "/docs/getting-started", label: "footer.start" },
      { path: "/docs/basics", label: "footer.basics" },
      { path: "/docs/running/configuration", label: "footer.configuration" },
      { href: DIFFERENCES, label: "nav.differences" },
    ],
  },
  {
    title: "footer.project",
    links: [
      { href: REPOSITORY, label: "GitHub" },
      { href: `${REPOSITORY}/releases`, label: "footer.releases" },
      { href: "https://pypi.org/project/oldman-sanic/", label: "PyPI" },
      { href: `${REPOSITORY}/issues`, label: "footer.issues" },
    ],
  },
  {
    title: "footer.related",
    links: [
      { href: "https://github.com/alexliyu7352/oldman-server", label: "oldman-server" },
      { href: "https://oldman.go5.si", label: "Oldman" },
      { href: "https://sanic.dev/", label: "Sanic" },
    ],
  },
];
