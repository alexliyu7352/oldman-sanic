"""JSON as Sanic's ujson takes and reads it, at oldman-server's speed for what
orjson takes as well."""

import re
from functools import partial

import orjson
import ujson
from oldman_server import response
from oldman_server.helpers import json_dumps
from oldman_server.response import BaseHTTPResponse

ujson_dumps = partial(ujson.dumps, escape_forward_slashes=False)

# orjson reads an integer beyond 64 bits as a float.
_long_number = re.compile(rb"\d{19}").search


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
    if not dumps and BaseHTTPResponse._dumps is json_dumps:
        if not kwargs:
            try:
                return response.json(body, status, headers, content_type)
            except TypeError:
                pass  # a namedtuple, a longer integer, an object's __json__()
        dumps = ujson_dumps
    return response.json(body, status, headers, content_type, dumps, **kwargs)


def loads(data):
    if isinstance(data, str):
        data = data.encode()
    if _long_number(data):
        return ujson.loads(data)
    try:
        return orjson.loads(data)
    except orjson.JSONDecodeError:
        return ujson.loads(data)  # NaN, a lone surrogate
