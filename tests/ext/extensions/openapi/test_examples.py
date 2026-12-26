from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Optional
from uuid import UUID

import pytest

from attrs import define
from msgspec import Struct
from pydantic import BaseModel
from sanic import Sanic, empty

from sanic_ext import openapi
from sanic_ext.extensions.openapi.definitions import (
    Component,
    Example,
    MediaType,
    Parameter,
    RequestBody,
    Response,
)
from sanic_ext.extensions.openapi.types import Integer

from .utils import get_path


EXAMPLES = {
    "one": Example({"n": 1}, summary="One"),
    "many": {"value": {"n": 9}},
    "file": Example.external("https://example.com/n.json"),
}
EXPECTED = {
    "one": {"summary": "One", "value": {"n": 1}},
    "many": {"value": {"n": 9}},
    "file": {"externalValue": "https://example.com/n.json"},
}


FILTER = {"application/json": {"id": [int]}}


def test_parameters(app: Sanic):
    @app.get("/")
    @openapi.parameter("n", int, example=3)
    @openapi.definition(
        parameter=[
            Parameter("ids", [int], style="form", explode=False),
            Parameter("m", int, examples={"some": Example(3)}),
        ]
    )
    @openapi.parameter("filter", content=FILTER, required=True)
    @openapi.parameter(
        parameter=Parameter("other", content=FILTER, required=True)
    )
    async def handler(_): ...

    parameters = {
        parameter.pop("name"): parameter
        for parameter in get_path(app, "/")["parameters"]
    }
    integer = {"type": "integer", "format": "int32"}
    assert parameters["n"] == {"in": "query", "schema": integer, "example": 3}
    assert parameters["m"]["examples"] == {"some": {"value": 3}}
    assert parameters["ids"]["style"] == "form"
    assert parameters["ids"]["explode"] is False
    assert parameters["filter"] == {
        "in": "query",
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "properties": {"id": {"type": "array", "items": integer}},
                }
            }
        },
    }
    assert parameters["other"] == parameters["filter"]


def test_bodies_and_responses(app: Sanic):
    content = {"application/json": {"schema": {"n": int}, "examples": EXAMPLES}}
    headers = {"x-total": {"schema": {"type": "integer"}}}
    links = {"next": {"operationId": "get~next"}}

    @app.post("/")
    @openapi.body(content)
    @openapi.response(200, content, "Fine", headers=headers, links=links)
    async def one(_): ...

    @app.put("/")
    @openapi.definition(
        body=RequestBody(content),
        response=Response(content, 200, "Fine", headers=headers, links=links),
    )
    async def two(_): ...

    @app.patch("/")
    @openapi.body(
        {"application/json": MediaType({"n": int}, examples=EXAMPLES)}
    )
    @openapi.response(
        response=Response(content, 200, "Fine", headers=headers, links=links)
    )
    async def three(_): ...

    for method in ("post", "put", "patch"):
        operation = get_path(app, "/", method)
        body = operation["requestBody"]["content"]["application/json"]
        assert body["examples"] == EXPECTED
        response = operation["responses"]["200"]
        assert response["description"] == "Fine"
        assert response["headers"] == headers
        assert response["links"] == links
        assert response["content"]["application/json"]["examples"] == EXPECTED


class Color(Enum):
    RED = "red"


@dataclass
class Point:
    n: int


@pytest.mark.parametrize("schema", (Point, list[Point], Component(Point)))
def test_of_a_class(app: Sanic, schema):
    content = {"application/json": {"schema": schema, "examples": EXAMPLES}}

    @app.post("/")
    @openapi.body(content)
    @openapi.response(200, content)
    async def handler(_): ...

    @app.put("/")
    @openapi.body(
        {"application/json": MediaType(schema, examples=EXAMPLES)},
        validate=schema is Point,
    )
    async def validated(_, body=None):
        return empty()

    assert app.test_client.put("/", json={"n": 1})[1].status == 204
    expected = get_path(app, "/", "post")["requestBody"]["content"]
    assert expected["application/json"]["schema"]
    assert expected["application/json"]["examples"] == EXPECTED
    responses = get_path(app, "/", "post")["responses"]
    assert responses["200"]["content"] == expected
    assert get_path(app, "/", "put")["requestBody"]["content"] == expected


@dataclass
class Point:
    n: int
    when: date = date(2026, 1, 2)


@define
class AttrsPoint:
    n: int


class StructPoint(Struct):
    n: int


class ModelPoint(BaseModel):
    n: int


@pytest.mark.parametrize(
    "value,expected",
    (
        (Point(1), {"n": 1, "when": "2026-01-02"}),
        (AttrsPoint(1), {"n": 1}),
        (StructPoint(1), {"n": 1}),
        (ModelPoint(n=1), {"n": 1}),
        ([ModelPoint(n=1)], [{"n": 1}]),
        ({"a"}, ["a"]),
        ((1, 2), [1, 2]),
        (date(2026, 1, 2), "2026-01-02"),
        (Color.RED, "red"),
        (UUID(int=1), "00000000-0000-0000-0000-000000000001"),
        (Decimal("1.5"), 1.5),
        (b"text", "text"),
        (Path("/tmp"), "/tmp"),
    ),
)
def test_examples_that_are_objects(app: Sanic, value, expected):
    """None of them may cost the document."""

    @app.get("/")
    @openapi.parameter("one", str, example=value)
    @openapi.response(200, {"application/json": {"schema": str, "example": value}})
    async def handler(_): ...

    operation = get_path(app, "/")
    assert operation["parameters"][0]["example"] == expected
    content = operation["responses"]["200"]["content"]["application/json"]
    assert content["example"] == expected


@pytest.mark.parametrize(
    "header",
    (int, {"schema": int}, Integer(), Optional[int], {"schema": Optional[int]}),
)
@pytest.mark.parametrize("as_object", (False, True))
def test_headers_with_a_type(app: Sanic, header, as_object):
    content = {"application/json": str}
    if as_object:
        described = openapi.definition(
            response=Response(content, 200, headers={"x-total": header})
        )
    else:
        described = openapi.response(200, content, headers={"x-total": header})

    @app.get("/")
    @described
    async def handler(_): ...

    headers = get_path(app, "/")["responses"]["200"]["headers"]
    schema = headers["x-total"]["schema"]
    schema.pop("nullable", None)
    assert schema == {"type": "integer", "format": "int32"}


def test_warning_with_a_body_that_has_types(caplog):
    """The message is the reason to write the description as text."""
    openapi.body(Integer(example=date(2026, 1, 2)), validate=True)
    assert "2026-01-02" in caplog.text
