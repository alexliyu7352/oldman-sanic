"""What is done once, before the first of Sanic's modules is there. It is the
body of a module for the import system to see to that: whichever threads ask
for it, and once more if it failed."""

import logging
from functools import wraps

from oldman_sanic import _environment

_environment.before_import()

# The loggers that the program has got already, under oldman-server's names:
# its modules then hold the same ones, not others that take their place.
known = logging.Logger.manager.loggerDict
for name, logger in [*known.items()]:
    if name.startswith("sanic.") and isinstance(logger, logging.Logger):
        known.setdefault(name.replace("sanic.", "oldman_server.", 1), logger)

import oldman_server  # noqa: E402, F401 - waits for a thread that imports it
from oldman_sanic import _json, _logs  # noqa: E402
from oldman_server.exceptions import OldmanServerException  # noqa: E402
from oldman_server.native import cpus  # noqa: E402
from oldman_server.request import Request  # noqa: E402
from oldman_server.response import BaseHTTPResponse  # noqa: E402
from oldman_server.worker.manager import WorkerManager  # noqa: E402
from oldman_server.worker.process import Worker  # noqa: E402


def with_stream_id(init):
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
        init(self, url_bytes, headers, version, method, transport, app, head, **kwargs)

    return __init__


_logs.rename()
Request.__init__ = with_stream_id(Request.__init__)
BaseHTTPResponse._dumps = _json.dumps
Request._loads = _json.loads
# Some applications act in one worker only, by its name.
Worker.WORKER_PREFIX = "Sanic"
cpus._WORKER_PREFIX = "Sanic-Server-"  # by which a worker knows its number
WorkerManager.MAIN_NAME = "Sanic-Main"
# In an answer or a report that names the class of an error. (__qualname__ is
# what pickle looks for.)
OldmanServerException.__name__ = "SanicException"
