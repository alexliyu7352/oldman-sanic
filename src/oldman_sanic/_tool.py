"""The `oldman-sanic` command. `oldman-sanic check DIRECTORY` reads a project
written for Sanic, without running or changing it, and lists what has to be
changed for oldman-server and what behaves differently there."""

import argparse
import ast
import contextlib
import importlib
import io
import json
import os
import re
import shlex
import sys
import tokenize
import warnings
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

import oldman_sanic
from oldman_sanic._removed import ATTRIBUTES, PROXY, TLS
from oldman_sanic._startup import ROOTS

# What a finding asks for, in the order they are printed.
KINDS = {
    "change": "Has to be changed",
    "look": "Behaves differently, or may have to be changed: look at it",
    "ignored": "Has no effect here",
}

NOT_ASGI = (
    "oldman-server is its own server, not an ASGI application: start it "
    "with `python server.py` or the sanic command"
)
IGNORED = {"coffee", "motd", "motd_display"}
# request.<name> and conn_info.<name>
REQUEST = {
    "scope": (
        "change",
        "request.scope belongs to ASGI, which oldman-server does not have",
    ),
    "stream_id": (
        "change",
        "request.stream_id belongs to HTTP/3, which oldman-server does not have",
    ),
    "protocol": (
        "look",
        "request.protocol is a stand-in with state, version and conn_info, "
        "not an HttpProtocol",
    ),
    "transport": (
        "look",
        "the connection belongs to the native host: request.transport is no "
        "asyncio transport",
    ),
}
CONNECTION = ("cert", "server_name", "ssl")
SIGNALS = {
    f"http.lifecycle.{event}"
    for event in ("begin", "complete", "read_body", "read_head", "send")
}
ASGI_SERVERS = ("daphne", "hypercorn", "uvicorn")

SKIPPED_DIRECTORIES = {"__pycache__", "build", "dist", "node_modules"}
STARTS_SOMETHING = re.compile(
    r"(.*dockerfile.*|(docker-)?compose.*\.ya?ml|procfile.*|makefile"
    r"|.*\.(service|sh|conf|toml))$",
    re.IGNORECASE,
)
REQUIREMENTS = re.compile(
    r"(.*requirements.*\.(txt|in)|pyproject\.toml|setup\.(py|cfg)|pipfile)$",
    re.IGNORECASE,
)
PIN = re.compile(r"""\bsanic(?:\[[^\]]*\])?["'\s]*(?:==|~=|=)[\s"'=]*(\d+)\.(\d+)""")
IMAGE = re.compile(r"\bpython:3\.(\d+)")
UPPER_LIMIT = re.compile(
    r"(?:requires-python|python_requires)\b.*?(<=|<|==|~=)\s*3\.(\d+)"
)
OLDEST_PYTHON = 12


class Finding(NamedTuple):
    kind: str
    file: str
    line: int
    text: str


class Code(ast.NodeVisitor):
    """The findings in one Python file."""

    def __init__(self, file: str):
        self.file = file
        self.findings: list[Finding] = []
        self.modules: set[str] = set()  # names of imported modules of Sanic
        self.classes: set[str] = set()  # names the class Sanic has here
        self.apps: set[str] = set()  # names of applications
        self.imports_sanic = False
        self.guarded = 0  # inside `try:` with `except ImportError:`

    def add(self, kind: str, node: ast.AST, text: str) -> None:
        self.findings.append(Finding(kind, self.file, node.lineno, text))

    # Imports: whether the name is there is asked of the package itself.

    def visit_Import(self, node):
        for alias in node.names:
            if alias.name.partition(".")[0] in ROOTS:
                self.imports_sanic = True
                self.modules.add(alias.asname or alias.name.partition(".")[0])
                self._check_import(node, alias.name)

    def visit_ImportFrom(self, node):
        if node.level or (node.module or "").partition(".")[0] not in ROOTS:
            return
        self.imports_sanic = True
        for alias in node.names:
            if alias.name == "Sanic":
                self.classes.add(alias.asname or alias.name)
            self._check_import(node, node.module, alias.name)

    def _check_import(self, node, module, name=None):
        if self.guarded:
            return  # the program expects it to be missing
        try:
            found = importlib.import_module(module)
            if name in (None, "*") or hasattr(found, name):
                return
            importlib.import_module(f"{module}.{name}")
        except ImportError as error:
            self.add("change", node, str(error))

    def visit_Try(self, node):
        names = {
            each.id
            for handler in node.handlers
            for each in ast.walk(handler.type or ast.Name("Exception"))
            if isinstance(each, ast.Name)
        }
        guards = bool(names & {"Exception", "ImportError", "ModuleNotFoundError"})
        self.guarded += guards
        for each in node.body:
            self.visit(each)
        self.guarded -= guards
        for each in (*node.handlers, *node.orelse, *node.finalbody):
            self.visit(each)

    # Which names are applications.

    def visit_Assign(self, node):
        if self._makes_app(node.value):
            self.apps.update(ast.unparse(target) for target in node.targets)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if self._makes_app(node.value) or self._is_class(node.annotation):
            self.apps.add(ast.unparse(node.target))
        self.generic_visit(node)

    def visit_arg(self, node):
        if self._is_class(node.annotation):
            self.apps.add(node.arg)
        self.generic_visit(node)

    def _is_class(self, node) -> bool:
        if isinstance(node, ast.Attribute):
            return node.attr == "Sanic" and ast.unparse(node.value) in self.modules
        return isinstance(node, ast.Name) and node.id in self.classes

    def _makes_app(self, node) -> bool:
        if not isinstance(node, ast.Call):
            return False
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get_app":
            return self._is_class(node.func.value)
        return self._is_class(node.func)

    def _app_kind(self, node) -> str | None:
        """How sure it is that `node` is an application: "change" what is
        wrong with it, only "look", or None."""
        name = ast.unparse(node)
        if name in self.apps or self._makes_app(node):
            return "change"
        if self.imports_sanic and name.rpartition(".")[2].endswith("app"):
            return "look"
        return None

    # Calls and attributes.

    def visit_Call(self, node):
        options = {
            each.arg: each.value
            for each in node.keywords
            if each.arg
            and not (
                isinstance(each.value, ast.Constant)
                and each.value.value in (None, False)
            )
        }
        if self._is_class(node.func):
            for name in ("inspector", "inspector_class", "certloader_class"):
                if name in options:
                    self.add(
                        "look",
                        node,
                        f"Sanic({name}=) has no effect: "
                        f"{ATTRIBUTES.get(name, ATTRIBUTES['inspector'])}",
                    )
        if isinstance(node.func, ast.Attribute):
            self._check_method(node, node.func, options)
        self.generic_visit(node)

    def _check_method(self, node, func, options):
        if func.attr in ("create_server", "prepare", "run"):
            if kind := self._app_kind(func.value):
                for name in ("auto_tls", "ssl"):
                    if name in options:
                        self.add(kind, node, f"{func.attr}({name}=): {TLS}")
                version = options.get("version")
                if version and not re.search(r"(^|_)1$", ast.unparse(version)):
                    self.add(
                        kind,
                        node,
                        f"{func.attr}(version=): oldman-server "
                        f"serves HTTP/1.1: {PROXY} for HTTP/3",
                    )
                for name in sorted(IGNORED & {k.arg for k in node.keywords}):
                    self.add("ignored", node, f"{func.attr}({name}=)")
            server = ast.unparse(func.value)
            if self.imports_sanic and server in ASGI_SERVERS:
                self.add("change", node, f"{server}.run(): {NOT_ASGI}")
        elif func.attr == "static" and "directory_view" in options:
            if self.imports_sanic:
                self.add(
                    "change",
                    node,
                    "static(directory_view=): oldman-server "
                    f"has no directory listing: {PROXY} for it",
                )

    def visit_Attribute(self, node):
        if self.imports_sanic:
            owner = ast.unparse(node.value).rpartition(".")[2]
            if owner == "request" and node.attr in REQUEST:
                kind, text = REQUEST[node.attr]
                self.add(kind, node, text)
            elif owner == "conn_info" and node.attr in CONNECTION:
                self.add("change", node, f"conn_info.{node.attr}: {TLS}")
        if node.attr in ATTRIBUTES or node.attr in ("m", "multiplexer"):
            if kind := self._app_kind(node.value):
                if node.attr in ATTRIBUTES:
                    text = ATTRIBUTES[node.attr]
                else:
                    kind = "look"
                    text = (
                        "only there with several workers, fast=True or "
                        "auto-reload: a single worker is served from the "
                        "main process"
                    )
                self.add(kind, node, f"app.{node.attr}: {text}")
        self.generic_visit(node)

    def visit_Constant(self, node):
        if self.imports_sanic and node.value in SIGNALS:
            self.add(
                "look", node, f"the native host does not send the signal {node.value}"
            )


def check_code(path: Path, file: str) -> list[Finding]:
    try:
        with tokenize.open(path) as source, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(source.read())
    except (SyntaxError, UnicodeDecodeError, ValueError) as error:
        line = getattr(error, "lineno", None) or 1
        return [Finding("look", file, line, f"cannot be read: {error}")]
    code = Code(file)
    code.visit(tree)
    return code.findings


def _refused(words: list[str]) -> str | None:
    """Why `sanic WORDS...` does not work here."""
    from oldman_sanic.__main__ import (
        make_parser,
        refused_command,
        refused_options,
    )

    if reason := refused_command(*words):
        return reason
    with contextlib.redirect_stderr(io.StringIO()):
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                args, _ = make_parser().parse_known_args(words)
            except SystemExit:
                return None
    return refused_options(args)


def check_start(line: str) -> tuple[str, str] | None:
    """A line of a Dockerfile, a unit or a script that starts something."""
    if "sanic.worker.GunicornWorker" in line:
        return "change", f"Gunicorn: {NOT_ASGI}"
    # ["sanic", "server:app"] as well.
    text = re.sub(r"[\[\],]", " ", line)
    try:
        words = shlex.split(text)
    except ValueError:
        words = text.split()
    for index, word in enumerate(words):
        name = word.rpartition("/")[2]
        rest = words[index + 1 :]
        end = next((i for i, w in enumerate(rest) if w in "&&||;"), len(rest))
        rest = rest[:end]
        starts_app = any(re.fullmatch(r"[\w.]+:\w+(\(\))?", w) for w in rest)
        if name in (*ASGI_SERVERS, "gunicorn") and starts_app:
            return "look", f"{name}, if it starts the application: {NOT_ASGI}"
        if name == "sanic" and rest and (starts_app or rest[0] == "inspect"):
            if reason := _refused(rest):
                return "change", f"sanic {' '.join(rest)}: {reason}"
    return None


def check_text(path: Path, file: str) -> Iterator[Finding]:
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError as error:
        yield Finding("look", file, 1, f"cannot be read: {error}")
        return
    needs = f"oldman-server needs Python 3.{OLDEST_PYTHON} or later"
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith("#"):
            continue
        if path.name == ".python-version":
            found = re.match(r"\s*3\.(\d+)", line)
            if found and int(found[1]) < OLDEST_PYTHON:
                yield Finding("change", file, number, needs)
            continue
        if STARTS_SOMETHING.match(path.name):
            if problem := check_start(line):
                yield Finding(problem[0], file, number, problem[1])
            image = IMAGE.search(line)
            if image and int(image[1]) < OLDEST_PYTHON:
                yield Finding("change", file, number, f"{image[0]}: {needs}")
        if REQUIREMENTS.match(path.name):
            if limit := UPPER_LIMIT.search(line):
                newest = int(limit[2]) - (limit[1] == "<")
                if newest < OLDEST_PYTHON:
                    yield Finding("change", file, number, needs)
            pin = PIN.search(line)
            if pin and (int(pin[1]), int(pin[2])) < (25, 12):
                yield Finding(
                    "look",
                    file,
                    number,
                    f"written for Sanic {pin[1]}.{pin[2]}: the interface here "
                    f"is that of {oldman_sanic.SANIC_VERSION}, see Sanic's "
                    "release notes for what changed in between",
                )


def check(root: Path) -> list[Finding]:
    oldman_sanic.install()
    findings: list[Finding] = []
    for directory, directories, files in os.walk(root):
        directories[:] = sorted(
            name
            for name in directories
            if name not in SKIPPED_DIRECTORIES
            and not name.startswith(".")
            and not os.path.exists(os.path.join(directory, name, "pyvenv.cfg"))
        )
        for name in sorted(files):
            path = Path(directory, name)
            file = str(path.relative_to(root))
            if name.endswith(".py"):
                findings += check_code(path, file)
            if name == ".python-version" or (
                STARTS_SOMETHING.match(name) or REQUIREMENTS.match(name)
            ):
                findings += check_text(path, file)
    return findings


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="oldman-sanic",
        description="Applications written for Sanic on oldman-server.",
    )
    parser.add_argument("--version", action="version", version=oldman_sanic.__version__)
    commands = parser.add_subparsers(required=True, metavar="COMMAND")
    command = commands.add_parser(
        "check",
        help="list what has to be changed in a project, and what behaves "
        "differently; exit status 1 if something has to be changed",
    )
    command.add_argument("directory", type=Path)
    command.add_argument("--json", action="store_true", help="for programs")
    args = parser.parse_args(arguments)
    if not args.directory.is_dir():
        parser.error(f"{args.directory} is not a directory")
    findings = check(args.directory)
    if args.json:
        print(json.dumps([finding._asdict() for finding in findings], indent=2))
    else:
        for kind, title in KINDS.items():
            if some := [each for each in findings if each.kind == kind]:
                print(f"{title}:")
                for _, file, line, text in some:
                    print(f"  {file}:{line}: {text}")
                print()
        if not findings:
            print("Nothing found that has to be changed.")
    return int(any(finding.kind == "change" for finding in findings))


if __name__ == "__main__":
    sys.exit(main())
