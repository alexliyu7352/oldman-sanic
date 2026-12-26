// Settings of the code blocks. In a file of its own because the homepage's <Code> can read them only from here.
// Code is dark in the light and the dark theme, so one set of colours is enough. The title bar is Expressive Code's
// own and gets only its colours here; the place of the copy button is in src/styles/docs.css.

import { defineEcConfig } from "@astrojs/starlight/expressive-code";
import { codeTitle } from "./src/plugins/code-title.ts";

export default defineEcConfig({
  themes: ["tokyo-night"],
  // Its variables on each block instead of the page: the homepage gives one block other colours.
  themeCssRoot: ".expressive-code",
  plugins: [codeTitle()],
  defaultProps: { frame: "none" },
  frames: { extractFileNameFromCode: false },
  styleOverrides: {
    borderColor: "var(--code-line)",
    borderRadius: "0.75rem",
    codeBackground: "var(--code)",
    codeFontFamily: "var(--__sl-font-mono)",
    codeFontSize: "var(--sl-text-code)",
    codeLineHeight: "1.7",
    codePaddingBlock: "0.9375rem",
    codePaddingInline: "1.125rem",
    uiFontSize: "0.75rem",
    uiPaddingBlock: "0.625rem",
    uiPaddingInline: "1.125rem",
    frames: {
      editorActiveTabBackground: "transparent",
      editorActiveTabBorderColor: "transparent",
      editorActiveTabForeground: "var(--color-gray-400)",
      editorActiveTabIndicatorBottomColor: "transparent",
      editorActiveTabIndicatorHeight: "0px",
      editorActiveTabIndicatorTopColor: "transparent",
      editorTabBarBackground: "var(--code)",
      editorTabBarBorderBottomColor: "var(--code-line)",
      editorTabBarBorderColor: "var(--code-line)",
      inlineButtonBorder: "transparent",
      shadowColor: "transparent",
    },
  },
});
