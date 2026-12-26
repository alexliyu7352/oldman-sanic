# OpenAPI

The extensions generate a description of your API in the [OpenAPI 3.0](https://swagger.io/specification/v3/) format, and serve pages that show it. There is nothing to set up:

```python
from sanic import Sanic

app = Sanic("MyApp")

# Add your routes
```

- [http://localhost:8000/docs](http://localhost:8000/docs) shows Redoc
- [http://localhost:8000/docs/redoc](http://localhost:8000/docs/redoc)
- [http://localhost:8000/docs/swagger](http://localhost:8000/docs/swagger)
- [http://localhost:8000/docs/openapi.json](http://localhost:8000/docs/openapi.json) is the description itself

The addresses, and which of the pages exist, can be [configured](openapi-ui.md). `app.config.OAS = False` switches all of it off.

[Redoc](https://github.com/Redocly/redoc):

![Redoc](../../images/sanic-ext-redoc.png)

[Swagger UI](https://github.com/swagger-api/swagger-ui):

![Swagger UI](../../images/sanic-ext-swagger.png)

> [!NOTE]
> The browser loads Redoc, Swagger UI and their fonts from public servers. For a network without access to these, set `OAS_UI_REDOC_CDN_URL` and `OAS_UI_SWAGGER_CDN_URL` to addresses of your own.

## Title, version and description

```python
from textwrap import dedent

app.ext.openapi.describe(
    "Testing API",
    version="1.2.3",
    description=dedent(
        """
        # Info
        This is a description. It is a good place for general documentation.

        **MARKDOWN** is supported.
        """
    ),
)
```

Without this call the title is `API` and the version `1.0.0`. They can also be set in the configuration, as `API_TITLE`, `API_VERSION` and `API_DESCRIPTION`.

## What describes a route

Three sources are put together. Where they differ, a later one in this list replaces an earlier one:

1. The route: its path, methods, path parameters and name, and the name of its blueprint as a tag
2. The [docstring](openapi-autodoc.md) of the handler
3. The [decorators](openapi-decorators.md) of the handler

<!-- from: guide/content/en/plugins/sanic-ext/openapi/basics.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
