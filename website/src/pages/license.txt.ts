// The license of Sanic's guide, from which the pages began: its text has to go with every copy of them.

import type { APIRoute } from "astro";
import license from "../../../docs/LICENSE?raw";

export const GET: APIRoute = () => new Response(license, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
