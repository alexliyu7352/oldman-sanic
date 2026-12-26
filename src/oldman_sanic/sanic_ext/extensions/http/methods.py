from collections.abc import Sequence
from copy import copy
from types import SimpleNamespace
from typing import Union

from sanic import Request, Sanic
from sanic.constants import HTTPMethod
from sanic.exceptions import MethodNotAllowed, NotFound, SanicException
from sanic.response import empty, raw

from sanic_ext.config import PRIORITY


def add_http_methods(
    app: Sanic, methods: Sequence[Union[str, HTTPMethod]]
) -> None:
    """
    Adds HTTP methods to an app

    :param app: Your Sanic app
    :type app: Sanic
    :param methods: The http methods being added, eg: CONNECT, TRACE
    :type methods: Sequence[str]
    """

    app.router.ALLOWED_METHODS = tuple(
        [*app.router.ALLOWED_METHODS, *methods]  # type: ignore
    )


async def _options_handler(request, *args, **kwargs):
    """What middleware finds in request.route.handler: the server answers."""
    return empty()


_options_handler.__auto_handler__ = True


def route_options(request: Request, methods: Sequence[str]) -> None:
    """Gives a route to an OPTIONS request that the server answers itself, for
    middleware: one of its own, that has the path, the parameters and the CORS
    settings of the route that a preflight request asks for, or of any that the
    path has for this host. What else is in the ctx of that one, or is noted at
    its handler, such as who may call it, is not true of OPTIONS.

    Without the middleware of its blueprint: that for requests does not run,
    so that for responses must not either."""
    wanted = request.headers.get("access-control-request-method", "")
    router = request.app.router
    for method in (wanted.strip().upper(), *methods):
        if method in methods and method != "OPTIONS":
            try:
                found, _, match_info = router.get(
                    request.path, method, request._get_routing_host()
                )
            except (NotFound, MethodNotAllowed):
                continue
            names = [each.name for each in router.groups[found.segments]]
            name = next(
                (each for each in names if not each.endswith("_head")), names[0]
            )
            request.route = route = copy(found)
            route.name = f"{name}_options"
            route.handler = _options_handler
            route.methods = frozenset(("OPTIONS",))
            route.ctx = SimpleNamespace()
            if cors := getattr(found.ctx, "_cors", None):
                route.ctx._cors = cors
            route.extra = copy(found.extra)
            route.extra.response_middleware = ()
            request.match_info = {**match_info}
            return


def add_auto_trace(app: Sanic) -> None:
    """A TRACE handler for every route. HEAD and OPTIONS are answered by the
    server: HTTP_AUTO_HEAD, HTTP_AUTO_OPTIONS."""
    if "TRACE" not in app.router.ALLOWED_METHODS:
        raise SanicException(
            "HTTP_AUTO_TRACE needs TRACE to be an allowed HTTP method: "
            "HTTP_ALL_METHODS has to be True."
        )

    async def trace_handler(request, *args, **kwargs):
        cleaned_head = b""
        for line in request.head.split(b"\r\n"):
            name = line.split(b":", 1)[0].strip().lower().decode("utf-8")
            if name not in request.app.config.TRACE_EXCLUDED_HEADERS:
                cleaned_head += line + b"\r\n"

        message = "\r\n\r\n".join(
            [part.decode("utf-8") for part in [cleaned_head, request.body]]
        )
        return raw(message, content_type="message/http")

    @app.before_server_start(priority=PRIORITY)
    def _add_handlers(app):
        app.router.reset()
        for group in app.router.groups.values():
            if "TRACE" not in group.methods:
                hosts = {each.get("host") for each in group.requirements}
                app.add_route(
                    handler=trace_handler,
                    uri=group.uri,
                    methods=["TRACE"],
                    strict_slashes=group.strict,
                    name=f"{next(iter(group)).name}_trace",
                    host=hosts or None,
                    unquote=group.unquote,
                )
        app.finalize()
