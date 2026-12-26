"""CORS headers, which oldman-server adds to the responses that it writes.

Its policies are those of Sanic Extensions where an application has them
(sanic_ext/extensions/http/cors.py), and else come from OLDMAN_SERVER_CORS_*
variables. In both cases a handler may have written such headers as well: a
browser refuses an answer that has two of them."""

import sys

from collections.abc import Callable
from functools import wraps
from importlib import import_module
from typing import Any, NamedTuple, Optional

from oldman_server import cors
from oldman_server.request import Request

NOTHING = {"origins": ()}


class Policies(NamedTuple):
    """Those of Sanic Extensions for an application (Sanic._cors)."""

    # The default one: NOTHING if Python adds the headers, None if the
    # application has no CORS_ORIGINS: then it is the server's own
    default: Optional[dict[str, Any]]
    # left_out(CORS(...), where): the values that cors=CORS(...) leaves out
    left_out: Callable[[cors.CORS, str], dict[str, Any]]
    # complete(request, response): adds the headers of the settings where only
    # a handler allows the origin
    complete: Optional[Callable[[Any, Any], None]] = None


class Handed(NamedTuple):
    """route.extra.cors: the policy of a route with @cors() (None: nothing is
    allowed, or Python adds the headers), not one from cors=."""

    policy: Optional[cors.CORS]


_settings, _resolve, _compile = cors._settings, cors._resolve, cors.compile
_server_config: Any = {}
_policies: Optional[Policies] = None  # of the application that is compiled


def settings(server_config) -> None:
    """The configuration with the OLDMAN_SERVER_CORS_* variables."""
    global _server_config
    _server_config = server_config


def _default(config):
    if _policies and _policies.default is not None:
        return _policies.default
    return _settings(_server_config)


def resolve(option, default_settings, default, where):
    if isinstance(option, Handed):
        option = option.policy or False
    if (
        _policies
        and isinstance(option, cors.CORS)
        # Those of the server are used as a whole
        and (_policies.default is not None or not default_settings["origins"])
    ):
        default_settings = _policies.left_out(option, where)
    return _resolve(option, default_settings, default, where)


@wraps(_compile)
def compile(app):
    global _policies
    _policies = getattr(app, "_cors", None)
    try:
        _compile(app)
    except Exception:
        # create_server() has the native host listen before the application
        # starts, when Sanic Extensions is set up and this is done again. Until
        # then, a policy that needs its settings allows nothing.
        if app.router.finalized:
            raise


def _join(request, response, lines) -> None:
    """What the server adds takes the place of what the handler has written,
    as with the response middleware of Sanic Extensions."""
    headers = response.headers
    for name, _ in lines:
        if name != "Vary" and name in headers:
            headers.popall(name)
    policies = getattr(request.app, "_cors", None)
    if (
        policies
        and policies.complete
        and "access-control-allow-origin" in headers
    ):
        policies.complete(request, response)


class Table(cors.CorsTable):
    __slots__ = ()

    def __init__(self, *args):
        super().__init__(*args)
        _in_the_native_host()

    def response_headers(self, code, origin):
        # The server in Python adds these to the response at once
        lines = super().response_headers(code, origin)
        request = Request._current.get(None)
        response = request and request.stream and request.stream.response
        if response:
            _join(request, response, lines)
        return lines


def _in_the_native_host() -> None:
    """The native host adds its lines where Python no longer sees them. The
    headers that a handler has written all pass here before."""
    try:
        from oldman_server.native.host import _BufferedExchange
    except ImportError:
        return
    encode = _BufferedExchange._encode_headers
    if hasattr(encode, "__wrapped__"):
        return

    @wraps(encode)
    def _encode_headers(self, response):
        headers = response.headers
        if (
            "access-control-allow-origin" in headers
            or "access-control-allow-credentials" in headers
            or "access-control-expose-headers" in headers
        ):
            request = Request._current.get(None)
            table = request and request.app._cors_table
            if table:
                code = getattr(getattr(request.route, "extra", None), "cors_code", 0)
                origin = request.headers.get("origin")
                _join(
                    request,
                    response,
                    cors.CorsTable.response_headers(table, code, origin),
                )
        return encode(self, response)

    _BufferedExchange._encode_headers = _encode_headers


cors._settings, cors._resolve, cors.compile = _default, resolve, compile
cors.CorsTable = Table
import_module("oldman_server.app").cors_compile = compile
if host := sys.modules.get("oldman_server.native.host"):
    host.cors_compile = compile
