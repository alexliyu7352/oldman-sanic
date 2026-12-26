from collections.abc import Sequence
from typing import Union

from sanic import Sanic
from sanic.constants import HTTPMethod
from sanic.exceptions import SanicException
from sanic.response import raw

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
