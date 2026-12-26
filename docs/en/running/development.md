# Development

The server that runs your application in development is the one that runs it in production. Debug mode and the automatic reloader are switched on for development only.

## Debug mode

In debug mode the log is more detailed, error pages show the traceback, and several optimizations are off.

```python
# server.py
from sanic import Sanic
from sanic.response import json

app = Sanic(__name__)

@app.route("/")
async def hello_world(request):
    return json({"hello": "world"})
```
```sh
sanic server:app --host=0.0.0.0 --port=1234 --debug
```

> [!CAUTION]
> Do not use debug mode in production. It makes the server slower, and its error pages show parts of the source code.

## Automatic reloader

With `--reload` the server restarts the application every time a Python file is changed.

```sh
sanic path.to:app --reload
```
The short form is
```sh
sanic path.to:app -r
```

> [!NOTE]
> The reloader is a process of the [worker manager](manager.md). It is not available with `--single-process`.

To reload when files of other directories change too, such as HTML templates, name them with `--reload-dir`.

```sh
sanic path.to:app --reload --reload-dir=/path/to/templates
```
The option can be given several times. Its short form is `-R`.
```sh
sanic path.to:app -r -R /path/to/one -R /path/to/two
```

All files below such a directory are watched, so name the smallest directory that will do.

## Development mode

`--dev` is debug mode and the reloader together.

```sh
sanic path.to:app --dev
```
The short form is
```sh
sanic path.to:app -d
```

In a program that starts the server itself, pass `dev=True`.

```python
if __name__ == "__main__":
    app.run(dev=True)
```

> [!NOTE]
> **Different from Sanic**
> In Sanic, `--dev` also starts an interactive shell. The options `--repl` and `--no-repl` are accepted here and do nothing.

## Interactive shell

oldman-sanic has no interactive shell of its own. In Python's, import the application and send it requests with the [test client](../sanic-testing/clients.md), which needs `httpx`. Each call starts the application on a free port, sends the request and stops the application again, so its listeners run too.

```python
>>> from server import app
>>> request, response = app.test_client.get("/")
>>> response.status, response.json
(200, {'hello': 'world'})
```

Routes added in the shell can be tried at once:

```python
>>> from sanic.response import json
>>> @app.get("/new-route")
... async def new_route(request):
...     return json({"new": True})
...
>>> request, response = app.test_client.get("/new-route")
>>> response.json
{'new': True}
```

`python -m asyncio` starts a shell that understands `await`. There, use `app.asgi_client`, which has the same methods.

```python
>>> from server import app
>>> request, response = await app.asgi_client.get("/")
```

## TLS for local development

oldman-sanic does not serve TLS, and `--auto-tls` is refused with a message. If you need `https://` on your own machine, for cookies or browser features that require it, put a proxy in front of the application. [Caddy](https://caddyserver.com/docs/quick-starts/reverse-proxy) creates and installs a local certificate by itself:

```sh
sanic path.to:app --dev --port=8000
caddy reverse-proxy --from localhost --to 127.0.0.1:8000
```

The application then answers at `https://localhost`. For certificates in production, see [Configure TLS](../how-to/tls.md).

<!-- from: guide/content/en/guide/running/development.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
