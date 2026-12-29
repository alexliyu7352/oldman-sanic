"""Sanic, Blueprint and Config: oldman-server's, with the parts of Sanic's
interface that these do not have. None of the methods on the request path is
overridden here, so the native host serves the application as fast as one
written for oldman-server."""

import os
import sys
from contextlib import nullcontext
from functools import cache, partial, wraps
from importlib import import_module
from inspect import isawaitable

import oldman_server
from oldman_server import OldmanServer
from oldman_server.app import config_type, ctx_type
from oldman_server.exceptions import OldmanServerException
from oldman_server.log import error_logger
from oldman_server.native import native_server
from oldman_server.server import HttpProtocol
from oldman_server.server.protocols.websocket_protocol import WebSocketProtocol
from oldman_server.worker.loader import AppLoader

from oldman_sanic import _apart, _environment, _logs
from oldman_sanic._removed import (
    ATTRIBUTES,
    PROXY,
    SETTINGS,
    TLS,
    FutureCommand,
)
from oldman_sanic._startup import ROOTS


# sanic.config.DEFAULT_CONFIG
DEFAULT_CONFIG = {
    name: value
    for name, value in {**oldman_server.config.DEFAULT_CONFIG, **SETTINGS}.items()
    if name not in _apart.NAMES
}


class Config(oldman_server.Config):
    """The settings, from SANIC_* variables. Those of oldman-server that Sanic
    does not have are read from OLDMAN_SERVER_* as well."""

    def __init__(
        self,
        defaults=None,
        env_prefix="SANIC_",
        keep_alive=None,
        *,
        converters=None,
    ):
        # Before this one's own: each sets the server's limits of a header.
        _apart.read(converters)
        given = {**type(self).__class_defaults__, **(defaults or {})}
        # Sanic's own, and those that the program has changed in the dictionary.
        ours = oldman_server.config.DEFAULT_CONFIG
        defaults = {
            name: value
            for name, value in DEFAULT_CONFIG.items()
            if name not in ours or value != ours[name]
        }
        defaults |= given
        super().__init__(defaults, _environment.OURS, keep_alive, converters=converters)
        for name in _apart.NAMES:
            del self[name]
        self.update({name: given[name] for name in _apart.NAMES & given.keys()})
        if env_prefix:
            self.load_environment_vars(env_prefix)

    def __getattr__(self, name):
        if name in _apart.EXPECTED and name not in self:
            return None
        return super().__getattr__(name)


def _checked(app, options: dict) -> dict:
    """The arguments of run(), prepare() and create_server(), without those
    that oldman-server does not know."""
    protocol = options.get("protocol")
    # (If two applications in one process both have one, the workers use that
    # of the first only: the setting of the other one does not reach them, and
    # the native host, which serves one application of a process, is free.)
    if protocol not in (None, HttpProtocol, WebSocketProtocol):
        if native_server(app.config):
            error_logger.warning(
                f"protocol={getattr(protocol, '__name__', protocol)}: the asyncio server serves this "
                "application, for the faster native host has no protocol classes"
            )
        app.config.NATIVE_SERVER = False
    if options.pop("ssl", None) or options.pop("auto_tls", None):
        raise OldmanServerException(TLS)
    version = options.pop("version", None)
    if version not in (None, 1):  # HTTP.VERSION_1 is 1
        raise OldmanServerException(
            f"oldman-server serves HTTP/1.1: {PROXY} for HTTP/2 and HTTP/3"
        )
    for name in ("auto_tls", "coffee", "motd", "motd_display"):
        options.pop(name, None)
    return options


def _check_directory_view(directory_view: bool) -> None:
    if directory_view:
        raise OldmanServerException(
            "oldman-server has no directory listing (directory_view): "
            f"{PROXY} for it, or serve an index file (index=)"
        )


@cache
def _warn_once(message: str) -> None:
    error_logger.warning(message)


def setup_ext(app, *, fail=False, **kwargs):
    """Extend the application with sanic-ext, if that is installed. Without
    PyYAML, which it imports, the application runs without it, as on Sanic."""
    if not app.config.AUTO_EXTEND:
        return None
    try:
        sanic_ext = import_module("sanic_ext")
    except ModuleNotFoundError as error:
        missing = error.name or ""
        if missing.partition(".")[0] in ROOTS:
            raise  # Sanic has this module, and oldman-server does not
        if missing == "sanic_ext":
            if fail:
                raise RuntimeError(
                    "Sanic Extensions is not installed: pip install 'oldman-sanic[ext]'"
                ) from None
            return None
        message = f"Sanic Extensions is installed but cannot be used: {error}"
        if fail:
            raise RuntimeError(message) from error
        if "SANIC_WORKER_NAME" not in os.environ:
            _warn_once(message)
        return None
    if getattr(app, "_ext", None) is None:
        app._ext = sanic_ext.Extend(app, **kwargs)
    return app._ext


# Switches on the class, which oldman-server reads from its own, and what they
# were before each assignment.
_switches: dict[str, list] = {
    "START_METHOD_SET": [],
    "_app_registry": [],
    "start_method": [],
    "test_mode": [],
}


class _Meta(type(OldmanServer)):
    """Sanic.test_mode = True, Sanic.start_method = "fork"."""

    def __setattr__(cls, name, value):
        if name in _switches:
            _switches[name].append(getattr(OldmanServer, name))
            setattr(OldmanServer, name, value)
        else:
            super().__setattr__(name, value)

    def __delattr__(cls, name):
        """How pytest's monkeypatch and mock.patch.object() take back what
        they set, for an attribute that the class has from another."""
        if _switches.get(name):
            setattr(OldmanServer, name, _switches[name].pop())
        else:
            super().__delattr__(name)


async def _call_error_handler(request, exception, **_):
    """The handler of @app.exception for what a WebSocket handler has raised.
    What it returns is dropped, for the connection is no longer HTTP's; what
    it raises is logged by the server."""
    handler = request.app.error_handler.lookup(exception, request.name)
    if handler:
        response = handler(request, exception)
        if isawaitable(response):
            await response


class Sanic(OldmanServer[config_type, ctx_type], metaclass=_Meta):
    __doc__ = OldmanServer.__doc__
    __slots__ = ("_cors", "_ext", "_future_commands")

    def __init__(
        self,
        name,
        config=None,
        ctx=None,
        router=None,
        signal_router=None,
        error_handler=None,
        env_prefix="SANIC_",
        request_class=None,
        strict_slashes=False,
        log_config=None,
        configure_logging=True,
        dumps=None,
        loads=None,
        inspector=False,
        inspector_class=None,
        certloader_class=None,
    ):
        if config is None:
            config = Config(env_prefix=env_prefix)
        elif env_prefix != "SANIC_":
            raise OldmanServerException(
                "When instantiating Sanic with config, you cannot also pass env_prefix"
            )
        for key, value in SETTINGS.items():  # a Config of another kind
            config.setdefault(key, value)
        self._future_commands: set[FutureCommand] = set()
        super().__init__(
            name,
            config,
            ctx,
            router,
            signal_router,
            error_handler,
            request_class=request_class,
            strict_slashes=strict_slashes,
            log_config=log_config or _logs.DEFAULTS,
            configure_logging=configure_logging,
            dumps=dumps,
            loads=loads,
        )
        if inspector or inspector_class or config.INSPECTOR:
            error_logger.warning(
                "oldman-server has no inspector: the application runs without it"
            )

    def __getattr__(self, name):
        if name in ATTRIBUTES:
            raise AttributeError(f"app.{name}: {ATTRIBUTES[name]}")
        raise AttributeError(
            f"{type(self).__name__!r} object has no attribute {name!r}"
        )

    async def __call__(self, scope, receive, send):
        raise OldmanServerException(
            "oldman-server is its own server, not an ASGI application: start "
            "it with app.run() or the sanic command, not with uvicorn or the "
            "like, and test it with app.test_client or app.asgi_client"
        )

    @property
    def asgi(self) -> bool:
        """Whether an ASGI server runs the application."""
        return False

    @property
    def asgi_client(self):
        """A test client to await."""
        from oldman_sanic._testing import SanicASGITestClient

        return SanicASGITestClient(self)

    @property
    def ext(self):
        """Sanic Extensions."""
        if getattr(self, "_ext", None) is None:
            setup_ext(self, fail=True)
        return self._ext

    def extend(
        self,
        *,
        extensions=None,
        built_in_extensions=True,
        config=None,
        **kwargs,
    ):
        """Set up Sanic Extensions, with settings of its own."""
        if getattr(self, "_ext", None) is not None:
            raise RuntimeError(
                "Cannot extend Sanic after Sanic Extensions has been setup."
            )
        setup_ext(
            self,
            fail=True,
            extensions=extensions,
            built_in_extensions=built_in_extensions,
            config=config,
            **kwargs,
        )
        return self.ext

    def command(self, maybe_func=None, *, name=""):
        """A function for `sanic path.to.server:app exec NAME`."""

        def decorator(func):
            @wraps(func)
            async def command(*args, **kwargs):
                result = func(*args, **kwargs)
                return await result if isawaitable(result) else result

            self._future_commands.add(FutureCommand(name or func.__name__, command))
            return command

        return decorator(maybe_func) if maybe_func else decorator

    def native_single_process(self, *args, **kwargs) -> bool:
        """One worker is a process of its own too, as with Sanic: app.manager,
        app.m and the extensions that use them (health, logging) need the
        main process. run(single_process=True) serves without it."""
        return False

    @classmethod
    def serve(cls, primary=None, *, app_loader=None, factory=None):
        """Extensions add listeners of the main process, and may create queues
        and locks for the workers: they are set up before it starts."""
        cls._set_startup_method()
        if factory:
            primary = factory()
            app_loader = app_loader or AppLoader(factory=factory)
            factory = partial(cls.get_app, primary.name)
        elif primary is None and app_loader:
            primary = app_loader.load()
        primary = primary or next(iter(cls._app_registry.values()), None)
        if isinstance(primary, Sanic) and primary.state.server_info:
            setup_ext(primary)
        super().serve(primary, app_loader=app_loader, factory=factory)

    def run(self, *args, **kwargs):
        return super().run(*args, **_checked(self, kwargs))

    def prepare(self, *args, **kwargs):
        kwargs = _checked(self, kwargs)
        _apart.preload()
        return super().prepare(*args, **kwargs)

    def create_server(self, *args, **kwargs):
        return super().create_server(*args, **_checked(self, kwargs))

    @staticmethod
    def _native_worker_config(app):
        """Settings for the workers, where the application is loaded anew."""
        if app.config.NATIVE_SERVER is False:  # _checked()
            return {"NATIVE_SERVER": False}
        return OldmanServer._native_worker_config(app)

    def static(self, *args, directory_view=False, **kwargs):
        _check_directory_view(directory_view)
        return super().static(*args, **kwargs)

    def register_middleware(self, *args, **kwargs):
        with self._until_served():
            return super().register_middleware(*args, **kwargs)

    def register_named_middleware(self, *args, **kwargs):
        with self._until_served():
            return super().register_named_middleware(*args, **kwargs)

    def _until_served(self):
        """Sanic Extensions completes the routes after the listeners of
        before_server_start: they have the middleware that one of these adds
        without app.amend(). (Here that of after_server_start listeners too.
        With Sanic it is for requests without a route only.)"""
        if getattr(self, "_ext", None) and not self.state.is_running:
            return self.amend()
        return nullcontext()

    def signalize(self, *args, **kwargs):
        """At the start and after each app.amend(): the first WebSocket route
        may come from a listener. (Whether there are exception handlers is not
        asked here: they can be added later, without app.amend().)"""
        if (
            self.websocket_enabled
            and self.config.WEBSOCKET_EXCEPTION_HANDLERS
            and all(
                signal.handler is not _call_error_handler
                for signal in self.signal_router.routes
            )
        ):
            # This signal goes to the highest priority last: the application's
            # own handlers of it come first, also those added later.
            self.signal("websocket.handler.exception", priority=sys.maxsize)(
                _call_error_handler
            )
        super().signalize(*args, **kwargs)

    def finalize(self):
        try:
            if extensions := getattr(self, "_ext", None):
                extensions._finalize()
        finally:  # after app.amend(), the application serves in any case
            super().finalize()

    async def _answer_options(self, request, exception, run_middleware):
        """With Sanic Extensions, middleware finds a route in these requests."""
        if getattr(self, "_ext", None) and request.route is None:
            from sanic_ext.extensions.http.methods import route_options

            route_options(request, exception.allowed_methods)
        await super()._answer_options(request, exception, run_middleware)

    async def _startup(self):
        _environment.in_worker()
        # The first application of a process to start compiles what all of them
        # use: only the signals that each of them has by then are sent.
        for app in (self, *self._app_registry.values()):
            if app is self or (isinstance(app, Sanic) and app.state.server_info):
                if getattr(app, "_ext", None) is None:
                    if extensions := setup_ext(app):
                        extensions.early = app is not self
                if extensions := getattr(app, "_ext", None):
                    extensions._before_startup()
        _apart.check()
        await super()._startup()


class Blueprint(oldman_server.Blueprint):
    __doc__ = oldman_server.Blueprint.__doc__
    __slots__ = ()

    def static(self, *args, directory_view=False, **kwargs):
        _check_directory_view(directory_view)
        return super().static(*args, **kwargs)
