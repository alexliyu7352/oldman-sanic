"""Extensions made for Sanic, as they are: each requires Sanic's own package,
so that one is installed as well and must not be the one that runs."""

import contextlib
import json
import pickle
import subprocess
import sys
import time
from importlib import metadata, resources
from importlib.util import find_spec
from pathlib import Path

import oldman_sanic
import pytest
from conftest import SERVERS, free_port


def needs(module):
    return pytest.mark.skipif(
        find_spec(module) is None, reason=f"{module} is not installed"
    )


@pytest.fixture(params=["shards", "same-thread"])
def env(request):
    return SERVERS[request.param]


END = """
if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), workers=2)
"""

EXT = (
    """
import os
from dataclasses import dataclass
from sanic import Sanic
from sanic.response import json
from sanic_ext import openapi, render, validate

app = Sanic("Ext")
app.config.HEALTH = True
app.config.HEALTH_ENDPOINT = True
app.config.CORS_ORIGINS = "https://a.example"

@dataclass
class Query:
    n: int

class Greeting:
    text = "hello"

app.ext.add_dependency(Greeting)

@app.get("/v")
@openapi.summary("The number")
@validate(query=Query)
async def v(request, query: Query):
    return json({"n": query.n})

@app.get("/injected")
async def injected(request, greeting: Greeting):
    return json(greeting.text)

@app.get("/page")
async def page(request):
    return await render(template_source="<b>{{ a }}</b>", context={"a": 1})

@app.command
async def greet(greeting: Greeting):
    print(greeting.text)
"""
    + END
)


@needs("sanic_ext")
def test_the_extensions_are_this_packages():
    import sanic_ext
    from sanic_ext.extensions.openapi import blueprint

    ours = Path(oldman_sanic.__file__).parent / "sanic_ext"
    assert Path(sanic_ext.__file__) == ours / "__init__.py"
    assert Path(blueprint.__file__).is_relative_to(ours)
    # Under the names of the original, for whoever pickles them.
    assert sanic_ext.Extend.__module__ == "sanic_ext.bootstrap"
    assert pickle.loads(pickle.dumps(sanic_ext.Extend)) is sanic_ext.Extend
    page = resources.files("sanic_ext") / "extensions/openapi/ui/swagger.html"
    assert "swagger-ui" in page.read_text()


def test_the_extensions_are_there_where_they_are_installed(run):
    """A plugin that finds them leaves its work to them: CORS() of sanic-cors,
    in an application that does not have them, would do nothing."""
    try:
        metadata.version("sanic-ext")
    except metadata.PackageNotFoundError:
        assert find_spec("sanic_ext") is None
        result = run("from sanic import Sanic; Sanic('Without').ext")
        assert "pip install 'oldman-sanic[ext]'" in result.stderr
    else:
        assert find_spec("sanic_ext") is not None


@needs("sanic_ext")
def test_sanic_ext(serve, env):
    with serve(EXT, env=env) as server:
        assert "oldman-server" in server.output()
        assert server.get("/v?n=3") == '{"n":3}'
        assert server.request("/v?n=x")[0] == 400
        assert server.get("/injected") == '"hello"'
        assert server.get("/page") == "<b>1</b>"
        # Loaded without a word in the program.
        paths = json.loads(server.get("/docs/openapi.json"))["paths"]
        assert paths["/v"]["get"]["summary"] == "The number"
        assert "Sanic-Server-0-0" in server.get("/__health__")
        _, headers, _ = server.request(
            "/v?n=3", headers={"Origin": "https://a.example"}
        )
        assert headers["access-control-allow-origin"] == "https://a.example"


# Nothing here touches app.ext: the extensions load on their own.
MAIN_PROCESS = """
import os
from sanic import Sanic
from sanic.response import json

app = Sanic("Main")
app.config.LOGGING = True

@app.get("/")
async def index(request):
    return json(sorted(request.app.m.workers))

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), workers=int(os.environ["WORKERS"]))
"""


@needs("sanic_ext")
@pytest.mark.parametrize("command", ["server.py", "-m sanic server:app -p $PORT"])
@pytest.mark.parametrize("workers", ["1", "2"])
def test_extensions_with_a_process_of_their_own(serve, env, command, workers):
    if command != "server.py":
        command += f" -w {workers}"
    env = {**env, "WORKERS": workers}
    with serve(MAIN_PROCESS, *command.split(), env=env) as server:
        names = json.loads(server.get())
        assert names[:2] == ["Sanic-Logger-0", "Sanic-Main"], names
        assert len(names) == 2 + int(workers)


LOGGING = """
import copy, logging, os
from sanic import Sanic
from sanic.log import LOGGING_CONFIG_DEFAULTS, logger
from sanic.response import text

config = copy.deepcopy(LOGGING_CONFIG_DEFAULTS)
config["handlers"]["file"] = {
    "class": "logging.handlers.RotatingFileHandler",
    "filename": "server.log",
    "formatter": "generic",
}
config["loggers"]["sanic.root"]["handlers"] = ["console", "file"]
app = Sanic("Logging", log_config=config)
app.config.LOGGING = True

@app.get("/")
async def index(request):
    logger.info("from the handler")
    logging.getLogger("sanic.root.child").info("from a child")
    return text("")

@app.after_server_stop
async def stop(app):
    logger.info("last words")

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), single_process="ALONE" in os.environ)
"""


@needs("sanic_ext")
@pytest.mark.parametrize("single", [False, True])
def test_background_logger(serve, env, tmp_path, single):
    if single:
        env = {**env, "ALONE": "1"}
    with serve(LOGGING, env=env) as server:
        server.get()
        server.get()
        end = time.monotonic() + 10
        while server.output().count("from a child") < 2:
            assert time.monotonic() < end, server.output()
            time.sleep(0.05)
    output, written = server.output(), (tmp_path / "server.log").read_text()
    for text in (output, written):
        assert text.count("from the handler") == 2
        assert text.count("from a child") == 2
        if sys.platform != "win32":
            assert text.count("last words") == 1
    assert "Traceback" not in output


TWO_APPLICATIONS = """
import os
from sanic import Sanic
from sanic.response import text

class Greeting:
    text = "hello"

first, second = Sanic("First"), Sanic("Second")

@first.get("/")
async def index(request):
    return text("first")

@second.get("/")
async def injected(request, greeting: Greeting):
    return text(greeting.text)

second.ext.add_dependency(Greeting)

if __name__ == "__main__":
    first.prepare(port=int(os.environ["PORT"]))
    second.prepare(port=int(os.environ["PORT2"]))
    Sanic.serve(primary=first)
"""


@needs("sanic_ext")
def test_injection_of_the_second_application(serve, env):
    """The first one, which starts before it, has nothing to inject."""
    port = free_port()
    with serve(TWO_APPLICATIONS, env={**env, "PORT2": str(port)}) as server:
        assert server.get() == "first"
        server.port = port
        assert server.get() == "hello"


CREATE_SERVER = """
import asyncio, os
from sanic import Sanic
from sanic.response import text
from sanic_ext import cors

app = Sanic("CreateServer")
app.config.CORS_ORIGINS = "https://a.example"

@app.get("/")
async def index(request):
    return text("")

@app.get("/b")
@cors(origin="https://b.example")
async def other(request):
    return text("")

async def main(port):
    server = await app.create_server(port=port, return_asyncio_server=True)
    await server.startup()
    await server.before_start()
    await server.after_start()
    print("ready", flush=True)
    await server.serve_forever()

asyncio.run(main(int(os.environ["PORT"])))
"""


@needs("sanic_ext")
def test_cors_with_create_server(serve):
    with serve(CREATE_SERVER) as server:
        end = time.monotonic() + 10  # it listens before the startup
        while "ready" not in server.output():
            assert time.monotonic() < end, server.output()
            time.sleep(0.05)
        for path, origin in (("/", "https://a.example"), ("/b", "https://b.example")):
            status, headers, _ = server.request(path, {"origin": origin})
            assert status == 200
            assert headers.get_all("access-control-allow-origin") == [origin]


BLOCKED = """
import os, time
from sanic import Sanic
from sanic.response import json

app = Sanic("Blocked")
app.config.HEALTH = True
app.config.HEALTH_MAX_MISSES = 2
app.config.HEALTH_MISSED_THRESHHOLD = 1

@app.get("/")
async def index(request):
    return json(os.getpid())

@app.get("/block")
async def block(request):
    time.sleep(60)

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), workers=1)
"""


@needs("sanic_ext")
def test_the_health_monitor_replaces_a_blocked_worker(serve, env):
    with serve(BLOCKED, env=env) as server:
        blocked = server.get()
        with pytest.raises(OSError):  # its connection is closed at the end
            server.request("/block")
        assert server.get() != blocked
        advice = "Set WORKER_HEALTH_TIMEOUT = 2,"
        assert server.output().count(advice) == 1, server.output()


OWN_CORS = """
from sanic import Sanic
from sanic.response import text

app = Sanic("Own")
app.config.AUTO_EXTEND = False
app.config.CORS_ORIGINS = ["https://a.example"]

@app.on_response
async def cors(request, response):
    if request.headers.get("origin") in request.app.config.CORS_ORIGINS:
        response.headers["access-control-allow-origin"] = request.headers["origin"]

@app.route("/", methods=["GET", "OPTIONS"])
async def index(request):
    return text("x")
"""
EXT_CORS = """
from sanic import Sanic
from sanic.response import text
from sanic_ext import cors

app = Sanic("Ext")
app.config.CORS_ORIGINS = "https://a.example"

@app.get("/")
async def index(request):
    return text("x")

@app.post("/")
@cors(origin="https://b.example")
async def post(request):
    return text("x")
"""


@pytest.mark.parametrize(
    "source", [OWN_CORS, pytest.param(EXT_CORS, marks=needs("sanic_ext"))]
)
def test_cors_is_the_applications(serve, env, source):
    """One policy, that of the application or its extension: a browser refuses
    an answer with a second access-control-allow-origin."""
    name = "access-control-allow-origin"
    with serve("import os\n" + source + END, env=env) as server:
        if source is EXT_CORS:
            origin, data = "https://b.example", b""
        else:
            origin, data = "https://a.example", None
        _, headers, _ = server.request(headers={"Origin": origin}, data=data)
        assert headers.get_all(name) == [origin]


HANDLERS_WITH_CORS = """
from sanic import Sanic
from sanic.response import text

app = Sanic("Twice")
OWN = {"Access-Control-Allow-Origin": "*", "x-own": "1"}

@app.get("/")
async def index(request):
    return text("x", headers=OWN)

@app.get("/stream")
async def stream(request):
    response = await request.respond(headers=OWN)
    await response.send("x")
    await response.eof()
"""


@pytest.mark.parametrize(
    "by_the_server", [True, pytest.param(False, marks=needs("sanic_ext"))]
)
def test_one_header_if_the_handler_has_one(serve, env, by_the_server):
    """oldman-server adds the headers of its policy, whether that comes from
    its own settings or from those of Sanic Extensions."""
    origin, other = "https://a.example", "https://b.example"
    source = "import os\n" + HANDLERS_WITH_CORS
    if by_the_server:
        env = {**env, "OLDMAN_SERVER_CORS_ORIGINS": origin}
    else:
        source += f'app.config.CORS_ORIGINS = "{origin}"\n'
    with serve(source + END, env=env) as server:
        for path in ("/", "/stream"):
            for each, expected in ((origin, origin), (other, "*")):
                _, headers, _ = server.request(path, headers={"Origin": each})
                name = "access-control-allow-origin"
                assert headers.get_all(name) == [expected]
                assert headers["x-own"] == "1"


@needs("sanic_ext")
def test_an_extension_that_creates_a_queue(serve, env):
    """At its start, in the main process: with the start method that the
    workers have."""
    source = """
import multiprocessing, os
from sanic import Sanic
from sanic.response import text
from sanic_ext import Extend, Extension

class Jobs(Extension):
    name = "jobs"

    def startup(self, bootstrap):
        self.app.ctx.jobs = multiprocessing.Queue()

    def label(self):
        return ""

Extend.register(Jobs)
app = Sanic("Queue")

@app.get("/")
async def index(request):
    return text(type(request.app.ctx.jobs).__name__)
"""
    with serve(source + END, env=env) as server:
        assert server.get() == "Queue"


@needs("sanic_ext")
@pytest.mark.parametrize("workers", ["1", "2"])
def test_extensions_without_a_package_that_they_import(serve, env, workers):
    # Installed with --no-deps, say. Sanic runs without extensions then.
    source = """
import os, sys
sys.modules["yaml"] = None
from sanic import Sanic
from sanic.response import text

app = Sanic("Without")

@app.get("/")
async def index(request):
    try:
        return text(str(request.app.ext))
    except RuntimeError as error:
        return text(str(error))

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), workers=int(os.environ["WORKERS"]))
"""
    message = "Sanic Extensions is installed but cannot be used: import of yaml"
    with serve(source, env={**env, "WORKERS": workers}) as server:
        assert server.get().startswith(message)
        assert server.get().startswith(message)
    assert server.output().count(message) == 1


@needs("sanic_ext")
def test_extensions_that_import_what_the_server_does_not_have(run):
    source = """
import sys, types
from sanic import Sanic
app = Sanic("Lacking")
sys.modules.pop("sanic_ext", None)
class Finder:
    def find_spec(name, path=None, target=None):
        if name == "sanic_ext": import sanic.asgi
sys.meta_path.insert(0, Finder)
app.test_client.get("/")
"""
    assert "oldman-server has no ASGI interface" in run(source).stderr


@needs("sanic_ext")
def test_injection_into_a_command(tmp_path):
    (tmp_path / "server.py").write_text(EXT)
    result = subprocess.run(
        [sys.executable, "-m", "sanic", "server:app", "exec", "greet"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.stdout == "hello\n", result.stderr


@needs("sanic_cors")
def test_sanic_cors(serve, env):
    source = (
        """
import os, sys
sys.modules["sanic_ext"] = None  # where that is installed, CORS() leaves it to it
from sanic import Sanic
from sanic.response import text
from sanic_cors import CORS

app = Sanic("Cors")
app.config.CORS_ORIGINS = "https://a.example"
CORS(app)

@app.get("/")
async def index(request):
    return text("x")
"""
        + END
    )
    with serve(source, env=env) as server:
        _, headers, _ = server.request(headers={"Origin": "https://a.example"})
        assert headers.get_all("access-control-allow-origin") == ["https://a.example"]


@needs("sanic_jwt")
def test_sanic_jwt(serve, env):
    source = (
        """
import asyncio, os
asyncio.set_event_loop(asyncio.new_event_loop())  # sanic-jwt on Python 3.14
from sanic import Sanic
from sanic.response import json
from sanic_jwt import initialize, protected

app = Sanic("Jwt")

async def authenticate(request, *args, **kwargs):
    return {"user_id": 1}

initialize(app, authenticate=authenticate)

@app.get("/private")
@protected()
async def private(request):
    return json({"ok": True})
"""
        + END
    )
    with serve(source, env=env) as server:
        assert server.request("/private")[0] == 401
        status, _, body = server.request("/auth", data=b'{"u": 1}')
        assert status == 200
        token = json.loads(body)["access_token"]
        status, _, body = server.request(
            "/private", headers={"Authorization": f"Bearer {token}"}
        )
        assert (status, body) == (200, '{"ok":true}')


@needs("sentry_sdk")
def test_sentry(serve, env):
    source = (
        """
import os
import sentry_sdk
from sanic import Sanic
from sentry_sdk.integrations.sanic import SanicIntegration

def show(event, hint):
    error = event["exception"]["values"][0]["type"]
    print("SENT", error, event["transaction"], flush=True)

sentry_sdk.init(dsn="http://a@127.0.0.1:9/1", before_send=show,
                integrations=[SanicIntegration()])
app = Sanic("Sentry")

@app.get("/boom/<n:int>")
async def boom(request, n):
    raise RuntimeError("bang")
"""
        + END
    )
    with serve(source, env=env) as server:
        assert server.request("/boom/3")[0] == 500
        assert "SENT RuntimeError boom" in server.output()


RESTARTED = """
import os
from sanic import Sanic
from sanic.log import logger
from sanic.response import json

app = Sanic("Restarted")
app.config.LOGGING = True

@app.get("/log/<number>")
async def log(request, number):
    logger.info("the handler has %s.", number)
    return json(None)

@app.get("/restart")
async def restart(request):
    request.app.m.restart(all_workers=True)
    return json(None)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ["PORT"]))
"""


@needs("sanic_ext")
def test_logging_after_a_restart_of_all_processes(serve, env):
    with serve(RESTARTED, env=env) as server:
        server.get("/restart")
        time.sleep(2)  # the previous logger ends once nothing is logged
        end = time.monotonic() + 20
        while True:
            with contextlib.suppress(OSError):  # not serving yet
                server.get("/log/more")
                break
            assert time.monotonic() < end, server.output()
            time.sleep(0.1)
        while "the handler has more." not in server.output():
            assert time.monotonic() < end, server.output()
            time.sleep(0.05)
