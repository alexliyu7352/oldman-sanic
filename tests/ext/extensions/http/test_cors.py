from asyncio import create_task, run, sleep
from re import compile
from socket import socket

import pytest

from httpx import AsyncClient

from oldman_server import CORS
from sanic import Blueprint, Request, Sanic, text
from sanic.exceptions import Forbidden
from sanic_testing.reusable import ReusableClient

from sanic_ext import Extend, cors
from sanic_ext.exceptions import InitError


ORIGIN = "https://a.example"


@pytest.fixture
def free_port():
    with socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _preflight(bare_app, path="/", headers="x-two", origin=ORIGIN):
    _, response = bare_app.test_client.options(
        path,
        headers={
            "origin": origin,
            "access-control-request-method": "GET",
            "access-control-request-headers": headers,
        },
    )
    assert response.status == 204
    return response.headers


@pytest.mark.parametrize(
    "origins",
    (
        "https://b.example, https://a.example",
        ["https://b.example", ORIGIN],
        ("https://b.example", ORIGIN),
        {"https://b.example", ORIGIN},
        frozenset((ORIGIN,)),
        compile("https://[ab][.]example"),
    ),
)
def test_origins(bare_app: Sanic, origins):
    bare_app.config.CORS_ORIGINS = origins
    Extend(bare_app)

    @bare_app.get("/")
    async def handler(_):
        return text("")

    @bare_app.get("/route")
    @cors(origin=origins)
    async def route(_):
        return text("")

    for path in ("/", "/route"):
        for origin, expected in ((ORIGIN, ORIGIN), ("https://c.example", None)):
            _, response = bare_app.test_client.get(path, headers={"origin": origin})
            assert response.headers.get("access-control-allow-origin") == (
                expected
            )


# oldman-server adds the headers. A regular expression is one of the settings
# that it does not have: then the middleware of the extension does.
@pytest.mark.parametrize("of_the_route", (False, True))
@pytest.mark.parametrize("nothing", ("", " ", ",", [], [""], None))
def test_no_origin(bare_app: Sanic, nothing, of_the_route):
    bare_app.config.CORS_ORIGINS = ORIGIN if of_the_route else nothing
    Extend(bare_app)

    async def handler(request):
        return text("")

    bare_app.add_route(
        cors(origin=nothing)(handler) if of_the_route else handler, "/"
    )
    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.status == 200
    assert "access-control-allow-origin" not in response.headers


BOTH = pytest.mark.parametrize("origins", (ORIGIN, compile(ORIGIN)))


def _names(headers, name):
    return {each.strip().lower() for each in headers[name].split(",")}


@BOTH
@pytest.mark.parametrize(
    "as_list", (", ".join, ",".join, list, tuple, set, frozenset)
)
@pytest.mark.parametrize("of_the_route", (False, True))
def test_lists(bare_app: Sanic, as_list, of_the_route, origins):
    values = dict(
        allow_headers=as_list(["X-One", "X-Two"]),
        allow_methods=as_list(["PUT", "GET"]),
        expose_headers=as_list(["X-Three", "X-Four"]),
    )
    bare_app.config.CORS_ORIGINS = origins
    if not of_the_route:
        bare_app.config.CORS_ALLOW_HEADERS = values["allow_headers"]
        bare_app.config.CORS_METHODS = values["allow_methods"]
        bare_app.config.CORS_EXPOSE_HEADERS = values["expose_headers"]
    Extend(bare_app)

    async def handler(_):
        return text("")

    if of_the_route:
        handler = cors(**values)(handler)
    bare_app.add_route(handler, "/", methods=["GET", "PUT", "POST"])

    headers = _preflight(bare_app)
    assert "x-two" in _names(headers, "access-control-allow-headers")
    assert _names(headers, "access-control-allow-methods") == {"get", "put"}
    assert _names(headers, "access-control-expose-headers") == {
        "x-three",
        "x-four",
    }


@pytest.mark.parametrize(
    "settings,there",
    (
        ({}, False),
        ({"origins": ORIGIN}, False),
        ({"origins": "*"}, False),
        ({"origins": [ORIGIN], "supports_credentials": True}, False),
        ({"origins": [ORIGIN, compile(ORIGIN)]}, True),
        ({"origins": "https://*.example"}, True),
        ({"origins": "null"}, True),
        ({"origins": ORIGIN, "automatic_options": False}, True),
    ),
)
def test_middleware_only_if_needed(bare_app: Sanic, settings, there):
    Extend(bare_app, **{f"cors_{key}": settings[key] for key in settings})

    @bare_app.get("/")
    async def handler(_):
        return text("")

    bare_app.test_client.get("/")
    assert bool(bare_app.response_middleware) is there


@BOTH
def test_credentials(bare_app: Sanic, origins):
    """"*" in the answer to a preflight request, which has no credentials
    itself, would be a name for the request that has them."""
    Extend(bare_app, cors_origins=origins, cors_supports_credentials=True)

    @bare_app.put("/")
    async def handler(_):
        return text("")

    _, response = bare_app.test_client.options(
        "/",
        headers={
            "origin": ORIGIN,
            "access-control-request-method": "PUT",
            "access-control-request-headers": "authorization, x-two",
        },
    )
    headers = response.headers
    assert headers["access-control-allow-credentials"] == "true"
    assert headers["access-control-allow-origin"] == ORIGIN
    assert "put" in _names(headers, "access-control-allow-methods")
    assert _names(headers, "access-control-allow-headers") == {
        "authorization",
        "x-two",
    }


def test_wildcard_of_a_route_with_credentials(bare_app: Sanic):
    """Not every website may read what is for a user."""
    Extend(bare_app, cors_origins="*", cors_send_wildcard=True)

    @bare_app.get("/")
    @cors(supports_credentials=True)
    async def handler(_):
        return text("")

    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == "*"


def test_every_origin_without_credentials(bare_app: Sanic):
    """"*" is one answer for all, which a cache can keep."""
    Extend(bare_app, cors_origins=compile("https://b[.]example$"))

    @bare_app.get("/")
    @cors(origin="*")
    async def handler(_):
        return text("")

    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == "*"
    assert "vary" not in response.headers


def test_every_origin_with_credentials(bare_app: Sanic):
    """"*" stays a name that no request with cookies has: other websites
    cannot send all kinds of requests for a user."""
    Extend(bare_app)

    @bare_app.get("/")
    @cors(origin="*", allow_methods="*", supports_credentials=True)
    async def handler(_):
        return text("")

    headers = _preflight(bare_app)
    assert headers["access-control-allow-origin"] == ORIGIN
    assert headers["access-control-allow-credentials"] == "true"
    assert headers["access-control-allow-headers"] == "*"
    assert headers["access-control-allow-methods"] == "*"


@BOTH
def test_headers_of_the_handler(bare_app: Sanic, origins):
    """One access-control-allow-origin, and its other values for a cache."""
    Extend(bare_app, cors_origins=origins)

    @bare_app.get("/")
    async def handler(_):
        return text(
            "",
            headers={
                "Access-Control-Allow-Origin": "*",
                "vary": "accept-language",
            },
        )

    for origin, expected in ((ORIGIN, ORIGIN), ("https://c.example", "*")):
        _, response = bare_app.test_client.get("/", headers={"origin": origin})
        headers = response.headers
        assert headers.get_list("access-control-allow-origin") == [expected]
        assert _names(headers, "vary") == {"accept-language", "origin"}


@BOTH
def test_other_headers_for_an_origin_of_the_handler(bare_app: Sanic, origins):
    """The handler allows an origin that the settings do not."""
    Extend(
        bare_app,
        cors_origins=origins,
        cors_supports_credentials=True,
        cors_expose_headers="x-one",
    )
    _allow_in_a_handler(bare_app)


def test_other_headers_without_an_origin_in_the_settings(bare_app: Sanic):
    Extend(
        bare_app, cors_supports_credentials=True, cors_expose_headers="x-one"
    )
    _allow_in_a_handler(bare_app)


def _allow_in_a_handler(app):
    other = "https://c.example"

    @app.route("/", methods=["GET", "OPTIONS"])
    async def handler(_):
        return text("", headers={"access-control-allow-origin": other})

    _, response = app.test_client.get("/", headers={"origin": other})
    headers = response.headers
    assert headers.get_list("access-control-allow-origin") == [other]
    assert headers.get_list("access-control-allow-credentials") == ["true"]
    assert headers.get_list("access-control-expose-headers") == ["x-one"]

    _, response = app.test_client.options(
        "/",
        headers={"origin": other, "access-control-request-method": "GET"},
    )
    headers = response.headers
    assert headers.get_list("access-control-allow-origin") == [other]
    assert "GET" in headers["access-control-allow-methods"]


@BOTH
@pytest.mark.parametrize(
    "header,value",
    (
        ("access-control-allow-credentials", "true"),
        ("access-control-expose-headers", "x-one"),
    ),
)
def test_no_header_twice(bare_app: Sanic, origins, header, value):
    """A browser takes "true, true" for no permission."""
    Extend(
        bare_app,
        cors_origins=origins,
        cors_supports_credentials=True,
        cors_expose_headers="x-one",
    )

    @bare_app.get("/")
    async def handler(_):
        return text("", headers={header: value})

    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.headers.get_list(header) == [value]


@BOTH
@pytest.mark.parametrize("of", ("application", "blueprint", "priority"))
def test_middleware_that_removes_the_header(bare_app: Sanic, origins, of):
    """It runs after that of the extension, which is added last, or because
    of its priority, and has the last word: also for a preflight request."""
    bare_app.config.CORS_ORIGINS = origins
    if of == "priority":
        Extend(bare_app)
    bp = Blueprint("bp")

    async def remove(request, response):
        if request.path == "/private":
            response.headers.pop("access-control-allow-origin", None)

    async def handler(_):
        return text("")

    for path in ("/", "/private"):
        bp.add_route(handler, path, methods=["PUT"], name=f"r{len(path)}")
    if of == "blueprint":
        bp.on_response(remove)
    else:
        bare_app.on_response(remove, priority=1 if of == "priority" else 0)
    bare_app.blueprint(bp)

    for path, there in (("/", True), ("/private", False)):
        for method in ("PUT", "OPTIONS"):
            if of == "blueprint" and method == "OPTIONS":
                continue  # the answer to it has no route, so not this one
            _, response = bare_app.test_client.request(
                path,
                http_method=method,
                headers={
                    "origin": ORIGIN,
                    "access-control-request-method": "PUT",
                },
            )
            assert response.status in (200, 204)
            headers = response.headers
            assert ("access-control-allow-origin" in headers) is there


@pytest.mark.parametrize("cors_of", ("settings", "route", "nothing"))
@pytest.mark.parametrize("first", (True, False))
def test_middleware_beside_other_middleware(bare_app: Sanic, cors_of, first):
    """Only what can change the headers, keep the middleware from running, or
    allow an origin itself needs it."""
    if first:
        Extend(bare_app, cors_origins=ORIGIN * (cors_of == "settings"))
    bare_app.config.CORS_ORIGINS = ORIGIN * (cors_of == "settings")

    @bare_app.on_response
    async def other(request, response): ...

    async def handler(_):
        return text("")

    if cors_of == "route":
        handler = cors(origin=ORIGIN)(handler)
    bare_app.add_route(handler, "/")
    bare_app.test_client.get("/")
    # Middleware that is added first runs last.
    needed = first or cors_of != "nothing"
    assert len(bare_app.response_middleware) == 1 + needed


def _remove(response):
    response.headers.pop("access-control-allow-origin", None)


class OwnMiddleware(Sanic):
    async def _run_response_middleware(self, *args, **kwargs):
        response = await super()._run_response_middleware(*args, **kwargs)
        _remove(response)
        return response


class OwnDispatch(Sanic):
    async def dispatch(self, event, *args, context=None, **kwargs):
        if event == "http.lifecycle.response":
            _remove(context["response"])
        return await super().dispatch(event, *args, context=context, **kwargs)


class OwnRespond(Request):
    async def respond(self, response=None, **_):
        return self.stream.respond(response)  # without any middleware


SIGNALS = {
    "signal": "http.lifecycle.response",
    "middleware signal": "http.middleware.after",
    "any signal": "http.lifecycle.<name>",
    "any middleware signal": "http.middleware.<name>",
}
CLASSES = {"middleware": OwnMiddleware, "dispatch": OwnDispatch}


def test_signal_handler_before_the_middleware(bare_app: Sanic):
    """The middleware of the extension does not run after an error in it."""
    bare_app.config.CORS_ORIGINS = ORIGIN
    called = []

    @bare_app.signal(
        "http.middleware.before", condition={"attach_to": "response"}
    )
    async def refuse(**_):
        called.append(True)
        raise Forbidden

    bare_app.add_route(lambda _: text(""), "/")
    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert called
    assert "access-control-allow-origin" not in response.headers


def test_method_that_is_replaced_in_the_class(monkeypatch):
    run = Sanic._run_response_middleware

    async def replaced(self, *args, **kwargs):
        response = await run(self, *args, **kwargs)
        _remove(response)
        return response

    monkeypatch.setattr(Sanic, "_run_response_middleware", replaced)
    app = Sanic("app")
    app.config.CORS_ORIGINS = ORIGIN
    app.config.TOUCHUP = False
    app.add_route(lambda _: text(""), "/")
    _, response = app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.status == 200
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("of_the_route", (False, True))
@pytest.mark.parametrize(
    "way", (*SIGNALS, "other response", *CLASSES, "request")
)
def test_application_that_removes_the_header(way, of_the_route):
    """Whatever sees a response with Sanic Extensions sees the headers too."""
    app = CLASSES.get(way, Sanic)(
        "app", request_class=OwnRespond if way == "request" else None
    )
    app.config.CORS_ORIGINS = "" if of_the_route else ORIGIN
    # Else only handlers of the exact name are called, if there are some
    app.config.TOUCHUP = not way.startswith(("any", "dispatch"))

    async def signal(response=None, **_):
        if response:
            _remove(response)

    if way in SIGNALS:
        event = SIGNALS[way]
        of_middleware = {"attach_to": "response"} if "middleware" in way else None
        app.add_signal(signal, event, condition=of_middleware)
    elif way == "other response":

        @app.on_response
        async def replace(request, response):
            return text("")  # the middleware after this one does not run

    async def handler(_):
        return text("")

    if of_the_route:
        handler = cors(origin=ORIGIN)(handler)
    app.add_route(handler, "/")

    _, response = app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.status == 200
    assert "access-control-allow-origin" not in response.headers


async def _removed(request):
    _remove(await request.respond(text("")))


async def _removed_from_a_stream(request):
    response = await request.respond(content_type="text/plain")
    _remove(response)
    await response.send("a")
    await response.eof()


async def _removed_in_a_task(request):
    await create_task(_removed_from_a_stream(request))


async def _removed_after_a_while(request):
    response = await request.respond(text("a"))
    send = request.stream.send
    await sleep(0)
    _remove(response)
    await send(b"a", end_stream=True)


async def _another_response(request):
    await request.respond(text("a"))
    request.reset_response()
    return text("b")


async def _another_response_with_headers(request):
    await request.respond(text("a"))
    request.reset_response()
    return text("b", headers={"x-one": "1"})


async def _another_stream(request):
    await request.respond(text("a"))
    request.reset_response()
    response = await request.respond(content_type="text/plain")
    await response.send("b")
    await response.eof()


async def _kept(request):
    await request.respond(text(""))


async def _kept_in_a_stream(request):
    response = await request.respond(content_type="text/plain")
    await response.send("a")
    await response.eof()


async def _changed(request):
    response = await request.respond(text(""))
    response.headers["access-control-allow-origin"] = "https://c.example"


@BOTH
@pytest.mark.parametrize("of_the_route", (False, True))
@pytest.mark.parametrize(
    "handler,expected",
    (
        (_removed, []),
        (_removed_from_a_stream, []),
        (_removed_in_a_task, []),
        (_removed_after_a_while, []),
        (_another_response, []),
        (_another_response_with_headers, []),
        (_another_stream, []),
        (_kept, [ORIGIN]),
        (_kept_in_a_stream, [ORIGIN]),
        (_changed, ["https://c.example"]),
    ),
)
def test_handler_that_responds_itself(
    bare_app: Sanic, origins, of_the_route, handler, expected
):
    """request.respond() returns a response that has the headers."""
    Extend(bare_app, cors_origins="https://b.example" if of_the_route else origins)

    async def respond(request):
        return await handler(request)

    if of_the_route:
        respond = cors(origin=origins)(respond)
    bare_app.add_route(respond, "/", methods=["GET", "HEAD"])

    for method in ("get", "head"):
        _, response = bare_app.test_client.request(
            "/", http_method=method, headers={"origin": ORIGIN}
        )
        assert response.status == 200
        headers = response.headers
        assert headers.get_list("access-control-allow-origin") == expected


def test_handler_that_responds_itself_on_a_route_of_the_server(bare_app: Sanic):
    """Only the server knows the policy of cors=."""
    Extend(bare_app, cors_origins="https://b.example")

    @bare_app.get("/", cors=CORS(origins=ORIGIN))
    async def handler(request):
        await request.respond(text(""))

    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    headers = response.headers
    assert headers.get_list("access-control-allow-origin") == [ORIGIN]


LISTENERS = ("before_server_start", "after_server_start")


@pytest.mark.parametrize("listener", LISTENERS)
def test_middleware_that_comes_later(bare_app: Sanic, listener):
    Extend(bare_app, cors_origins=ORIGIN)
    bare_app.add_route(lambda _: text(""), "/")

    async def keep_out(request, response):
        response.headers.pop("access-control-allow-origin", None)

    @bare_app.listener(listener)
    async def add(app):
        with app.amend():
            app.on_response(keep_out, priority=1)

    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.status == 200
    assert "access-control-allow-origin" not in response.headers


# The values that a regular expression is compared with
@pytest.mark.parametrize("beside", ((), (compile("https://b[.]example$"),)))
@pytest.mark.parametrize("of_the_route", (False, True))
def test_no_other_origin(bare_app: Sanic, beside, of_the_route):
    origins = [ORIGIN, *beside]
    Extend(bare_app, cors_origins=() if of_the_route else origins)

    async def handler(_):
        return text("")

    if of_the_route:
        handler = cors(origin=origins)(handler)
    bare_app.add_route(handler, "/")

    for origin, allowed in (
        (ORIGIN, True),
        ("HTTPS://b.example", False),
        ("https://a.example.evil.example", False),
        ("https://aXexample", False),
        ("https://evil.example?https://a.example", False),
        ("https://evil.example?https://b.example", False),
        ("http://a.example", False),
        ("null", False),
    ):
        _, response = bare_app.test_client.get("/", headers={"origin": origin})
        headers = response.headers
        assert headers.get("access-control-allow-origin") == (
            origin if allowed else None
        )


@BOTH
@pytest.mark.parametrize("of_the_route", (False, True))
def test_headers_that_are_not_allowed(bare_app: Sanic, origins, of_the_route):
    names = {"cors_allow_headers": "x-one, x-two"}
    Extend(bare_app, cors_origins=origins, **({} if of_the_route else names))

    async def handler(_):
        return text("")

    if of_the_route:
        handler = cors(allow_headers=["x-one", "x-two"])(handler)
    bare_app.add_route(handler, "/")

    headers = _preflight(bare_app, headers="x-two, x-evil")
    allowed = _names(headers, "access-control-allow-headers")
    assert "x-two" in allowed
    assert not allowed & {"x-evil", "*"}


@BOTH
def test_for_every_handler_of_the_path(bare_app: Sanic, origins):
    """@cors() at one of them is for all, as a preflight request is."""
    Extend(bare_app, cors_origins=origins)
    other = "https://c.example"

    @bare_app.get("/")
    @cors(origin=other)
    async def get(_):
        return text("")

    @bare_app.put("/")
    async def put(_):
        return text("")

    for origin, expected in ((ORIGIN, None), (other, other)):
        headers = {"origin": origin}
        for method in ("get", "put"):
            _, response = bare_app.test_client.request(
                "/", http_method=method, headers=headers
            )
            assert response.status == 200
            assert (
                response.headers.get("access-control-allow-origin") == expected
            )
            _, response = bare_app.test_client.options(
                "/",
                headers={**headers, "access-control-request-method": method},
            )
            assert (
                response.headers.get("access-control-allow-origin") == expected
            )


@BOTH
def test_credentials_and_age_of_a_route(bare_app: Sanic, origins):
    Extend(bare_app, cors_origins=origins, cors_supports_credentials=True)

    for path, values in (
        ("/", {}),
        ("/without", {"supports_credentials": False}),
        ("/age", {"max_age": 7}),
    ):
        handler = cors(**values)(lambda _: text(""))
        bare_app.add_route(handler, path, name=f"at{path[1:]}")

    for path, credentials, age in (
        ("/", "true", "5"),
        ("/without", None, "5"),
        ("/age", "true", "7"),
    ):
        headers = _preflight(bare_app, path)
        assert headers["access-control-allow-origin"] == ORIGIN
        assert headers["access-control-max-age"] == age
        assert headers.get("access-control-allow-credentials") == credentials
        _, response = bare_app.test_client.get(path, headers={"origin": ORIGIN})
        assert (
            response.headers.get("access-control-allow-credentials")
            == credentials
        )


@BOTH
def test_headers_of_a_handler_with_its_own_origins(bare_app: Sanic, origins):
    Extend(bare_app, cors_origins=origins)
    other = "https://c.example"

    @bare_app.get("/")
    @cors(origin=other)
    async def handler(_):
        return text("", headers={"access-control-allow-origin": "*"})

    for origin, expected in ((other, other), (ORIGIN, "*")):
        _, response = bare_app.test_client.get("/", headers={"origin": origin})
        headers = response.headers
        assert headers.get_list("access-control-allow-origin") == [expected]


@BOTH
def test_hosts(bare_app: Sanic, origins):
    """The policy of the route that has the host."""
    Extend(bare_app, cors_origins=origins)
    other = "https://c.example"

    @bare_app.get("/", host="one.example", name="one")
    async def one(_):
        return text("")

    @bare_app.get("/", host="two.example", name="two", cors=CORS(origins=other))
    async def two(_):
        return text("")

    for host, origin, expected in (
        ("one.example", ORIGIN, ORIGIN),
        ("one.example", other, None),
        ("two.example", ORIGIN, None),
        ("two.example", other, other),
    ):
        headers = {"host": host, "origin": origin}
        _, response = bare_app.test_client.get("/", headers=headers)
        assert response.status == 200
        assert response.headers.get("access-control-allow-origin") == expected
        headers["access-control-request-method"] = "GET"
        _, response = bare_app.test_client.options("/", headers=headers)
        assert response.status == 204
        assert response.headers.get("access-control-allow-origin") == expected


@BOTH
def test_policy_of_the_server(bare_app: Sanic, origins):
    """cors= of a route is that of oldman-server, and goes before."""
    Extend(bare_app, cors_origins=origins)

    async def handler(_):
        return text("")

    other = "https://c.example"
    for path, policy in (("/own", CORS(origins=other)), ("/off", False)):
        bare_app.add_route(handler, path, name=path[1:], cors=policy)
    bare_app.add_route(
        cors(origin=ORIGIN)(handler),
        "/both",
        name="both",
        cors=CORS(origins=other),
    )

    for path, origin, expected in (
        ("/own", other, other),
        ("/own", ORIGIN, None),
        ("/off", ORIGIN, None),
        ("/both", other, other),
        ("/both", ORIGIN, None),
    ):
        _, response = bare_app.test_client.get(path, headers={"origin": origin})
        assert response.headers.get("access-control-allow-origin") == expected


@pytest.mark.parametrize("in_python", (False, True))
def test_what_the_policy_of_a_route_leaves_out(bare_app: Sanic, in_python):
    """It is that of the settings, whoever adds the headers of other routes."""
    Extend(
        bare_app,
        cors_origins=ORIGIN,
        cors_supports_credentials=True,
        cors_methods="*",
        cors_expose_headers="X-Total",
        cors_max_age=7,
    )
    if in_python:
        bare_app.on_response(lambda request, response: None)

    async def handler(_):
        return text("")

    policies = {"age": CORS(max_age=9), "origins": CORS(origins=ORIGIN)}
    for name, policy in policies.items():
        bare_app.add_route(handler, f"/{name}", name=name, cors=policy)

    for name, age in (("age", "9"), ("origins", "7")):
        headers = _preflight(bare_app, f"/{name}")
        assert headers["access-control-allow-origin"] == ORIGIN
        assert headers["access-control-allow-credentials"] == "true"
        # The names: "*" would be one where there are credentials
        assert "get" in _names(headers, "access-control-allow-methods")
        assert headers["access-control-max-age"] == age
        _, response = bare_app.test_client.get(
            f"/{name}", headers={"origin": ORIGIN}
        )
        exposed = response.headers.get_list("access-control-expose-headers")
        assert [each.lower() for each in exposed] == ["x-total"]


@pytest.mark.parametrize("of_the_route", (False, True))
def test_names_for_a_policy_with_credentials(bare_app: Sanic, of_the_route):
    """"*" would be one, for a request that has them."""
    Extend(
        bare_app,
        cors_origins=ORIGIN,
        cors_supports_credentials=not of_the_route,
        cors_methods="*",
    )
    policy = CORS(credentials=of_the_route)
    bare_app.add_route(lambda _: text(""), "/", cors=policy)
    methods = _names(_preflight(bare_app), "access-control-allow-methods")
    assert ("get" in methods) is of_the_route
    assert ("*" in methods) is not of_the_route


@BOTH
def test_origin_of_a_handler_on_a_route_of_the_server(bare_app: Sanic, origins):
    """The settings add nothing to it."""
    Extend(bare_app, cors_origins=origins, cors_supports_credentials=True)
    other = "https://c.example"

    @bare_app.get("/", cors=CORS(origins=ORIGIN, credentials=False))
    async def handler(_):
        return text("", headers={"access-control-allow-origin": other})

    _, response = bare_app.test_client.get("/", headers={"origin": other})
    assert response.headers["access-control-allow-origin"] == other
    assert "access-control-allow-credentials" not in response.headers


@pytest.mark.parametrize(
    "setting,value,left_out",
    (
        ("CORS_ORIGINS", compile("https://a[.]example$"), True),
        ("CORS_ORIGINS", compile("https://a[.]example$"), False),
        ("CORS_MAX_AGE", "1h", True),
    ),
)
def test_a_setting_that_the_policy_of_a_route_cannot_have(
    bare_app: Sanic, setting, value, left_out
):
    """Not another value without a word."""
    bare_app.config.CORS_ORIGINS = ORIGIN
    bare_app.config[setting] = value
    policy = CORS(credentials=True) if left_out else CORS(origins=ORIGIN)
    bare_app.add_route(lambda _: text(""), "/", cors=policy)

    if left_out:
        with pytest.raises(ValueError, match=f"cannot have .* {setting}"):
            bare_app.test_client.get("/")
    else:
        _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
        assert response.headers["access-control-allow-origin"] == ORIGIN


@BOTH
@pytest.mark.parametrize("as_later", (str, compile))
@pytest.mark.parametrize("listener", LISTENERS)
def test_routes_that_come_later(bare_app: Sanic, origins, as_later, listener):
    Extend(bare_app, cors_origins=origins)

    @bare_app.get("/")
    @cors(expose_headers="x-one")
    async def handler(_):
        return text("")

    other = "https://c.example"

    @bare_app.listener(listener)
    async def add(app):
        if app.router.find_route_by_view_name("later"):
            return
        with app.amend():
            later = cors(origin=as_later(other))(lambda _: text(""))
            app.add_route(later, "/later", name="later")

    for path, origin, expected in (
        ("/", ORIGIN, [ORIGIN]),
        ("/later", ORIGIN, []),
        ("/later", other, [other]),
    ):
        _, response = bare_app.test_client.get(path, headers={"origin": origin})
        assert response.status == 200
        headers = response.headers
        assert headers.get_list("access-control-allow-origin") == expected


@pytest.mark.parametrize("name", ("ALWAYS_SEND", "VARY_HEADER"))
def test_deprecated(bare_app: Sanic, name):
    with pytest.warns(DeprecationWarning, match=f"CORS_{name} is deprecated"):
        Extend(bare_app, config={f"cors_{name}".upper(): False})


@pytest.mark.parametrize("default", (None, "*"))
@pytest.mark.parametrize("when", ("after_server_start", "serving"))
def test_without_automatic_options_later(monkeypatch, when, default):
    """app.amend() raises, and the application goes on serving. The route has
    the origin that it names, not the default of the server."""
    if default:
        monkeypatch.setenv("OLDMAN_SERVER_CORS_ORIGINS", default)
    app = Sanic("app")
    app.config.HTTP_AUTO_OPTIONS = False
    Extend(app)
    errors = []

    @app.get("/")
    async def handler(_):
        return text("")

    @cors(origin=ORIGIN)
    async def later(_):
        return text("")

    async def add(*_):
        try:
            with app.amend():
                app.add_route(later, "/later")
        except InitError as error:
            errors.append(error)
        return text("")

    if when == "serving":
        app.add_route(add, "/add")
    else:
        app.after_server_start(add)

    with ReusableClient(app) as client:
        client.get("/add")
        for origin in (ORIGIN, "https://b.example"):
            for path in ("/", "/later"):
                _, response = client.get(path, headers={"origin": origin})
                assert response.status == 200
                allowed = response.headers.get("access-control-allow-origin")
                if path == "/":
                    assert allowed == default
                else:
                    assert allowed == (origin if origin == ORIGIN else None)
    assert len(errors) == 1


def test_origin_in_capitals(bare_app: Sanic):
    """A browser sends it in small letters. The expression has the middleware
    of the extension add the headers."""
    capitals = "https://A.Example"
    Extend(bare_app, cors_origins=[capitals, compile("https://b[.]example$")])
    bare_app.add_route(lambda _: text(""), "/")
    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == ORIGIN


@pytest.mark.parametrize("of", ("settings", "route", "nothing"))
@pytest.mark.parametrize("automatic", (False, True))
def test_without_automatic_options(bare_app: Sanic, of, automatic):
    """HTTP_AUTO_OPTIONS says that nothing but the application answers."""
    bare_app.config.HTTP_AUTO_OPTIONS = False
    bare_app.config.CORS_AUTOMATIC_OPTIONS = automatic
    bare_app.config.CORS_ORIGINS = ORIGIN * (of == "settings")

    async def handler(_):
        return text("")

    if of == "route":
        handler = cors(origin=ORIGIN)(handler)
    bare_app.add_route(handler, "/")

    if automatic and of != "nothing":
        with pytest.raises(InitError, match="Configuration mismatch"):
            bare_app.test_client.get("/")
        return
    _, response = bare_app.test_client.options(
        "/", headers={"origin": ORIGIN, "access-control-request-method": "GET"}
    )
    assert response.status == 405


def test_settings_of_an_application_that_is_set_up_early(
    bare_app: Sanic, free_port
):
    """That is so for all applications of a process when one starts."""
    other, responses = Sanic("other"), []
    for app in (bare_app, other):
        app.add_route(lambda _: text(""), "/")
    other.prepare(host="127.0.0.1", port=free_port)

    @bare_app.before_server_start
    async def set_origins(_):
        other.config.CORS_ORIGINS = ORIGIN

    @bare_app.after_server_start
    async def ask(_):
        async with AsyncClient() as client:
            url = f"http://127.0.0.1:{free_port}/"
            response = await client.get(url, headers={"origin": ORIGIN})
            responses.append(response)

    bare_app.test_client.get("/")
    assert responses[0].headers["access-control-allow-origin"] == ORIGIN


def test_settings_are_read_when_the_extensions_are_set_up(bare_app: Sanic):
    bare_app.config.CORS_ORIGINS = ORIGIN
    bare_app.extend()
    bare_app.config.CORS_ORIGINS = "*"
    bare_app.add_route(lambda _: text(""), "/")
    _, response = bare_app.test_client.get("/", headers={"origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == ORIGIN


@pytest.mark.parametrize("in_python", (False, True))
def test_origins_of_the_environment(monkeypatch, in_python):
    """They are for the routes that have no policy with @cors()."""
    other = "https://c.example"
    monkeypatch.setenv("OLDMAN_SERVER_CORS_ORIGINS", other)
    app = Sanic("app")
    if in_python:
        app.on_response(lambda request, response: None)

    @app.get("/")
    async def of_the_server(_):
        return text("")

    @app.get("/own")
    @cors(origin=ORIGIN)
    async def own(_):
        return text("")

    @app.get("/nothing")
    @cors(origin="")
    async def nothing(_):
        return text("")

    @app.get("/age", cors=CORS(max_age=9))
    async def age(_):
        return text("")

    for path, allowed in (
        ("/", other),
        ("/own", ORIGIN),
        ("/nothing", None),
        ("/age", other),
    ):
        for origin in (ORIGIN, other):
            _, response = app.test_client.get(path, headers={"origin": origin})
            headers = response.headers
            assert headers.get("access-control-allow-origin") == (
                origin if origin == allowed else None
            )


def test_policy_of_a_route_with_create_server(bare_app: Sanic, free_port):
    """The native host reads the policies before the extensions are set up."""
    bare_app.config.CORS_ORIGINS = ORIGIN
    bare_app.add_route(lambda _: text(""), "/", cors=CORS(max_age=9))
    bare_app.add_fixed_response("/none", "", cors=False)
    bare_app.add_fixed_response("/fixed", "", cors=CORS(max_age=9))

    async def main():
        server = await bare_app.create_server(
            host="127.0.0.1", port=free_port, return_asyncio_server=True
        )
        await server.startup()
        await server.before_start()
        await server.after_start()
        async with AsyncClient() as client:
            responses = [
                await client.get(
                    f"http://127.0.0.1:{free_port}{path}",
                    headers={"origin": ORIGIN},
                )
                for path in ("/", "/fixed", "/none")
            ]
        server.close()
        await server.wait_closed()
        return [
            response.headers.get("access-control-allow-origin")
            for response in responses
        ]

    assert run(main()) == [ORIGIN, ORIGIN, None]
