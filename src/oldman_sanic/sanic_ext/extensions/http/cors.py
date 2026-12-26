import re

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from itertools import chain
from types import SimpleNamespace
from typing import Any, Optional, Union

from oldman_server import OldmanServer
from oldman_server.cors import _UNSET, CORS, DEFAULT_METHODS
from oldman_server.cors import _policy as check
from sanic import HTTPResponse, Request, Sanic
from sanic.exceptions import MethodNotAllowed, NotFound, SanicException
from sanic.helpers import Default, _default
from sanic.log import logger
from sanic_routing import Route
from sanic_routing.group import RouteGroup

from oldman_sanic._cors import NOTHING, Handed, Policies
from sanic_ext.config import replaced
from sanic_ext.exceptions import InitError


LISTS = (list, set, frozenset, tuple)
WILDCARD_PATTERN = re.compile(r".*")
ORIGIN_HEADER = "access-control-allow-origin"
ALLOW_HEADERS_HEADER = "access-control-allow-headers"
ALLOW_METHODS_HEADER = "access-control-allow-methods"
EXPOSE_HEADER = "access-control-expose-headers"
CREDENTIALS_HEADER = "access-control-allow-credentials"
REQUEST_METHOD_HEADER = "access-control-request-method"
REQUEST_HEADERS_HEADER = "access-control-request-headers"
MAX_AGE_HEADER = "access-control-max-age"
VARY_HEADER = "vary"
WITHOUT_EFFECT = ("CORS_ALWAYS_SEND", "CORS_VARY_HEADER")
# The settings for the arguments of cors=CORS(...)
SETTINGS = {
    "origins": "CORS_ORIGINS",
    "credentials": "CORS_SUPPORTS_CREDENTIALS",
    "methods": "CORS_METHODS",
    "headers": "CORS_ALLOW_HEADERS",
    "expose": "CORS_EXPOSE_HEADERS",
    "max_age": "CORS_MAX_AGE",
}
REFUSED = CORS()  # stands for a policy that the server cannot express
RESPONSE_SIGNALS = (
    "http.lifecycle.response",
    "http.middleware.before",
    "http.middleware.after",
    "http.middleware.*",  # with a parameter
)
RESPONSE_METHODS = ("dispatch", "_run_response_middleware")


@dataclass(frozen=True)
class CORSSettings:
    origins: Any
    allow_headers: frozenset[str]
    allow_methods: frozenset[str]
    allow_origins: tuple[re.Pattern, ...]
    automatic_options: bool
    expose_headers: frozenset[str]
    max_age: str
    send_wildcard: bool
    supports_credentials: bool


def add_cors(app: Sanic) -> Callable[[], None]:
    """Returns the function to call whenever the routes are complete.

    oldman-server adds the headers itself, without running Python for a
    response. The middleware adds all of them, except those of routes with
    cors=, which only the server knows,

    - if the server cannot express one of the policies, such as a regular
      expression for the origins,
    - if something else of the application sees the responses, such as other
      response middleware: it may remove the headers, or allow fewer origins,
    - if no origin is allowed, but the application may allow some itself. The
      other headers are added to such a response."""
    _setup_cors_settings(app)
    app.on_response(_middleware)
    middleware = app.response_middleware[0]

    def finalize() -> None:
        if app._ext.early:
            app._ext.early = False
            _setup_cors_settings(app)  # a listener may have changed them

        default, groups = _policies(app)
        policies = [default, *(policy for _, policy in groups)]
        others = [
            each.order
            for each in chain(
                app.response_middleware,
                *app.named_response_middleware.values(),
            )
            if each is not middleware
        ]
        if any(policies):
            in_python = bool(
                REFUSED in policies or others or _sees_responses(app)
            )
        else:
            in_python = _may_allow_itself(app) or any(
                order < middleware.order for order in others
            )

        if in_python and middleware not in app.response_middleware:
            app.response_middleware.appendleft(middleware)
        elif not in_python and middleware in app.response_middleware:
            app.response_middleware.remove(middleware)

        def left_out(own: CORS, where: str) -> dict[str, Any]:
            return _left_out(app, own, where)

        def add(request: Request, response) -> bool:
            route = _route(request)
            if not default and not (route and vars(route.ctx._cors)):
                return False  # it has those of the server, or none
            return _add_headers(request, response)

        app._cors = Policies(
            default and (NOTHING if in_python else _values(default)),
            left_out,
            None if in_python or not any(policies) else add,
            None if in_python else _complete,
        )
        for group, policy in groups:
            for route in group:
                if not _only_the_server_knows(route):
                    route.extra.cors = Handed(None if in_python else policy)

        # Last: after app.amend(), the routes serve all the same.
        if default or groups:
            _check_automatic_options(app)

    return finalize


def _sees_responses(app: Sanic) -> bool:
    """Whether a signal handler or an overridden method may change a response
    after the middleware of the extension, or keep that from running. (What
    follows request.respond() needs nothing: see Policies.add.)"""
    return (
        any(
            route.name in RESPONSE_SIGNALS
            for route in app.signal_router.routes
        )
        or any(
            getattr(type(app), name) is not getattr(OldmanServer, name)
            for name in RESPONSE_METHODS
        )
        or (app.request_class or Request).respond is not Request.respond
    )


def _may_allow_itself(app: Sanic) -> bool:
    """Whether a handler that writes access-control-allow-origin itself gets
    other headers from the settings, or for a preflight request."""
    settings = app.ctx.cors
    return bool(
        settings.supports_credentials
        or settings.expose_headers
        or any("OPTIONS" in route.methods for route in app.router.routes)
    )


def _policies(
    app: Sanic,
) -> tuple[Optional[CORS], list[tuple[RouteGroup, Optional[CORS]]]]:
    """The policy of the application, and those of its routes with @cors().
    REFUSED if the server cannot express it."""
    groups = []

    def policy(own: SimpleNamespace) -> Optional[CORS]:
        try:
            return _policy(app, own)
        except ValueError:
            return REFUSED

    default = policy(SimpleNamespace())
    for group in app.router.groups.values():
        own = SimpleNamespace()
        for route in group:
            if cors := getattr(route.handler, "__cors__", None):
                for key, value in cors.__dict__.items():
                    setattr(own, key, value)

        for route in group:
            route.ctx._cors = own
        if vars(own):
            groups.append((group, policy(own)))

    return default, groups


def _check_automatic_options(app: Sanic) -> None:
    if app.ctx.cors.automatic_options and not app.config.HTTP_AUTO_OPTIONS:
        raise InitError(
            "Configuration mismatch. If CORS_AUTOMATIC_OPTIONS is set to "
            "True, then HTTP_AUTO_OPTIONS must be True as well."
        )


def _policy(app: Sanic, own: SimpleNamespace) -> Optional[CORS]:
    """That of a route with these values of @cors(), or of the application.
    None if no origin is allowed, ValueError if the server cannot have it."""
    settings = app.ctx.cors

    def value(key, default):
        value = getattr(own, key, _default)
        return default if value is _default else value

    origins = _origins(value("_cors_origin", settings.origins))
    if not origins:
        return None
    if not settings.automatic_options:
        raise ValueError  # the application answers preflight requests

    policy = CORS(
        origins,
        credentials=value(
            "_cors_supports_credentials", settings.supports_credentials
        ),
        methods=_names(value("_cors_allow_methods", settings.allow_methods))
        or DEFAULT_METHODS,
        headers=_names(value("_cors_allow_headers", settings.allow_headers)),
        expose=_names(value("_cors_expose_headers", settings.expose_headers)),
        max_age=value("_cors_max_age", settings.max_age) or 0,
    )
    check(_values(policy), "")
    return policy


def _origins(origins) -> Any:
    """As the server has them: "*", a list, or None."""
    if not origins or origins == "*":
        return origins or None
    if isinstance(origins, str):
        origins = origins.split(",")
    # Text stands for itself, where the server has https://*.example.com for
    # every subdomain.
    if not isinstance(origins, LISTS) or any(
        not isinstance(each, str) or "*" in each for each in origins
    ):
        raise ValueError
    # None also for os.getenv("ORIGINS", "").split(",")
    return origins if any(each.strip() for each in origins) else None


def _names(names: frozenset[str]) -> list[str]:
    return ["*"] if "*" in names else sorted(names)


def _values(policy: CORS) -> dict[str, Any]:
    return dict(zip(CORS.__slots__, policy._fields(), strict=True))


def _left_out(app: Sanic, own: CORS, where: str) -> dict[str, Any]:
    """The values of the settings for what cors=CORS(...) leaves out."""
    settings = app.ctx.cors
    missing = [
        name for name, value in _values(own).items() if value is _UNSET
    ]
    credentials = (
        settings.supports_credentials
        if "credentials" in missing
        else own.credentials
    )

    def names(names, instead):
        # The server refuses "*" together with credentials
        names = _names(names)
        return instead if credentials and "*" in names else names or instead

    values = {
        "origins": lambda: _origins(settings.origins),
        "credentials": lambda: credentials,
        "methods": lambda: names(settings.allow_methods, DEFAULT_METHODS),
        "headers": lambda: _names(settings.allow_headers),
        "expose": lambda: names(settings.expose_headers, ()),
        "max_age": lambda: settings.max_age or 0,
    }
    given = {}
    for name in missing:
        try:
            given[name] = _values(CORS(**{name: values[name]()}))[name]
        except ValueError as error:
            raise ValueError(
                f"CORS for {where}: cors= cannot have the value of "
                f"{SETTINGS[name]}. Give {name}=, or use @cors()."
            ) from error
    return given


def _only_the_server_knows(route: Route) -> bool:
    """Whether it has a policy from cors=."""
    policy = route.extra.cors
    return not (policy is None or isinstance(policy, Handed))


def _route(request: Request):
    """The route of a request. A preflight request, which the server answers
    without one, has that of the request that it asks for."""
    method = request.headers.get(REQUEST_METHOD_HEADER)
    if request.route or request.method != "OPTIONS" or not method:
        return request.route
    try:
        return request.app.router.get(
            request.path, method.strip().upper(), request._get_routing_host()
        )[0]
    except (NotFound, MethodNotAllowed):
        return None


async def _middleware(request, response):
    _add_headers(request, response)


def _add_headers(request, response) -> bool:
    """False if only the server knows them."""
    route = _route(request)
    if route and _only_the_server_knows(route):
        return False

    if _is_preflight(request) and not request.headers.get(
        REQUEST_METHOD_HEADER
    ):
        logger.info(
            "No Access-Control-Request-Method header found on request. "
            "CORS headers will not be applied."
        )
    elif (
        _add_origin_header(request, response, route)
        or ORIGIN_HEADER in response.headers  # the application allows it
    ):
        _add_other_headers(request, response, route)
    return True


def _complete(request, response) -> None:
    """The server does not allow the origin, but the handler does."""
    route = _route(request)
    if not route or not _only_the_server_knows(route):
        _add_other_headers(request, response, route)


def _is_preflight(request) -> bool:
    return (
        request.app.ctx.cors.automatic_options and request.method == "OPTIONS"
    )


def _add_other_headers(request, response, route) -> None:
    _add_expose_header(request, response, route)
    _add_credentials_header(request, response, route)

    if _is_preflight(request) and request.headers.get(REQUEST_METHOD_HEADER):
        _add_max_age_header(request, response, route)
        _add_allow_header(request, response, route)
        _add_methods_header(request, response, route)


def cors(
    *,
    origin: Union[str, Default] = _default,
    expose_headers: Union[str, list[str], Default] = _default,
    allow_headers: Union[str, list[str], Default] = _default,
    allow_methods: Union[str, list[str], Default] = _default,
    supports_credentials: Union[bool, Default] = _default,
    max_age: Union[str, int, timedelta, Default] = _default,
):
    def decorator(f):
        f.__cors__ = SimpleNamespace(
            _cors_origin=origin,
            _cors_expose_headers=(
                _parse_list(expose_headers)
                if expose_headers is not _default
                else expose_headers
            ),
            _cors_supports_credentials=supports_credentials,
            _cors_allow_origins=(
                _parse_allow_origins(origin)
                if origin is not _default
                else origin
            ),
            _cors_allow_headers=(
                _parse_list(allow_headers)
                if allow_headers is not _default
                else allow_headers
            ),
            _cors_allow_methods=(
                _parse_list(allow_methods)
                if allow_methods is not _default
                else allow_methods
            ),
            _cors_max_age=(
                _parse_max_age(max_age) if max_age is not _default else max_age
            ),
        )
        return f

    return decorator


def _setup_cors_settings(app: Sanic) -> None:
    if app.config.CORS_ORIGINS == "*" and app.config.CORS_SUPPORTS_CREDENTIALS:
        raise SanicException(
            "Cannot use supports_credentials in conjunction with "
            "an origin string of '*'. See: "
            "http://www.w3.org/TR/cors/#resource-requests"
        )

    for name in WITHOUT_EFFECT:
        if not app.config[name]:
            replaced(f"{name} is deprecated: it has no effect.")

    allow_headers = _get_allow_headers(app)
    allow_methods = _get_allow_methods(app)
    allow_origins = _get_allow_origins(app)
    expose_headers = _get_expose_headers(app)
    max_age = _get_max_age(app)

    app.ctx.cors = CORSSettings(
        origins=app.config.CORS_ORIGINS,
        allow_headers=allow_headers,
        allow_methods=allow_methods,
        allow_origins=allow_origins,
        automatic_options=app.config.CORS_AUTOMATIC_OPTIONS,
        expose_headers=expose_headers,
        max_age=max_age,
        send_wildcard=app.config.CORS_SEND_WILDCARD,
        supports_credentials=app.config.CORS_SUPPORTS_CREDENTIALS,
    )


def _get_from_cors_ctx(route, key: str, default: Any = None):
    if route:
        value = getattr(route.ctx._cors, key, default)
        if value is not _default:
            return value
    return default


def _add_origin_header(
    request: Request, response: HTTPResponse, route
) -> bool:
    """Whether the origin of the request is allowed."""
    settings = request.app.ctx.cors
    allow_origins = _get_from_cors_ctx(
        route, "_cors_allow_origins", settings.allow_origins
    )
    if not allow_origins:
        return False

    # With credentials a browser refuses "*": CORS_SEND_WILDCARD keeps them
    # from being allowed for every origin.
    if WILDCARD_PATTERN in allow_origins and (
        settings.send_wildcard
        or not _get_from_cors_ctx(
            route, "_cors_supports_credentials", settings.supports_credentials
        )
    ):
        response.headers[ORIGIN_HEADER] = "*"
        return True

    # Also where the origin is not allowed, or there is none: a cache must not
    # give that response to another origin.
    response.headers.add(VARY_HEADER, "origin")
    origin = request.headers.get("origin")
    if not origin or not any(each.match(origin) for each in allow_origins):
        return False

    response.headers[ORIGIN_HEADER] = origin
    return True


def _add_expose_header(
    request: Request, response: HTTPResponse, route
) -> None:
    with_credentials = _is_request_with_credentials(request)
    headers = None
    expose_headers = _get_from_cors_ctx(
        route, "_cors_expose_headers", request.app.ctx.cors.expose_headers
    )
    # MDN: The value "*" only counts as a special wildcard value for requests
    # without credentials (requests without HTTP cookies or HTTP
    # authentication information). In requests with credentials, it is
    # treated as the literal header name "*" without special semantics.
    # Note that the Authorization header can't be wildcarded and always
    # needs to be listed explicitly.
    # https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Access-Control-Expose-Headers
    if not with_credentials and "*" in expose_headers:
        headers = ["*"]
    elif expose_headers:
        headers = expose_headers

    if headers:
        response.headers[EXPOSE_HEADER] = ",".join(headers)


def _add_credentials_header(
    request: Request, response: HTTPResponse, route
) -> None:
    if _with_credentials(request, route):
        response.headers[CREDENTIALS_HEADER] = "true"


def _with_credentials(request: Request, route) -> bool:
    return _get_from_cors_ctx(
        route,
        "_cors_supports_credentials",
        request.app.ctx.cors.supports_credentials,
    )


def _needs_names(request: Request, route) -> bool:
    """A preflight request has no credentials, whether or not the request that
    it asks for does. For a request that has them, "*" is a name like any
    other in these headers, so they need the names.

    Not where every origin is allowed: any website could then send requests of
    all kinds with the cookies of its visitors."""
    return _with_credentials(
        request, route
    ) and WILDCARD_PATTERN not in _get_from_cors_ctx(
        route, "_cors_allow_origins", request.app.ctx.cors.allow_origins
    )


def _add_allow_header(
    request: Request, response: HTTPResponse, route
) -> None:
    allow_headers = _get_from_cors_ctx(
        route, "_cors_allow_headers", request.app.ctx.cors.allow_headers
    )
    if "*" not in allow_headers or _needs_names(request, route):
        request_headers = {
            h.strip().lower()
            for h in request.headers.get(REQUEST_HEADERS_HEADER, "").split(",")
        }
        if "*" not in allow_headers:
            request_headers &= allow_headers
        allow_headers = request_headers
    else:
        allow_headers = ["*"]

    if allow_headers:
        response.headers[ALLOW_HEADERS_HEADER] = ",".join(sorted(allow_headers))


def _add_max_age_header(
    request: Request, response: HTTPResponse, route
) -> None:
    max_age = _get_from_cors_ctx(
        route, "_cors_max_age", request.app.ctx.cors.max_age
    )
    if max_age:
        response.headers[MAX_AGE_HEADER] = max_age


def _add_methods_header(
    request: Request, response: HTTPResponse, route
) -> None:
    methods = None
    allow_methods = _get_from_cors_ctx(
        route, "_cors_allow_methods", request.app.ctx.cors.allow_methods
    )

    if "*" in allow_methods and not _needs_names(request, route):
        methods = {"*"}
    elif route:
        group = request.app.router.groups.get(route.segments)
        if group:
            methods = {method.lower() for method in group.methods}
            methods |= {"options"}
            if "get" in methods and request.app.config.HTTP_AUTO_HEAD:
                methods |= {"head"}
            if allow_methods and "*" not in allow_methods:
                methods &= allow_methods

    if methods:
        response.headers[ALLOW_METHODS_HEADER] = ",".join(sorted(methods)).upper()


def _get_allow_origins(app: Sanic) -> tuple[re.Pattern, ...]:
    origins = app.config.CORS_ORIGINS
    return _parse_allow_origins(origins)


def _parse_allow_origins(
    value: Union[str, re.Pattern, list[Union[str, re.Pattern]]],
) -> tuple[re.Pattern, ...]:
    origins: Optional[
        Union[list[str], list[re.Pattern], list[Union[str, re.Pattern]]]
    ] = None
    if value and isinstance(value, str):
        if value == "*":
            origins = [WILDCARD_PATTERN]
        else:
            origins = [origin.strip() for origin in value.split(",")]
    elif isinstance(value, re.Pattern):
        origins = [value]
    elif isinstance(value, LISTS):
        origins = [*value]

    return tuple(
        pattern
        if isinstance(pattern, re.Pattern)
        else re.compile(re.escape(pattern.lower()) + "$")
        for pattern in (origins or [])
    )


def _get_expose_headers(app: Sanic) -> frozenset[str]:
    return _parse_list(app.config.CORS_EXPOSE_HEADERS)


def _get_allow_headers(app: Sanic) -> frozenset[str]:
    return _parse_list(app.config.CORS_ALLOW_HEADERS)


def _parse_list(value) -> frozenset[str]:
    if not value:
        return frozenset()
    if not isinstance(value, LISTS):
        value = value.split(",")
    return frozenset(item.strip().lower() for item in value)


def _get_max_age(app: Sanic) -> str:
    return _parse_max_age(app.config.CORS_MAX_AGE or "")


def _parse_max_age(value) -> str:
    max_age = value or ""
    if isinstance(max_age, timedelta):
        max_age = str(int(max_age.total_seconds()))
    return str(max_age)


def _get_allow_methods(app: Sanic) -> frozenset[str]:
    return _parse_list(app.config.CORS_METHODS)


def _is_request_with_credentials(request: Request) -> bool:
    return bool(request.headers.get("authorization") or request.cookies)
