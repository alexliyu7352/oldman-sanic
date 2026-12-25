"""The modules `sanic`, `sanic_routing` and `sanic_testing`, in front of
oldman-server's. What this package replaces is an attribute of the module in
front; of oldman-server itself, install() changes the names of the loggers and
of the worker processes, and what Request() takes."""

import importlib
import importlib.util
import os
import sys
from functools import wraps
from importlib.abc import Loader, MetaPathFinder
from types import ModuleType

from oldman_sanic import SANIC_VERSION
from oldman_sanic._startup import FirstImport, ROOTS

PACKAGES = {
    "sanic": "oldman_server",
    "sanic_routing": "oldman_server.routing",
    "sanic_testing": "oldman_server.testing",
}

# Sanic's names, where they are not oldman-server's with "OldmanServer" for
# "Sanic".
NAMES = {
    "BaseSanic": "BaseApp",
    "DefaultSanic": "DefaultServer",
    "SanicMeta": "AppMeta",
    "SanicProtocol": "ConnectionProtocol",
    "SanicTestClient": "TestClient",
}

# Modules of features that oldman-server does not have.
REMOVED = {
    "sanic.application.logo": "startup banner",
    "sanic.application.motd": "startup banner",
    "sanic.asgi": "ASGI interface",
    "sanic.cli": "command line in Python; the sanic command itself works",
    "sanic.http.http3": "HTTP/3",
    "sanic.http.tls": "TLS",
    "sanic.simple": "file server command",
    "sanic.worker.daemon": "background mode",
}


def _replaced(name: str) -> dict:
    """The attributes of the module `name` that are this package's."""
    from oldman_server.config import DEFAULT_CONFIG

    from oldman_sanic import _app, _json, _logs, _removed

    if name in ("sanic_testing", "sanic_testing.testing"):
        # Needs httpx: only for programs that import it.
        from oldman_sanic import _testing

        client = {"SanicASGITestClient": _testing.SanicASGITestClient}
        if name == "sanic_testing":
            return {"__version__": "24.6.0", **client}
        constants = {
            constant: getattr(_testing, constant)
            for constant in ("ASGI_BASE_URL", "ASGI_HOST", "ASGI_PORT")
        }
        return {**client, **constants}
    app = {"Sanic": _app.Sanic}
    blueprint = {"Blueprint": _app.Blueprint}
    config = {"Config": _app.Config}
    dumps = {"json_dumps": _json.ujson_dumps}
    json = {"json": _json.json}
    logs = {"LOGGING_CONFIG_DEFAULTS": _logs.DEFAULTS}
    version = {"__version__": SANIC_VERSION}
    return {
        "sanic": {**app, **blueprint, **config, **json, **version},
        "sanic.__version__": version,
        "sanic.app": {**app, **blueprint, **config},
        "sanic.application.ext": {"setup_ext": _app.setup_ext},
        "sanic.blueprints": blueprint,
        "sanic.config": {
            **config,
            "DEFAULT_CONFIG": {**DEFAULT_CONFIG, **_removed.SETTINGS},
            "SANIC_PREFIX": "SANIC_",
        },
        "sanic.constants": {"LocalCertCreator": _removed.LocalCertCreator},
        "sanic.log": logs,
        "sanic.logging.default": logs,
        "sanic.models.futures": {"FutureCommand": _removed.FutureCommand},
        "sanic.helpers": dumps,
        "sanic.response": {**json, **dumps},
        "sanic.response.convenience": json,
        "sanic.response.types": dumps,
        "sanic_routing": {"__version__": "23.12.0"},
    }.get(name, {})


class Alias(ModuleType):
    """A module under Sanic's name: the attributes of oldman-server's, which
    also answer to the names Sanic gives them."""

    def __getattr__(self, name):
        # Not there yet while the import system fills in the module.
        real = self.__dict__.get("_real")
        if name == "__all__" and real is not None:
            # Always there: `import *` would look into this module's own
            # dictionary, which has only what is replaced.
            names = getattr(real, "__all__", None) or [
                *(each for each in vars(real) if not each.startswith("_")),
                *(each for each in vars(self) if not each.startswith("_")),
            ]
            return list(dict.fromkeys(map(_sanic_name, names)))
        if name.startswith("__") or real is None:
            raise AttributeError(name)
        own = _own_name(name)
        try:
            value = getattr(real, own)
        except AttributeError:
            raise AttributeError(
                f"{self.__name__}.{name} does not exist on oldman-server, "
                "which runs this application (oldman-sanic)"
            ) from None
        if isinstance(value, ModuleType) and value.__name__ == f"{real.__name__}.{own}":
            return importlib.import_module(f"{self.__name__}.{name}")
        return value

    def __setattr__(self, name, value):
        """In oldman-server's module, where its code finds it: what a test
        replaces with mock.patch("sanic.server.runners.serve"), say."""
        submodule = f"{self.__name__}.{name}"
        if (
            name in self.__dict__
            or "_real" not in self.__dict__
            or name.startswith("__")
            or isinstance(value, ModuleType)
            and value.__name__ == submodule
        ):
            super().__setattr__(name, value)
            return
        own = _own_name(name)
        before = self.__dict__.setdefault("_before", {})
        before.setdefault(own, []).append(getattr(self._real, own, _MISSING))
        setattr(self._real, own, value)

    def __delattr__(self, name):
        """What was there before the last assignment: mock.patch() ends with
        this for an attribute that is not in the module's own dictionary."""
        before = self.__dict__.get("_before", {}).get(_own_name(name))
        if name in self.__dict__ or not before:
            super().__delattr__(name)
        elif (value := before.pop()) is _MISSING:
            delattr(self._real, _own_name(name))
        else:
            setattr(self._real, _own_name(name), value)

    def __dir__(self):
        return sorted({*self.__dict__, *map(_sanic_name, dir(self._real))})


_MISSING = object()


def _own_name(name: str) -> str:
    return NAMES.get(name) or name.replace("Sanic", "OldmanServer")


def _sanic_name(name: str) -> str:
    for theirs, ours in NAMES.items():
        if name == ours:
            return theirs
    return name.replace("OldmanServer", "Sanic")


class Finder(MetaPathFinder, Loader):
    def find_spec(self, name, path=None, target=None):
        root, _, rest = name.partition(".")
        if root not in ROOTS:
            return None
        if name == "sanic.__main__":
            # `python -m sanic`, and the sanic command, of this package or of
            # Sanic's own.
            return importlib.util.spec_from_file_location(
                name, os.path.join(os.path.dirname(__file__), "__main__.py")
            )
        for module, what in REMOVED.items():
            if f"{name}.".startswith(f"{module}."):
                raise ModuleNotFoundError(
                    f"{name}: oldman-server has no {what}", name=name
                )
        package = False
        if name in ("sanic.application.ext", "sanic.worker.inspector"):
            real = "oldman_sanic._removed"
        else:
            real = PACKAGES[root] + (rest and f".{rest}")
            try:
                found = importlib.util.find_spec(real)
            except ModuleNotFoundError:
                found = None
            if found is None:
                # Never Sanic's own module, among oldman-server's.
                raise ModuleNotFoundError(
                    f"{name} does not exist on oldman-server, which runs "
                    "this application (oldman-sanic)",
                    name=name,
                )
            package = found.submodule_search_locations is not None
        spec = importlib.util.spec_from_loader(name, self, is_package=package)
        spec.loader_state = real
        return spec

    def create_module(self, spec):
        return Alias(spec.name)

    def exec_module(self, module):
        module.__dict__["_real"] = importlib.import_module(module.__spec__.loader_state)
        module.__dict__.update(_replaced(module.__name__))


def _with_stream_id(init):
    """Request.__init__() for classes derived from it: Sanic's has one more
    argument, which they pass on."""

    @wraps(init)
    def __init__(
        self,
        url_bytes,
        headers,
        version,
        method,
        transport,
        app,
        head=b"",
        stream_id=0,
        **kwargs,
    ):
        init(
            self,
            url_bytes,
            headers,
            version,
            method,
            transport,
            app,
            head,
            **kwargs,
        )

    return __init__


def install() -> Finder:
    for finder in sys.meta_path:
        if isinstance(finder, Finder):
            return finder
    loaded = sorted(m for m in sys.modules if m.partition(".")[0] in ROOTS)
    if loaded:
        raise ImportError(
            "oldman_sanic.install() has to run before Sanic is imported; "
            f"already imported: {', '.join(loaded[:5])}"
        )
    from oldman_sanic import _environment

    _environment.before_import()
    finder = Finder()
    sys.meta_path.insert(0, finder)
    if FirstImport in sys.meta_path:
        sys.meta_path.remove(FirstImport)
    from oldman_sanic import _logs
    from oldman_server.request import Request
    from oldman_server.worker.process import Worker

    _logs.rename()
    Request.__init__ = _with_stream_id(Request.__init__)
    # Some applications act in one worker only, by its name.
    Worker.WORKER_PREFIX = "Sanic"
    return finder
