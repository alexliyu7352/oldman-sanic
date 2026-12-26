# Configuration

The settings of the extensions are in `app.config`, with [those of the application](../running/configuration.md), and can be set in the same ways:

```python
app = Sanic("MyApp")
app.config.OAS_URL_PREFIX = "/apidocs"
```

Set them before the extensions are loaded. That is when the program uses `app.ext` or `app.extend()` for the first time, or else at the start of the server.

## With `extend()`

`app.extend()` loads the extensions, and takes the same settings in small letters. They can be keyword arguments, a dictionary, or an object of the class `Config`, whose arguments an editor can complete:

```python
from sanic_ext import Config

app.extend(oas_url_prefix="/apidocs")
app.extend(config={"oas_url_prefix": "/apidocs"})
app.extend(config=Config(oas_url_prefix="/apidocs"))
```

Use one of these lines, once for an application. If a setting is in `app.config` already, that value counts.

> [!NOTE]
> **Different from Sanic**
>
> Keyword arguments of `app.extend()` have an effect. Sanic Extensions 25.12.0 ignores them.

## Settings

The pages of the extensions have the details.

| Settings | Page |
|---|---|
| `AUTO_EXTEND` | [Getting started](getting-started.md#extend-your-application) |
| `CORS`, `CORS_*` | [HTTP: CORS](http-cors.md) |
| `HEALTH`, `HEALTH_*` | [Health monitor](health-monitor.md) |
| `HTTP_AUTO_*`, `HTTP_ALL_METHODS`, `TRACE_EXCLUDED_HEADERS` | [HTTP: methods](http-methods.md) |
| `INJECTION_*` | [Dependency injection](injection.md), and below |
| `LOGGING`, `LOGGING_QUEUE_MAX_SIZE`, `LOGGERS` | [Background logger](logger.md) |
| `OAS`, `OAS_*`, `SWAGGER_UI_CONFIGURATION` | [OpenAPI: UI](openapi-ui.md), and below |
| `TEMPLATING_*` | [Templates: Jinja](templating-jinja.md#configuration) |

These are not on a page of their own:

| Key | Type | Default | Description |
|---|---|---|---|
| `OAS` | `bool` | `True` | Whether there is a description of the API |
| `OAS_AUTODOC` | `bool` | `True` | Whether the [docstrings](openapi-autodoc.md) of the handlers are part of it |
| `INJECTION_SIGNAL` | `str` | `"http.routing.after"` | When the arguments are created: at this [signal](../advanced/signals.md#built-in-signals), or at `"http.handler.before"` |
| `INJECTION_PRIORITY` | `int` | `-1000` | The priority among the handlers of this signal |
| `INJECTION_LOAD_CUSTOM_CONSTANTS` | `bool` | `False` | Whether the application's own settings can be [injected as constants](injection.md#constants) |

### `SWAGGER_UI_CONFIGURATION`

The default is

```python
{
    "apisSorter": "alpha",
    "operationsSorter": "alpha",
    "docExpansion": "full",
}
```

A dictionary of your own replaces all of it.

<!-- from: guide/content/en/plugins/sanic-ext/configuration.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
