"""oldman-server's loggers under Sanic's names, for the logging configuration
that an application has already."""

import copy
import logging

from oldman_server.log import LOGGING_CONFIG_DEFAULTS

OURS, SANICS = "oldman_server.", "sanic."


def _defaults() -> dict:
    config = copy.deepcopy(LOGGING_CONFIG_DEFAULTS)
    config["loggers"] = {
        name.replace(OURS, SANICS): {
            key: value.replace(OURS, SANICS) if key == "qualname" else value
            for key, value in logger.items()
        }
        for name, logger in config["loggers"].items()
    }
    return config


DEFAULTS = _defaults()


def rename() -> None:
    """The logger objects themselves: oldman-server's modules hold them."""
    manager = logging.Logger.manager
    known = manager.loggerDict
    for name in [name for name in known if name.startswith(OURS)]:
        logger = known.pop(name)
        if not isinstance(logger, logging.Logger):
            continue  # a placeholder: there is no such logger
        logger.name = name.replace(OURS, SANICS)
        early = known.get(logger.name)
        if early is not logger and isinstance(early, logging.Logger):
            # The program imported oldman-server first (else: _prepare).
            logger.handlers[:] = early.handlers
            logger.filters[:] = early.filters
            logger.setLevel(early.level)
            logger.propagate = early.propagate
            logger.disabled = early.disabled
            # One logger with two objects, for the program's modules hold this
            # one, and oldman-server's the other. (Only the other one can be
            # pickled: it is what getLogger() gives.)
            early.__dict__ = logger.__dict__
        known[logger.name] = logger
        # As getLogger() does for a new one: above the program's loggers of a
        # longer name, and below the logger "sanic", now or once the program
        # asks for it.
        if isinstance(early, logging.PlaceHolder):
            manager._fixupChildren(early, logger)
        manager._fixupParents(logger)
    # Asked for later, this one would take them back.
    if isinstance(known.get(OURS[:-1]), logging.PlaceHolder):
        del known[OURS[:-1]]
