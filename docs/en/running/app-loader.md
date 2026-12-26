# Dynamic applications

The [`sanic` command](running.md#running-via-command) serves an application that is a global variable of a module:

```sh
sanic path.to.server:app
```
```python
# server.py
app = Sanic("TestApp")

@app.get("/")
async def handler(request: Request):
    return json({"foo": "bar"})
```

It also serves the result of a factory, a function that creates the application:

```sh
sanic path.to.server:create_app --factory
```
```python
# server.py
def create_app():
    app = Sanic("TestApp")

    @app.get("/")
    async def handler(request: Request):
        return json({"foo": "bar"})

    return app
```

If the factory needs arguments, start the server from Python with an `AppLoader`. Each [worker process](manager.md#how-sanic-server-starts-processes) creates the application for itself, and the `AppLoader` tells it how. It takes a callable that returns the application.

```python
import sys
from functools import partial

from sanic import Request, Sanic, json
from sanic.worker.loader import AppLoader

def attach_endpoints(app: Sanic):
    @app.get("/")
    async def handler(request: Request):
        return json({"app_name": request.app.name})

def create_app(app_name: str) -> Sanic:
    app = Sanic(app_name)
    attach_endpoints(app)
    return app

if __name__ == "__main__":
    app_name = sys.argv[-1]
    loader = AppLoader(factory=partial(create_app, app_name))
    app = loader.load()
    app.prepare(port=9999, dev=True)
    Sanic.serve(primary=app, app_loader=loader)
```
```sh
python path/to/server.py MyTestAppName
```

Pass the loader to `Sanic.serve()` as shown. `app.run()` would create a loader of its own, which does not know the arguments.

<!-- from: guide/content/en/guide/running/app-loader.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
