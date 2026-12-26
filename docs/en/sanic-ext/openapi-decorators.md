# Decorators

Decorators describe a route in its code. Their names and arguments are close to those of the [OpenAPI 3.0 specification](https://swagger.io/specification/v3/).

The decorator of the route, such as `@app.get`, is the first one, and these come after it:

```python
from sanic_ext import openapi

@app.get("/path/to/<something>")
@openapi.summary("This is a summary")
@openapi.description("This is a description")
async def handler(request, something: str):
    ...
```

The examples on this page use this class. It can be any class with type annotations: a dataclass, or a model of attrs, msgspec or pydantic.

```python
class UserProfile:
    name: str
    age: int
    email: str
```

Objects such as `RequestBody` and `Response` are imported from `sanic_ext.extensions.openapi.definitions`.

## All in one: `openapi.definition`

`openapi.definition` takes everything that the other decorators do. Which form you use is a question of style.

| Field | Type |
|---|---|
| `body` | `dict`, `RequestBody`, your model |
| `validate` | `bool`: see [Validation of the body](#validation-of-the-body) |
| `deprecated` | `bool` |
| `description` | `str` |
| `document` | `str`, `ExternalDocumentation` |
| `exclude` | `bool` |
| `operation` | `str` |
| `parameter` | `str`, `dict`, `Parameter`, or a list of these |
| `response` | `dict`, `Response`, your model, or a list of `dict` and `Response` |
| `summary` | `str` |
| `tag` | `str`, `Tag`, or a list of these |
| `secured` | `str`, `dict` |

```python
from sanic_ext.extensions.openapi.definitions import RequestBody, Response

@app.post("/user")
@openapi.definition(
    body=RequestBody(UserProfile, required=True),
    summary="User profile update",
    tag="one",
    response=[Response(Success), Response(Failure, status=400)],
)
async def update_user(request):
    ...
```

## One by one

### body

The content is a model, or a dictionary with a media type for each model. A model alone is described with the media type `*/*`.

```python
@openapi.body(UserProfile)
```

```python
@openapi.body({"application/json": UserProfile})
```

```python
@openapi.body(RequestBody({"application/json": UserProfile}, required=True))
```

In place of a class, the fields can be written out:

```python
@openapi.body({"application/json": {"name": str, "tags": [str]}})
```

With examples:

```python
@openapi.body(
    {
        "application/json": {
            "schema": UserProfile,
            "examples": {
                "alice": {"value": {"name": "Alice", "age": 21, "email": "a@b.c"}}
            },
        }
    }
)
```

#### Validation of the body

With `validate=True` the body is checked too, and the handler gets the object, as with [`validate`](validation.md):

```python
@app.post("/user")
@openapi.body({"application/json": UserProfile}, validate=True)
async def create_user(request, body: UserProfile):
    ...
```

The class has to be a dataclass or a model of attrs, msgspec or pydantic here, and it has to be the same one for all media types. A body that is not JSON is read as a form. `body_argument` changes the name of the argument.

### deprecated

```python
@openapi.deprecated
```

### description

```python
@openapi.description(
    """This is a **description**.

## You can use `markdown`

- And
- make
- lists.
"""
)
```

### document

A link to documentation elsewhere.

```python
@openapi.document("http://example.com/docs", "The description of the link")
```

### exclude

Leaves a route out of the documentation, or all routes of a blueprint.

```python
@openapi.exclude()
```

```python
openapi.exclude(bp=some_blueprint)
```

### operation

Sets the `operationId`, which programs that generate clients use as a name. By default it is made from the method and the name of the route: `get~handler`.

```python
@openapi.operation("doNothing")
```

### parameter

| Field | Type | Default |
|---|---|---|
| `name` | `str` | |
| `schema` | a type | `str` |
| `location` | `"query"`, `"header"`, `"path"` or `"cookie"` | `"query"` |

The other fields of the specification are keyword arguments: `description`, `required`, `deprecated`, `allowEmptyValue`, `example`, `examples`, `style`, `explode`, `allowReserved` and `content`.

```python
@openapi.parameter("thing")
```

```python
@openapi.parameter("Authorization", str, "header")
```

```python
@openapi.parameter("limit", int, required=True, example=20)
```

```python
@openapi.parameter("size", openapi.Integer(enum=[0, 1, 2]))
```

```python
@openapi.parameter(parameter=Parameter("foobar", deprecated=True))
```

`content` takes the place of `schema` for a parameter that is JSON, for example:

```python
@openapi.parameter("filter", content={"application/json": {"ids": [int]}})
```

Path parameters are described without a decorator, from the path.

### response

| Field | Type | Default |
|---|---|---|
| `status` | `int` or `"default"` | `"default"` |
| `content` | a type, your model, `dict` | `str` |
| `description` | `str` | `"Default Response"` |
| `response` | `Response`, in place of the others | |

`headers` and `links` are keyword arguments.

```python
@openapi.response(200, {"text/plain": str}, "The text")
```

```python
@openapi.response(200, {"application/json": UserProfile}, "The user")
```

```python
@openapi.response(
    200,
    {"application/json": UserProfile},
    "The user",
    headers={"X-Total": {"schema": {"type": "integer"}}},
)
```

```python
@openapi.response(
    response=Response(
        {"application/json": UserProfile},
        description="Created",
        status=201,
    )
)
```

Use one decorator for each status.

### summary

```python
@openapi.summary("This is an endpoint")
```

### tag

Tags group the routes in the documentation. A route of a blueprint has the name of the blueprint as its tag, unless it has others.

```python
@openapi.tag("foo")
```

```python
@openapi.tag("foo", Tag("bar", description="About bar"))
```

### secured

Names the [security schemes](openapi-security.md) of the route.

```python
@openapi.secured("foo")
```

```python
@openapi.secured({"my_api_key": []})
```

## Components

A model that is used in several places can be written once, in the section `components` of the document, with references to it elsewhere:

```python
from dataclasses import dataclass

@openapi.component
@dataclass
class Location:
    city: str

@openapi.component
@dataclass
class Person:
    name: str
    home: Location

@app.post("/person")
@openapi.body({"application/json": Person})
async def create_person(request):
    ...
```

Declare a component before the models that use it.

A schema that is not a class needs a name:

```python
openapi.component({"type": "string", "format": "uuid"}, name="UserId")
```

`openapi.Component(Location)` returns the reference itself, for use in a decorator.

## Models of pydantic

Models of pydantic can be used like other classes. pydantic can also make the schema itself, which then has the details that only it knows, such as limits. As a component, a model is described that way:

```python
from pydantic import BaseModel, Field

@openapi.component
class Item(BaseModel):
    name: str
    price: float = Field(gt=0)

@openapi.component
class ItemList(BaseModel):
    items: list[Item]

@app.post("/items")
@openapi.body({"application/json": ItemList})
async def create_items(request):
    ...
```

Without a component, pass the output of `model_json_schema()`. The `ref_template` is necessary: pydantic writes its references for another kind of document otherwise.

```python
@app.post("/items")
@openapi.body(
    {
        "application/json": ItemList.model_json_schema(
            ref_template="#/components/schemas/{model}"
        )
    }
)
async def create_items(request):
    ...
```

<!-- from: guide/content/en/plugins/sanic-ext/openapi/decorators.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
