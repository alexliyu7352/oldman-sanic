"""stage.py: how a page of docs/ becomes a page of the site, the menu, and the link check.

Run with `python website/test_stage.py`; only the standard library is needed.
"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import stage as stager

ENGLISH = stager.LOCALES[0]
NOT_VERIFIED = "<!-- from: guide/content/en/guide/basics/app.md, Sanic 25.12.1; not verified -->\n"


def pages(**texts: str) -> dict[str, Any]:
    """Pages by file name, `__` standing for a directory."""
    names = {f"{key.replace('__', '/')}.md": text for key, text in texts.items()}
    return {name: stager.Page(stager.PUBLIC_DOCS / "en" / name, text, False) for name, text in names.items()}


def body(text: str, **others: str) -> str:
    """What the page `users/a.md` with this text looks like below its frontmatter."""
    return stager.published("users/a.md", pages(users__a=text, **others), ENGLISH).split("\n---\n\n", 1)[1]


class PublishedPageTest(unittest.TestCase):
    """A page of the repository as the site gets it."""

    def test_the_heading_becomes_the_title_and_the_edit_link_names_the_source(self) -> None:
        page = stager.published("users/a.md", pages(users__a='# `x` "a"\n\nFirst [b](a.md).\n\n## Two\n'), ENGLISH)
        head, _, rest = page.partition("\n---\n\n")
        self.assertIn('title: "x \\"a\\""', head)
        self.assertIn('description: "First b."', head)
        self.assertIn('editUrl: "https://github.com/alexliyu7352/oldman-sanic/edit/main/docs/en/users/a.md"', head)
        self.assertEqual("First [b](/docs/users/a).\n\n## Two\n", rest)

    def test_the_description_is_the_first_paragraph_of_text(self) -> None:
        for first in (
            "```python\nx = 1\n\ny = 2\n```",
            "~~~\na\n\nb\n~~~",
            "> [!TIP]\n> a\n>\n> b",
            "- a\n\n  ```css\n  a: b\n\n  c: d\n  ```",
            "| a |\n|---|",
            "![a](https://e.com/a.png)",
        ):
            with self.subTest(first):
                page = stager.published("a.md", pages(a=f"# a\n\n{first}\n\nIts _own_ `text_`, *the*\n**first** `_one_`.\n\nMore.\n"), ENGLISH)
                self.assertIn('\ndescription: "Its own text_, the first _one_."\n', page)

    def test_links_name_the_published_address(self) -> None:
        text = "# a\n\n[1](b.md#x) [2](../README.md) [3](README.md) [4](https://e.com/x.md) [5](#x) `[6](b.md)`\n\n```md\n[7](b.md)\n```\n"
        self.assertEqual(
            "[1](/docs/users/b#x) [2](/docs) [3](/docs/users) [4](https://e.com/x.md) [5](#x) `[6](b.md)`\n\n```md\n[7](b.md)\n```\n",
            body(text, users__b="# b\n", users__README="# u\n", README="# r\n"),
        )

    def test_a_link_to_no_page_and_no_picture_stops_the_build(self) -> None:
        for target in ("gone.md", "../../images/gone.png", "../../LICENSE"):
            with self.subTest(target), self.assertRaisesRegex(ValueError, rf"docs/en/users/a\.md: no page for the link '{target}'"):
                body(f"# a\n\n[x]({target})\n")

    def test_a_picture_is_taken_from_the_staged_copy(self) -> None:
        name = next((stager.PUBLIC_DOCS / "images").iterdir()).name
        self.assertEqual(f"![x](../../../../assets/docs/{name})\n", body(f"# a\n\n![x](../../images/{name})\n"))
        page = stager.CONTENT / "docs" / "users" / "a.md"
        self.assertEqual(stager.IMAGES / name, (page.parent / f"../../../../assets/docs/{name}").resolve())

    def test_only_a_page_that_says_so_is_not_verified(self) -> None:
        verified = NOT_VERIFIED.replace("not verified", "verified with oldman-sanic 0.2.0")
        for last, expected in ((NOT_VERIFIED, True), (NOT_VERIFIED.replace("\n", "  \n"), True), (verified, False), ("", False)):
            with self.subTest(last):
                page = stager.published("a.md", pages(a=f"# a\n\ntext\n\n{last}"), ENGLISH)
                self.assertEqual(expected, "\nunverified: true\n" in page.split("\n---\n")[0] + "\n")

    def test_a_state_that_is_neither_of_the_two_stops_the_build(self) -> None:
        for state in ("Not verified", "verified", "not verified yet"):
            with self.subTest(state), self.assertRaisesRegex(ValueError, r"basics/app\.md, Sanic 25\.12\.1"):
                body(f"# a\n\n{NOT_VERIFIED.replace('not verified', state)}")


class NoticeTest(unittest.TestCase):
    """GitHub's notices become Starlight's."""

    def test_each_kind_with_code_in_it(self) -> None:
        for kind, name in (("NOTE", "note"), ("IMPORTANT", "note"), ("TIP", "tip"), ("WARNING", "caution"), ("CAUTION", "danger")):
            with self.subTest(kind):
                text = f"before\n\n> [!{kind}]\n> one\n>\n> ```python\n> >>> 1\n>     2\n> ```\n\nafter"
                self.assertEqual(f"before\n\n:::{name}\none\n\n```python\n>>> 1\n    2\n```\n:::\n\nafter", stager.with_asides(text))

    def test_a_bold_first_line_is_the_title(self) -> None:
        self.assertEqual(":::note[New in 25.12]\n\ntext\n:::", stager.with_asides("> [!NOTE]\n> **New in 25.12**\n>\n> text"))
        self.assertEqual(":::note\n**Bold** and more\n:::", stager.with_asides("> [!NOTE]\n> **Bold** and more"))

    def test_quotations_and_code_stay_as_written(self) -> None:
        for text in ("> a quotation\n> [!NOTE]", "```md\n> [!NOTE]\n> text\n```"):
            with self.subTest(text):
                self.assertEqual(text, stager.with_asides(text))

    def test_the_links_in_it_are_published_too(self) -> None:
        self.assertEqual(":::tip\n[b](/docs/users/a)\n:::\n", body("# a\n\n> [!TIP]\n> [b](a.md)\n"))


class SidebarTest(unittest.TestCase):
    """Order and names come from each README, and nothing is lost."""

    def sidebar(self, readme: str) -> tuple[list[dict[str, Any]], str]:
        """The menu with this README in the group `users`, and what was reported."""
        tree = pages(README="# r\n\n[u](users/README.md)\n", users__README=readme, users__a="# Long title of a\n", users__b="# Long title of b\n")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            menu = stager.sidebar({ENGLISH: tree}, {"en": {"nav.overview": "Overview"}})
        return menu, output.getvalue()

    def test_pages_follow_their_readme_by_the_words_of_the_first_link(self) -> None:
        (root, users), reported = self.sidebar("# Users\n\n[`B` short](b.md#x), [again](b.md), [A](./a.md)\n")
        self.assertEqual({"slug": "docs"}, root)
        self.assertEqual(("Users", True), (users["label"], users["collapsed"]))
        self.assertEqual(
            [("docs/users", "Overview"), ("docs/users/b", "B short"), ("docs/users/a", "A")],
            [(item["slug"], item["label"]) for item in users["items"]],
        )
        self.assertEqual("", reported)

    def test_a_page_that_its_readme_does_not_list_comes_last_by_its_title(self) -> None:
        (_, users), reported = self.sidebar("# Users\n\n[B](b.md)\n")
        self.assertEqual(["Overview", "B", "Long title of a"], [item["label"] for item in users["items"]])
        self.assertEqual("note     users/README.md does not list a; shown last\n", reported)

    def test_a_directory_without_a_readme_stops_the_build(self) -> None:
        tree = pages(README="# r\n", users__a="# a\n")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "directory users has no README"):
            stager.sidebar({ENGLISH: tree}, {"en": {"nav.overview": "Overview"}})

    def test_links_to_other_places_are_not_entries_of_the_directory(self) -> None:
        elsewhere = ["../a.md", "../developers/a.md", "README.md", "https://e.com/users/a.md", f"{stager.ON_GITHUB}en/developers/a.md"]
        readme = "".join(f"[no]({target}) " for target in elsewhere)
        self.assertEqual({"a": "A", "deep": "D"}, stager.readme_entries("users", f"{readme}[A](a.md) [D](deep/b.md)"))

    def test_a_name_that_needs_a_second_line_is_reported(self) -> None:
        fits, long = "x" * stager.NAME_WIDTH, "x" * (stager.NAME_WIDTH + 1)
        _, reported = self.sidebar(f"# Users\n\n[{fits}](a.md) [{long}](b.md)\n")
        self.assertEqual(f"note     users/b.md has a name too long for one line of the sidebar: {long}\n", reported)


class DeadLinksTest(unittest.TestCase):
    """The check of the built site finds what a reader would run into."""

    def test_missing_pages_and_headings_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            dist = Path(directory)
            (dist / "docs").mkdir()
            (dist / "logo.svg").write_text("<svg/>")
            (dist / "a b.png").write_bytes(b"")
            links = ["/docs/b#y", "/docs/b.html", "/docs/b/", "/", "#x", "/logo.svg", "https://e.com/q", "/docs/c", "/docs/b#z", "b#%E8%8A%82"]
            anchors = "".join(f'<a href="{link}">l</a>' for link in links)
            files = (
                '<link rel="stylesheet" href="/gone.css"><link rel="shortcut icon" href="/gone.ico"><script src="/gone.js"></script>'
                '<link rel="canonical" href="/elsewhere"><img src="/logo.svg#i"><img src="/a%20b.png?v=1">'
                '<img src="https://e.com/p.png"><img src="//e.com/p.png"><img src="data:image/png;base64,AA=="><img src="../logo.svg"><img src="../../images/x.png">'
            )
            (dist / "docs/a.html").write_text(f'{files}<h1 id="x">a</h1>{anchors}', encoding="utf-8")
            (dist / "docs/b.html").write_text('<h2 id="y">b</h2><h2 id="节">c</h2>', encoding="utf-8")
            (dist / "index.html").write_text("<p>home</p>")
            self.assertEqual(
                [
                    "/docs/a: no file at /gone.css",
                    "/docs/a: no file at /gone.ico",
                    "/docs/a: no file at /gone.js",
                    "/docs/a: no file at /images/x.png",
                    "/docs/a: no such heading on the page: /docs/b#z",
                    "/docs/a: no page at /docs/c",
                ],
                stager.dead_links(dist),
            )


class ExitStatusTest(unittest.TestCase):
    """What stops the build in the end: the exit status of each action."""

    def run_action(self, action: str, **replaced: Any) -> tuple[int, str]:
        output = io.StringIO()
        with mock.patch.multiple(stager, **replaced), mock.patch("sys.argv", ["stage.py", action]):
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                return stager.main(), output.getvalue()

    def test_a_dead_link_and_a_page_that_cannot_be_staged_are_failures(self) -> None:
        self.assertEqual((1, "x\n1 links lead nowhere\n"), self.run_action("verify", dead_links=lambda dist: ["x"]))
        self.assertEqual((0, "0 links lead nowhere\n"), self.run_action("verify", dead_links=lambda dist: []))
        for action, function in (("stage", "stage"), ("check", "not_verified")):
            with self.subTest(action):
                status, output = self.run_action(action, **{function: mock.Mock(side_effect=ValueError("reason"))})
                self.assertEqual(1, status)
                self.assertIn("error: reason", output)


if __name__ == "__main__":
    unittest.main()
