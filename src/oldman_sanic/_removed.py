"""Names of what oldman-server does not have, for code that only imports them
(sanic-ext does), and the reasons given to code that uses it."""

from collections.abc import Callable
from datetime import datetime
from enum import StrEnum, auto
from typing import NamedTuple

PROXY = "put a proxy such as nginx in front of it"
TLS = f"oldman-server does not serve TLS: {PROXY}"

ATTRIBUTES = {
    "certloader_class": TLS,
    "inspector": "oldman-server has no inspector",
    "make_coffee": "oldman-server has no startup banner",
    "motd": "oldman-server has no startup banner",
    "repl_ctx": "oldman-server has no interactive shell",
}

# Settings of Sanic's, with its defaults, for code that reads them.
SETTINGS = {
    "AUTO_EXTEND": True,
    "INSPECTOR": False,
    "INSPECTOR_API_KEY": "",
    "INSPECTOR_HOST": "localhost",
    "INSPECTOR_PORT": 6457,
    "LOCALHOST": "localhost",
    "MOTD": True,
    "MOTD_DISPLAY": {},
}


class FutureCommand(NamedTuple):
    """A function of app.command()."""

    name: str
    func: Callable


class Inspector:
    @classmethod
    def _make_safe(cls, value):
        """`value` with dates as text: sanic-ext's health page uses it."""
        if isinstance(value, dict):
            return {key: cls._make_safe(each) for key, each in value.items()}
        return value.isoformat() if isinstance(value, datetime) else value


class LocalCertCreator(StrEnum):
    AUTO = auto()
    TRUSTME = auto()
    MKCERT = auto()
