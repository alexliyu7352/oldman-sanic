import gc
import weakref

from functools import partial
from typing import Annotated, Literal, Union

import pytest

from sanic import text

from sanic_ext import validate
from sanic_ext.exceptions import ValidationError
from sanic_ext.extras.validation.validators import _validate_instance, validate_body


def _dataclass_spec(annotation):
    from dataclasses import dataclass

    @dataclass
    class Spec:
        name: annotation

    return Spec


def _attrs_spec(annotation):
    import attrs

    @attrs.define
    class Spec:
        name: annotation

    return Spec


def _msgspec_spec(annotation):
    from msgspec import Struct

    class Spec(Struct):
        name: annotation

    return Spec


def _pydantic_spec(annotation):
    from pydantic.dataclasses import dataclass as pydataclass

    @pydataclass
    class Spec:
        name: annotation

    return Spec


@pytest.mark.parametrize(
    "annotation",
    (
        (
            Literal["foo"],
            Literal["foo", "bar"],
            Union[Literal["foo"], Literal["bar"]],
        )
    ),
)
@pytest.mark.parametrize(
    "spec_builder",
    (
        _dataclass_spec,
        _attrs_spec,
        _msgspec_spec,
        _pydantic_spec,
    ),
)
def test_literal(app, annotation, spec_builder):
    Spec = spec_builder(annotation)

    @app.get("/")
    @validate(query=Spec)
    def route(_, query: Spec):
        return text(query.name)

    _, response = app.test_client.get("", params={"name": "foo"})
    assert response.text == "foo"


@pytest.mark.parametrize(
    "spec_builder",
    (
        _dataclass_spec,
        _attrs_spec,
        _msgspec_spec,
        _pydantic_spec,
    ),
)
def test_literal_3_10(app, spec_builder):
    Spec = spec_builder(Literal["foo"] | Literal["bar"])

    @app.get("/")
    @validate(query=Spec)
    def route(_, query: Spec):
        return text(query.name)

    _, response = app.test_client.get("", params={"name": "foo"})
    assert response.text == "foo"


@pytest.mark.parametrize(
    "spec_builder,library",
    (
        (_dataclass_spec, "builtins"),
        (_attrs_spec, "builtins"),
        (_msgspec_spec, "msgspec"),
        (_pydantic_spec, "pydantic_core"),
    ),
)
def test_the_error_of_the_library(app, spec_builder, library):
    """For an exception handler that writes the message itself."""
    Spec = spec_builder(int)

    @app.post("/")
    @validate(json=Spec)
    def route(_, body: Spec):
        return text("ok")

    @app.exception(ValidationError)
    def refused(request, exception):
        app.ctx.refused = exception
        return text("refused", 422)

    _, response = app.test_client.post("/", json={"name": "x"})
    refused = app.ctx.refused
    assert response.status == 422
    assert type(refused.original).__module__.startswith(library)
    assert str(refused.original) in str(refused)
    assert refused.extra == {"exception": str(refused.original)}
    if library == "pydantic_core":
        (error,) = refused.original.errors()
        assert (error["loc"], error["type"], error["input"]) == (("name",), "int_parsing", "x")


@pytest.mark.parametrize("by", ("type", "validator"))
@pytest.mark.parametrize("allow_coerce", (False, True), ids=("json", "form"))
def test_a_refused_body_is_not_kept(allow_coerce, by):
    """No cycle of references: the data would stay until the garbage collector
    runs, which is seldom while the server serves."""
    from pydantic import AfterValidator

    class Data(str): ...

    def refuse(_):
        raise ValueError("no")

    annotation = int if by == "type" else Annotated[str, AfterValidator(refuse)]

    data = Data("x")
    kept = weakref.ref(data)
    gc.disable()
    try:
        with pytest.raises(ValidationError) as raised:
            validate_body(
                partial(_validate_instance, allow_coerce=allow_coerce),
                _pydantic_spec(annotation),
                {"name": [data] if allow_coerce else data},
            )
        assert raised.value.original.errors()[0]["input"] == "x"
        del raised, data
        assert kept() is None
    finally:
        gc.enable()


@pytest.mark.parametrize("raises", (TypeError, ValidationError))
def test_the_error_of_a_function(app, raises):
    def refuse(request, data, handler_kwargs):
        raise raises("no")

    @app.post("/")
    @validate(json=refuse)
    def route(_):
        return text("ok")

    @app.exception(ValidationError)
    def refused(request, exception):
        return text(f"{exception} {exception.original!r}", 422)

    _, response = app.test_client.post("/", json={})
    assert response.text == ("no None" if raises is ValidationError else "no TypeError('no')")
