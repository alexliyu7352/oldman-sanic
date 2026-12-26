from dataclasses import dataclass

import pytest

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
