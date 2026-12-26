"""
Classes defined from the OpenAPI 3.0 specifications.

I.e., the objects described https://swagger.io/docs/specification

"""

from __future__ import annotations

import sys

from inspect import isclass
from typing import (
    Any,
    Literal,
    Optional,
    Union,
    get_type_hints,
)

from sanic.exceptions import SanicException

from sanic_ext.utils.typing import (
    contains_annotations,
    is_generic,
    is_msgspec,
    is_pydantic,
)

from .types import Definition, Schema


try:
    from pydantic import TypeAdapter
except ImportError:
    TypeAdapter = None  # type: ignore


class Reference(Schema):
    model = None  # the class that was made the component

    def __init__(self, value):
        super().__init__(**{"$ref": value})

    def guard(self, fields: dict[str, Any]):
        return fields


class Contact(Definition):
    name: str
    url: str
    email: str


class License(Definition):
    name: str
    url: str

    def __init__(self, name: str, **kwargs):
        super().__init__(name=name, **kwargs)


class Info(Definition):
    title: str
    description: str
    termsOfService: str
    contact: Contact
    license: License
    version: str

    def __init__(self, title: str, version: str, **kwargs):
        super().__init__(title=title, version=version, **kwargs)


class Example(Definition):
    summary: str
    description: str
    value: Any
    externalValue: str

    def __init__(self, value: Any = None, **kwargs):
        if "externalValue" not in kwargs:
            kwargs["value"] = value
        super().__init__(**kwargs)

    @staticmethod
    def make(value: Any, **kwargs):
        return Example(Schema.make(value), **kwargs)

    @staticmethod
    def external(value: Any, **kwargs):
        return Example(externalValue=value, **kwargs)


class MediaType(Definition):
    schema: Schema
    example: Any
    examples: dict[str, Example]
    encoding: dict[str, Any]

    def __init__(self, schema: Union[Schema, dict[str, Any]], **kwargs):
        # For openapi.body(validate=True)
        self.model = schema if isclass(schema) else getattr(schema, "model", None)
        if (
            contains_annotations(schema)
            if isinstance(schema, dict)
            else not isinstance(schema, Definition)
        ):
            schema = Schema.make(schema)
        super().__init__(schema=schema, **kwargs)

    @staticmethod
    def make(value: Any):
        if isinstance(value, MediaType):
            return value
        if isinstance(value, dict):
            kwargs = {}
            if "schema" in value:
                kwargs = {**value}
                value = kwargs.pop("schema")
            return MediaType(value, **kwargs)
        # See https://github.com/sanic-org/sanic-ext/issues/152
        # The following lines will automatically inject pydantic models as
        # components if that feature is desired. Until that decision is made
        # this commented out code will remain.
        # elif isclass(value) and is_pydantic(value):
        #     return MediaType(Component(value))
        return MediaType(Schema.make(value))

    @staticmethod
    def all(content: Any):
        media_types = (
            content if isinstance(content, dict) else {"*/*": content or {}}
        )

        return {x: MediaType.make(v) for x, v in media_types.items()}


def _header(header: Any) -> Any:
    """A type or a schema alone is the schema of the header."""
    if isinstance(header, Reference) or not (
        isinstance(header, Schema) or isclass(header) or is_generic(header)
    ):
        return header
    return {"schema": Schema.make(header)}


class Response(Definition):
    content: Union[Any, dict[str, Union[Any, MediaType]]]
    description: Optional[str]
    status: Union[Literal["default"], int]
    headers: dict[str, Any]
    links: dict[str, Any]

    __nullable__ = None
    __ignore__ = ["status"]

    def __init__(
        self,
        content: Optional[Union[Any, dict[str, Union[Any, MediaType]]]] = None,
        status: Union[Literal["default"], int] = "default",
        description: Optional[str] = None,
        **kwargs,
    ):
        if isinstance(headers := kwargs.get("headers"), dict):
            kwargs["headers"] = {
                name: _header(header) for name, header in headers.items()
            }
        super().__init__(
            content=content,
            status=status,
            description=description,
            **kwargs,
        )

    @staticmethod
    def make(content, description: Optional[str] = None, **kwargs):
        if not description:
            description = "Default Response"

        return Response(
            MediaType.all(content), description=description, **kwargs
        )


class RequestBody(Definition):
    description: Optional[str]
    required: Optional[bool]
    content: Union[Any, dict[str, Union[Any, MediaType]]]

    __nullable__ = None

    def __init__(
        self,
        content: Union[Any, dict[str, Union[Any, MediaType]]],
        required: Optional[bool] = None,
        description: Optional[str] = None,
        **kwargs,
    ):
        """Can be initialized with content in one of a few ways:

        RequestBody(SomeModel)
        RequestBody({"application/json": SomeModel})
        RequestBody({"application/json": {"name": str}})
        """
        super().__init__(
            content=content,
            required=required,
            description=description,
            **kwargs,
        )

    @staticmethod
    def make(content: Any, **kwargs):
        return RequestBody(MediaType.all(content), **kwargs)


class ExternalDocumentation(Definition):
    url: str
    description: str

    __nullable__ = None

    def __init__(self, url: str, description=None):
        super().__init__(url=url, description=description)

    @staticmethod
    def make(url: str, description: Optional[str] = None):
        return ExternalDocumentation(url, description)


class Header(Definition):
    name: str
    description: str
    externalDocs: ExternalDocumentation

    def __init__(self, url: str, description=None):
        super().__init__(url=url, description=description)

    @staticmethod
    def make(url: str, description: Optional[str] = None):
        return Header(url, description)


class Parameter(Definition):
    name: str
    schema: Union[type, Schema]
    location: str
    description: Optional[str]
    required: Optional[bool]
    deprecated: Optional[bool]
    allowEmptyValue: Optional[bool]
    style: str
    explode: bool
    allowReserved: bool
    example: Any
    examples: dict[str, Example]
    content: dict[str, Union[Any, MediaType]]  # in place of the schema

    __nullable__ = None

    def __init__(
        self,
        name: str,
        schema: Union[type, Schema] = str,
        location: str = "query",
        description: Optional[str] = None,
        required: Optional[bool] = None,
        deprecated: Optional[bool] = None,
        allowEmptyValue: Optional[bool] = None,
        **kwargs,
    ):
        content = kwargs.pop("content", None)
        if content is not None:
            kwargs["content"] = MediaType.all(content)
            schema = None
        super().__init__(
            name=name,
            schema=schema,
            location=location,
            description=description,
            required=required,
            deprecated=deprecated,
            allowEmptyValue=allowEmptyValue,
            **kwargs,
        )

    @property
    def fields(self):
        values = super().fields

        if "location" in values:
            values["in"] = values.pop("location")

        return values

    @staticmethod
    def make(name: str, schema: type, location: str, **kwargs):
        if location == "path" and "required" not in kwargs:
            kwargs["required"] = True

        return Parameter(name, Schema.make(schema), location, **kwargs)


class Operation(Definition):
    tags: list[str]
    summary: str
    description: str
    operationId: str
    requestBody: RequestBody
    externalDocs: ExternalDocumentation
    parameters: list[Parameter]
    responses: dict[str, Response]
    security: dict[str, list[str]]
    callbacks: list[str]  # TODO
    deprecated: bool
    servers: list[dict[str, str]]


class PathItem(Definition):
    summary: str
    description: str
    get: Operation
    put: Operation
    post: Operation
    delete: Operation
    options: Operation
    head: Operation
    patch: Operation
    trace: Operation


class Flow(Definition):
    authorizationUrl: str
    tokenUrl: str
    refreshUrl: str
    scopes: dict[str, str]


class Flows(Definition):
    implicit: Flow
    password: Flow
    clientCredentials: Flow
    authorizationCode: Flow


class SecurityRequirement(Definition):
    name: str
    value: list[str]


class SecurityScheme(Definition):
    type: str
    bearerFormat: str
    description: str
    flows: Flows
    location: str
    name: str
    openIdConnectUrl: str
    scheme: str

    __nullable__ = None

    def __init__(self, type: str, **kwargs):
        super().__init__(type=type, **kwargs)

    @property
    def fields(self):
        values = super().fields

        if "location" in values:
            values["in"] = values.pop("location")

        return values

    @staticmethod
    def make(_type: str, cls: type, **kwargs):
        params: dict[str, Any] = getattr(cls, "__dict__", {})
        return SecurityScheme(_type, **params, **kwargs)


class ServerVariable(Definition):
    default: str
    description: str
    enum: list[str]

    def __init__(self, default: str, **kwargs):
        super().__init__(default=default, **kwargs)


class Server(Definition):
    url: str
    description: str
    variables: dict[str, ServerVariable]

    __nullable__ = None

    def __init__(
        self,
        url: str,
        description: Optional[str] = None,
        variables: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            url=url, description=description, variables=variables or {}
        )


class Tag(Definition):
    name: str
    description: str
    externalDocs: ExternalDocumentation

    def __init__(self, name: str, **kwargs):
        super().__init__(name=name, **kwargs)


class Components(Definition):
    # This class is not being used in sanic-openapi right now, but the
    # definition is kept here to keep in close accordance with the openapi
    # spec, in case it is desired to be added later.
    schemas: dict[str, Schema]
    responses: dict[str, Response]
    parameters: dict[str, Parameter]
    examples: dict[str, Example]
    requestBodies: dict[str, RequestBody]
    headers: dict[str, Header]
    securitySchemes: dict[str, SecurityScheme]
    links: dict[str, Schema]  # TODO
    callbacks: dict[str, Schema]  # TODO


def _of_python(cls: type) -> bool:
    """str, UUID and the like. A component that is made of one of them, such
    as an email address, does not say what it is in other places."""
    return cls.__module__.partition(".")[0] in sys.stdlib_module_names


def Component(
    obj: Any, *, name: str = "", field: str = "schemas"
) -> Reference:
    hints = get_type_hints(Components)

    if field not in hints:
        raise AttributeError(
            f"Unknown field '{field}'. Must be a valid field per OAS3 "
            "requirements. See "
            "https://swagger.io/specification/#components-object."
        )

    if not isclass(obj) and not name:
        raise SanicException(
            f"Components {obj} must be created with a declared name"
        )

    if not name:
        name = obj.__name__

    from sanic_ext.extensions.openapi.builders import SpecificationBuilder

    spec = SpecificationBuilder()
    refval = f"#/components/{field}/{name}"
    ref = Reference(refval)
    ref.model = obj if isclass(obj) else None

    if not spec.has_component(field, name):
        prop_info = hints[field]
        type_ = prop_info.__args__[1]
        if isinstance(obj, dict) and "content" in obj and hasattr(type_, "make"):
            # A response or a request body as it is to be in the document,
            # if necessary with classes in it
            obj = type_(**obj)
        if isinstance(obj, (Response, RequestBody)) and obj.fields["content"]:
            obj = type(obj).make(**obj.fields)
        if isinstance(obj, Definition) or (
            isinstance(obj, dict) and not contains_annotations(obj)
        ):
            # As it is to be in the document
            spec.add_component(field, name, obj)
        elif isclass(obj) and is_msgspec(obj):
            import msgspec

            _, definitions = msgspec.json.schema_components(
                [obj], ref_template="#/components/schemas/{name}"
            )
            if definitions:
                for key, value in definitions.items():
                    spec.add_component(field, key, value)
        elif isclass(obj) and is_pydantic(obj):
            if hasattr(obj, "model_json_schema"):
                component = obj.model_json_schema(
                    ref_template="#/components/schemas/{model}"
                )
            elif TypeAdapter:
                component = TypeAdapter(obj).json_schema(
                    ref_template="#/components/schemas/{model}"
                )
            else:
                component = {}
            definitions = component.pop("$defs", None)
            if definitions:
                for key, value in definitions.items():
                    spec.add_component(field, key, value)
            spec.add_component(field, name, component)
        else:
            component = (
                type_.make(obj) if hasattr(type_, "make") else type_(obj)
            )
            spec.add_component(field, name, component)

        if (
            isclass(obj)
            and field == "schemas"
            and spec.has_component(field, name)
            and not _of_python(obj)
        ):
            # Later uses of the class refer to it. Not where another class
            # has the name already.
            spec._schemas[obj] = ref

    return ref


class OpenAPI(Definition):
    openapi: str
    info: Info
    servers: list[Server]
    paths: dict[str, PathItem]
    components: Components
    security: dict[str, SecurityScheme]
    tags: list[Tag]
    externalDocs: ExternalDocumentation

    def __init__(self, info: Info, paths: dict[str, PathItem], **kwargs):
        use = {k: v for k, v in kwargs.items() if v is not None}
        super().__init__(openapi="3.0.3", info=info, paths=paths, **use)
