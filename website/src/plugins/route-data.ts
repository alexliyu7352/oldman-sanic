import { defineRouteMiddleware, type StarlightRouteData } from "@astrojs/starlight/route-data";

type Entry = StarlightRouteData["sidebar"][number];
type Link = Extract<Entry, { type: "link" }>;

/** The pages in reading order. The first of a group is its overview, which goes by the group's name outside of it. */
const readingOrder = (entries: Entry[]): Link[] =>
  entries.flatMap((entry) => {
    if (entry.type === "link") return [entry];
    const [overview, ...pages] = readingOrder(entry.entries);
    return [{ ...overview, label: entry.label }, ...pages];
  });

const nameNeighbours = (route: StarlightRouteData) => {
  const pages = readingOrder(route.sidebar);
  const current = pages.findIndex((link) => link.isCurrent);
  if (current >= 0) route.pagination = { prev: pages[current - 1], next: pages[current + 1] };
};

/**
 * Cloudflare Pages serves `name.html` at `/name` and redirects the longer
 * address, so the addresses given to search engines must be the short ones.
 */
const cleanAddresses = (route: StarlightRouteData, origin: string) => {
  for (const { attrs } of route.head)
    for (const name of ["href", "content"]) {
      const value = attrs?.[name];
      if (typeof value === "string" && value.startsWith(origin)) attrs![name] = value.replace(/(\/index)?\.html$/, "");
    }
};

export const onRequest = defineRouteMiddleware(({ locals, site }) => {
  nameNeighbours(locals.starlightRoute);
  cleanAddresses(locals.starlightRoute, site!.origin);
});
