import { renderMermaidSVG } from "beautiful-mermaid";

/**
 * Draws a `mermaid` code block while the site is built; GitHub draws the same block itself.
 *
 * The package asks Google for its font; the text is in the font of the page instead. Two things that
 * it would draw wrongly without a word stop the build.
 */
export const diagram = () => ({
  name: "diagram",
  code(node: any, ctx: any) {
    if (node.lang !== "mermaid") return;
    const lines = node.value.split("\n").map((line: string) => line.trim());
    const note = lines.findIndex((line: string) => /^note /i.test(line));
    const message = lines.findIndex((line: string) => line.includes("->"));
    if (note >= 0 && note < message) throw new Error(`A diagram cannot draw a note before the first message: ${lines[note]}`);
    if (lines.some((line: string) => /^rect /i.test(line))) throw new Error("A diagram cannot draw a colored background (rect)");
    const svg = renderMermaidSVG(node.value, {
      bg: "var(--sl-color-bg)",
      fg: "var(--sl-color-text)",
      accent: "var(--sl-color-text-accent)",
      muted: "var(--sl-color-gray-3)",
      transparent: true,
    })
      .replace(/@import url\([^)]*\);/, "")
      .replace(/font-family: 'Inter'[^;]*;/, "font-family: inherit;");
    // A block of raw HTML ends at an empty line.
    ctx.replaceNode(node, { rawHtml: `<div class="diagram not-content">${svg.replace(/\n\s*\n/g, "\n")}</div>` });
  },
});
