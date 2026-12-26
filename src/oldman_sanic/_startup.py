"""What oldman_sanic.pth runs at every start of Python: it only registers a
finder, and everything else waits for the first `import sanic`, so that
programs without Sanic pay next to nothing."""

import os
import sys
from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader

# The modules of Sanic's, and oldman-server's behind them.
ROOTS = {
    "sanic": "oldman_server",
    "sanic_routing": "oldman_server.routing",
    "sanic_testing": "oldman_server.testing",
}
# Those of features that oldman-server does not have.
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
# Those that this package has itself.
OWN = {
    "sanic.application.ext": "oldman_sanic._removed",
    "sanic.worker.inspector": "oldman_sanic._removed",
}
# Sanic Extensions, in the version of this package.
EXT = os.path.join(os.path.dirname(__file__), "sanic_ext")


def real_name(name: str) -> str:
    """The module behind the one that Sanic calls `name`."""
    root, dot, rest = name.partition(".")
    return OWN.get(name) or ROOTS[root] + dot + rest


def _find(name: str):
    """The spec of a module of oldman-server's, which need not be loaded."""
    parent = name.rpartition(".")[0]
    if not parent:
        return PathFinder.find_spec(name)
    if parent in sys.modules:
        path = getattr(sys.modules[parent], "__path__", None)
    else:
        found = _find(parent)
        path = found and found.submodule_search_locations
    return PathFinder.find_spec(name, path) if path else None


def _package(name: str, directory: str) -> ModuleSpec:
    file = os.path.join(directory, "__init__.py")
    spec = ModuleSpec(name, SourceFileLoader(name, file), origin=file)
    spec.submodule_search_locations = [directory]
    spec.has_location = True
    return spec


class Finder:
    """In front of the other finders, for Sanic's own package may be installed
    too (its plugins require it)."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        """Imports nothing: Python calls it holding the lock of all imports,
        and another thread's import would wait for this one, and this one for
        it. It may also be only a question, from importlib.util.find_spec().
        For a module that is not there this raises, instead of the None that
        such a question expects: an import is by far the more common, and
        its message says what is missing."""
        if name == "sanic_ext":
            # Where it is installed, and only there, as with Sanic: plugins try
            # to import it, and sanic-cors, say, then leaves its work to it.
            if PathFinder.find_spec(name) is None:
                return None
            return _package(name, EXT)
        if name.partition(".")[0] not in ROOTS:
            return None
        for module, what in REMOVED.items():
            if f"{name}.".startswith(f"{module}."):
                raise ModuleNotFoundError(
                    f"{name}: oldman-server has no {what}", name=name
                )
        if name == "sanic.__main__":
            # `python -m sanic`, and the sanic command, of this package or of
            # Sanic's own.
            file = os.path.join(os.path.dirname(__file__), "__main__.py")
            spec = ModuleSpec(name, SourceFileLoader(name, file), origin=file)
            spec.has_location = True
            return spec
        if name in OWN or name in ROOTS:
            return ModuleSpec(name, Finder, is_package=name in ROOTS)
        found = _find(real_name(name))
        if found is None:
            # Never Sanic's own module, among oldman-server's.
            raise ModuleNotFoundError(
                f"{name} does not exist on oldman-server, which runs this "
                "application (oldman-sanic)",
                name=name,
            )
        package = found.submodule_search_locations is not None
        return ModuleSpec(name, Finder, is_package=package)

    # As the loader, which holds the lock of its module only.

    @staticmethod
    def create_module(spec):
        from oldman_sanic._alias import Alias

        return Alias(spec.name)

    @staticmethod
    def exec_module(module):
        from oldman_sanic._alias import fill

        fill(module)


def register() -> None:
    if os.environ.get("OLDMAN_SANIC", "").lower() in ("0", "off", "false", "no"):
        return
    if "OLDMAN_SERVER_WORKER_NAME" in os.environ:
        # A worker process: its program may read the name before it imports Sanic.
        from oldman_sanic._environment import in_worker

        in_worker()
    if Finder not in sys.meta_path:
        sys.meta_path.insert(0, Finder)
