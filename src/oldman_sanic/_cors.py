"""CORS headers, which oldman-server adds to the responses that it writes.

Its policies are those of Sanic Extensions where an application has them
(sanic_ext/extensions/http/cors.py), and else come from OLDMAN_SERVER_CORS_*
variables. In both cases a handler may have written such headers as well: a
browser refuses an answer that has two of them."""

from functools import wraps

from oldman_server import cors
from oldman_server.request import Request

_settings = cors._settings


def settings(server_config) -> None:
    """The default policy of an application: see hand_over()."""
    cors._settings = lambda config: (
        vars(config).get("_cors_policy") or _settings(server_config)
    )


def hand_over(config, policy, complete=None) -> None:
    """The default policy of the application that has this configuration, or
    None for the server's own. complete(request, response) adds the headers of
    the settings where only a handler allows the origin."""
    # Not items of the configuration, which is a dict
    object.__setattr__(config, "_cors_policy", policy)
    object.__setattr__(config, "_cors_complete", complete)


def _join(request, response, lines) -> None:
    """What the server adds takes the place of what the handler has written,
    as with the response middleware of Sanic Extensions."""
    headers = response.headers
    for name, _ in lines:
        if name != "Vary" and name in headers:
            headers.popall(name)
    complete = vars(request.app.config).get("_cors_complete")
    if complete and "access-control-allow-origin" in headers:
        complete(request, response)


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


cors.CorsTable = Table
