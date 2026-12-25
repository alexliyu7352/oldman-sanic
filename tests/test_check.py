"""`oldman-sanic check`."""

import json
import sys

import pytest
from oldman_sanic._tool import main


@pytest.fixture
def check(tmp_path, capsys):
    def check(files):
        for name, content in files.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        status = main(["check", str(tmp_path), "--json"])
        found = json.loads(capsys.readouterr().out)
        return status, [
            (each["kind"], each["file"], each["line"], each["text"]) for each in found
        ]

    return check


GOOD = """
from sanic import Blueprint, Sanic
from sanic.response import json
from sanic_ext import validate
app = Sanic("Good")
app.static("/s", "s", directory_view=False)
@app.command
def job(): ...
app.run(host="0.0.0.0", workers=4, ssl=None)
"""


def test_nothing_to_change(check):
    files = {
        "good.py": GOOD,
        "other.py": "import subprocess\nsubprocess.run([], ssl=1)\n",
        "Dockerfile": "FROM python:3.12-slim\nRUN pip install sanic uvicorn\n"
        'CMD ["sanic", "good:app", "--workers", "4"]\n',
        "typed.py": "from typing import TYPE_CHECKING\nfrom sanic import Sanic\n"
        "if TYPE_CHECKING:\n    from sanic.asgi import ASGIApp\n",
        "older.py": "try:\n    from sanic import Sanic\nexcept ImportError:\n"
        "    from sanic.app_of_2019 import Sanic\n",
        "library/pyproject.toml": 'requires-python = "~=3.10"\n',
        "requirements.txt": "sanic==25.12.1\nsanic-ext==24.12.0\n",
        "pyproject.toml": 'requires-python = ">=3.10,<3.15"\n',
        ".venv/pyvenv.cfg": "",
        "env/pyvenv.cfg": "",
        "env/bad.py": "import sanic.asgi\n",
    }
    assert check(files) == (0, [])


CODE = [
    ("from sanic.asgi import ASGIApp", "change", "no ASGI interface"),
    ("from sanic.response import stream", "change", "stream does not exist"),
    ("app.run(ssl=context)", "change", "does not serve TLS"),
    ("other_app.run(ssl=context)", "look", "does not serve TLS"),
    ("app.run(version=HTTP.VERSION_3)", "change", "HTTP/1.1"),
    ("app.run(motd=False)", "ignored", "motd"),
    ("bp.static('/', '.', directory_view=True)", "change", "no directory"),
    ("print(app.inspector)", "change", "no inspector"),
    ("print(request.scope)", "change", "ASGI"),
    ("print(request.conn_info.ssl)", "change", "TLS"),
    ("print(request.transport)", "look", "native host"),
    ("uvicorn.run(app)", "change", "not an ASGI application"),
    ("app.run(protocol=Mine)", "look", "asyncio server"),
    ("app.config.INSPECTOR = True", "look", "no inspector"),
    ("app.config.LOCAL_TLS_CERT = 'c'", "change", "TLS"),
    ("app.signal(Event.HTTP_LIFECYCLE_READ_BODY)(f)", "look", "lifecycle.read_body"),
    ("app.signal('http.lifecycle.send')(f)", "look", "http.lifecycle.send"),
    ("other = Sanic('x', inspector=True)", "look", "no inspector"),
    ("def f(server: Sanic): server.run(ssl=1)", "change", "TLS"),
]


@pytest.mark.parametrize("line, kind, text", CODE)
def test_code(check, line, kind, text):
    head = "from sanic import Sanic\napp = Sanic('x')\n"
    status, [found] = check({"server.py": head + line + "\n"})
    assert found[:3] == (kind, "server.py", 3) and text in found[3]
    assert status == (kind == "change")


FILES = [
    ("Dockerfile", "FROM python:3.9-slim", "change", "Python 3.12"),
    ("Dockerfile", 'CMD ["uvicorn", "a:app"]', "look", "not an ASGI"),
    ("Procfile", "web: sanic a:app --cert c --key k", "change", "TLS"),
    ("compose.yml", "command: sanic a.app:app -D && x", "change", "background"),
    ("a.service", "ExecStart=/v/bin/sanic a:app stop", "change", "background"),
    (
        "run.sh",
        "gunicorn a:app -k sanic.worker.GunicornWorker",
        "change",
        "not an ASGI",
    ),
    (
        "run.sh",
        "sanic a:app -p $PORT -w ${WORKERS:-4} --daemon",
        "change",
        "background",
    ),
    ("run.sh", "exec sanic a.app --cert c.pem", "change", "TLS"),
    ("Dockerfile", "FROM sanicframework/sanic:3.9-latest", "change", "Python 3.12"),
    ("Dockerfile", "FROM sanicframework/sanic", "look", "install oldman-sanic"),
    ("requirements.txt", "sanic[ext]==23.6.0", "look", "Sanic 23.6"),
    ("pyproject.toml", 'sanic = "^21.9"', "look", "Sanic 21.9"),
    ("pyproject.toml", 'requires-python = "~=3.10.1"', "change", "3.12"),
    ("pyproject.toml", 'requires-python = ">=3.8,<3.12"', "change", "3.12"),
    (".python-version", "3.11.4", "change", "3.12"),
    ("broken.py", "def", "look", "cannot be read"),
]


@pytest.mark.parametrize("name, line, kind, text", FILES)
def test_files(check, name, line, kind, text):
    status, [found] = check({name: line + "\n"})
    assert found[:3] == (kind, name, 1) and text in found[3]
    assert status == (kind == "change")


def test_sanics_own_protocols(check):
    source = "from sanic import Sanic\napp = Sanic('x')\napp.run(protocol={})\n"
    names = ("HttpProtocol", "server.WebSocketProtocol")
    files = {f"{index}.py": source.format(name) for index, name in enumerate(names)}
    assert check(files) == (0, [])


def test_an_enum_with_its_own_json(check):
    source = (
        "import enum\nclass {0}(enum.{1}):\n    RED = 1\n"
        "    def __json__(self): return '1'\n"
    )
    status, [found] = check(
        {"a.py": source.format("Color", "Enum"), "b.py": source.format("N", "IntEnum")}
    )
    assert (status, found[:3]) == (0, ("look", "a.py", 4))
    assert "Color.__json__() is not used" in found[3]


def test_a_command_over_several_lines(check):
    file = "FROM python:3.13\nCMD sanic a:app \\\n  --workers 2 \\\n  --cert c.pem\n"
    status, [found] = check({"Dockerfile": file})
    assert (status, found[2]) == (1, 4) and "TLS" in found[3]


@pytest.mark.parametrize("module", ["server", "package/server", "server/__init__"])
def test_an_application_of_another_module(check, module):
    main = f"from {module.split('/')[0]} import app\n"
    if module.startswith("package"):
        main = "from package.server import app\n"
    status, found = check(
        {
            f"{module}.py": "from sanic import Sanic\napp = Sanic('x')\n",
            "main.py": main + "app.run(ssl=1, version=3)\n",
            "asgi.py": "import uvicorn\nuvicorn.run('server:app')\n",
        }
    )
    assert status == 1
    assert [each[:3] for each in found] == [
        ("change", "asgi.py", 2),
        ("change", "main.py", 2),
        ("change", "main.py", 2),
    ]


def test_files_that_cannot_be_read(check, tmp_path):
    (tmp_path / ".#a.py").symlink_to("nowhere")
    (tmp_path / "Procfile").symlink_to("nowhere")
    secret = tmp_path / "secret.py"
    secret.write_text("x = 1")
    secret.chmod(0)
    files = {
        "deep.py": "x = " + "+".join(["1"] * 5000) + "\n",
        "server.py": "from sanic import asgi\n",
    }
    status, found = check(files)
    assert status == 1
    expected = [
        ("look", ".#a.py"),
        ("look", "Procfile"),
        ("look", "deep.py"),
        ("look", "secret.py"),
        ("change", "server.py"),
    ]
    if sys.platform == "win32":  # chmod() does not keep anyone from reading
        expected.remove(("look", "secret.py"))
    assert [each[:2] for each in found] == expected


def test_an_import_that_may_fail_is_the_programs_business(check):
    source = "try:\n    from sanic.asgi import A\nexcept ImportError:\n    A = 1\n"
    assert check({"a.py": source}) == (0, [])
