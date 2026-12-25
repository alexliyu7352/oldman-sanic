"""The `sanic` command, and `python -m sanic`: Sanic's options for running an
application, and `exec` for the functions of app.command()."""

import argparse
import asyncio
import inspect
import os
import sys

import oldman_server
from oldman_server import OldmanServer
from oldman_server.compat import OS_IS_WINDOWS
from oldman_server.exceptions import ServerError
from oldman_server.log import error_logger
from oldman_server.startup.errors import maybe_handle_startup_error
from oldman_server.worker.loader import AppLoader

import oldman_sanic
from oldman_sanic._removed import PROXY, TLS

BACKGROUND = (
    "oldman-server has no background mode: run it under systemd or another "
    "process manager"
)


def make_parser() -> argparse.ArgumentParser:
    """The options, under the names and with the defaults that Sanic's have in
    the namespace: a factory gets it."""
    parser = argparse.ArgumentParser(
        prog="sanic",
        description="Run an application written for Sanic on oldman-server.",
    )
    add = parser.add_argument
    add(
        "--version",
        action="version",
        version=f"oldman-sanic {oldman_sanic.__version__}, oldman-server "
        f"{oldman_server.__version__} (interface of Sanic "
        f"{oldman_sanic.SANIC_VERSION})",
    )
    add("target", help="path.to.server:app, or a factory: path:create_app")
    add(
        "action",
        nargs="?",
        default="serve",
        choices=("serve", "exec"),
        help="serve [default], or exec NAME: run a function of app.command()",
    )

    def switch(name, **options):
        add(name, action=argparse.BooleanOptionalAction, **options)

    add("--factory", action="store_true", help="target is a factory")
    add("-H", "--host", help="address [default 127.0.0.1]")
    add("-p", "--port", type=int, help="port [default 8000]")
    if not OS_IS_WINDOWS:
        add("-u", "--unix", default="", help="path of a unix socket instead")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-w", "--workers", type=int, default=1)
    group.add_argument("--fast", action="store_true", help="a worker per CPU")
    group.add_argument("--single-process", dest="single", action="store_true")
    switch("--access-logs", dest="access_log", default=None)
    add("--debug", action="store_true")
    add("-r", "--reload", "--auto-reload", dest="auto_reload", action="store_true")
    add(
        "-R",
        "--reload-dir",
        dest="path",
        action="append",
        help="watch this one as well",
    )
    add("-d", "--dev", action="store_true", help="--debug and --auto-reload")
    add("-v", "--verbosity", action="count", default=0)
    switch("--noisy-exceptions", default=None)
    # Without an effect here.
    ignored = {"default": None, "help": argparse.SUPPRESS}
    for name, default in (("--motd", True), ("--coffee", False), ("--repl", False)):
        switch(name, default=default, help=argparse.SUPPRESS)
    # Refused, with the reason.
    add("-1", dest="http", action="append_const", const=1, **ignored)
    add("-3", dest="http", action="append_const", const=3, **ignored)
    add("--http", dest="http", action="append", type=int, **ignored)
    for name in ("--cert", "--key", "--tls", "--pidfile", "--logfile"):
        add(name, **ignored)
    for name in ("user", "group"):
        add(f"--{name}", dest=f"daemon_{name}", **ignored)
    add("--auto-tls", action="store_true", help=argparse.SUPPRESS)
    add(
        "--tls-strict-host", dest="tlshost", action="store_true", help=argparse.SUPPRESS
    )
    add("-D", "--daemon", action="store_true", help=argparse.SUPPRESS)
    add("-s", "--simple", action="store_true", help=argparse.SUPPRESS)
    return parser


def refused_command(first: str = "", second: str = "", *_) -> str | None:
    """`sanic inspect`, `sanic status`, `sanic path.to.server:app stop`: why
    this one does not have it."""
    if first == "inspect":
        return "oldman-server has no inspector"
    if first in ("kill", "restart", "status"):
        return BACKGROUND
    return BACKGROUND if second in ("restart", "status", "stop") else None


def refused_options(args: argparse.Namespace) -> str | None:
    if args.cert or args.key or args.tls or args.auto_tls or args.tlshost:
        return TLS
    if set(args.http or ()) - {1}:
        return f"oldman-server serves HTTP/1.1: {PROXY} for HTTP/3"
    if (
        args.daemon
        or args.pidfile
        or args.logfile
        or args.daemon_user
        or args.daemon_group
    ):
        return BACKGROUND
    # `sanic package` is a module, also where a directory has that name.
    if args.simple or (
        os.path.isdir(args.target) and ("/" in args.target or "\\" in args.target)
    ):
        return (
            "oldman-server has no command that serves a directory: "
            "`python -m http.server --directory DIRECTORY` does"
        )
    return None


def load(args: argparse.Namespace):
    """The application, and what the worker processes load it by."""
    loader = AppLoader(args.target, as_factory=args.factory, args=args)
    try:
        app = loader.load()
        if not isinstance(app, OldmanServer) and ":" not in args.target:
            # `sanic path.to.server`: the module's `app`.
            loader = AppLoader(f"{args.target}:app", args=args)
            app = loader.load()
    except ImportError as error:
        if error.name and loader.module_name.startswith(error.name):
            sys.exit(
                f"No module named {error.name} found: give the path of the "
                "application as in path.to.server:app, from the directory it "
                "starts in"
            )
        raise
    except ValueError as error:
        # The loader's own, or of the program's code: only the traceback tells.
        error_logger.exception(f"Failed to run app: {error}")
        sys.exit(1)
    if not isinstance(app, OldmanServer):
        sys.exit(
            f"{args.target} is a {type(app).__name__}, not an application (Sanic())"
        )
    return app, loader


def execute(app, arguments: list[str]) -> None:
    """A function of app.command(), its parameters given as --name value."""
    parser = argparse.ArgumentParser(prog="sanic ... exec")
    commands = parser.add_subparsers(dest="command", metavar="NAME")
    functions = {}
    for command in sorted(app._future_commands, key=lambda each: each.name):
        functions[command.name] = command.func
        sub = commands.add_parser(command.name, help=command.func.__doc__)
        for parameter in inspect.signature(command.func).parameters.values():
            options = {}
            if parameter.default is not parameter.empty:
                options["default"] = parameter.default
            if parameter.annotation is not parameter.empty:
                options["help"] = inspect.formatannotation(
                    parameter.annotation
                ).replace("%", "%%")
            sub.add_argument(f"--{parameter.name}", **options)
    values = vars(parser.parse_args(arguments))
    if (name := values.pop("command")) is None:
        parser.print_help()
    else:
        asyncio.run(functions[name](**values))


def serve(app, loader: AppLoader, args: argparse.Namespace) -> None:
    layout = {
        "workers": args.workers,
        "fast": args.fast,
        "dev": args.dev,
        "auto_reload": args.auto_reload or bool(args.path) or None,
    }
    options = {
        **layout,
        "host": args.host,
        "port": args.port,
        "unix": getattr(args, "unix", None) or None,
        "debug": args.debug,
        "single_process": args.single,
        "reload_dir": args.path,
        "access_log": args.access_log,
        "noisy_exceptions": args.noisy_exceptions,
        "verbosity": args.verbosity,
    }
    if args.single or app.native_single_process(**layout):
        app.run(**options)
    else:
        # As run(), with what the worker processes load the application by.
        app.prepare(**options)
        OldmanServer.serve(primary=app, app_loader=loader)


def main(arguments: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if arguments is None else arguments
    parser = make_parser()
    if reason := refused_command(*arguments):
        parser.exit(2, f"sanic: {reason}\n")
    command = None
    if arguments[1:2] == ["exec"]:
        arguments, command = arguments[:2], arguments[2:]
    if arguments == ["-v"]:
        arguments = ["--version"]
    if arguments[:1] == ["help"]:
        arguments = ["--help"]
    args, unknown = parser.parse_known_args(arguments)
    if unknown:
        if args.factory:  # the factory's own: it gets the namespace
            for each in unknown:
                if each.startswith("--"):
                    parser.add_argument(each.partition("=")[0])
        args = parser.parse_args(arguments)
    if reason := refused_options(args):
        parser.exit(2, f"sanic: {reason}\n")
    try:
        app, loader = load(args)
        if command is None:
            serve(app, loader, args)
        else:
            execute(app, command)
    except (OSError, ServerError) as error:
        maybe_handle_startup_error(error)


if __name__ == "__main__":
    main()
