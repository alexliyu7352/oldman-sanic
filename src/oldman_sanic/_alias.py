"""The modules `sanic`, `sanic_routing` and `sanic_testing`, in front of
oldman-server's. What this package replaces is an attribute of the module in
front; what it changes in oldman-server itself is in _prepare."""

import importlib
from functools import partial
from types import ModuleType

from oldman_sanic import SANIC_VERSION
from oldman_sanic._startup import real_name

# Sanic's names, where they are not oldman-server's with "OldmanServer" for
# "Sanic".
NAMES = {
    "BaseSanic": "BaseApp",
    "DefaultSanic": "DefaultServer",
    "SanicMeta": "AppMeta",
    "SanicProtocol": "ConnectionProtocol",
    "SanicTestClient": "TestClient",
}


def _replaced(name: str) -> dict:
    """The attributes of the module `name` that are this package's."""
    from oldman_server.cookies.request import parse_cookie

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
            "DEFAULT_CONFIG": _app.DEFAULT_CONFIG,
            "SANIC_PREFIX": "SANIC_",
        },
        "sanic.constants": {"LocalCertCreator": _removed.LocalCertCreator},
        "sanic.log": logs,
        "sanic.logging.default": logs,
        "sanic.models.futures": {"FutureCommand": _removed.FutureCommand},
        "sanic.helpers": dumps,
        # Sanic's module uses it and so has it; oldman-server's no longer does.
        "sanic.request.types": {"parse_cookie": parse_cookie},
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


def fill(module: Alias) -> None:
    import oldman_sanic._prepare  # noqa: F401

    real = importlib.import_module(real_name(module.__name__))
    module.__dict__["_real"] = real
    # Python 3.12's LazyLoader makes an ordinary module of this one.
    module.__dict__["__getattr__"] = partial(Alias.__getattr__, module)
    module.__dict__["__file__"] = real.__file__
    module.__dict__.update(_replaced(module.__name__))
