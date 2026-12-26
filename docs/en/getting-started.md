# Getting Started

oldman-sanic needs Python 3.12, 3.13 or 3.14.

## Install

```sh
pip install oldman-sanic
```

The package provides the module `sanic` and the command `sanic`. An application is written as for Sanic, and an application that was written for Sanic runs as it is.

## Hello, world application

```python
from sanic import Sanic
from sanic.response import text

app = Sanic("MyHelloWorldApp")

@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

### Important to note

- A request handler is a function, with `def` or with `async def`. Use `async def`, unless you have a reason not to: a worker can then serve other requests while this one waits. See [Handlers](basics/handlers.md).
- The `request` object is the first argument of every handler. There is no global variable for the current request.
- A handler returns a response object, which functions such as `text()`, `json()` and `html()` create. A plain `return "Hello, world."` is an error. See [Response](basics/response.md).

### Running

Save the file as `server.py` and start it:

```sh
sanic server
```

`http://localhost:8000` answers `Hello, world.`

This server is also the one for production: no other server is needed to run the application. During development, `--dev` restarts it when a file changes. For production, more [workers](running/running.md#workers) use more CPUs.

```sh
sanic server --dev
```
```sh
sanic server --host=0.0.0.0 --workers=4
```

## Where to go next

- [Basics](basics/README.md): routes, requests, responses, middleware and background tasks
- [Running](running/README.md): the settings and the `sanic` command
- [Deployment](deployment/README.md): with nginx, Caddy or Docker
- [Testing](sanic-testing/getting-started.md): requests to your application in a test

## Sanic Extensions

[Sanic Extensions](sanic-ext/getting-started.md) is a separate package with functions that many APIs need:

- **OpenAPI** documentation with Redoc and Swagger
- **CORS** headers
- **Dependency injection** into route handlers
- **Validation** of query arguments and request bodies
- Rendering of templates
- Serializers for the responses of an endpoint

```sh
pip install oldman-sanic sanic-ext pydantic
```

sanic-ext 25.12.0 needs `pydantic` and does not install it.

If the package is installed, applications load it when they start. `app.extend()` configures it, and `app.ext` is the object that it adds to the application.

<!-- from: guide/content/en/guide/getting-started.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
