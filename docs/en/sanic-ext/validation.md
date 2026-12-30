# Validation

The decorator `validate` checks the data of a request against a class. If the data does not fit, the client gets the status 400 and a message. If it does, the handler gets an object of the class.

The class can be a [dataclass](https://docs.python.org/3/library/dataclasses.html), or a model of [attrs](https://www.attrs.org/), [msgspec](https://jcristharif.com/msgspec/) or [pydantic](https://docs.pydantic.dev/) if the package is installed.

## With a dataclass

```python
from dataclasses import asdict, dataclass

from sanic import json
from sanic_ext import validate

@dataclass
class SearchParams:
    q: str

@app.route("/search")
@validate(query=SearchParams)
async def handler(request, query: SearchParams):
    return json(asdict(query))
```

```
$ curl "localhost:8000/search?q=python"
{"q":"python"}
```
```
$ curl localhost:8000/search
{"description":"Bad Request","status":400,"message":"Invalid request body: SearchParams. Error: missing a required argument: 'q'"}
```

Dataclasses and attrs classes do not accept data that they have no field for: `?q=python&page=2` is answered with 400 too. pydantic and msgspec ignore it, unless the model says otherwise.

## With attrs, msgspec or pydantic

```python
from pydantic import BaseModel

class Person(BaseModel):
    name: str
    age: int

@app.post("/person")
@validate(json=Person)
async def handler(request, body: Person):
    return json(body.model_dump())
```

```
$ curl localhost:8000/person -d '{"name": "Alice", "age": 21}'
{"name":"Alice","age":21}
```

The decorator is the same for the others: a class with `@attrs.define`, or one that inherits from `msgspec.Struct`.

## What can be validated

| Argument of `validate` | Data | Argument of the handler |
|---|---|---|
| `json` | The JSON body, `request.json` | `body` |
| `form` | The form, `request.form` | `body` |
| `query` | The query arguments, `request.args` | `query` |

`query` can be combined with one of the other two:

```python
@validate(json=ModelA, query=ModelB)
async def handler(request, body: ModelA, query: ModelB):
    ...
```

`body_argument` and `query_argument` change the names of the handler's arguments.

## Text and other types

Forms and query arguments consist of text. If a field has another type, the text is converted: `?n=3` for an `int`, `?flag=false` for a `bool`, and `?tag=a&tag=b`, or `?tag=a` alone, for a list. Text that cannot be converted is answered with 400.

For a `bool` in a dataclass or an attrs class, `false`, `no`, `off`, `0` and the empty text are false. Any other text is true, such as the value of a checkbox. Pydantic and msgspec have rules of their own: `on`, which a checkbox sends, is true for pydantic, and is refused by msgspec.

JSON has types of its own, and `"21"` is not accepted for an `int`, except by pydantic, which converts it. `validate(json=Person, strict=True)` stops pydantic from doing so. For a model of msgspec, `strict=False` allows it.

## With a function

In place of a class you can pass a function, which is called for each request. It raises `ValidationError` if the data is not acceptable, and can add arguments for the handler to `handler_kwargs`.

```python
from sanic_ext.exceptions import ValidationError

def even(request, data, handler_kwargs):
    if data["n"] % 2:
        raise ValidationError("n has to be even")
    handler_kwargs["n"] = data["n"]

@app.post("/even")
@validate(json=even)
async def handler(request, n: int):
    return json(n)
```

## An error message of your own

An [exception handler](../best-practices/exceptions.md) for `ValidationError` writes the answer to data that do not fit, for example in the language of the user. `exception.original` is what the library of the model has raised. That of pydantic has a list of all errors, each with the field, the kind of the error and the value:

```python
import pydantic
from sanic_ext.exceptions import ValidationError

MESSAGES = {"missing": "Please fill in this field.", "int_parsing": "Please enter a number."}

@app.exception(ValidationError)
async def refused(request, exception):
    if not isinstance(exception.original, pydantic.ValidationError):
        return json({"": str(exception)}, status=400)
    return json(
        {
            ".".join(map(str, error["loc"])): MESSAGES.get(error["type"], error["msg"])
            for error in exception.original.errors()
        },
        status=400,
    )
```

```
$ curl localhost:8000/person -d '{"age": "young"}'
{"name":"Please fill in this field.","age":"Please enter a number."}
```

An error of the data as a whole, such as a list in place of an object, has no field: its `loc` is empty, and so is the name above.

For a model of msgspec `original` is a `msgspec.ValidationError`, for a dataclass or an attrs class a `TypeError`. Both have one message and no list. It is `None` if a function has raised the `ValidationError`.

> [!NOTE]
> **Different from Sanic**
> Sanic Extensions have no `original`. The text of the error is in `exception.extra["exception"]` in both.

## Together with the documentation

[`openapi.body(..., validate=True)`](openapi-decorators.md#validation-of-the-body) describes the body and validates it.

<!-- from: guide/content/en/plugins/sanic-ext/validation.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
