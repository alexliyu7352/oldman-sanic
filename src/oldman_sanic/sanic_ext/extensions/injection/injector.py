from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from functools import partial
from inspect import getmembers, isclass, isfunction
from typing import Any, Callable, Optional, get_origin, get_type_hints
from uuid import UUID

from sanic import Request, Sanic, Websocket
from sanic.constants import HTTP_METHODS
from sanic.log import logger
from sanic_routing import Route

from sanic_ext.config import PRIORITY
from sanic_ext.extensions.injection.constructor import gather_args

from .registry import ConstantRegistry, InjectionRegistry, SignatureRegistry


PATH_TYPES = (str, int, float, date, UUID)


def add_injection(
    app: Sanic,
    injection_registry: InjectionRegistry,
    constant_registry: ConstantRegistry,
) -> Callable[[], None]:
    """Returns the function to call when the routes are complete."""
    signature_registry = _setup_signature_registry(
        app, injection_registry, constant_registry
    )

    @app.listener("before_server_start", priority=PRIORITY)
    async def finalize_injections(app: Sanic):
        router_converters = {
            allowed[0] for allowed in app.router.regex_types.values()
        }
        router_types = set()
        for converter in router_converters:
            if isclass(converter):
                router_types.add(converter)
            elif isfunction(converter):
                hints = get_type_hints(converter)
                if return_type := hints.get("return"):
                    router_types.add(return_type)
        injection_registry.finalize(app, constant_registry, router_types)
        if (
            not added
            and (injection_registry.length or constant_registry.length)
            and _any_may_be_injected(app)
        ):
            logger.warning(
                "Nothing is injected in this process: both the first "
                "dependency or constant and the only handlers with a "
                "parameter for it were added by a listener. Add one of them "
                "before the start of the server."
            )

    injection_signal = app.ext.config.INJECTION_SIGNAL
    injection_priority = app.ext.config.INJECTION_PRIORITY

    async def inject_kwargs(request, **_):
        nonlocal signature_registry

        for name in (
            request.route.name,
            f"{request.route.name}_{request.method.lower()}",
        ):
            dependencies, constants = signature_registry.get(
                name, (None, None)
            )
            if dependencies or constants:
                break

        if dependencies:
            injected_args = await gather_args(
                dependencies, request, **request.match_info
            )
            request.match_info.update(injected_args)
        if constants:
            request.match_info.update(constants)

    added = False

    def finalize() -> None:
        """Each request pays for the signal, so it is there only if it may
        have something to do. A listener can still add dependencies, but not
        both the first of them and, with app.amend(), the only handler that
        has a parameter for it."""
        nonlocal added
        if not added and (
            injection_registry.length
            or constant_registry.length
            or _any_may_be_injected(app)
        ):
            added = True
            app.signal(injection_signal, priority=injection_priority)(
                inject_kwargs
            )

    return finalize


def _any_may_be_injected(app: Sanic) -> bool:
    return any(
        _may_be_injected(app, route)
        for route in app.router.routes
        if not route.extra.static and ".openapi." not in route.name
    )


def _may_be_injected(app: Sanic, route: Route) -> bool:
    """Whether a handler has a parameter that nothing else gives it."""
    in_path = {param.name for param in route.defined_params.values()}
    request_class = app.request_class or Request
    for _, handler in _handlers(app, route):
        try:
            hints = get_type_hints(handler)
        except Exception:
            return True
        validated = getattr(handler, "__validated__", ())
        for param, annotation in hints.items():
            annotation = get_origin(annotation) or annotation
            if not (
                param == "return"
                or param in validated
                or (param in in_path and annotation in PATH_TYPES)
                or annotation is Websocket
                or (
                    isclass(annotation)
                    and issubclass(annotation, Request)
                    # A class that no request has can be a dependency
                    and issubclass(request_class, annotation)
                )
            ):
                return True
    return False


def _handlers(app: Sanic, route: Route) -> Iterator[tuple[str, Callable]]:
    """The functions of a route, each with the name of its signature."""
    handlers = [(route.name, route.handler)]
    if viewclass := getattr(route.handler, "view_class", None):
        handlers = [
            (f"{route.name}_{name}", member)
            for name, member in getmembers(viewclass, _http_method_predicate)
        ]
    for name, handler in handlers:
        if isinstance(handler, partial):
            if handler.func == app._websocket_handler:
                handler = handler.args[0]
            else:
                handler = handler.func
        yield name, handler


def _http_method_predicate(member):
    return isfunction(member) and member.__name__ in HTTP_METHODS


def _setup_signature_registry(
    app: Sanic,
    injection_registry: InjectionRegistry,
    constant_registry: ConstantRegistry,
) -> SignatureRegistry:
    registry = SignatureRegistry()

    @app.listener("before_server_start", priority=PRIORITY - 1)
    async def setup_signatures(app):
        nonlocal registry

        for route in app.router.routes:
            if ".openapi." in route.name:
                continue
            for name, handler in _handlers(app, route):
                try:
                    hints = get_type_hints(handler)
                except TypeError:
                    continue

                dependencies: dict[
                    str, tuple[type, Optional[Callable[..., Any]]]
                ] = {}
                constants: dict[str, Any] = {}
                for param, annotation in hints.items():
                    if annotation in injection_registry:
                        dependencies[param] = (
                            annotation,
                            injection_registry[annotation],
                        )
                    if param in constant_registry:
                        constants[param] = app.config[param.upper()]

                registry.register(name, dependencies, constants)

    return registry
