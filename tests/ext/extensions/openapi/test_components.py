from uuid import UUID

import pytest

from sanic import Sanic

from sanic_ext import openapi
from sanic_ext.extensions.openapi.definitions import Parameter, Response
from sanic_ext.extensions.openapi.types import String

from .utils import get_spec


@pytest.mark.parametrize(
    "obj,field,expected",
    (
        (
            {"type": "string", "format": "uuid"},
            "schemas",
            {"type": "string", "format": "uuid"},
        ),
        (
            {"id": UUID},
            "schemas",
            {
                "type": "object",
                "properties": {"id": {"type": "string", "format": "uuid"}},
            },
        ),
        (String(maxLength=3), "schemas", {"type": "string", "maxLength": 3}),
        (
            Parameter("limit", {"type": "integer"}),
            "parameters",
            {"name": "limit", "in": "query", "schema": {"type": "integer"}},
        ),
        (
            Response(description="Not there"),
            "responses",
            {"description": "Not there"},
        ),
    ),
)
def test_a_component_that_is_not_a_class(app: Sanic, obj, field, expected):
    openapi.component(obj, name="it", field=field)

    assert get_spec(app)["components"] == {field: {"it": expected}}
