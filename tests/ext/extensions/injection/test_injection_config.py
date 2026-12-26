from dataclasses import dataclass
from datetime import date
from functools import partial
from pathlib import Path
from unittest.mock import Mock

import pytest

from sanic import Request, Sanic, Websocket, text
from sanic.exceptions import SanicException
from sanic.signals import Event
from sanic.views import HTTPMethodView

from sanic_ext import openapi, validate
from sanic_ext.config import Config
from sanic_ext.extensions.injection.injector import add_injection


def test_default_config_signal():
    config = Config()
    assert config.INJECTION_SIGNAL == Event.HTTP_ROUTING_AFTER


def test_not_allowed_signals_error():
    with pytest.raises(SanicException):
        Config(injection_signal=Event.HTTP_LIFECYCLE_REQUEST)


def test_http_routing_after_succeeds():
    Config(injection_signal=Event.HTTP_ROUTING_AFTER)


@pytest.mark.skipif(
    not hasattr(Event, "HTTP_HANDLER_BEFORE"),
    reason="Sanic version does not support HTTP_HANDLER_BEFORE",
)
def test_http_handler_before_succeeds():
    Config(injection_signal=Event.HTTP_HANDLER_BEFORE)


def test_add_injection_uses_signal_config():
    app = Mock()

    app.signal = Mock(return_value=Mock())
    app.ext.config.INJECTION_SIGNAL = "random_string"
    app.ext.config.INJECTION_PRIORITY = 99999
    finalize = add_injection(app, Mock(), Mock())
    app.signal.assert_not_called()
    finalize()
    finalize()  # a second start in the same process

    app.signal.assert_called_once_with("random_string", priority=99999)


class Injected: ...


@dataclass
class Data:
    n: int = 0


async def _plain(request): ...


async def _typed(request: Request[Sanic, None], n: int, d: date) -> str: ...


async def _feed(request: Request, ws: Websocket): ...


@validate(form=Data, query=Data)
@openapi.body({"application/json": Data}, validate=True, body_argument="b")
async def _validated(request: Request, body: Data, query: Data, b: Data): ...


async def _injected(request: Request, other: Injected): ...


class _OtherRequest(Request): ...


async def _injected_request(request: Request, other: _OtherRequest): ...


async def _same_name(request: Request, n: Injected): ...


async def _unknown(request: Request, other: "NotThere"): ...  # noqa: F821


class _View(HTTPMethodView):
    async def get(self, request: Request): ...


class _InjectedView(HTTPMethodView):
    async def get(self, request: Request): ...

    async def post(self, request: Request, other: Injected): ...


@pytest.mark.parametrize(
    "handler,expected",
    (
        (_plain, False),
        (_typed, False),
        (_validated, False),
        (partial(_injected, other=Injected()), True),
        (_View.as_view(), False),
        (_injected, True),
        (_same_name, True),
        (_injected_request, True),
        (_unknown, True),
        (partial(_injected), True),
        (_InjectedView.as_view(), True),
    ),
)
def test_signal_only_if_something_can_be_injected(app, handler, expected):
    app.add_route(handler, "/<n:int>/<d:ymd>", name="route")
    app.add_websocket_route(_feed, "/feed")
    app.static("/file", __file__, name="file")
    app.static("/files", Path(__file__).parent, name="files")
    app.ext._before_startup()

    assert _has_signal(app) is expected


def test_no_signal_for_the_request_class_of_the_application():
    app = Sanic("OwnRequest", request_class=_OtherRequest)

    @app.get("/")
    async def handler(request: _OtherRequest): ...

    app.ext._before_startup()
    assert not _has_signal(app)


def _has_signal(app):
    return any(
        getattr(signal.handler, "__name__", None) == "inject_kwargs"
        for signal in app.signal_router.routes
    )


@pytest.mark.parametrize("before", ("nothing", "dependency", "handler"))
def test_all_of_it_by_a_listener(app, caplog, before):
    async def handler(_, one: Injected):
        return text(type(one).__name__)

    if before == "dependency":
        app.ext.add_dependency(Injected)
    elif before == "handler":
        app.add_route(handler, "/other", name="other")

    @app.before_server_start
    async def add(app):
        with app.amend():
            app.add_route(handler, "/", name="late")
        if before != "dependency":
            app.ext.add_dependency(Injected)

    _, response = app.test_client.get("/")
    assert response.status == (500 if before == "nothing" else 200)
    warned = "Nothing is injected in this process" in caplog.text
    assert warned is (before == "nothing")


def test_constant_of_a_listener(app):
    """int is what a parameter of the path can be, but this is none."""

    @app.before_server_start
    async def add(app):
        app.ext.add_constant("limit", 3)

    @app.get("/<number:int>")
    async def handler(_, number: int, limit: int):
        return text(f"{number} {limit}")

    _, response = app.test_client.get("/1")
    assert response.text == "1 3"


@pytest.mark.parametrize("websocket", (False, True))
def test_dependencies_of_a_listener(app, websocket):
    """The signal is there for them, although nothing was registered yet."""

    @app.before_server_start
    async def add(app):
        app.ext.add_dependency(Injected)
        app.ext.add_constant("limit", 3)

    got = []

    if websocket:

        @app.websocket("/")
        async def feed(request, ws, one: Injected, limit: int):
            got.extend((type(one), limit))

        app.test_client.websocket("/")
    else:

        @app.get("/")
        async def handler(_, one: Injected, limit: int):
            got.extend((type(one), limit))
            return text("")

        app.test_client.get("/")

    assert got == [Injected, 3]
