"""The `sanic` command."""

import shutil
import subprocess
import sys
import sysconfig

import pytest

SOURCE = """
from sanic import Sanic
from sanic.response import text

app = Sanic("Command")

@app.get("/")
async def index(request):
    return text("served")

@app.command
async def greet(name: str = "you"):
    "Say hello."
    print("hello", name)

@app.command(name="add-user")
def add(user):
    print("added", user)

def create_app(args=None):
    app = Sanic("Factory")
    app.get("/")(lambda request: text("from a factory"))
    return app

def show(args):
    print(args.target, args.path, args.single, args.motd)
    raise SystemExit

number = 1
"""


@pytest.fixture
def sanic(tmp_path):
    (tmp_path / "server.py").write_text(SOURCE)
    (tmp_path / "package").mkdir()
    (tmp_path / "package" / "server.py").write_text(SOURCE)
    (tmp_path / "whole").mkdir()
    (tmp_path / "whole" / "__init__.py").write_text(SOURCE)
    (tmp_path / "bad.py").write_text("import json\njson.loads('{x')\n")

    def sanic(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "sanic", *arguments],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=60,
        )

    return sanic


def test_a_logger_from_before_the_import_is_heard(serve):
    # The command's worker has the server loaded before the application.
    source = """
import logging
early = logging.getLogger("sanic.root")
from sanic import Sanic
from sanic.log import logger
from sanic.response import text

app = Sanic("Early")

@app.get("/")
async def index(request):
    early.info("from the first one")
    early.setLevel("ERROR")
    logger.info("not this one")
    return text("x")
"""
    with serve(source, *"-m sanic server:app -p $PORT".split()) as server:
        server.get()
        assert "from the first one" in server.output()
        assert "not this one" not in server.output()


@pytest.mark.parametrize(
    "command, answer",
    [
        (["server:app", "--single-process"], "served"),
        (["server:app"], "served"),
        (["server", "--no-motd", "--no-access-logs"], "served"),
        (["server:app", "--workers", "2"], "served"),
        (["server:create_app", "--factory"], "from a factory"),
        (["server:create_app()", "-w", "2"], "from a factory"),
        (["server:app", "--dev"], "served"),
    ],
    ids=" ".join,
)
def test_it_serves(serve, command, answer):
    with serve(SOURCE, "-m", "sanic", *command, "-p", "$PORT") as server:
        assert server.get() == answer
        # One worker is a process of its own, too.
        assert ("Srv " in server.output()) == ("--single-process" not in command)


@pytest.mark.parametrize("target", ["whole", "package.server"])
def test_it_loads_the_app_of_a_module_in_a_package(sanic, target):
    # `whole` is a directory here as well.
    assert sanic(target, "exec", "greet").stdout == "hello you\n"


def test_a_factory_gets_sanics_names(sanic):
    result = sanic("server:show", "-R", "watched", "--single-process")
    assert result.stdout == "server:show ['watched'] True True\n", result.stderr


def test_an_error_while_loading_shows_where(sanic):
    result = sanic("bad:app")
    assert result.returncode == 1
    assert "Failed to run app: Expecting property name" in result.stderr
    assert "bad.py" in result.stderr


def test_help(sanic):
    assert "--workers" in sanic("help").stdout


def test_exec(sanic):
    assert sanic("server:app", "exec", "greet").stdout == "hello you\n"
    named = sanic("server:app", "exec", "greet", "--name=Ann")
    assert named.stdout == "hello Ann\n"
    added = sanic("server", "exec", "add-user", "--user", "ann")
    assert added.stdout == "added ann\n"
    assert "Say hello." in sanic("server:app", "exec").stdout
    unknown = sanic("server:app", "exec", "nothing")
    assert unknown.returncode == 2 and "greet" in unknown.stderr


@pytest.mark.parametrize(
    "command, reason",
    [
        ("server:app --cert c.pem --key k.pem", "does not serve TLS"),
        ("server:app --http 3", "HTTP/1.1"),
        ("server:app -3", "HTTP/1.1"),
        ("server:app --daemon --logfile x", "no background mode"),
        ("server:app --user www", "no background mode"),
        ("server:app status", "no background mode"),
        ("stop --pid 1", "no background mode"),
        ("inspect reload", "no inspector"),
        (". --simple", "serves a directory"),
        ("./package", "serves a directory"),
        ("server:number", "is a int, not an application"),
        ("nothing:app", "No module named nothing"),
        ("server:app --no-such-option", "unrecognized arguments"),
    ],
)
def test_what_does_not_work_says_why(sanic, command, reason):
    result = sanic(*command.split())
    assert result.returncode in (1, 2)
    assert reason in result.stderr
    assert "Traceback" not in result.stderr


def test_the_version(sanic):
    assert "interface of Sanic 25.12.1" in sanic("--version").stdout
    assert shutil.which("sanic", path=sysconfig.get_path("scripts"))
