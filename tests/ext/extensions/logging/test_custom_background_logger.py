import io
import logging
import multiprocessing
import pickle
import re
import sys

from logging.handlers import RotatingFileHandler
from queue import Queue
from unittest.mock import Mock, patch

import pytest

from oldman_server.logging.formatter import AutoFormatter
from sanic import Sanic

from sanic_ext.extensions.logging.logger import (
    Logger,
    SanicQueueHandler,
    pack,
    pack_loggers,
    remove_server_logging,
    setup_server_logging,
    unpack,
)


@pytest.fixture(autouse=True)
def start_method():
    """The one that the server sets before the listeners"""
    before = multiprocessing.get_start_method()
    multiprocessing.set_start_method("spawn", force=True)
    yield
    multiprocessing.set_start_method(before, force=True)


def test_defult_config(app: Sanic):
    assert hasattr(app.config, "LOGGERS")


def test_custom_background_logger(app: Sanic):
    assert Logger.LOGGERS == []
    Logger.prepare(app)
    assert hasattr(app.shared_ctx, "logger_queue")
    assert Logger.LOGGERS == app.config.LOGGERS
    assert "sanic.root" in Logger.LOGGERS

    logger = Logger()
    assert (
        len(logger.loggers) == len(Logger.LOGGERS) == len(app.config.LOGGERS)
    )


class Kept(logging.Handler):
    """Not one that writes to the output or to a file."""

    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record.getMessage())


def _loggers(app, **handlers):
    """A logger for each keyword, that has these handlers"""
    app.config.LOGGERS = [f"tests.{name}" for name in handlers]
    for name, value in handlers.items():
        logger = logging.getLogger(f"tests.{name}")
        logger.setLevel("INFO")
        logger.propagate = False
        logger.handlers = value
        yield logger


def _in_the_other_process(queue, config):
    """What the logger does there, until the queue is empty"""
    before = AutoFormatter.IDENT, AutoFormatter.LOG_EXTRA
    logger = Logger()
    logger.run = False
    with patch("sanic_ext.extensions.logging.logger.signal_func"):
        logger(queue, config, AutoFormatter.LOG_EXTRA)
    AutoFormatter.IDENT, AutoFormatter.LOG_EXTRA = before


def _file(path, level=0, **kwargs):
    handler = RotatingFileHandler(path, **kwargs)
    handler.setLevel(level)
    handler.setFormatter(AutoFormatter("%(ident)s %(name)s %(message)s"))
    return handler


@pytest.mark.parametrize("mode", ("a", "w"))
async def test_records_from_a_worker_to_a_file(app: Sanic, tmp_path, mode):
    shared = _file(tmp_path / "all", mode=mode, maxBytes=200, backupCount=1)
    errors = _file(tmp_path / "errors", logging.ERROR)
    kept = Kept()
    one, two = _loggers(app, one=[shared, kept], two=[shared, errors])
    app.shared_ctx.logger_queue = queue = Queue()
    config = pack_loggers(app.config.LOGGERS)
    one.info("before the start")

    await setup_server_logging(app)
    one.info("from %s", "one")
    logging.getLogger("tests.one.child").info("from a child")
    two.error("from two")
    assert kept.records == ["before the start", "from one", "from a child"]
    assert "from one" not in (tmp_path / "all").read_text()

    await remove_server_logging(app)
    assert one.handlers == [shared, kept]
    assert two.handlers == [shared, errors]

    _in_the_other_process(queue, config)
    ident = AutoFormatter.IDENT
    assert (tmp_path / "all").read_text().splitlines() == [
        f"{ident} tests.one before the start",
        f"{ident} tests.one from one",
        f"{ident} tests.one.child from a child",
        f"{ident} tests.two from two",
    ]
    assert (tmp_path / "errors").read_text() == f"{ident} tests.two from two\n"


@pytest.mark.parametrize("problem", ("full", "gone", "record"))
async def test_records_that_the_queue_does_not_take(
    app: Sanic, tmp_path, problem, monkeypatch, caplog
):
    monkeypatch.setattr(SanicQueueHandler, "warned", False)
    (one,) = _loggers(app, one=[_file(tmp_path / "all")])
    app.shared_ctx.logger_queue = queue = Queue(maxsize=1)
    if problem == "gone":
        queue.put_nowait = Mock(side_effect=BrokenPipeError)
    elif problem == "record":
        queue.put_nowait = pickle.dumps
    await setup_server_logging(app)

    one.info("one")
    for name in ("two", "three"):
        one.info(name, extra={"value": lambda: ...})
    await remove_server_logging(app)

    written = (tmp_path / "all").read_text()
    here = ["one", "two", "three"][problem != "gone" :]
    assert re.findall(r"tests.one (\w+)", written) == here
    assert caplog.text.count("is full") == (problem == "full")


async def test_no_background_logger_in_a_single_process(app: Sanic, caplog):
    kept = Kept()
    (one,) = _loggers(app, one=[kept])

    await setup_server_logging(app)
    await remove_server_logging(app)

    assert one.handlers == [kept]
    assert "LOGGING has no effect" in caplog.text


@pytest.mark.parametrize(
    "handler,packed",
    (
        (logging.StreamHandler(sys.stdout), True),
        (logging.StreamHandler(sys.stderr), True),
        (logging.StreamHandler(io.StringIO()), False),
        (logging.NullHandler(), False),
        (Kept(), False),
    ),
)
def test_handlers_for_the_other_process(handler, packed):
    data = pack(handler)

    assert (data is not None) is packed
    if packed:
        copy = unpack(data)
        assert copy.stream is handler.stream
        assert copy.level == handler.level


def test_a_handler_that_cannot_be_pickled(tmp_path):
    handler = _file(tmp_path / "all")
    assert pack(handler)
    handler.addFilter(lambda record: True)
    assert pack(handler) is None
