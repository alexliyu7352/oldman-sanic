"""Environment variables under Sanic's names."""

import os

OURS, SANICS = "OLDMAN_SERVER_", "SANIC_"

# Read while oldman-server is imported, or outside the configuration. (The
# settings are the Config's, by its own prefix: _app.Config.)
_EARLY = ("IGNORE_PRODUCTION_WARNING", "LOG_EXTRA", "NO_COLOR")
# Set in a worker process, for the application to read.
_WORKER = ("WORKER_IDENTIFIER", "WORKER_NAME", "WORKER_PROCESS")


def before_import() -> None:
    for name in _EARLY:
        if SANICS + name in os.environ:
            os.environ.setdefault(OURS + name, os.environ[SANICS + name])
    in_worker()


def in_worker() -> None:
    if OURS + "WORKER_NAME" in os.environ:
        for name in _WORKER:
            if OURS + name in os.environ:
                os.environ[SANICS + name] = os.environ[OURS + name]
