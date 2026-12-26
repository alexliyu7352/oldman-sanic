import logging

from dataclasses import dataclass

import pytest

from msgspec import Struct
from pydantic import BaseModel
from sanic import Request, Sanic
from sanic.response import json, text

from sanic_ext import openapi
from sanic_ext.extensions.openapi.definitions import MediaType, RequestBody

from .utils import get_spec


@dataclass
class UserProfile:
    name: str
    age: int
    email: str


def test_body(app: Sanic):
    @app.route("/test0")
    async def handler0(request: Request):
        """
        openapi:
        ---
        summary: Updates a pet in the store with form data
        description: some description
        operationId: someId
        requestBody:
          description: user to add to the system
          required: true
          content:
            application/json:
              schema:
                type: object
                required:
                  - name
                  - age
                  - email
                properties:
                  name:
                    type: string
                  email:
                    type: string
                  age:
                    type: integer
                    format: int32
                    minimum: 0
        """
        return text("ok")

    @app.route("/test1")
    @openapi.body({"application/json": UserProfile})
    async def handler1(request: Request):
        return text("ok")

    @app.route("/test2")
    @openapi.body(RequestBody({"application/json": UserProfile}))
    async def handler2(request: Request):
        return text("ok")

    @app.route("/test3")
    @openapi.body(RequestBody(UserProfile))
    async def handler3(request: Request):
        return text("ok")

    @app.route("/test4")
    @openapi.body(UserProfile)
    async def handler4(request: Request):
        return text("ok")

    spec = get_spec(app)
    for i in range(5):
        assert f"/test{i}" in spec["paths"]
        content = spec["paths"][f"/test{i}"]["get"]["requestBody"]["content"]
        media_type = next(iter(content.keys()))
        if i <= 2:
            assert media_type == "application/json"
        else:
            assert media_type == "*/*"
        properties = content[media_type]["schema"]["properties"]
        assert properties["name"]["type"] == "string"
        assert properties["age"]["type"] == "integer"
        assert properties["email"]["type"] == "string"


def test_body_in_a_decorator_that_returns_the_handler(app: Sanic):
    def described(func):
        openapi.summary("The summary")(func)
        openapi.body({"application/json": str})(func)
        openapi.tag("later")(func)
        return func

    @app.post("/")
    @described
    async def handler(_): ...

    operation = get_spec(app)["paths"]["/"]["post"]
    assert operation["summary"] == "The summary"
    assert operation["tags"] == ["later"]
    assert "requestBody" in operation


def test_bodies_of_one_handler_on_several_routes(app: Sanic):
    async def create(_): ...

    for name, model in (("a", int), ("b", str), ("c", None)):
        handler = create
        if model:
            described = openapi.definition(
                body={"application/json": model}, tag=f"tag {name}"
            )
            handler = openapi.body({"text/plain": model})(described(create))
        app.add_route(handler, f"/{name}", methods=["POST"], name=name)

    paths = get_spec(app)["paths"]
    for name, schema in (("a", "integer"), ("b", "string")):
        operation = paths[f"/{name}"]["post"]
        assert operation["tags"] == [f"tag {name}"]
        content = operation["requestBody"]["content"]
        assert content["text/plain"]["schema"]["type"] == schema
    assert "tags" not in paths["/c"]["post"]
    assert "requestBody" not in paths["/c"]["post"]


@dataclass
class Amount:
    n: int


class PydanticAmount(BaseModel):
    n: int


class MsgspecAmount(Struct):
    n: int


JSON = "application/json"
FORM = "application/x-www-form-urlencoded"


@pytest.mark.parametrize("model", (Amount, PydanticAmount, MsgspecAmount))
@pytest.mark.parametrize(
    "kind", (None, dict, "schema", MediaType, RequestBody, "several")
)
@pytest.mark.parametrize("component", (False, True))
@pytest.mark.parametrize("definition", (False, True))
def test_validation_of_a_described_body(
    app: Sanic, model, kind, component, definition
):
    content = openapi.Component(model) if component else model
    if kind is dict:
        content = {JSON: content}
    elif kind == "schema":
        content = {JSON: {"schema": content, "example": {"n": 1}}}
    elif kind is MediaType:
        content = {JSON: MediaType(content)}
    elif kind is RequestBody:
        content = RequestBody({JSON: content})
    elif kind == "several":
        content = {JSON: content, FORM: content}

    decorator = (
        openapi.definition(body=content, validate=True)
        if definition
        else openapi.body(content, validate=True)
    )

    @app.post("/")
    @decorator
    async def handler(_, body: model):
        assert isinstance(body, model)
        return json(body.n)

    _, response = app.test_client.post("/", json={"n": 3})
    assert (response.status, response.json) == (200, 3)
    _, response = app.test_client.post("/", json={"n": "x"})
    assert response.status == 400


def test_validation_with_another_class_than_the_description(app: Sanic):
    @app.post("/")
    @openapi.body({JSON: str}, validate=Amount)
    async def handler(_, body: Amount):
        return json(body.n)

    _, response = app.test_client.post("/", json={"n": 3})
    assert (response.status, response.json) == (200, 3)


@pytest.mark.parametrize(
    "content",
    (
        {JSON: {"type": "object"}},
        {JSON: {"name": str}},
        {JSON: {"amount": Amount}},
        {JSON: {"schema": {"amount": Amount}}},
        {JSON: MediaType({"amount": Amount})},
        {JSON: [Amount]},
        {JSON: Amount, FORM: UserProfile},
    ),
)
def test_validation_without_a_single_model(app: Sanic, caplog, content):
    with caplog.at_level(logging.WARNING):
        openapi.body(content, validate=True)
    assert "needs a body that is described with one class" in caplog.text


@pytest.mark.parametrize("model", (Amount, PydanticAmount, MsgspecAmount))
def test_validation_of_a_form(app: Sanic, model):
    @app.post("/")
    @openapi.body({FORM: model}, validate=True)
    async def handler(_, body: model):
        return json(body.n)

    _, response = app.test_client.post("/", data={"n": "3"})
    assert (response.status, response.json) == (200, 3)
    _, response = app.test_client.post("/", data={"n": "x"})
    assert response.status == 400
