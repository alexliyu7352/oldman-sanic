from __future__ import annotations

import logging
import pickle
import sys

from logging import FileHandler, Handler, LogRecord, StreamHandler
from logging.handlers import QueueHandler
from queue import Empty, Full
from signal import SIGINT, SIGTERM
from signal import signal as signal_func
from time import monotonic
from typing import Any, Optional

from oldman_server.logging.formatter import AutoFormatter
from oldman_server.worker.state import start_shared_state
from sanic import Sanic
from sanic.log import logger as root_logger

from sanic_ext.config import PRIORITY


async def prepare_logger(app: Sanic, *_):
    Logger.prepare(app)


async def setup_logger(app: Sanic, *_):
    app.manager.manage(
        "Logger",
        Logger(),
        {
            "queue": app.shared_ctx.logger_queue,
            # Not "config", which app.m.restart() replaces
            "loggers": pack_loggers(app.config.LOGGERS),
            "log_extra": AutoFormatter.LOG_EXTRA,
        },
        transient=True,
    )


def pack(handler: Handler) -> Optional[bytes]:
    """The handler for another process, or None if it has to stay in this one:
    it does not write to the output or a file, or cannot be pickled."""
    state = {key: value for key, value in vars(handler).items() if key != "lock"}
    stream = state.pop("stream", None)
    if isinstance(handler, FileHandler):
        output = None  # it opens the file for its first record,
        state["mode"] = "a"  # which is not the first of the file
    elif isinstance(handler, StreamHandler) and stream is sys.stdout:
        output = "stdout"
    elif isinstance(handler, StreamHandler) and stream is sys.stderr:
        output = "stderr"
    else:
        return None
    try:
        return pickle.dumps((type(handler), state, output))
    except Exception:
        return None


def unpack(data: bytes) -> Handler:
    kind, state, output = pickle.loads(data)
    handler = kind.__new__(kind)
    vars(handler).update(state)
    handler.stream = getattr(sys, output) if output else None
    handler.createLock()
    return handler


def pack_loggers(names: list[str]) -> dict[str, list[tuple[int, bytes]]]:
    """The handlers of each logger, with a number: loggers can share one."""
    return {
        name: [
            (id(handler), data)
            for handler in logging.getLogger(name).handlers
            if (data := pack(handler))
        ]
        for name in names
    }


def handle(record: LogRecord, handlers: list[Handler]) -> None:
    for handler in handlers:
        if record.levelno >= handler.level:
            handler.handle(record)


class SanicQueueHandler(QueueHandler):
    """Has the handlers of a logger do their work in the other process."""

    warned = False

    def __init__(self, queue, name: str = "", handlers: Any = ()):
        super().__init__(queue)
        self.logger_name = name
        self.handlers = handlers

    def emit(self, record: LogRecord) -> None:
        try:
            self.enqueue(
                (self.logger_name, AutoFormatter.IDENT, self.prepare(record))
            )
        except Exception as e:
            # The queue is full, or cannot have this record, or is gone
            handle(record, self.handlers)
            if isinstance(e, Full) and not SanicQueueHandler.warned:
                SanicQueueHandler.warned = True
                root_logger.warning(
                    "Background logger is full. Emitting log in process."
                )


async def setup_server_logging(app: Sanic):
    app.ctx._logger_handlers = {}
    if not hasattr(app.shared_ctx, "logger_queue"):
        root_logger.warning(
            "There is no background logger in a single process: LOGGING has "
            "no effect."
        )
        return

    for name in app.config.LOGGERS:
        logger = logging.getLogger(name)
        if any(isinstance(h, SanicQueueHandler) for h in logger.handlers):
            continue
        handlers = logger.handlers[:]
        away = [handler for handler in handlers if pack(handler)]
        app.ctx._logger_handlers[logger] = handlers
        logger.handlers = [
            SanicQueueHandler(app.shared_ctx.logger_queue, name, away),
            *(handler for handler in handlers if handler not in away),
        ]


async def remove_server_logging(app: Sanic):
    """The other process stops as well: the last records are for this one."""
    for logger, handlers in app.ctx._logger_handlers.items():
        logger.handlers = handlers


class Logger:
    LOGGERS: list[str] = []

    def __init__(self):
        self.run = True
        self.loggers: dict[str, list[Handler]] = {
            name: [] for name in self.LOGGERS
        }

    def __call__(self, queue, loggers, log_extra) -> None:
        signal_func(SIGINT, self.stop)
        signal_func(SIGTERM, self.stop)

        AutoFormatter.LOG_EXTRA = log_extra
        handlers: dict[int, Handler] = {}
        for name, packed in loggers.items():
            for number, data in packed:
                if number not in handlers:
                    handlers[number] = unpack(data)
            self.loggers[name] = [handlers[number] for number, _ in packed]

        while self.run:
            self.read(queue, 0.05)
        # What the workers have logged until they stopped. After a restart they
        # go on, and another process reads as well.
        end = monotonic() + 10
        while self.read(queue, 0.5) and monotonic() < end:
            ...

    def read(self, queue, timeout: float) -> bool:
        try:
            name, ident, record = queue.get(timeout=timeout)
        except Empty:
            return False
        except (EOFError, OSError):
            # The process that has the queue is gone: everything is stopping
            self.run = False
            return False
        AutoFormatter.IDENT = ident  # the worker's
        handle(record, self.loggers[name])
        return True

    def stop(self, *_):
        self.run = False

    @classmethod
    def update_cls_loggers(cls, logger_names: list[str]):
        cls.LOGGERS = logger_names

    @classmethod
    def prepare(cls, app: Sanic):
        app.shared_ctx.logger_queue = start_shared_state().Queue(
            maxsize=app.config.LOGGING_QUEUE_MAX_SIZE
        )
        cls.update_cls_loggers(app.config.LOGGERS)

    @classmethod
    def setup(cls, app: Sanic):
        app.main_process_start(prepare_logger)
        app.main_process_ready(setup_logger)
        app.before_server_start(setup_server_logging)
        # Before the listeners of the application: these run in reverse order
        app.before_server_stop(remove_server_logging, priority=PRIORITY)
