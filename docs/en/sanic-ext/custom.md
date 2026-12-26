# Custom extensions

An extension of your own adds routes, middleware or listeners to each application that has it.

## Example

This one prints a line for each request to a route that has `ctx_monitor=True`:

```python
from sanic import Request, Sanic, json
from sanic_ext import Extend, Extension

app = Sanic("MyApp")
app.config.MONITOR = True

class AutoMonitor(Extension):
    name = "automonitor"

    def startup(self, bootstrap) -> None:
        if self.included():
            self.app.before_server_start(self.ensure_monitor_set)
            self.app.on_request(self.monitor)

    @staticmethod
    async def monitor(request: Request):
        if request.route and request.route.ctx.monitor:
            print("....")

    @staticmethod
    async def ensure_monitor_set(app: Sanic):
        for route in app.router.routes:
            if not hasattr(route.ctx, "monitor"):
                route.ctx.monitor = False

    def included(self):
        return self.app.config.MONITOR

Extend.register(AutoMonitor)

@app.get("/", ctx_monitor=True)
async def handler(request: Request):
    return json({"foo": "bar"})
```

## Members

An extension is a subclass of `Extension`.

| Member | Required | Description |
|---|---|---|
| `name` | Yes | A name of letters only, which no other extension has |
| `startup(self, bootstrap)` | Yes | Runs when the extension is added; `bootstrap` is `app.ext` |
| `included(self)` | No | Whether the extension is switched on, for example by the configuration |
| `label(self)` | No | A text with details |
| `app` | | The application |
| `config` | | The [settings of the extensions](configuration.md); those of the application are in `app.config` |

`startup()` is called in every case. If the extension can be switched off, it asks `included()` itself, as in the example.

> [!NOTE]
> **Different from Sanic**
>
> The server does not print the list of the extensions at its start, where Sanic shows what `label()` returns.

## Adding an extension

`Extend.register()` adds an extension to each application of the process. It takes a class, or an object if the extension has arguments. Call it before the first use of `app.ext`:

```python
Extend.register(MyCustomExtension(limit=3))
```

For one application only:

```python
app.extend(extensions=[MyCustomExtension])
```

With `built_in_extensions=False`, `extend()` adds only yours, and not those of the package.

<!-- from: guide/content/en/plugins/sanic-ext/custom.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
