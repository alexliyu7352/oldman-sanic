"""Applications as they are written for Sanic."""

import json as std_json
import sys
import time
from collections import namedtuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

import oldman_server
import pytest
import ujson
from conftest import NATIVE, SERVERS, needs_native
from sanic import Blueprint, Sanic
from sanic.config import Config
from sanic.exceptions import SanicException
from sanic.response import JSONResponse, json, json_dumps, text


@pytest.fixture
def app():
    Sanic._app_registry.clear()
    return Sanic("app")


def test_settings_come_from_sanics_variables(monkeypatch):
    monkeypatch.setenv("SANIC_REQUEST_TIMEOUT", "7")
    monkeypatch.setenv("SANIC_MY_VALUE", "mine")
    monkeypatch.setenv("OLDMAN_SERVER_RESPONSE_TIMEOUT", "8")
    monkeypatch.setenv("OLDMAN_SERVER_REQUEST_TIMEOUT", "9")
    monkeypatch.setenv("OTHER_KEEP_ALIVE_TIMEOUT", "3")
    config = Config()
    assert (config.REQUEST_TIMEOUT, config.RESPONSE_TIMEOUT) == (7, 8)
    assert config.MY_VALUE == "mine"
    assert config.AUTO_EXTEND is True and config.INSPECTOR is False
    other = Sanic("prefix", env_prefix="OTHER_").config
    assert other.KEEP_ALIVE_TIMEOUT == 3 and "MY_VALUE" not in other


Point = namedtuple("Point", "x y")


class Own:
    def __json__(self):
        return '{"own": true}'


@pytest.mark.parametrize(
    "value, expected",
    [
        ({"a": [1, None, "é/"]}, '{"a":[1,null,"é/"]}'),
        (Point(1, 2), "[1,2]"),
        (2**70, str(2**70)),
        (Own(), '{"own": true}'),
    ],
)
def test_json_takes_what_ujson_takes(app, value, expected):
    app.get("/")(lambda request: json(value))
    _, response = app.test_client.get("/")
    assert response.text == expected
    assert response.headers["content-type"] == "application/json"


@dataclass
class User:
    name: str
    password: str

    def __json__(self):
        return std_json.dumps({"name": self.name})


@dataclass
class Account:
    name: str
    password: str

    def toDict(self):
        return {"name": self.name}


class Color(Enum):
    RED = 1


RESPONSES = {
    "json": json,
    "JSONResponse": JSONResponse,
    "set_body": lambda value: _set_body(value),
}


def _set_body(value):
    response = json({})
    response.set_body(value)
    return response


@pytest.mark.parametrize("native", [pytest.param("true", marks=needs_native), "false"])
@pytest.mark.parametrize("make", RESPONSES)
def test_every_response_has_the_same_json(monkeypatch, make, native):
    monkeypatch.setenv("OLDMAN_SERVER_NATIVE_SERVER", native)
    Sanic._app_registry.clear()
    values = [User("a", "secret"), {"u": [User("a", "secret")]}, [2**70, "\ud800"]]
    values += [Account("a", "secret"), Point(1, 2), {1: None, "f": 0.1}, "é/"]
    values += [{datetime(2020, 1, 2): 1}, {Color.RED: 1}, {float("nan"): 1}]
    app = Sanic("same")

    @app.get("/<index:int>")
    async def one(request, index):
        return RESPONSES[make](values[index])

    for index, value in enumerate(values):
        _, response = app.test_client.get(f"/{index}")
        assert response.status == 200, value
        assert std_json.loads(response.text) == std_json.loads(ujson.dumps(value))
        assert "secret" not in response.text


@pytest.mark.parametrize("native", [pytest.param("true", marks=needs_native), "false"])
def test_an_encoder_for_the_whole_application(run, native):
    result = run(
        """
from sanic import Sanic
from sanic.response import JSONResponse, json

app = Sanic("Own", dumps=lambda value: '"own"')
app.get("/a", name="a")(lambda request: json({}))
app.get("/b", name="b")(lambda request: JSONResponse({}))
print(*(app.test_client.get(path)[1].text for path in ("/a", "/b")))
""",
        env={"OLDMAN_SERVER_NATIVE_SERVER": native},
    )
    assert result.stdout.endswith('"own" "own"\n'), result.stderr


def test_json_options_and_own_encoders(app):
    @app.get("/")
    async def options(request):
        return json({"b": 1, "a": 2}, sort_keys=True)

    @app.get("/own")
    async def own(request):
        return json([1], dumps=std_json.dumps, indent=1)

    assert app.test_client.get("/")[1].text == '{"a":2,"b":1}'
    assert app.test_client.get("/own")[1].text == "[\n 1\n]"
    assert json_dumps({"a": "/"}) == '{"a":"/"}'


@pytest.mark.parametrize("body", [f'{{"n": {2**70}}}', '{"n": 1}', "[NaN]"])
def test_request_json_reads_what_ujson_reads(app, body):
    seen = []

    @app.post("/")
    async def handler(request):
        seen.append(request.json)
        return text("")

    app.test_client.post("/", content=body)
    assert repr(seen) == repr([std_json.loads(body)])


def test_settings_of_the_same_name_are_the_applications(run):
    """An application's CORS_*, PRELOAD and TRUSTED_PROXIES do not set up the
    server's own."""
    result = run(
        """
import copy
from sanic import Sanic
from sanic.config import Config, DEFAULT_CONFIG
from sanic.response import text

class Mine(Config):
    PRELOAD = True
    AUTO_EXTEND = False

assert not {"CORS_ORIGINS", "PRELOAD", "TRUSTED_PROXIES"} & {*DEFAULT_CONFIG, *Config()}
assert not hasattr(Config(), "CORS_ORIGINS")  # how an extension asks
app = Sanic("Apart", config=Mine({"TRUSTED_PROXIES": ["proxy.internal"]}))
app.config.CORS_ORIGINS = "http://a.example/"
app.get("/")(lambda request: text(str(dict(request.forwarded))))
for config in (app.config, copy.deepcopy(app.config)):
    assert config.PRELOAD is True and config.CORS_MAX_AGE == 7
    assert config.AUTO_EXTEND is False
    assert config.TRUSTED_PROXIES == ["proxy.internal"]
    assert config.CORS_ORIGINS == "http://a.example/"
for origin in ("http://a.example", "http://ours.example"):
    headers = {"Origin": origin, "X-Forwarded-Host": "h", "X-Scheme": "https"}
    _, response = app.test_client.get("/", headers=headers)
    print(response.status, response.headers.get("access-control-allow-origin"))
""",
        env={
            "SANIC_CORS_MAX_AGE": "7",
            "OLDMAN_SERVER_CORS_ORIGINS": "http://ours.example",
        },
    )
    answers = [each for each in result.stdout.splitlines() if each.startswith("200")]
    assert answers == ["200 None", "200 http://ours.example"], result.stderr


@pytest.mark.parametrize("own", ["None", "['0.0.0.0/0']"])
def test_the_servers_trusted_proxies_apply_whatever_the_applications(run, own):
    source = f"""
from sanic import Sanic
from sanic.response import text

app = Sanic("Trust")
app.config.TRUSTED_PROXIES = {own}
app.config.PROXIES_COUNT = 1
app.get("/")(lambda request: text(f"for {{request.remote_addr}}"))
print(app.test_client.get("/", headers={{"X-Forwarded-For": "1.2.3.4"}})[1].text)
"""
    for proxies, answer in {"10.0.0.0/8": "for", "127.0.0.1": "for 1.2.3.4"}.items():
        result = run(source, env={"OLDMAN_SERVER_TRUSTED_PROXIES": proxies})
        assert result.stdout.splitlines()[-1].strip() == answer, result.stderr
    result = run(source, env={"OLDMAN_SERVER_TRUSTED_PROXIES": "no address"})
    assert "ValueError" in result.stderr


@pytest.mark.skipif(sys.platform != "linux", reason="oldman-server ignores it")
def test_the_servers_preload_is_done(run):
    source = """
from sanic import Sanic

app = Sanic("Preload")
app.config.PRELOAD = "of the application's"
app.run(port=0, single_process=True)
"""
    result = run(source, env={"OLDMAN_SERVER_PRELOAD": "/none/missing.so"})
    assert result.returncode != 0
    assert "PRELOAD: no such library: /none/missing.so" in result.stderr


def test_an_application_and_its_types(run):
    result = run(
        """
from sanic import Request, Sanic
from sanic.config import Config
from sanic.response import text

class Settings(Config):
    pass

class Context:
    name = "typed"

app: Sanic[Settings, Context] = Sanic("Typed", config=Settings(), ctx=Context())

class Typed(Sanic[Settings, Context]):
    pass

@app.get("/")
async def index(request: Request[Sanic[Settings, Context], Context]):
    return text(request.app.ctx.name)

print(app.test_client.get("/")[1].text, isinstance(Typed("Other"), Sanic))
"""
    )
    assert result.stdout.endswith("typed True\n"), result.stderr


def test_defaults_that_a_program_changes(run):
    result = run(
        "import sanic.config\n"
        "from sanic import Sanic\n"
        "class Settings(sanic.config.Config):\n"
        "    FALLBACK_ERROR_FORMAT = 'json'\n"
        "    KEEP_ALIVE = False\n"
        "print(Settings().FALLBACK_ERROR_FORMAT, Settings().KEEP_ALIVE)\n"
        "sanic.config.DEFAULT_CONFIG['KEEP_ALIVE_TIMEOUT'] = 77\n"
        "print(Sanic('x').config.KEEP_ALIVE_TIMEOUT)\n"
    )
    assert result.stdout == "json False\n77\n", result.stderr


def test_the_empty_fields_of_a_form(app):
    """Dropped as in Sanic; oldman-server keeps them by default."""

    @app.post("/")
    async def handler(request):
        return json(request.form)

    form = {"name": "", "city": "Oslo"}
    _, response = app.test_client.post("/", data=form)
    assert response.json == {"city": ["Oslo"]}
    app.config.FORM_KEEP_BLANK_VALUES = True
    _, response = app.test_client.post("/", data=form)
    assert response.json == {"name": [""], "city": ["Oslo"]}


def test_what_the_server_does_not_have_is_refused(app):
    for method in (app.run, app.prepare, app.create_server):
        with pytest.raises(SanicException, match="does not serve TLS"):
            method(ssl={"cert": "c", "key": "k"})
        with pytest.raises(SanicException, match="HTTP/1.1"):
            method(version=3)
    for owner in (app, Blueprint("bp")):
        with pytest.raises(SanicException, match="no directory listing"):
            owner.static("/s", ".", directory_view=True)
        owner.static("/t", ".", directory_view=False, name="t")
    with pytest.raises(AttributeError, match="has no inspector"):
        app.inspector
    assert app.asgi is False
    with pytest.raises(AttributeError, match="has no attribute 'nothing'"):
        app.nothing


def test_an_asgi_server_is_told_why(app):
    with pytest.raises(SanicException, match="not an ASGI application"):
        app({"type": "http"}, None, None).send(None)


def test_options_without_an_effect_are_accepted(app):
    app.prepare(motd=False, motd_display={"a": "b"}, coffee=True, version=1)


def test_the_client_for_async_tests(app):
    import asyncio

    from sanic_testing.testing import SanicASGITestClient

    @app.route("/<name>", methods=["DELETE", "POST"])
    async def index(request, name):
        return json([name, request.json])

    async def test():
        request, response = await app.asgi_client.post("/a", json=1)
        assert (request.path, response.json) == ("/a", ["a", 1])
        assert response.status == response.status_code == 200
        client = SanicASGITestClient(app)
        # httpx's own delete() takes no content.
        return await client.request("DELETE", "/b", content="2")

    request, response = asyncio.run(test())
    assert (request.path, response.json) == ("/b", ["b", 2])


FAILED_WEBSOCKETS = """
import asyncio
from sanic import Blueprint, Sanic
from sanic.response import text
from websockets.asyncio.client import connect

def make(name, setting):
    app = Sanic(name)
    if setting:
        app.config.WEBSOCKET_EXCEPTION_HANDLERS = True
    app.ctx.seen = []

    async def fails(request, ws):
        raise ValueError("the WebSocket handler")

    def handles(name):
        async def handle(request, exception):
            app.ctx.seen.append(f"{name} {type(exception).__name__}")
            if name == "answers":
                await request.respond(text("not HTTP any more"))
            return text("dropped", 500)
        return handle

    @app.before_server_start
    async def at_the_start(app):
        app.exception(ValueError)(handles("app"))
        with app.amend():  # after the package's own of this signal
            app.signal("websocket.handler.exception")(own)

    async def own(**_):
        app.ctx.seen.append("signal")

    app.websocket("/app")(fails)
    for name in ("blueprint", "answers"):
        bp = Blueprint(name, url_prefix=f"/{name}")
        bp.websocket("/")(fails)
        bp.exception(ValueError)(handles(name))
        app.blueprint(bp)
    return app

async def main():
    on, off = make("on", True), make("off", False)
    async with on.async_test_client as one, off.async_test_client as other:
        for app, client in ((on, one), (off, other)):
            for path in ("app", "blueprint", "answers"):
                ws = await connect(f"ws://127.0.0.1:{client.port}/{path}")
                await asyncio.wait_for(ws.wait_closed(), 5)
                assert (ws.close_code, ws.close_reason) == (1011, "")
    print("SEEN", on.ctx.seen, off.ctx.seen)

asyncio.run(main())
"""


@pytest.mark.parametrize("mode", SERVERS if NATIVE else ["asyncio"])
def test_exception_handlers_are_for_websockets_with_a_setting(run, mode):
    result = run(FAILED_WEBSOCKETS, env=SERVERS[mode])
    on = ["signal", "app ValueError", "signal", "blueprint ValueError", "signal", "answers ValueError"]
    assert f"SEEN {on} {['signal'] * 3}" in result.stdout, result.stderr
    # What the handler itself raises is in the log.
    assert result.stderr.count("RuntimeError: Response already started") == 1, result.stderr


@pytest.mark.parametrize("server", SERVERS)
def test_a_request_class_with_sanics_arguments(run, server):
    result = run(
        """
from sanic import Request, Sanic
from sanic.response import text

class Own(Request):
    __slots__ = ("number",)

    def __init__(self, url_bytes, headers, version, method, transport, app,
                 head=b"", stream_id=0):
        super().__init__(url_bytes, headers, version, method, transport, app,
                         head, stream_id)
        self.number = 3

app = Sanic("Own", request_class=Own)

@app.get("/")
async def index(request):
    return text(f"{request.number} {isinstance(request, Request)}")

print(app.test_client.get("/")[1].text)
""",
        env=SERVERS[server],
    )
    assert "3 True" in result.stdout.splitlines(), result.stderr


PROGRAM = """
import os
from sanic import Sanic
from sanic.response import json, text

app = Sanic("Program")

@app.get("/")
async def index(request):
    return text("hello")

@app.get("/worker")
async def worker(request):
    from oldman_server.native import cpus
    return json([
        os.environ.get("SANIC_WORKER_NAME"),
        cpus.worker_number(),
        app.m.name if hasattr(app, "multiplexer") else None,
    ])

@app.get("/unsupported")
async def unsupported(request):
    from oldman_server.native import host
    return json(host.NativeApplication._flat_unsupported(app))

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), workers=int(os.environ["WORKERS"]),
            motd=False, access_log=False)
"""


@pytest.mark.parametrize("server", SERVERS)
@pytest.mark.parametrize("workers", [1, 2])
def test_a_program_runs_as_fast_as_one_for_the_server(serve, server, workers):
    env = {**SERVERS[server], "WORKERS": str(workers)}
    with serve(PROGRAM, env=env) as running:
        assert running.get() == "hello"
        name, number, m_name = std_json.loads(running.get("/worker"))
        assert "Program on http" in running.output()
        if NATIVE:
            # The path without a request object's detours, for a plain handler.
            assert running.get("/unsupported") == "null"
    # The name Sanic gives, and the number that the worker's CPUs and its turn
    # at accepting depend on.
    assert name == m_name == f"Sanic-Server-{number}-0"
    assert number in range(workers)


PROTOCOL = """
import asyncio, functools, os
from sanic import Sanic
from sanic.response import text
from sanic.server import HttpProtocol
from sanic.server.protocols.websocket_protocol import WebSocketProtocol

app = Sanic("Protocol")

class Counted(HttpProtocol):
    count = 0

    def connection_made(self, transport):
        super().connection_made(transport)
        Counted.count += 1

class CountedWebSocket(WebSocketProtocol, Counted):
    pass

@app.get("/")
async def index(request):
    return text(str(Counted.count))

async def main(port):
    server = await app.create_server(
        port=port, protocol=Counted, return_asyncio_server=True
    )
    await server.startup()
    await server.before_start()
    await server.after_start()
    await server.serve_forever()

if __name__ == "__main__":
    port, how = int(os.environ["PORT"]), os.environ["HOW"]
    if how == "create_server":
        asyncio.run(main(port))
    elif how == "single":
        app.run(port=port, single_process=True, protocol=CountedWebSocket)
    elif how == "partial":
        app.run(port=port, protocol=functools.partial(Counted))
    else:
        app.run(port=port, workers=int(how), protocol=Counted)
"""


@pytest.mark.parametrize("how", ["1", "2", "partial", "single", "create_server"])
def test_a_protocol_of_ones_own_is_used(serve, how):
    with serve(PROTOCOL, env={"HOW": how}) as server:
        assert int(server.get()) >= 1
        if NATIVE:
            assert "asyncio server" in server.output()


def test_a_worker_has_its_name_before_the_import(serve):
    source = """
import os
name = os.environ.get("SANIC_WORKER_NAME")
from sanic import Sanic
from sanic.response import text

app = Sanic("Name")
app.get("/")(lambda request: text(str(name)))

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]))
"""
    with serve(source) as server:
        assert server.get() == "Sanic-Server-0-0"


def test_a_process_beside_a_single_worker(serve):
    source = """
import os, time
from sanic import Sanic
from sanic.response import json

app = Sanic("Beside")

def job(path):
    with open(path, "w") as file:
        file.write("done")
    time.sleep(60)

@app.main_process_ready
async def ready(app):
    app.manager.manage("Job", job, {"path": "job"}, transient=False)

@app.get("/")
async def index(request):
    return json([os.path.exists("job"), sorted(request.app.m.workers)])

if __name__ == "__main__":
    app.run(port=int(os.environ["PORT"]), single_process="ALONE" in os.environ)
"""
    with serve(source) as server:
        end = time.monotonic() + 20
        while (found := std_json.loads(server.get()))[0] is False:
            assert time.monotonic() < end
            time.sleep(0.1)
        assert found[1] == ["Sanic-Job-0", "Sanic-Main", "Sanic-Server-0-0"]
    with serve(source, env={"ALONE": "1"}) as server:  # no main process here
        assert server.request()[0] == 500


def test_serve_with_a_factory(serve):
    source = """
import os
from functools import partial
from sanic import Sanic
from sanic.response import text
from sanic.worker.loader import AppLoader

def create(name):
    app = Sanic(name)
    app.get("/")(lambda request: text(request.app.name))
    app.prepare(port=int(os.environ["PORT"]))
    return app

if __name__ == "__main__":
    if os.environ["HOW"] == "factory":
        Sanic.serve(factory=partial(create, "Made"))
    else:
        loader = AppLoader(factory=partial(create, "Made"))
        Sanic.serve(primary=loader.load(), app_loader=loader)
"""
    for how in ("factory", "loader"):
        with serve(source, env={"HOW": how}) as server:
            assert server.get() == "Made"


def test_a_factory_of_an_application_that_is_not_prepared(run):
    result = run(
        "from sanic import Sanic\nSanic.serve(factory=lambda: Sanic('x'))\n",
    )
    assert "No server information found for x" in result.stderr


@needs_native
def test_warnings_of_the_native_host_use_sanics_logger():
    from oldman_server.native import engine

    assert engine.error_logger.name == "sanic.error"


def test_the_package_itself_is_unchanged_for_others():
    assert oldman_server.OldmanServer is not Sanic
    assert not hasattr(oldman_server.OldmanServer, "extend")
