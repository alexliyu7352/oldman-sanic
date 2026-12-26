# UI

There are pages for Redoc and for Swagger UI. By default these addresses exist:

- `/docs`: Redoc
- `/docs/redoc`
- `/docs/swagger`
- `/docs/openapi.json`: the description of the API
- `/docs/swagger-config`: the configuration of Swagger UI

## Settings

| Key | Type | Default | Description |
|---|---|---|---|
| `OAS_UI_DEFAULT` | `Optional[str]` | `"redoc"` | The page at `/docs`: `redoc`, `swagger`, or `None` for no page |
| `OAS_UI_REDOC` | `bool` | `True` | Whether there is a page for Redoc |
| `OAS_UI_SWAGGER` | `bool` | `True` | Whether there is a page for Swagger UI |
| `OAS_URL_PREFIX` | `str` | `"/docs"` | The first part of all addresses |
| `OAS_URI_TO_JSON` | `str` | `"/openapi.json"` | The address of the description |
| `OAS_URI_TO_REDOC` | `str` | `"/redoc"` | The address of the Redoc page |
| `OAS_URI_TO_SWAGGER` | `str` | `"/swagger"` | The address of the Swagger UI page |
| `OAS_URI_TO_CONFIG` | `str` | `"/swagger-config"` | The address of the configuration of Swagger UI |
| `OAS_UI_REDOC_CDN_URL` | `str` | the latest version at `cdn.redoc.ly` | The address of Redoc's script, version 2 or 3 |
| `OAS_UI_REDOC_HTML_TITLE` | `str` | `"ReDoc"` | The title of the page |
| `OAS_UI_REDOC_CUSTOM_CSS` | `str` | `""` | CSS for the page |
| `OAS_UI_SWAGGER_CDN_URL` | `str` | `swagger-ui` at `cdnjs.cloudflare.com` | The address of Swagger UI, without the version |
| `OAS_UI_SWAGGER_VERSION` | `str` | `"4.10.3"` | The version of Swagger UI |
| `OAS_UI_SWAGGER_HTML_TITLE` | `str` | `"OpenAPI Swagger"` | The title of the page |
| `OAS_UI_SWAGGER_CUSTOM_CSS` | `str` | `""` | CSS for the page |
| `OAS_UI_SWAGGER_OAUTH2_REDIRECT` | `str` | `"/oauth2-redirect.html"` | The address to which an OAuth 2 server sends the browser back |
| `SWAGGER_UI_CONFIGURATION` | `dict` | see [Configuration](configuration.md#swagger_ui_configuration) | [Parameters](https://swagger.io/docs/open-source-tools/swagger-ui/usage/configuration/) of Swagger UI |
| `OAS_PATH_TO_REDOC_HTML` | `Optional[str]` | `None` | A file with HTML of your own for the Redoc page |
| `OAS_PATH_TO_SWAGGER_HTML` | `Optional[str]` | `None` | A file with HTML of your own for the Swagger UI page |
| `OAS_CUSTOM_FILE` | `Optional[str]` | `None` | A JSON file to serve as the description, in place of the generated one |
| `OAS_IGNORE_HEAD` | `bool` | `True` | Whether to leave `HEAD` out of the description |
| `OAS_IGNORE_OPTIONS` | `bool` | `True` | Whether to leave `OPTIONS` out of the description |

`API_TITLE`, `API_VERSION` and `API_DESCRIPTION` are described in [OpenAPI](openapi-basics.md#title-version-and-description).

<!-- from: guide/content/en/plugins/sanic-ext/openapi/ui.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
