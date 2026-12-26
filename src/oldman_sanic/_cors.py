"""CORS headers, which oldman-server adds to the responses that it writes.

Its policies are those of Sanic Extensions where an application has them
(sanic_ext/extensions/http/cors.py), and else come from OLDMAN_SERVER_CORS_*
variables. In both cases a handler may have written such headers as well: a
browser refuses an answer that has two of them.

A response that a handler gets from request.respond() has the headers at once,
as with Sanic Extensions: the handler may change them."""

import sys

from collections.abc import Callable
from functools import wraps
from importlib import import_module
from typing import Any, NamedTuple, Optional

from oldman_server import cors
from oldman_server.http.constants import Stage
from oldman_server.http.http1 import Http
from oldman_server.request import Request
from oldman_server.response import BaseHTTPResponse, ResponseStream

NOTHING = {"origins": ()}
# Request._response_middleware_started where the headers were added in Python
DONE = "done"
# The number of a policy that no server has: it adds nothing
NONE = 0x7FFFFF


class Policies(NamedTuple):
    """Those of Sanic Extensions for an application (Sanic._cors)."""

    # The default one: NOTHING if Python adds the headers, None if the
    # application has no CORS_ORIGINS: then it is the server's own
    default: Optional[dict[str, Any]]
    # left_out(CORS(...), where): the values that cors=CORS(...) leaves out
    left_out: Callable[[cors.CORS, str], dict[str, Any]]
    # add(request, response): adds the headers to a response that a handler
    # sends itself, unless only the server knows them. None if a middleware
    # does, or there are none
    add: Optional[Callable[[Any, Any], bool]] = None
    # complete(request, response): adds the headers of the settings where only
    # a handler allows the origin
    complete: Optional[Callable[[Any, Any], None]] = None


class Handed(NamedTuple):
    """route.extra.cors: the policy of a route with @cors() (None: nothing is
    allowed, or Python adds the headers), not one from cors=."""

    policy: Optional[cors.CORS]


_settings, _resolve, _compile = cors._settings, cors._resolve, cors.compile
_response_headers = cors.CorsTable.response_headers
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
        if app._fixed_cors and app._cors_table is None:
            # The native host keeps the numbers that these have now
            fixed = {
                path: 1 if option is False else number
                for number, (path, option) in enumerate(
                    app._fixed_cors.items(), 2
                )
            }
            app._cors_table = Table([None] * (len(fixed) + 1), 0, False, fixed)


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
        _in_the_servers()

    def response_headers(self, code, origin):
        # The server in Python adds these to the response at once
        global _sending
        http, _sending = _sending, None
        request = http and http.fixed is None and http.request
        if request and request._response_middleware_started is DONE:
            return []
        lines = _response_headers(self, code, origin)
        if request and http.response:
            _join(request, http.response, lines)
        return lines


_respond = Request.respond
_sending: Optional[Http] = None  # the one that sends the head of a response
_exchange = _done = None  # the native host's class for a request, and Done


@wraps(_respond)
async def respond(self, *args, **kwargs):
    response = await _respond(self, *args, **kwargs)
    policies = getattr(self.app, "_cors", None)
    if (
        policies
        and policies.add
        and self._response_middleware_started is not DONE
        and isinstance(response, (BaseHTTPResponse, ResponseStream))
        and policies.add(self, response)
    ):
        # Also for another response, after request.reset_response(): it has no
        # headers, as with middleware, which runs once.
        self._response_middleware_started = DONE
        if _exchange and type(self.stream) is _exchange:
            self.stream.__class__ = _done
    return response


def _in_the_servers() -> None:
    """The headers that a handler has written pass here before the server adds
    its own."""
    global _exchange, _done
    if hasattr(Http.send.fget, "__wrapped__"):
        return
    send = Http.send.fget

    @wraps(send)
    def noted(self):
        # BaseHTTPResponse.send() reads this directly before the server
        # calls Table.response_headers().
        global _sending
        if self.stage is Stage.HANDLER:
            _sending = self
        return send(self)

    Http.send = property(noted)

    try:
        from oldman_server.native.host import _BufferedExchange
    except ImportError:
        return
    encode, slot = _BufferedExchange._encode_headers, _BufferedExchange.result

    @wraps(encode)
    def _encode_headers(self, response):
        # The native host adds its lines where Python no longer sees them
        headers = response.headers
        if (
            "access-control-allow-origin" in headers
            or "access-control-allow-credentials" in headers
            or "access-control-expose-headers" in headers
        ):
            request = self.request
            table = request and request.app._cors_table
            if table:
                code = getattr(getattr(request.route, "extra", None), "cors_code", 0)
                origin = request.headers.get("origin")
                _join(
                    request,
                    response,
                    _response_headers(table, code, origin),
                )
        return encode(self, response)

    class Done(_BufferedExchange):
        """That of a request whose response has the headers already: every
        answer names a policy that the host does not have."""

        __slots__ = ()
        _encode_headers = encode

        def _cors_code(self):
            return NONE

        def _name_the_policy(self, answer):
            status, body, headers, kind, length = (*answer, 0, len(answer[1]))[:5]
            slot.__set__(self, (status, body, headers, kind | NONE << 8, length))

        result = property(slot.__get__, _name_the_policy)

    _BufferedExchange._encode_headers = _encode_headers
    _exchange, _done = _BufferedExchange, Done


cors._settings, cors._resolve, cors.compile = _default, resolve, compile
cors.CorsTable = Table
import_module("oldman_server.app").cors_compile = compile
if host := sys.modules.get("oldman_server.native.host"):
    host.cors_compile = compile
Request.respond = respond
