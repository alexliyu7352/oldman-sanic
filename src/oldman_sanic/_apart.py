"""Settings of oldman-server's under names that an application, or an extension
(sanic-ext and sanic-cors: CORS_*), has for its own. They are the application's
here; the server's come from OLDMAN_SERVER_* variables only. So where
oldman-server reads one of them from the application's configuration, it reads
its own; or not at all, and what it does with it is done here."""

import oldman_server
from oldman_server import app, cors
from oldman_server.headers import trusted_networks, trusted_peer, trusted_sources
from oldman_server.mixins import startup
from oldman_server.request import Request
from oldman_server.request import types as request_types

from oldman_sanic._environment import OURS

NAMES = {
    name
    for name in oldman_server.config.DEFAULT_CONFIG
    if name.startswith("CORS_") or name in ("PRELOAD", "TRUSTED_PROXIES")
}
# Those that oldman-server takes to be there. (Not CORS_*: extensions ask with
# hasattr() whether the application has set them.)
EXPECTED = {"PRELOAD", "TRUSTED_PROXIES"}

# oldman-server's own values, of all its settings.
_server = oldman_server.Config(None, OURS)
_cors_settings, _preload = cors._settings, startup._preload
_server_forwarded = Request.forwarded.fget


def read(converters=None) -> None:
    """The variables, as they are when an application is created."""
    _server.update(oldman_server.Config(None, OURS, converters=converters))


def preload() -> None:
    """What oldman-server's prepare() does with PRELOAD."""
    if _server.PRELOAD:
        _preload(_server.PRELOAD)


def check() -> None:
    """What its start does with TRUSTED_PROXIES: a malformed entry fails."""
    if _server.TRUSTED_PROXIES is not None:
        trusted_networks(trusted_sources(_server.TRUSTED_PROXIES))


def _forwarded(request):
    if request.parsed_forwarded is None:
        trusted = _server.TRUSTED_PROXIES
        if trusted is not None and not trusted_peer(request.conn_info, trusted):
            request.parsed_forwarded = {}
    return _server_forwarded(request)


cors._settings = lambda config: _cors_settings(_server)
startup._preload = lambda libraries: None
app.trusted_sources = lambda trusted: ()
request_types.trusted_peer = lambda connection, trusted: True
Request.forwarded = property(_forwarded, doc=Request.forwarded.__doc__)
