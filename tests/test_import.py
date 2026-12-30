"""`import sanic` and what it gives."""

import importlib
import logging
import sys
from unittest import mock

import oldman_server
import oldman_server.worker.process
import pytest
import sanic
from oldman_server import OldmanServer
from sanic import Sanic


def test_the_modules_are_oldman_servers():
    from sanic.exceptions import NotFound, SanicException
    from sanic_routing.exceptions import RouteExists
    from sanic_testing.testing import SanicTestClient

    assert sanic.__version__ == "25.12.1"
    assert issubclass(Sanic, OldmanServer)
    assert NotFound is oldman_server.exceptions.NotFound
    assert SanicException is oldman_server.exceptions.OldmanServerException
    assert RouteExists is oldman_server.routing.exceptions.RouteExists
    assert SanicTestClient is oldman_server.testing.testing.TestClient
    assert "SanicException" in dir(sanic.exceptions)


@pytest.mark.parametrize(
    "module",
    ["sanic", "sanic.response", "sanic.server", "sanic.worker.manager"],
)
def test_star_imports_give_sanics_names(module):
    names = {}
    exec(f"from {module} import *", names)
    assert not [name for name in names if "OldmanServer" in name]


def test_star_imports_of_modules_without_a_list_of_names():
    names = {}
    exec(
        "from sanic.exceptions import *\n"
        "from sanic.views import *\n"
        "from sanic.config import *\n",
        names,
    )
    assert names["NotFound"] is sanic.exceptions.NotFound
    assert names["SanicException"] is sanic.exceptions.SanicException
    assert names["HTTPMethodView"] is sanic.views.HTTPMethodView
    assert names["Config"] is sanic.Config and "SANIC_PREFIX" in names


def test_the_settings_only_sanic_has_are_defaults():
    from sanic.config import DEFAULT_CONFIG

    assert DEFAULT_CONFIG["AUTO_EXTEND"] is True
    assert "AUTO_EXTEND" not in oldman_server.config.DEFAULT_CONFIG


def test_what_is_missing_says_why():
    with pytest.raises(ModuleNotFoundError, match="no ASGI interface"):
        importlib.import_module("sanic.asgi")
    with pytest.raises(ModuleNotFoundError, match="does not exist on oldman"):
        importlib.import_module("sanic.no_such_module")
    with pytest.raises(ImportError):
        exec("from sanic.response import no_such_name")
    assert not hasattr(sanic.response, "no_such_name")


def test_a_name_that_oldman_server_has_elsewhere():
    from sanic.cookies.request import parse_cookie
    from sanic.request import types

    assert types.parse_cookie is parse_cookie
    assert types.parse_cookie("a=1; a=2; b=3") == {"a": ["1", "2"], "b": ["3"]}


def test_a_replaced_attribute_reaches_the_server():
    # Otherwise a program's tests would run what they mean to replace.
    real = oldman_server.worker.process
    before = real.os
    with mock.patch("sanic.worker.process.os") as replaced:
        assert real.os is replaced is importlib.import_module("sanic.worker.process").os
    assert real.os is before
    patch = pytest.MonkeyPatch()
    patch.setattr("sanic.worker.process.os", 1)
    patch.setattr("sanic.worker.process.new", 2, raising=False)
    assert (real.os, real.new) == (1, 2)
    patch.undo()
    assert real.os is before and not hasattr(real, "new")


def test_switches_of_the_class_reach_the_server():
    before = OldmanServer.test_mode
    patch = pytest.MonkeyPatch()
    patch.setattr(Sanic, "test_mode", True)
    assert OldmanServer.test_mode
    with mock.patch.object(Sanic, "test_mode", False):
        assert not OldmanServer.test_mode
    assert OldmanServer.test_mode
    patch.undo()
    assert OldmanServer.test_mode is before
    with pytest.raises(AttributeError):
        del Sanic.test_mode


def test_methods_are_replaced_on_sanic_only():
    before = OldmanServer.handle_request
    with mock.patch.object(Sanic, "handle_request"):
        assert OldmanServer.handle_request is before
    assert Sanic.handle_request is before


def test_the_loggers_have_sanics_names(run):
    result = run(
        "import logging\n"
        "early = logging.getLogger('sanic.access')\n"
        "early.setLevel(logging.ERROR)\n"
        "import sanic.log\n"
        "from oldman_server.log import access_logger, error_logger\n"
        "root = logging.getLogger('sanic')\n"
        "other = logging.getLogger('oldman_server')\n"
        "print(access_logger.name, access_logger.level,\n"
        "      logging.getLogger('sanic.error') is error_logger,\n"
        "      error_logger.parent is root, access_logger.parent is root)\n"
    )
    assert result.stdout.split() == [
        "sanic.access",
        str(logging.ERROR),
        "True",
        "True",
        "True",
    ], result.stderr


def test_a_logger_from_before_the_import_is_the_one_in_use(run):
    result = run(
        "import logging\n"
        "early = logging.getLogger('sanic.root')\n"
        "from sanic import Sanic\n"
        "from sanic.log import logger\n"
        "app = Sanic('x')\n"
        "print(early is logger is logging.getLogger('sanic.root'))\n"
        "early.info('heard')\n"
    )
    first, second = result.stdout.splitlines()
    assert first == "True" and second.endswith("heard"), result.stderr


@pytest.mark.parametrize("first", ["", "import oldman_server"])
def test_a_logger_below_one_of_sanics_reaches_it(run, first):
    result = run(
        f"import logging\n{first}\n"
        "early = logging.getLogger('sanic.root.shop')\n"
        "from sanic import Sanic\n"
        "late = logging.getLogger('sanic.root.shop.late')\n"
        "app = Sanic('x')\n"
        "late.info('heard')\n"
        "print(early.parent.name, late.parent is early, late.getEffectiveLevel())\n"
    )
    heard, names = result.stdout.splitlines()
    assert names == "sanic.root True 20" and heard.endswith("heard"), result.stderr


def test_the_switch_and_the_explicit_start(run):
    source = (
        "import sys\n"
        "try:\n"
        "    import sanic\n"
        "    print('oldman_server' in sys.modules)\n"
        "except ImportError:\n"
        "    print('no sanic')\n"
    )
    assert run(source).stdout == "True\n"
    off = run(source, env={"OLDMAN_SANIC": "off"}).stdout
    assert off in ("False\n", "no sanic\n")  # Sanic itself, if installed
    # Without the site module nothing is registered at the start.
    paths = [path for path in sys.path if path]
    explicit = (
        f"import sys; sys.path[:0] = {paths!r}\n"
        "import oldman_sanic; oldman_sanic.install()\n" + source
    )
    result = run(explicit, options=["-S"])
    assert result.stdout == "True\n", result.stderr


@pytest.mark.parametrize(
    "other", ["xmlrpc.client", "sanic_routing", "sanic.response", "oldman_server"]
)
def test_another_thread_imports_at_the_same_time(run, other):
    # Python asks for a module with the lock of all imports held. The modules
    # of its own that import each other are there before: several threads that
    # import typing or asyncio fail at times, with Sanic itself as well.
    source = (
        "import asyncio, importlib, logging, threading, typing\n"
        f"load = lambda: importlib.import_module({other!r})\n"
        "threads = [threading.Thread(target=load) for _ in range(4)]\n"
        "for thread in threads: thread.start()\n"
        "import sanic\n"
        "for thread in threads: thread.join()\n"
        "from oldman_server.request import Request\n"
        "print(sanic.Sanic.__name__, hasattr(Request.__init__, '__wrapped__'),\n"
        "      hasattr(Request.__init__.__wrapped__, '__wrapped__'))\n"
    )
    for _ in range(5):
        result = run(source)  # fails if it takes a minute
        assert result.stdout == "Sanic True False\n", result.stderr


def test_asking_for_sanic_does_not_load_it(run):
    result = run(
        "import importlib.util, sys\n"
        "print(importlib.util.find_spec('sanic') is not None)\n"
        "print('oldman_server' in sys.modules, 'sanic' in sys.modules)\n"
        "spec = importlib.util.find_spec('sanic')\n"
        "spec.loader = importlib.util.LazyLoader(spec.loader)\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "sys.modules['sanic'] = module\n"
        "spec.loader.exec_module(module)\n"
        "print('oldman_server' in sys.modules, module.Sanic.__name__)\n"
        "import sanic.exceptions\n"
        "print(sanic.exceptions.NotFound.__name__, module.Request.__name__)\n"
    )
    assert result.stdout == "True\nFalse False\nFalse Sanic\nNotFound Request\n", (
        result.stderr
    )


def test_a_module_is_found_before_the_one_it_is_in(run):
    # What Python 3.12 and 3.13 ask while another thread imports that one.
    result = run(
        "import sys\n"
        "from oldman_sanic._startup import Finder\n"
        "for name in ('sanic.log', 'sanic.server.protocols.http_protocol'):\n"
        "    print(Finder.find_spec(name).name, 'oldman_server' in sys.modules)\n"
        "for name in ('sanic.none.such', 'sanic.log.socket'):\n"
        "    try: Finder.find_spec(name)\n"
        "    except ModuleNotFoundError as error: print(error.name)\n"
    )
    assert result.stdout.splitlines() == [
        "sanic.log False",
        "sanic.server.protocols.http_protocol False",
        "sanic.none.such",
        "sanic.log.socket",
    ], result.stderr


def test_a_failed_import_is_tried_again_in_full(run):
    result = run(
        "import sys\n"
        "sys.modules['orjson'] = None\n"
        "for _ in range(2):\n"
        "    try:\n"
        "        import sanic\n"
        "    except ImportError as error:\n"
        "        print(error.name)\n"
        "del sys.modules['orjson']\n"
        "import sanic.log\n"
        "from oldman_server.worker.process import Worker\n"
        "print(sanic.log.logger.name, Worker.WORKER_PREFIX)\n"
    )
    assert result.stdout == "orjson\norjson\nsanic.root Sanic\n", result.stderr


def test_what_names_a_module_or_a_class():
    from sanic.worker.manager import WorkerManager

    assert sanic.__file__ == oldman_server.__file__
    assert sanic.exceptions.SanicException.__name__ == "SanicException"
    assert WorkerManager.MAIN_NAME == "Sanic-Main"


def test_a_program_without_sanic_loads_nothing_of_it(run):
    result = run(
        "import sys\nprint([m for m in sys.modules if m.startswith('oldman')])\n"
    )
    assert result.stdout == "['oldman_sanic', 'oldman_sanic._startup']\n"
