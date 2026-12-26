// The documentation site. The pages are in ../docs/<language>/; stage.py turns them into what
// Starlight reads and makes the menu from the README of each directory.
//
// The look is Tailwind: src/styles/global.css has the theme's variables and docs.css the layout of a
// page. The homepage (src/components/Home.astro) has a layout of its own on the same variables. The
// code blocks are set up in ec.config.mjs; name, addresses and navigation are in src/site.ts.

import { satteri } from "@astrojs/markdown-satteri";
import starlight from "@astrojs/starlight";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "astro/config";
import { STARLIGHT_STRINGS } from "./src/i18n/index.ts";
import sidebar from "./src/sidebar.json";
import { NAME, REPOSITORY, SITE } from "./src/site.ts";
import { diagram } from "./src/plugins/diagram.ts";
import { tableScroll } from "./src/plugins/table-scroll.ts";

export default defineConfig({
  site: SITE,
  publicDir: "./static",
  // Every page is a file name.html, which Cloudflare Pages serves at /name.
  build: { format: "preserve" },
  trailingSlash: "never",

  markdown: {
    // Quotes and dashes stay as written: the pages are full of commands and options.
    processor: satteri({ mdastPlugins: [diagram], hastPlugins: [tableScroll], features: { smartPunctuation: false } }),
  },

  vite: { plugins: [tailwindcss()] },

  integrations: [
    starlight({
      title: NAME,
      favicon: "/img/logo.svg",
      social: [{ icon: "github", label: "GitHub", href: REPOSITORY }],
      customCss: ["./src/styles/global.css", "./src/styles/fonts.css", "./src/styles/theme.css"],
      components: {
        Footer: "./src/components/Footer.astro",
        Head: "./src/components/Head.astro",
        Header: "./src/components/Header.astro",
        PageTitle: "./src/components/PageTitle.astro",
        ThemeSelect: "./src/components/ThemeSelect.astro",
      },
      routeMiddleware: "./src/plugins/route-data.ts",
      // The 404 page is in src/pages/.
      disable404Route: true,
      sidebar,
      plugins: [
        {
          name: "strings",
          hooks: {
            "i18n:setup": ({ injectTranslations }) => injectTranslations(STARLIGHT_STRINGS),
            // Starlight wants every plugin to have this one.
            "config:setup": () => {},
          },
        },
      ],
    }),
  ],
});
