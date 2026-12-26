# Getting Started

Sanic Extensions add these functions to an application:

- API documentation in the OpenAPI format, with Redoc and Swagger
- Validation of query arguments, forms and JSON bodies
- Dependency injection into route handlers
- CORS headers
- Rendering of Jinja templates
- Serializers for the responses of an endpoint
- Automatic `TRACE` handlers, an address with the state of the workers, and logging in the background

## Install

```sh
pip install "oldman-sanic[ext]"
```

This installs `sanic-ext`, and with it Sanic's own package and PyYAML. If `sanic-ext` is in the environment already, there is nothing to install.

> [!NOTE]
> **Different from Sanic**
>
> `import sanic_ext` loads the copy that is part of oldman-sanic, not the installed package, whatever version that is. The installed package only shows that the program wants the extensions: without it, `sanic_ext` does not exist. With `OLDMAN_SANIC=off` in the environment, the program runs on Sanic and on the installed extensions.

Jinja, pydantic, attrs and msgspec are optional. Install those that you use.

## Extend your application

An application loads the extensions by itself. The program from [Getting started](../getting-started.md) needs no change:

```python
from sanic import Sanic
from sanic.response import text

app = Sanic("MyHelloWorldApp")

@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

The documentation of its API is at [http://localhost:8000/docs](http://localhost:8000/docs).

The object of the extensions is `app.ext`. To [configure](configuration.md) them, set values in `app.config` or call `app.extend()`:

```python
app = Sanic("MyHelloWorldApp")
app.extend(config={"oas_url_prefix": "/apidocs"})
```

An application that should not have them, although `sanic-ext` is installed, sets `AUTO_EXTEND`:

```python
app.config.AUTO_EXTEND = False
```

## Differences from sanic-ext 25.12.0

Applications that were written for sanic-ext 25.12.0 need no change. Some things are done by oldman-server, the server under oldman-sanic, and problems are corrected.

**Done by the server**

- `HEAD` and `OPTIONS` requests are answered [without additional routes](http-methods.md). `HTTP_AUTO_HEAD` and `HTTP_AUTO_OPTIONS` still switch them.
- The [CORS](http-cors.md) headers are added after the handler, without running Python code, to error responses too. Preflight requests are answered before the middleware and before a handler of your own for `OPTIONS`. An application with response middleware, and some settings, need the [slower way in Python](http-cors.md#when-python-adds-the-headers).
- The [health monitor](health-monitor.md) is that of the worker manager, which ends a blocked worker at once.

**Deprecated settings**

They are accepted, and the log names what to use instead: `HEALTH_MAX_MISSES`, `HEALTH_MISSED_THRESHHOLD`, `HEALTH_REPORT_INTERVAL`, `CORS_ALWAYS_SEND` and `CORS_VARY_HEADER`.

**Corrected in general**

- The extensions can be used without `pydantic`.
- `app.ext.template()` names Jinja in its message if that is not installed.
- Settings can be [given to `app.extend()`](configuration.md#with-extend) as keyword arguments.
- The [background logger](logger.md) works with handlers for files, with loggers of your own, and until the last record.
- A request does not pay for [dependency injection](injection.md#cost) that is not used.
- `HTTP_AUTO_TRACE` works with more than one route, and with routes that have parameters.
- CORS settings can be lists in a string with spaces (`"X-One, X-Two"`), and origins can be a tuple or a set.
- A type such as `list[Client]` can be [injected into another dependency](injection.md#generic-types).

**Corrected in the validation**

- `?flag=false` is false for a `bool` in a dataclass or an attrs class. Every text was true.
- `?tag=a` is accepted for each field that takes several values. It was answered with 400 for a bare `list`, `Optional[list[str]]`, `set[str]` and fields with an alias.
- `openapi.body(..., validate=True)` accepts a body that is described with its media type or as a component. It answered each request with 400.

**Corrected in the API documentation**

- The Redoc page works with Redoc 3, which the default address serves now, and with Redoc 2.
- Each method of a route has an `operationId` of its own, such as `get~handler` and `post~handler`. They all had the same one before, so a client that is generated from the document may get functions with other names.
- Views with a common base class each have their own description.
- Tags from a docstring are used in a blueprint too. The name of the blueprint is the tag of the routes that have no other.
- The decorators apply to WebSocket handlers.
- `openapi.exclude(bp=...)` works before the blueprint is registered.
- `openapi.component()` accepts dictionaries, responses and bodies. A class that is a component is referred to wherever it is used.
- Examples, headers and links are part of the document. They were left out without a message.

<!-- from: guide/content/en/plugins/sanic-ext/getting-started.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
