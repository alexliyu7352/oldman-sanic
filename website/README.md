# The documentation site

https://oldman-sanic.go5.si, built with [Astro Starlight](https://starlight.astro.build/) from the pages in [docs/](../docs/).

## Changing a page

The pages are plain Markdown in `docs/en/`, one directory for each group of the menu. `docs/zh/` has their translations into Simplified Chinese; Traditional Chinese is converted from them when the site is built. A push to `main` that changes `docs/` or `website/` publishes the site within a few minutes ([docs.yml](../.github/workflows/docs.yml)); no release is needed.

- **Title**: the first line, `# ...`. There is no frontmatter.
- **Links** between pages are relative and name the file: `[Routing](../basics/routing.md#path-parameters)`. A link to a page or a heading that does not exist stops the build.
- **Menu**: order and names come from the links in the `README.md` of each directory. A new page needs a row there. A name has up to 27 characters; the build says when one is longer.
- **Notices** are written as on GitHub: `> [!NOTE]`, `[!IMPORTANT]`, `[!TIP]`, `[!WARNING]`, `[!CAUTION]`. A first line that is all bold becomes the title.
- **Pictures** are in `docs/images/` and written as `![text](../../images/name.png)`, not as HTML.
- **Diagrams** are code blocks with the language `mermaid`. A note before the first message and `rect` stop the build, because they would not be drawn.

## Translations

A translation has the path of its original and names the version it was made from:

```html
<!-- source: en/basics/app.md @ 5234440a -->
```

`pnpm check` lists the pages that have no translation, and those whose original has changed since. A page without one is shown in English, with a note. The texts outside of the pages are in `website/src/i18n/`; `zh-Hant.json` is converted as well.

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
pnpm dev       # http://localhost:4321; after a change in docs/ also: pnpm run stage
pnpm build     # the pages, and the check for links that lead nowhere; the result is dist/
```

| File | What it is for |
|---|---|
| `site.json` | Name, address, logo, and where the pages are |
| `src/site.ts` | Links of the header and the footer |
| `src/i18n/` | All texts of the homepage, the header and the footer |
| `src/components/Home.astro` | The homepage; its numbers are those of the repository's README |
| `src/components/Footer.astro` | The line about Sanic below every page |
| `docs-kit`, in `package.json` | Everything else: the look, the menu, the search, the code blocks, and `stage.py`, which turns `docs/` into what Starlight reads |

## The look

[docs-kit](https://github.com/alexliyu7352/oldman/tree/main/website/kit) is shared with [Oldman's site](https://oldman.go5.si); its README describes all settings and how pages are written. A change that both sites should have is made there. To take it over, write the full 40-character SHA of the commit in `package.json`, then:

```sh
pnpm install   # also writes the SHA to pnpm-lock.yaml
pnpm build     # then look at the site with pnpm preview
```

Never write a branch or a tag there: the SHA is what pins the content.
