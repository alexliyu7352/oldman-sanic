# From docstrings

The description of a route can be written in the docstring of its handler.

## Summary and description

The first line is the summary, the rest is the description. Markdown is allowed.

```python
@app.get("/foo")
async def handler(request):
    """This is a simple foo handler

    It is helpful to know that you could also use **markdown** inside your
    docstrings.

    - one
    - two
    - three"""
    return text(">>>")
```
```json
"paths": {
  "/foo": {
    "get": {
      "operationId": "get~handler",
      "summary": "This is a simple foo handler",
      "description": "It is helpful to know that you could also use **markdown** inside your<br>docstrings.<br><br>- one<br>- two<br>- three",
      "responses": {
        "default": {
          "description": "OK"
        }
      }
    }
  }
}
```

Without a docstring, the summary is made from the name of the route.

## YAML

For more, write OpenAPI as YAML after a line with `openapi:`. The line with `---` is optional; it makes the block easier to see.

```python
@app.get("/foo")
async def handler(request):
    """This is a simple foo handler

    Now we will add some more details

    openapi:
    ---
    operationId: fooDots
    tags:
      - one
      - two
    parameters:
      - name: limit
        in: query
        description: How many items to return at one time (max 100)
        required: false
        schema:
          type: integer
          format: int32
    responses:
      '200':
        description: Just some dots
    """
    return text("...")
```
```json
"paths": {
  "/foo": {
    "get": {
      "operationId": "fooDots",
      "summary": "This is a simple foo handler",
      "description": "Now we will add some more details",
      "tags": [
        "one",
        "two"
      ],
      "parameters": [
        {
          "name": "limit",
          "in": "query",
          "description": "How many items to return at one time (max 100)",
          "required": false,
          "schema": {
            "type": "integer",
            "format": "int32"
          }
        }
      ],
      "responses": {
        "200": {
          "description": "Just some dots"
        }
      }
    }
  }
}
```

> [!NOTE]
> If a handler has both, a value from a [decorator](openapi-decorators.md) replaces the one from the docstring.

## Docstrings that are not documentation

If a docstring is not meant for the readers of the documentation, switch this off for the handler:

```python
from sanic_ext import openapi

@app.get("/foo")
@openapi.no_autodoc
async def handler(request):
    """This is a docstring about internal info only. Do not parse it."""
    return text("...")
```

or for the whole application:

```python
app.config.OAS_AUTODOC = False
```

<!-- from: guide/content/en/plugins/sanic-ext/openapi/autodoc.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
