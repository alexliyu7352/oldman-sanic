# The documentation site

https://oldman-sanic.go5.si, built with [Astro Starlight](https://starlight.astro.build/) from the pages in [docs/](../docs/).

## Changing a page

The pages are plain Markdown in `docs/en/`, one directory for each group of the menu. A push to `main` that changes `docs/` or `website/` publishes the site within a few minutes ([docs.yml](../.github/workflows/docs.yml)); no release is needed.

- **Title**: the first line, `# ...`. There is no frontmatter.
- **Links** between pages are relative and name the file: `[Routing](../basics/routing.md#path-parameters)`. A link to a page or a heading that does not exist stops the build.
- **Menu**: order and names come from the links in the `README.md` of each directory. A new page needs a row there. A name has up to 27 characters; the build says when one is longer.
- **Notices** are written as on GitHub: `> [!NOTE]`, `[!IMPORTANT]`, `[!TIP]`, `[!WARNING]`, `[!CAUTION]`. A first line that is all bold becomes the title.
- **Pictures** are in `docs/images/` and written as `![text](../../images/name.png)`, not as HTML.
- **Diagrams** are code blocks with the language `mermaid`. A note before the first message and `rect` stop the build, because they would not be drawn.

## Pages from Sanic's guide

The last line of such a page names the file it came from and its state:

```html
<!-- from: guide/content/en/guide/basics/app.md, Sanic 25.12.1; not verified -->
```

The site shows "Not checked yet" at the top of a page as long as its last line says `not verified`. When a page has been checked against oldman-sanic and corrected, write with what instead:

```html
<!-- from: guide/content/en/guide/basics/app.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
```

`pnpm check` lists the pages that are left. The guide is under Sanic's MIT license; `docs/LICENSE` has its notice and stays; the site shows it at `/license.txt`.

## Working on the site

Node.js 22.23.4 or later, pnpm 9 and [uv](https://docs.astral.sh/uv/) are needed. In `website/`:

```sh
pnpm install
pnpm dev       # http://localhost:4321; run pnpm stage again after a change in docs/
pnpm build     # tests, pages, and the check for links that lead nowhere; the result is dist/
```

| File | What it is for |
|---|---|
| `stage.py` | Turns `docs/` into what Starlight reads, and makes the menu |
| `src/site.ts` | Name, addresses, links of the header and the footer |
| `src/i18n/en.json` | All texts of the homepage, the header and the footer |
| `src/components/Home.astro` | The homepage; its numbers are those of the repository's README |
| `src/styles/` | The look, on Tailwind's variables |
| `ec.config.mjs` | Code blocks |

The look and most of the components are those of [Oldman's site](https://github.com/alexliyu7352/oldman/tree/main/website). A change that both should have is made there first.
