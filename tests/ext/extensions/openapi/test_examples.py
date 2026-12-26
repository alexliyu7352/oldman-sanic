from sanic import Sanic

from sanic_ext import openapi
from sanic_ext.extensions.openapi.definitions import (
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
