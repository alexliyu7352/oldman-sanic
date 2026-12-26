import { definePlugin } from "@astrojs/starlight/expressive-code";

const LANGUAGES: Record<string, string> = {
  bash: "Shell",
  css: "CSS",
  dockerfile: "Dockerfile",
  html: "HTML",
  json: "JSON",
  nginx: "nginx",
  python: "Python",
  sh: "Shell",
  shell: "Shell",
  sql: "SQL",
  yaml: "YAML",
};

/**
 * Gives a code block a title bar with the name of its language, unless it has a title of its own.
 *
 * One or two lines are a command or a signature, too little for a bar; a block without a language is output.
 */
export const codeTitle = () =>
  definePlugin({
    name: "code-title",
    hooks: {
      preprocessCode: ({ codeBlock }) => {
        const { props, language } = codeBlock;
        if (codeBlock.getLines().length > 2) props.title ??= LANGUAGES[language.toLowerCase()];
        if (props.title) props.frame = "code";
      },
    },
  });
