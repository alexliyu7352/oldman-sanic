from dataclasses import dataclass, field, make_dataclass
from typing import Optional
from uuid import UUID

import pytest

from attrs import define
from sanic import Sanic

from sanic_ext import openapi
from sanic_ext.extensions.openapi.definitions import (
    Parameter,
    RequestBody,
    Response,
)
from sanic_ext.extensions.openapi.types import String

from .utils import get_spec


UUID_CONTENT = {
    "application/json": {"schema": {"type": "string", "format": "uuid"}}
}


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
        (
            Response({"application/json": UUID}, 404, "Not there"),
            "responses",
            {"description": "Not there", "content": UUID_CONTENT},
        ),
        (
            {
                "description": "Not there",
                "content": {"application/json": {"schema": UUID}},
            },
            "responses",
            {"description": "Not there", "content": UUID_CONTENT},
        ),
        (
            RequestBody({"application/json": UUID}, required=True),
            "requestBodies",
            {"content": UUID_CONTENT, "required": True},
        ),
        (
            Parameter("limit"),
            "parameters",
            {"name": "limit", "in": "query", "schema": {"type": "string"}},
        ),
    ),
)
def test_a_component_that_is_not_a_class(app: Sanic, obj, field, expected):
    openapi.component(obj, name="it", field=field)

    assert get_spec(app)["components"] == {field: {"it": expected}}


@dataclass
class Place:
    x: int


@define
class Tag:
    name: str


@dataclass
class Person:
    name: str
    home: Place
    work: Optional[Place]
    seen: list[Place]
    named: dict[str, Place]
    tag: Tag
    born: Place = field(metadata={"openapi": {"description": "Where"}})


def test_components_in_a_component(app: Sanic):
    openapi.component(Place)
    openapi.component(Person)

    @app.post("/")
    @openapi.body({"application/json": Person})
    @openapi.response(200, {"application/json": list[Place]})
    async def handler(_): ...

    spec = get_spec(app)
    place = {"$ref": "#/components/schemas/Place"}
    schemas = spec["components"]["schemas"]
    assert set(schemas) == {"Place", "Person"}
    assert schemas["Place"]["properties"]["x"]["type"] == "integer"
    properties = schemas["Person"]["properties"]
    assert properties["home"] == place
    assert properties["work"] == {
        "allOf": [place],
        "nullable": True,
        "title": "Work",
    }
    assert properties["seen"]["items"] == place
    assert properties["named"]["additionalProperties"] == place
    assert properties["tag"]["properties"]["name"]["type"] == "string"
    assert properties["born"] == {
        "allOf": [place],
        "description": "Where",
        "title": "Born",
    }

    operation = spec["paths"]["/"]["post"]
    assert operation["requestBody"]["content"]["application/json"] == {
        "schema": {"$ref": "#/components/schemas/Person"}
    }
    assert operation["responses"]["200"]["content"]["application/json"] == {
        "schema": {"type": "array", "items": place}
    }


def test_two_classes_with_the_name_of_a_component(app: Sanic):
    other = make_dataclass("Place", [("street", str)])
    openapi.component(Place)
    openapi.component(other)

    @app.post("/")
    @openapi.body({"application/json": other})
    async def handler(_): ...

    body = get_spec(app)["paths"]["/"]["post"]["requestBody"]
    schema = body["content"]["application/json"]["schema"]
    assert list(schema["properties"]) == ["street"]


def test_components_of_types_that_python_has(app: Sanic):
    """An email address is a text, but a text is no email address."""
    openapi.component(str, name="Email")
    openapi.component(str, name="Phone")
    openapi.component(int, name="Age")

    @app.post("/<number:int>")
    @openapi.body({"application/json": {"name": str}})
    async def handler(_, number: int): ...

    spec = get_spec(app)
    integer = {"type": "integer", "format": "int32"}
    assert spec["components"]["schemas"] == {
        "Email": {"type": "string"},
        "Phone": {"type": "string"},
        "Age": integer,
    }
    operation = spec["paths"]["/{number}"]["post"]
    assert operation["parameters"][0]["schema"] == integer
    schema = operation["requestBody"]["content"]["application/json"]["schema"]
    assert schema["properties"]["name"] == {"type": "string"}


def test_component_in_a_field_with_a_schema(app: Sanic):
    """allOf, as pydantic before 2.9 writes it for a field with a description,
    or the application itself."""
    first = [{"$ref": "#/$defs/Place"}]

    @dataclass
    class Trip:
        start: Place = field(
            metadata={"openapi": {"allOf": first, "description": "From"}}
        )
        end: Place = field(
            metadata={"openapi": {"allOf": [{"minProperties": 1}]}}
        )

    openapi.component(Place)

    @app.post("/")
    @openapi.body({"application/json": Trip})
    async def handler(_): ...

    body = get_spec(app)["paths"]["/"]["post"]["requestBody"]
    properties = body["content"]["application/json"]["schema"]["properties"]
    place = {"$ref": "#/components/schemas/Place"}
    assert properties["start"]["allOf"] == [place]
    assert properties["start"]["description"] == "From"
    assert properties["end"]["allOf"] == [place, {"minProperties": 1}]


def test_a_class_that_is_a_component_of_another_kind(app: Sanic):
    """It is not what a schema can refer to."""
    openapi.component(Place, name="it", field="responses")

    @app.get("/")
    @openapi.parameter("home", Place)
    async def handler(_): ...

    parameter = get_spec(app)["paths"]["/"]["get"]["parameters"][0]
    assert "$ref" not in parameter["schema"]
    assert list(parameter["schema"]["properties"]) == ["x"]
