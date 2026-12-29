"""Names of what oldman-server does not have, for code that only imports them
(sanic-ext does), and the reasons given to code that uses it."""

from collections.abc import Callable
from datetime import datetime
from enum import StrEnum, auto
from typing import NamedTuple

from oldman_server.helpers import _default

PROXY = "put a proxy such as nginx in front of it"
TLS = f"oldman-server does not serve TLS: {PROXY}"

ATTRIBUTES = {
    "certloader_class": TLS,
    "inspector": "oldman-server has no inspector",
    "make_coffee": "oldman-server has no startup banner",
    "motd": "oldman-server has no startup banner",
    "repl_ctx": "oldman-server has no interactive shell",
}


class LocalCertCreator(StrEnum):
    AUTO = auto()
    TRUSTME = auto()
    MKCERT = auto()


# Settings of Sanic's, with its defaults, for code that reads them.
SETTINGS = {
    "AUTO_EXTEND": True,
    "INSPECTOR": False,
    "INSPECTOR_API_KEY": "",
    "INSPECTOR_HOST": "localhost",
    "INSPECTOR_PORT": 6457,
    "INSPECTOR_TLS_CERT": _default,
    "INSPECTOR_TLS_KEY": _default,
    "LOCAL_CERT_CREATOR": LocalCertCreator.AUTO,
    "LOCAL_TLS_CERT": _default,
    "LOCAL_TLS_KEY": _default,
    "LOCALHOST": "localhost",
    "MOTD": True,
    "MOTD_DISPLAY": {},
    "TLS_CERT_PASSWORD": "",
    # oldman-server's, which keeps the empty fields of a form by default.
    "FORM_KEEP_BLANK_VALUES": False,
    # Of this package's own: Sanic.signalize() in _app.py.
    "WEBSOCKET_EXCEPTION_HANDLERS": False,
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
