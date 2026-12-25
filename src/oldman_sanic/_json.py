"""JSON as Sanic's ujson writes and reads it, at the speed of orjson for what
that takes as well."""

from functools import partial

import orjson
import ujson
from oldman_server.helpers import json_default
from oldman_server.response import BaseHTTPResponse, JSONResponse, convenience

ujson_dumps = partial(ujson.dumps, escape_forward_slashes=False)

# orjson would write every field of a dataclass; ujson asks its __json__() or
# toDict(). (Of an Enum with one of these orjson writes the value, which no
# option prevents: README.md.) Keys other than strings are left to ujson, which
# writes a date or an Enum among them in another way.
_OPTIONS = orjson.OPT_PASSTHROUGH_DATACLASS


def dumps(obj, **kwargs) -> str | bytes:
    """The encoder of every JSON response. Keyword arguments (`indent=`) are
    those of ujson."""
    if not kwargs:
        try:
            return orjson.dumps(obj, json_default, _OPTIONS)
        except TypeError:
            pass  # a namedtuple, a longer integer, a __json__(), {1: 2}
    return ujson_dumps(obj, **kwargs)


def json(
    body,
    status=200,
    headers=None,
    content_type="application/json",
    dumps=None,
    **kwargs,
):
    """A response with `body` as JSON. Keyword arguments (`indent=`) are
    those of ujson, or of `dumps`."""
    native = convenience.native_json  # there with the native host
    if (
        native is None
        or headers
        or dumps
        or kwargs
        or BaseHTTPResponse._dumps is not _dumps
    ):
        return JSONResponse(body, status, headers, content_type, dumps, **kwargs)
    encoded = _dumps(body)
    if isinstance(encoded, str):
        encoded = encoded.encode()
    response = native(body, encoded, status, content_type)
    response._use_dumps = _dumps  # for update() and the like
    return response


_dumps = dumps  # json() has a parameter of that name

# Any digit to "0": then a run of digits is found by a plain search, at a
# fraction of what a regular expression takes.
_DIGITS = bytes(ord("0") if 48 <= each <= 57 else each for each in range(256))


def loads(data):
    if isinstance(data, str):
        data = data.encode()
    # orjson reads an integer beyond 64 bits as a float.
    if b"0" * 19 in data.translate(_DIGITS):
        return ujson.loads(data)
    try:
        return orjson.loads(data)
    except orjson.JSONDecodeError:
        return ujson.loads(data)  # NaN, a lone surrogate
