// The navigation of this site, for the components of docs-kit. Labels are keys of src/i18n/.

import type { Site } from "docs-kit/site.ts";
import { repository } from "../site.json";

/** The server under it has pages of its own. */
export const DIFFERENCES = "https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md";
export const BENCHMARKS = "https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/benchmarks.md";

export default {
  navigation: [
    { path: "/docs", label: "nav.docs" },
    { href: DIFFERENCES, label: "nav.differences" },
  ],
  notFound: [{ path: "/docs", label: "notFound.docs" }],
  unverified: { href: DIFFERENCES, label: "nav.differences" },
  footer: [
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
        { href: repository, label: "GitHub" },
        { href: `${repository}/releases`, label: "footer.releases" },
        { href: "https://pypi.org/project/oldman-sanic/", label: "PyPI" },
        { href: `${repository}/issues`, label: "footer.issues" },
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
  ],
} satisfies Site;
