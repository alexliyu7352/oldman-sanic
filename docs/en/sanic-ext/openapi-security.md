# Security

How clients authenticate is described in two steps: the schemes that exist, and the routes that use them. This is documentation only. The application itself has to check the credentials; see [Authentication](../how-to/authentication.md).

## Describe the schemes

```python
app.ext.openapi.add_security_scheme("<NAME>", "<TYPE>")
```

The type is `"apiKey"`, `"http"`, `"oauth2"` or `"openIdConnect"`. The other arguments depend on the type and are those of the [OpenAPI specification](https://swagger.io/specification/v3/#security-scheme-object).

```python
app.ext.openapi.add_security_scheme("api_key", "apiKey")
app.ext.openapi.add_security_scheme(
    "token",
    "http",
    scheme="bearer",
    bearer_format="JWT",
)
app.ext.openapi.add_security_scheme("token2", "http")
app.ext.openapi.add_security_scheme(
    "oldschool",
    "http",
    scheme="basic",
)
app.ext.openapi.add_security_scheme(
    "oa2",
    "oauth2",
    flows={
        "implicit": {
            "authorizationUrl": "http://example.com/auth",
            "scopes": {
                "on:two": "something",
                "three:four": "something else",
                "threefour": "something else...",
            },
        }
    },
)
```

If nothing else is given, `apiKey` is a key in the `authorization` header, and `http` uses the scheme `Bearer`.

## Describe the routes

For all routes:

```python
app.ext.openapi.secured("token")
```

Call it without a name in addition if the credentials are optional:

```python
app.ext.openapi.secured()
app.ext.openapi.secured("token")
```

For one route, in the docstring or with a decorator:

```python
from sanic_ext import openapi

@app.route("/one")
async def handler1(request):
    """
    openapi:
    ---
    security:
        - foo: []
    """

@app.route("/two")
@openapi.secured("foo")
@openapi.secured({"bar": []})
@openapi.secured(baz=[])
async def handler2(request):
    ...

@app.route("/three")
@openapi.definition(secured="foo")
@openapi.definition(secured={"bar": []})
async def handler3(request):
    ...
```

Several decorators, as here, mean that one of the schemes is enough. `@openapi.secured("foo", "bar")` means that both are needed.

<!-- from: guide/content/en/plugins/sanic-ext/openapi/security.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
