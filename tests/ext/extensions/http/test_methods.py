import asyncio

from re import compile

import pytest

from sanic import Blueprint, Sanic
from sanic.response import empty, raw, text
from sanic.views import HTTPMethodView

from sanic_ext import openapi
from sanic_ext.bootstrap import Extend


def test_trace_and_connect_available(app: Sanic):
    @app.route("/", methods=["trace", "connect"])
    async def handler(_):
        return empty()

    _, response = app.test_client.request("", http_method="trace")
    assert response.status == 204
    _, response = app.test_client.request("", http_method="connect")
    assert response.status == 204
    _, response = app.test_client.request("", http_method="get")
    assert response.status == 405


def test_auto_head(app: Sanic, get_docs):
    app.config.TOUCHUP = False

    @app.get("/foo")
    async def foo_handler(_):
        return text("...")

    assert app.config.HTTP_AUTO_HEAD
    _, response = app.test_client.head("/foo")
    assert response.status == 200
    assert len(response.body) == 0
    assert int(response.headers["content-length"]) == 3

    schema = get_docs()
    assert "get" in schema["paths"]["/foo"]


def test_auto_options(app: Sanic, get_docs):
    @app.post("/foo")
    async def foo_handler(_):
        return text("...")

    _, response = app.test_client.options("/foo")
    assert response.status == 204
    assert len(response.body) == 0
    assert "POST" in response.headers["allow"]
    assert "OPTIONS" in response.headers["allow"]

    schema = get_docs()
    assert "post" in schema["paths"]["/foo"]


def test_auto_trace(bare_app: Sanic):
    Extend(bare_app, config={"http_auto_trace": True})

    @bare_app.get("/foo")
    async def foo_handler(_):
        return text("...")

    request, response = bare_app.test_client.request(
        "/foo", http_method="trace"
    )
    assert response.status == 200
    assert response.body.startswith(request.head)


def test_auto_trace_of_a_route_with_parameters(bare_app: Sanic):
    Extend(bare_app, config={"http_auto_trace": True})

    @bare_app.get("/foo/<number:int>")
    async def foo_handler(_, number: int):
        return text("...")

    request, response = bare_app.test_client.request(
        "/foo/3", http_method="trace"
    )
    assert response.status == 200
    assert response.body.startswith(request.head)


def test_auto_head_with_vhosts(app: Sanic, get_docs):
    @app.get("/foo", host="one.com", name="one")
    async def foo_handler_one(_):
        return text(".")

    @app.get("/foo", host="two.com", name="two")
    async def foo_handler_two(_):
        return text("..")

    assert app.config.HTTP_AUTO_HEAD
    _, response = app.test_client.head("/foo", headers={"host": "one.com"})
    assert response.status == 200
    assert len(response.body) == 0
    assert int(response.headers["content-length"]) == 1

    _, response = app.test_client.head("/foo", headers={"host": "two.com"})
    assert response.status == 200
    assert len(response.body) == 0
    assert int(response.headers["content-length"]) == 2

    schema = get_docs()
    assert "get" in schema["paths"]["/foo"]


def test_auto_options_with_vhosts(app: Sanic, get_docs):
    @app.post("/foo", host="one.com", name="one")
    async def foo_handler_one(_):
        return text(".")

    @app.post("/foo", host="two.com", name="two")
    async def foo_handler_two(_):
        return text("..")

    assert app.config.HTTP_AUTO_OPTIONS
    _, response = app.test_client.options("/foo", headers={"host": "one.com"})
    assert response.status == 204
    assert len(response.body) == 0
    assert "POST" in response.headers["allow"]
    assert "OPTIONS" in response.headers["allow"]

    _, response = app.test_client.options("/foo", headers={"host": "two.com"})
    assert response.status == 204
    assert len(response.body) == 0
    assert "POST" in response.headers["allow"]
    assert "OPTIONS" in response.headers["allow"]


# This test also appears in Core Sanic tests but is added here as well
# because of: https://github.com/sanic-org/sanic-ext/issues/148
@pytest.mark.parametrize("unquote", [True, False, None])
def test_unquote_add_route(app, unquote):
    async def handler1(_, foo):
        return text(foo)

    app.add_route(handler1, "/<foo>", unquote=unquote)
    value = "啊" if unquote else r"%E5%95%8A"

    _, response = app.test_client.get("/啊")
    assert response.text == value

    _, response = app.test_client.get(r"/%E5%95%8A")
    assert response.text == value


def test_auto_trace_of_several_routes(bare_app: Sanic):
    Extend(bare_app, config={"http_auto_trace": True})

    @bare_app.get("/one", name="one")
    @bare_app.get("/two", name="two")
    async def handler(_):
        return text("...")

    # An error at the start of a server, not only for the test client
    names = []

    @bare_app.after_server_start
    async def note(app):
        names.extend(route.name for route in app.router.routes)

    for path in ("/one", "/two"):
        request, response = bare_app.test_client.request(
            path, http_method="trace", headers={"authorization": "secret"}
        )
        assert response.status == 200
        assert response.body.startswith(f"TRACE {path} ".encode())
        assert b"secret" not in response.body
        _, response = bare_app.test_client.options(path)
        assert response.status == 204
    names = {name.split(".", 1)[1] for name in names}
    assert {"one", "one_trace", "two", "two_trace"} <= names
    # The server answers these without a route
    assert not [name for name in names if name.endswith(("_head", "_options"))]


def test_auto_trace_is_like_the_route(bare_app: Sanic):
    """It has the hosts, the strictness and the encoding of the others."""
    Extend(bare_app, config={"http_auto_trace": True})

    async def handler(_, **__):
        return text("")

    bare_app.add_route(handler, "/one", host="one.example", name="one")
    bare_app.add_route(handler, "/two/", strict_slashes=True, name="two")
    bare_app.add_route(handler, "/three", name="three")

    for path, host, status in (
        ("/one", "one.example", 200),
        ("/one", "two.example", 404),
        ("/two/", "one.example", 200),
        ("/two", "one.example", 404),
        ("/three", "one.example", 200),
        ("/three/", "one.example", 200),
    ):
        for method in ("get", "trace"):
            _, response = bare_app.test_client.request(
                path, http_method=method, headers={"host": host}
            )
            assert response.status == status, (path, host, method)


def test_trace_of_a_header_without_a_space(bare_app: Sanic):
    Extend(bare_app, config={"http_auto_trace": True})

    @bare_app.get("/")
    async def handler(request):
        reader, writer = await asyncio.open_connection(
            "127.0.0.1", request.server_port
        )
        writer.write(
            b"TRACE / HTTP/1.1\r\nhost:a\r\nx-one:1\r\ncookie:b=c\r\n"
            b"connection:close\r\n\r\n"
        )
        answer = await reader.read()
        writer.close()
        return raw(answer)

    _, response = bare_app.test_client.get("/")
    head, body = response.body.split(b"\r\n\r\n", 1)
    assert head.startswith(b"HTTP/1.1 200 ")
    assert b"x-one:" in body
    assert b"cookie" not in body


@pytest.mark.parametrize("method", ("head", "options"))
@pytest.mark.parametrize("in_config", (False, True))
def test_switched_off(bare_app: Sanic, method, in_config):
    name = f"http_auto_{method}"
    if in_config:
        bare_app.config[name.upper()] = False
        Extend(bare_app)
    else:
        Extend(bare_app, config={name: False, "cors_automatic_options": False})

    @bare_app.get("/")
    async def handler(_):
        return text("...")

    for each, on in (("head", 200), ("options", 204)):
        _, response = bare_app.test_client.request("/", http_method=each)
        assert response.status == (405 if each == method else on)


def test_options_has_a_route(bare_app: Sanic):
    """Of its own: what middleware reads in the ctx or at the handler of the
    others, such as who may call them, is not true of it."""
    bare_app.config.CORS_ORIGINS = compile("https://a[.]example$")
    Extend(bare_app)
    seen = []
    blueprint = Blueprint("things", url_prefix="/things")

    def protected(handler):
        handler.protected = True
        return handler

    @bare_app.on_request
    async def request_middleware(request):
        route = request.route
        assert request.match_info == {"number": 1}
        assert route.methods == {request.method}
        seen.append(route.name)
        if getattr(route.ctx, "closed", False) or getattr(
            route.handler, "protected", False
        ):
            return empty(401)

    @bare_app.on_response
    async def response_middleware(request, response):
        seen.append((request.endpoint, request.route.path))

    @blueprint.on_response
    async def of_the_blueprint(request, response):
        response.headers["x-things"] = request.method

    @blueprint.get("/<number:int>", host="a.example", ctx_closed=True)
    async def get(_, number: int): ...

    @blueprint.post("/<number:int>", host="a.example")
    @protected
    async def post(_, number: int): ...

    @blueprint.get("/<number:int>", host="b.example")
    async def elsewhere(_, number: int): ...

    bare_app.blueprint(blueprint)

    def options(method=None, host="a.example"):
        seen.clear()
        headers = {"host": host}
        if method:
            headers["origin"] = "https://a.example"
            headers["access-control-request-method"] = method
        _, response = bare_app.test_client.options("/things/1", headers=headers)
        assert response.status == 204
        assert "x-things" not in response.headers
        name = f"{bare_app.name}.things.elsewhere_options"  # one for all hosts
        assert seen == [name, (name, "things/<number:int>")]
        return response.headers.get("access-control-allow-origin")

    origin = "https://a.example"
    assert options() is None
    for method in ("GET", "POST", "PATCH"):
        assert options(method) == origin
    assert options("GET", host="b.example") == origin

    _, response = bare_app.test_client.get(
        "/things/1", headers={"host": "a.example"}
    )
    assert response.status == 401
    assert response.headers["x-things"] == "GET"


def test_options_changes_nothing_for_the_route(bare_app: Sanic):
    """The middleware of its blueprint still runs for the next requests."""
    Extend(bare_app)
    blueprint = Blueprint("things")

    @blueprint.on_response
    async def of_the_blueprint(_, response):
        response.headers["x-things"] = "1"

    @blueprint.get("/thing")
    async def thing(_):
        return text("")

    @bare_app.get("/")
    async def ask(request):
        answers = b""
        for method in ("OPTIONS", "GET"):
            reader, writer = await asyncio.open_connection(
                "127.0.0.1", request.server_port
            )
            writer.write(
                f"{method} /thing HTTP/1.1\r\nhost: a\r\n"
                "connection: close\r\n\r\n".encode()
            )
            answers += await reader.read()
            writer.close()
        return raw(answers)

    bare_app.blueprint(blueprint)
    _, response = bare_app.test_client.get("/")
    options, get = response.body.split(b"HTTP/1.1 ")[1:]
    assert options.startswith(b"204") and b"x-things" not in options
    assert get.startswith(b"200") and b"x-things: 1" in get


def test_described(bare_app: Sanic):
    bare_app.config.OAS_IGNORE_HEAD = False
    bare_app.config.OAS_IGNORE_OPTIONS = False
    Extend(bare_app)
    blueprint = Blueprint("things")

    @blueprint.get("/<number:int>")
    async def get(_, number: int): ...

    @blueprint.post("/<number:int>")
    async def post(_, number: int): ...

    @blueprint.post("/own")
    async def create(_): ...

    @blueprint.options("/own")
    @openapi.summary("Mine")
    async def own(_): ...

    @blueprint.get("/hidden")
    @openapi.exclude()
    async def hidden(_): ...

    @blueprint.websocket("/feed")
    async def feed(request, ws): ...

    class Things(HTTPMethodView):
        async def get(self, _): ...

        @openapi.exclude()
        async def delete(self, _): ...

    class Hidden(HTTPMethodView):
        @openapi.exclude()
        async def get(self, _): ...

        async def post(self, _): ...

    blueprint.add_route(Things.as_view(), "/things")
    blueprint.add_route(Hidden.as_view(), "/post")
    bare_app.blueprint(blueprint)
    _, response = bare_app.test_client.get("/docs/openapi.json")
    paths = response.json["paths"]
    assert {path: {*methods} for path, methods in paths.items()} == {
        "/{number}": {"get", "head", "options", "post"},
        "/own": {"options", "post"},
        "/feed": {"get"},
        "/things": {"get", "head", "options"},
        "/post": {"options", "post"},
    }
    head = paths["/{number}"]["head"]
    assert head["description"] == "Retrieve HEAD details"
    assert head["operationId"] == "head~things.get"
    assert head["parameters"][0]["name"] == "number"
    assert head["tags"] == ["things"]
    assert paths["/own"]["options"]["summary"] == "Mine"


@pytest.mark.parametrize("off", ("head", "options"))
def test_described_only_if_answered(bare_app: Sanic, off):
    bare_app.config.OAS_IGNORE_HEAD = False
    bare_app.config.OAS_IGNORE_OPTIONS = False
    Extend(
        bare_app,
        config={f"http_auto_{off}": False, "cors_automatic_options": False},
    )

    @bare_app.get("/")
    async def handler(_): ...

    @bare_app.get("/own")
    async def get(_): ...

    @bare_app.route("/own", methods=["HEAD", "OPTIONS"])
    @openapi.summary("Mine")
    async def own(_): ...

    _, response = bare_app.test_client.get("/docs/openapi.json")
    paths = response.json["paths"]
    assert {*paths["/"]} == {"get", "head", "options"} - {off}
    assert {*paths["/own"]} == {"get", "head", "options"}
    for method in ("head", "options"):
        assert paths["/own"][method]["summary"] == "Mine"
