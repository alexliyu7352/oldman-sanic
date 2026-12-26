import inspect

from collections import defaultdict
from functools import lru_cache, partial
from os.path import abspath, dirname, realpath

from sanic import Request
from sanic.blueprints import Blueprint
from sanic.config import Config
from sanic.log import logger
from sanic.response import file, html, json

from sanic_ext.config import PRIORITY
from sanic_ext.extensions.openapi.builders import (
    OperationStore,
    SpecificationBuilder,
)

from ...utils.route import (
    clean_route_name,
    get_all_routes,
    get_blueprinted_routes,
)


@lru_cache
def get_oauth2_redirect_html(version: str):
    import urllib

    response = urllib.request.urlopen(
        f"https://cdn.jsdelivr.net/npm/swagger-ui-dist@{version}/"
        "oauth2-redirect.html"
    ).read()

    return response.decode("utf-8")


def oauth2_handler(request: Request, version: str):
    return html(get_oauth2_redirect_html(version))


def blueprint_factory(config: Config):
    bp = Blueprint("openapi", url_prefix=config.OAS_URL_PREFIX)

    dir_path = dirname(realpath(__file__))
    dir_path = abspath(dir_path + "/ui")

    for ui in ("redoc", "swagger"):
        if getattr(config, f"OAS_UI_{ui}".upper()):
            path = getattr(config, f"OAS_PATH_TO_{ui}_HTML".upper())
            uri = getattr(config, f"OAS_URI_TO_{ui}".upper())
            version = getattr(config, f"OAS_UI_{ui}_VERSION".upper(), "")
            html_title = getattr(config, f"OAS_UI_{ui}_HTML_TITLE".upper())
            custom_css = getattr(config, f"OAS_UI_{ui}_CUSTOM_CSS".upper())
            cdn_url = getattr(config, f"OAS_UI_{ui}_CDN_URL".upper(), "")
            html_path = path if path else f"{dir_path}/{ui}.html"

            with open(html_path) as f:
                page = f.read()

            def index(
                request: Request,
                page: str,
                html_title: str,
                custom_css: str,
                cdn_url: str,
                version: str,
            ):
                prefix = (
                    request.app.url_for("openapi.index", _external=True)
                    if getattr(request.app.config, "SERVER_NAME", None)
                    else getattr(request.app.config, "OAS_URL_PREFIX", "/docs")
                ).rstrip("/")
                uri_to_json = getattr(
                    request.app.config, "OAS_URI_TO_JSON", "/openapi.json"
                ).lstrip("/")
                uri_to_config = getattr(
                    request.app.config, "OAS_URI_TO_CONFIG", "/swagger-config"
                ).lstrip("/")
                return html(
                    page.replace("__VERSION__", version)
                    .replace("__URL_PREFIX__", prefix)
                    .replace("__URI_TO_JSON__", uri_to_json)
                    .replace("__URI_TO_CONFIG__", uri_to_config)
                    .replace("__HTML_TITLE__", html_title)
                    .replace("__HTML_CUSTOM_CSS__", custom_css)
                    .replace("__CDN_URL__", cdn_url)
                )

            bp.add_route(
                partial(
                    index,
                    page=page,
                    html_title=html_title,
                    custom_css=custom_css,
                    cdn_url=cdn_url,
                    version=version,
                ),
                uri,
                name=ui,
            )
            if config.OAS_UI_DEFAULT and config.OAS_UI_DEFAULT == ui:
                bp.add_route(
                    partial(
                        index,
                        page=page,
                        html_title=html_title,
                        custom_css=custom_css,
                        cdn_url=cdn_url,
                        version=version,
                    ),
                    "",
                    name="index",
                )

            if ui == "swagger":
                oauth2_redirect_uri = getattr(
                    config, "OAS_UI_SWAGGER_OAUTH2_REDIRECT"
                )

                bp.add_route(
                    partial(oauth2_handler, version=version),
                    oauth2_redirect_uri,
                    name="oauth2-redirect",
                )

    @bp.get(config.OAS_URI_TO_JSON)
    async def spec(request: Request):
        if config.OAS_CUSTOM_FILE:
            return await file(config.OAS_CUSTOM_FILE)
        return json(SpecificationBuilder().build(request.app).serialize())

    if config.OAS_UI_SWAGGER:

        @bp.get(config.OAS_URI_TO_CONFIG)
        def openapi_config(request: Request):
            return json(request.app.config.SWAGGER_UI_CONFIGURATION)

    @bp.before_server_start(priority=PRIORITY)
    def build_spec(app):
        specification = SpecificationBuilder()
        # --------------------------------------------------------------- #
        # Blueprint Tags
        # --------------------------------------------------------------- #

        blueprints = dict(get_blueprinted_routes(app))

        # --------------------------------------------------------------- #
        # Operations
        # --------------------------------------------------------------- #
        operations = {}
        routes = [*get_all_routes(app, bp.url_prefix)]
        methods = defaultdict(set)
        for uri, _, _, method_handlers, _ in routes:
            methods[uri].update(method for method, _ in method_handlers)
        for (
            uri,
            route_name,
            route_parameters,
            method_handlers,
            host,
        ) in routes:
            # --------------------------------------------------------------- #
            # Methods
            # --------------------------------------------------------------- #

            described = set()
            for method, _handler in [
                *method_handlers,
                *_automatic(app, method_handlers, methods[uri]),
            ]:
                if (
                    (method == "OPTIONS" and app.config.OAS_IGNORE_OPTIONS)
                    or (method == "HEAD" and app.config.OAS_IGNORE_HEAD)
                    or method == "TRACE"
                    or (
                        _handler is _by_the_server
                        # The handler of GET answers HEAD
                        and (
                            "GET" not in described
                            if method == "HEAD"
                            else not described
                        )
                    )
                ):
                    continue

                if hasattr(_handler, "view_class"):
                    _handler = getattr(_handler.view_class, method.lower())
                elif (
                    isinstance(_handler, partial)
                    and _handler.func == app._websocket_handler
                ):
                    _handler = _handler.args[0]
                store = OperationStore()
                if (
                    _handler not in store
                    and (func := getattr(_handler, "__func__", None))
                    and func in store
                ):
                    _handler = func
                operation = store[_handler]
                blueprint_name = blueprints.get(route_name)

                exclude = operation._exclude
                if exclude is None and blueprint_name in app.blueprints:
                    ctx = app.blueprints[blueprint_name].ctx
                    exclude = getattr(ctx, "_openapi_exclude", False)

                if (
                    exclude
                    or "openapi" in operation.tags
                    or blueprint_name == "openapi"
                ):
                    continue
                described.add(method)

                # One for each path and method. The same handler there again
                # is on another host, which is added to it.
                operation = operations.setdefault(
                    (uri, method, _handler), operation.copy()
                )
                if blueprint_name:
                    operation._default["tags"] = [blueprint_name]

                docstring = inspect.getdoc(_handler)

                if (
                    docstring
                    and app.config.OAS_AUTODOC
                    and operation._allow_autodoc
                ):
                    operation.autodoc(docstring)

                operation._default["operationId"] = (
                    f"{method.lower()}~{route_name}"
                )
                operation._default["summary"] = clean_route_name(route_name)
                if _handler is _by_the_server:
                    operation._default["description"] = (
                        f"Retrieve {method} details"
                    )

                if host:
                    if "servers" not in operation._default:
                        operation._default["servers"] = []
                    operation._default["servers"].append({"url": f"//{host}"})

                for _parameter in route_parameters:
                    if any(
                        param.fields["name"] == _parameter.name
                        for param in operation.parameters
                    ):
                        continue

                    kwargs = {}
                    if operation._autodoc and (
                        parameters := operation._autodoc.get("parameters")
                    ):
                        for param in parameters:
                            if param.pop("name", None) == _parameter.name:
                                kwargs["description"] = param.get(
                                    "description"
                                )
                                kwargs["required"] = param.get("required")
                                if schema := param.get("schema"):
                                    logger.warning(
                                        f"Ignoring the schema {schema} in "
                                        f"'{route_name}' for "
                                        f"'{_parameter.name}'. "
                                        "Instead of using the definition in "
                                        "docstring definition, Sanic will use "
                                        "the actual schema defined for this "
                                        "parameter on the route."
                                    )
                                break

                    operation.parameter(
                        _parameter.name, _parameter.cast, "path", **kwargs
                    )

                operation._app = app
                specification.operation(uri, method, operation)

        add_static_info_to_spec_from_config(app, specification)

    return bp


def _by_the_server(): ...


def _automatic(app, method_handlers, methods):
    """The methods of a route that the server answers itself (Router._automatic
    in oldman-server), where the path has no handler for them."""
    own = {
        method
        for method, handler in method_handlers
        if getattr(handler, "func", None) != app._websocket_handler
    }
    if app.config.HTTP_AUTO_HEAD and "GET" in own and "HEAD" not in methods:
        yield "HEAD", _by_the_server
    if app.config.HTTP_AUTO_OPTIONS and own and "OPTIONS" not in methods:
        yield "OPTIONS", _by_the_server


def add_static_info_to_spec_from_config(app, specification):
    """
    Reads app.config and sets attributes to specification according to the
    desired values.

    Modifies specification in-place and returns None
    """
    specification._do_describe(
        getattr(app.config, "API_TITLE", "API"),
        getattr(app.config, "API_VERSION", "1.0.0"),
        getattr(app.config, "API_DESCRIPTION", None),
        getattr(app.config, "API_TERMS_OF_SERVICE", None),
    )

    specification._do_license(
        getattr(app.config, "API_LICENSE_NAME", None),
        getattr(app.config, "API_LICENSE_URL", None),
    )

    specification._do_contact(
        getattr(app.config, "API_CONTACT_NAME", None),
        getattr(app.config, "API_CONTACT_URL", None),
        getattr(app.config, "API_CONTACT_EMAIL", None),
    )

    schemes = getattr(app.config, "API_SCHEMES", ["http"]) or ["http"]
    if isinstance(schemes, str):
        schemes = [s.strip() for s in schemes.split(",")]
    for scheme in schemes:
        host = getattr(app.config, "API_HOST", None)
        basePath = getattr(app.config, "API_BASEPATH", "")
        if host is None or basePath is None:
            continue

        specification.url(f"{scheme}://{host}/{basePath}")
