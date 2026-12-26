// The settings are in site.json; the README of docs-kit explains them. The look, the components of a page and
// stage.py are in that package, which Oldman's site uses as well. Here are only the homepage, the line at the
// end of each page, the texts (src/i18n/) and src/site.ts.

import { docsSite } from "docs-kit";
import { diagram } from "docs-kit/plugins/diagram.js";

export default docsSite({ mdastPlugins: [diagram], components: { Footer: "./src/components/Footer.astro" } });
