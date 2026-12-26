import { defineCollection } from "astro:content";
import { z } from "astro/zod";
import { docsLoader } from "@astrojs/starlight/loaders";
import { docsSchema } from "@astrojs/starlight/schema";

export const collections = {
  docs: defineCollection({
    // The address of a page is its path; the rule built in would drop dots.
    loader: docsLoader({ generateId: ({ entry }) => entry.replace(/\.md$/, "") }),
    // Written by stage.py: a page that nobody has checked against oldman-sanic yet.
    schema: docsSchema({ extend: z.object({ unverified: z.boolean().default(false) }) }),
  }),
};
