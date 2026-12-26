#!/usr/bin/env python3
"""Assemble the documentation site's content from `docs/<language>/`, and check the built site.

The pages in docs/ are plain Markdown that reads well on GitHub. Starlight wants something
else: one content tree with a directory per language, a title in each page's frontmatter,
notices of its own kind, and links that name the published address. This script is the
adapter, so the pages do not follow Starlight.

It began as the script of Oldman's documentation site and still has its shape: a language
is added in LANGUAGES and LOCALES, and a page that it lacks is filled from another one.

Usage:
    stage.py check     list the pages that have not been checked against oldman-sanic yet
    stage.py stage     assemble the site's content
    stage.py verify    look for links and anchors in website/dist that lead nowhere
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from posixpath import dirname, join, normpath
from typing import Any
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DOCS = ROOT / "docs"
WEBSITE = ROOT / "website"

#: Staged content, its pictures, the sidebar and the interface strings; only the last are committed.
CONTENT = WEBSITE / "src" / "content" / "docs"
IMAGES = WEBSITE / "src" / "assets" / "docs"
SIDEBAR = WEBSITE / "src" / "sidebar.json"
STRINGS = WEBSITE / "src" / "i18n"
DIST = WEBSITE / "dist"
REPOSITORY = "https://github.com/alexliyu7352/oldman-sanic"

#: Languages with a directory in docs/, the site's default one first.
LANGUAGES = ("en",)
DEFAULT_LANGUAGE = "en"
#: The language the pages are written in; a page that another one lacks is shown in this one.
FALLBACK_LANGUAGE = "en"


@dataclass(frozen=True)
class Locale:
    """One language of the site: where its pages come from and where they are published."""

    #: Directory of the locale's pages and first part of their address; empty for the default language.
    path: str
    #: Name of its interface strings in website/src/i18n.
    strings: str
    #: Language tag of the pages; Starlight has its own interface strings under these tags.
    tag: str
    language: str


LOCALES = (Locale("", "en", "en", "en"),)

#: Every page is published below this path; the home page is the site's own.
DOCS = "docs"
#: The longest name that stays on one line of the sidebar in a window 1440 pixels wide; a Chinese character counts as two.
NAME_WIDTH = 27

FENCE = re.compile(r"^\s*(```|~~~)")
#: A code span, or the target of a Markdown link (`](target`).
CODE_OR_LINK_TARGET = re.compile(r"(`+).+?\1|\]\(([^)\s]+)")
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
#: A link to a Markdown file: its words, and its target without the anchor.
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s#]+\.md)[^)]*\)")
#: Where GitHub shows docs/; the language comes next.
ON_GITHUB = f"{REPOSITORY}/blob/main/{PUBLIC_DOCS.relative_to(ROOT)}/"
TITLE = re.compile(r"^#\s+(.+)$")
#: The first line of a notice as GitHub writes it, and Starlight's name for each kind.
NOTICE = re.compile(r"^( *)> \[!([A-Z]+)\]\s*$")
ASIDES = {"NOTE": "note", "IMPORTANT": "note", "TIP": "tip", "WARNING": "caution", "CAUTION": "danger"}
#: The last line of a page that came from Sanic's guide: where from, and whether it has been
#: checked. `not verified` puts a note at the top of the page.
ORIGIN = "<!-- from:"
STATE = re.compile(rf"{ORIGIN} .+; (not verified|verified with .+) -->")
#: What a page's description leaves out: link targets, and the marks of code and emphasis.
MARKUP = re.compile(r"\]\([^)]*\)|[\[`*]|(?<![\w`])_(?=[^\W_])|(?<=[^\W_])_(?![\w`])")
#: A block of code or a notice, from its first line to its last.
BLOCK = re.compile(r"^ *(```|~~~|:::).*\n(?:.*\n)*? *\1 *$", re.MULTILINE)


def source_files(language: str) -> dict[str, Path]:
    """Every Markdown file of one language, keyed by its path relative to that language."""
    base = PUBLIC_DOCS / language
    if not base.is_dir():
        return {}
    return {str(path.relative_to(base)): path for path in sorted(base.rglob("*.md"))}


def git_timestamp(path: Path) -> int:
    """Commit time of the file's last change, or 0 when git does not know it yet."""
    result = subprocess.run(
        ["git", "log", "-1", "--format=%ct", "--", str(path.relative_to(ROOT))],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return int(result.stdout.strip() or 0)


def report(languages: dict[str, dict[str, Path]]) -> list[str]:
    """Describe what a reader of the non-authoring languages would not get.

    Two different gaps, and they fail differently: a missing translation is visible
    (the page shows the other language), a stale one is not (it reads as current).
    """
    problems: list[str] = []
    source = languages[FALLBACK_LANGUAGE]

    for language, files in languages.items():
        if language == FALLBACK_LANGUAGE:
            continue
        missing = sorted(set(source) - set(files))
        for name in missing:
            problems.append(f"missing  {language}/{name}")

        for name in sorted(set(source) & set(files)):
            if git_timestamp(source[name]) > git_timestamp(files[name]):
                problems.append(f"stale    {language}/{name}  ({FALLBACK_LANGUAGE} changed later)")

    extra = sorted(set().union(*(set(f) for f in languages.values())) - set(source))
    for name in extra:
        owner = next(lang for lang, files in languages.items() if name in files)
        problems.append(f"note     {owner}/{name} has no {FALLBACK_LANGUAGE} counterpart")

    return problems


@dataclass(frozen=True)
class Page:
    """One page of a locale, still written as in the repository."""

    source: Path
    text: str
    #: The text is in another language, because this one has no such page yet.
    borrowed: bool


def pages_of(locale: Locale, languages: dict[str, dict[str, Path]]) -> dict[str, Page]:
    """The complete tree of one locale, gaps filled from the other languages."""
    # Prefer the authoring language, then anything that has the page at all.
    order = [locale.language, FALLBACK_LANGUAGE, *languages]
    pages: dict[str, Page] = {}
    for name in sorted(set().union(*(set(files) for files in languages.values()))):
        language = next(language for language in order if name in languages[language])
        source = languages[language][name]
        text = source.read_text(encoding="utf-8")
        pages[name] = Page(source, text, language != locale.language)
    return pages


def slug(name: str) -> str:
    """The published path of a repository file: `users/admin.md` -> `docs/users/admin`."""
    path = join(DOCS, name.removesuffix(".md"))
    return path.removesuffix("/README")


def title_of(page: Page) -> str:
    """The page's first heading, without the marks of code spans."""
    for line in page.text.splitlines():
        if match := TITLE.match(line):
            return match.group(1).strip().replace("`", "")
    return page.source.stem


def not_verified(text: str) -> bool:
    """Whether the page says of itself that nobody has checked it against oldman-sanic.

    Raises ValueError when its line about the origin says neither that nor what it was checked with.
    """
    for line in text.splitlines():
        if (line := line.strip()).startswith(ORIGIN):
            if (state := STATE.fullmatch(line)) is None:
                raise ValueError(f"neither `; not verified -->` nor `; verified with ... -->` at the end of the line: {line}")
            return state.group(1) == "not verified"
    return False


def with_asides(text: str) -> str:
    """GitHub's notices as Starlight's. A first line that is all bold becomes the title of the notice."""
    out: list[str] = []
    lines = text.split("\n")
    fenced = False
    while lines:
        line = lines.pop(0)
        if FENCE.match(line):
            fenced = not fenced
        # Only the first line of a quotation makes a notice of it.
        quoted = bool(out) and out[-1].lstrip().startswith(">")
        notice = None if fenced or quoted else NOTICE.match(line)
        if notice is None:
            out.append(line)
            continue
        indent = notice.group(1)
        body: list[str] = []
        while lines and lines[0].startswith(f"{indent}>"):
            body.append(lines.pop(0).removeprefix(f"{indent}>").removeprefix(" "))
        title = re.fullmatch(r"\*\*([^*]+)\*\*", body[0]) if body else None
        label = f"[{title.group(1)}]" if title else ""
        content = body[1:] if title else body
        out += [f"{indent}{part}".rstrip() for part in (f":::{ASIDES[notice.group(2)]}{label}", *content, ":::")]
    return "\n".join(out)


def description_of(text: str) -> str:
    """The first paragraph of the page itself, not of its code or its notices, for search engines."""
    for block in BLOCK.sub("", text).split("\n\n"):
        if re.match(r"[^\s#>|`~<:!-]", block := block.strip()):
            plain = " ".join(MARKUP.sub("", block).split())
            return plain if len(plain) <= 160 else f"{plain[:159].rstrip()}…"
    return ""


def published(name: str, pages: dict[str, Page], locale: Locale) -> str:
    """One page as Starlight reads it: frontmatter, no title of its own, links to published addresses.

    Raises ValueError for a relative link that leads to no page and no picture.
    """
    page = pages[name]
    target_directory = (CONTENT / locale.path / slug(name)).parent

    def address(match: re.Match[str]) -> str:
        target = match.group(2)
        if target is None or target.startswith("#") or URL_SCHEME.match(target):
            return match.group(0)
        path, _, fragment = target.partition("#")
        picture = (page.source.parent / path).resolve()
        if picture.parent == PUBLIC_DOCS / "images" and picture.is_file():
            return f"]({os.path.relpath(IMAGES / picture.name, target_directory)}"
        linked = normpath(join(dirname(name), path))
        if linked not in pages:
            raise ValueError(f"{page.source.relative_to(ROOT)}: no page for the link {target!r}")
        # The headings of a page in another language are others, so their anchors do not exist.
        if fragment and page.borrowed == pages[linked].borrowed:
            return f"](/{join(locale.path, slug(linked))}#{fragment}"
        return f"](/{join(locale.path, slug(linked))}"

    lines: list[str] = []
    fenced = titled = False
    for line in with_asides(page.text).splitlines(keepends=True):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and not titled and TITLE.match(line):
            titled = True
            continue
        lines.append(line if fenced else CODE_OR_LINK_TARGET.sub(address, line))
    body = "".join(lines).lstrip("\n")

    fields: dict[str, Any] = {
        "title": title_of(page),
        "description": description_of(body),
        # The staged copy is not in the repository, so the link names the file it was made from.
        "editUrl": f"{REPOSITORY}/edit/main/{page.source.relative_to(ROOT)}",
        "unverified": not_verified(page.text),
    }
    # A JSON value is a valid YAML value.
    head = "".join(f"{key}: {json.dumps(value, ensure_ascii=False)}\n" for key, value in fields.items() if value)
    return f"---\n{head}---\n\n{body}"


def readme_entries(directory: str, text: str) -> dict[str, str]:
    """What a README lists of its own directory, in that order, with the words of the first link to each.

    A file goes by its name and a directory is listed once; a link to another directory is a
    reference in the text and does not count. A page that exists in another language only is
    linked by its address on GitHub; it belongs to this directory too.
    """
    prefix = f"{directory}/" if directory else ""
    entries: dict[str, str] = {}
    for words, target in LINK.findall(text):
        if target.startswith(ON_GITHUB):
            path = target.removeprefix(ON_GITHUB).partition("/")[2]
        elif URL_SCHEME.match(target):
            continue
        else:
            path = normpath(join(directory, target))
        entry = path.removeprefix(prefix).removesuffix(".md").split("/")[0]
        if path.startswith(prefix) and entry not in ("..", "README"):
            entries.setdefault(entry, words.replace("`", ""))
    return entries


def sidebar(trees: dict[Locale, dict[str, Page]], strings: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    """The sidebar in Starlight's form: one group per directory, in the order its README lists the pages.

    The README is where a reader is told what to read first, so the order is written there
    and nowhere else, and so are the names: a page goes by the words of its link, which are
    shorter than its title. A page the README does not mention comes last, by its title, with a warning.
    Every group starts closed; Starlight opens the one that holds the current page.
    """
    default = next(locale for locale in LOCALES if locale.language == DEFAULT_LANGUAGE)
    names = sorted(trees[default])

    def labelled(label: Callable[[Locale], str]) -> dict[str, Any]:
        others = {locale.tag: label(locale) for locale in LOCALES if locale is not default}
        return {"label": label(default), "translations": others}

    def items(directory: str) -> list[dict[str, Any]]:
        prefix = f"{directory}/" if directory else ""
        present = list(dict.fromkeys(name[len(prefix) :].removesuffix(".md").split("/")[0] for name in names if name.startswith(prefix)))
        present = [entry for entry in present if entry != "README"]
        links = {locale: readme_entries(directory, trees[locale][f"{prefix}README.md"].text) for locale in LOCALES}
        listed = [entry for entry in links[default] if entry in present]
        unlisted = [entry for entry in present if entry not in listed]
        if unlisted:
            print(f"note     {prefix}README.md does not list {', '.join(unlisted)}; shown last")

        def page(entry: str) -> dict[str, Any]:
            name = f"{prefix}{entry}.md"
            if name not in names:
                raise ValueError(f"the directory {prefix}{entry} has no README.md, which gives the order and the names of its menu")
            label = labelled(lambda locale: links[locale].get(entry) or title_of(trees[locale][name]))
            for words in dict.fromkeys([label["label"], *label["translations"].values()]):
                if sum(2 if unicodedata.east_asian_width(character) in "WF" else 1 for character in words) > NAME_WIDTH:
                    print(f"note     {name} has a name too long for one line of the sidebar: {words}")
            return {"slug": slug(name), **label}

        return [group(f"{prefix}{entry}") if f"{prefix}{entry}/README.md" in names else page(entry) for entry in [*listed, *unlisted]]

    def group(directory: str) -> dict[str, Any]:
        readme = f"{directory}/README.md"
        label = labelled(lambda locale: title_of(trees[locale][readme]))
        overview = {"slug": slug(readme), **labelled(lambda locale: strings[locale.strings]["nav.overview"])}
        return {**label, "collapsed": True, "items": [overview, *items(directory)]}

    return [{"slug": DOCS}, *items("")]


def interface_strings() -> dict[str, dict[str, str]]:
    """The interface strings of every locale.

    Raises ValueError when a language lacks a string that another one has.
    """
    strings = {locale.strings: json.loads((STRINGS / f"{locale.strings}.json").read_text(encoding="utf-8")) for locale in LOCALES}
    for texts in strings.values():
        if different := set(texts) ^ set(strings[LOCALES[0].strings]):
            raise ValueError(f"interface strings not in every language: {', '.join(sorted(different))}")
    return strings


def stage(languages: dict[str, dict[str, Path]]) -> None:
    """Write the content of every locale and the sidebar."""
    strings = interface_strings()
    trees = {locale: pages_of(locale, languages) for locale in LOCALES}
    shutil.rmtree(CONTENT, ignore_errors=True)
    shutil.rmtree(IMAGES, ignore_errors=True)
    shutil.copytree(PUBLIC_DOCS / "images", IMAGES)
    for locale, pages in trees.items():
        for name in pages:
            # `docs/users.md` beside `docs/users/` is published as the page of that directory.
            target = CONTENT / locale.path / f"{slug(name)}.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(published(name, pages, locale), encoding="utf-8")
        borrowed = sum(page.borrowed for page in pages.values())
        unverified = sum(not_verified(page.text) for page in pages.values())
        print(f"staged {locale.strings}: {len(pages)} pages ({borrowed} filled from another language, {unverified} not verified yet)")
    SIDEBAR.write_text(json.dumps(sidebar(trees, strings), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


#: The kinds of `<link>` whose file the browser loads.
LOADED = {"stylesheet", "preload", "modulepreload", "icon"}


class Links(HTMLParser):
    """The anchors of one built page, the addresses its links lead to, and the files it loads.

    `srcset` is not looked at, and neither are addresses in scripts; the build tool writes both.
    """

    def __init__(self, page: Path) -> None:
        super().__init__()
        self.anchors: set[str] = set()
        self.targets: set[str] = set()
        self.files: set[str] = set()
        self.feed(page.read_text(encoding="utf-8"))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if identifier := values.get("id"):
            self.anchors.add(identifier)
        if tag == "a" and (target := values.get("href")):
            self.targets.add(target)
        loaded = tag == "link" and LOADED.intersection((values.get("rel") or "").split())
        source = values.get("href") if loaded else values.get("src")
        # `//` starts the address of another host.
        if source and not URL_SCHEME.match(source) and not source.startswith("//"):
            self.files.add(unquote(urlsplit(source).path))


def dead_links(dist: Path) -> list[str]:
    """Links between the built pages that lead to no page or to an anchor the page does not have, and missing files."""

    def address(page: Path) -> str:
        path = f"/{page.relative_to(dist).as_posix().removesuffix('.html')}"
        return path.removesuffix("/index") or "/"

    pages = {address(path): Links(path) for path in sorted(dist.rglob("*.html"))}
    problems: list[str] = []
    for page, links in pages.items():
        # A browser ignores `..` above the root.
        files = sorted({f"/{urljoin(page, file).lstrip('/')}" for file in links.files})
        problems += [f"{page}: no file at {file}" for file in files if not (dist / file[1:]).is_file()]
        for target in sorted(links.targets):
            if URL_SCHEME.match(target) or target.startswith("//"):
                continue
            path, _, fragment = urljoin(page, unquote(target)).partition("#")
            path = path.removesuffix(".html").rstrip("/") or "/"
            if path not in pages:
                if not (dist / path[1:]).is_file():
                    problems.append(f"{page}: no page at {target}")
            elif fragment and fragment not in pages[path].anchors:
                problems.append(f"{page}: no such heading on the page: {unquote(target)}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("check", "stage", "verify"))
    arguments = parser.parse_args()

    if arguments.action == "verify":
        problems = dead_links(DIST)
        for problem in problems:
            print(problem)
        print(f"{len(problems)} links lead nowhere")
        return 1 if problems else 0

    languages = {language: source_files(language) for language in LANGUAGES}
    if not languages[FALLBACK_LANGUAGE]:
        print(f"error: {PUBLIC_DOCS / FALLBACK_LANGUAGE} has no Markdown files", file=sys.stderr)
        return 1

    problems = report(languages)
    for problem in problems:
        print(problem)
    counts = ", ".join(f"{language}={len(files)}" for language, files in sorted(languages.items()))
    print(f"source files: {counts}")

    try:
        if arguments.action == "check":
            waiting = [
                f"{language}/{name}"
                for language, files in languages.items()
                for name, path in files.items()
                if not_verified(path.read_text(encoding="utf-8"))
            ]
            for name in waiting:
                print(f"not verified  {name}")
            print(f"{len(waiting)} pages not verified")
            return 1 if any(not p.startswith("note ") for p in problems) else 0
        stage(languages)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
