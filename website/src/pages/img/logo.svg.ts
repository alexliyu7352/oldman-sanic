// The brand mark as a file of its own: the favicon, and the picture at the top of the README.
// A picture cannot read the variables of the page around it, so it has its own colour for the dark theme.

import type { APIRoute } from "astro";
import { LOGO } from "../../logo.ts";

const DARK = "<style>@media (prefers-color-scheme: dark) { svg { --om-brand-tile: #1d293d } }</style>";

export const GET: APIRoute = () =>
  new Response(LOGO.replace(/<svg[^>]*>/, `$&${DARK}`), { headers: { "Content-Type": "image/svg+xml" } });
