# 页面

有 Redoc 与 Swagger UI 的页面。默认存在以下地址：

- `/docs`：Redoc
- `/docs/redoc`
- `/docs/swagger`
- `/docs/openapi.json`：API 的描述
- `/docs/swagger-config`：Swagger UI 的配置

## 设置

| 设置 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `OAS_UI_DEFAULT` | `Optional[str]` | `"redoc"` | `/docs` 处的页面：`redoc`、`swagger`，或 `None`（不设页面） |
| `OAS_UI_REDOC` | `bool` | `True` | 是否有 Redoc 的页面 |
| `OAS_UI_SWAGGER` | `bool` | `True` | 是否有 Swagger UI 的页面 |
| `OAS_URL_PREFIX` | `str` | `"/docs"` | 所有地址的前缀 |
| `OAS_URI_TO_JSON` | `str` | `"/openapi.json"` | 描述的地址 |
| `OAS_URI_TO_REDOC` | `str` | `"/redoc"` | Redoc 页面的地址 |
| `OAS_URI_TO_SWAGGER` | `str` | `"/swagger"` | Swagger UI 页面的地址 |
| `OAS_URI_TO_CONFIG` | `str` | `"/swagger-config"` | Swagger UI 配置的地址 |
| `OAS_UI_REDOC_CDN_URL` | `str` | 在 `cdn.redoc.ly` 上的最新版本 | Redoc 脚本的地址，版本 2 或 3 |
| `OAS_UI_REDOC_HTML_TITLE` | `str` | `"ReDoc"` | 页面的标题 |
| `OAS_UI_REDOC_CUSTOM_CSS` | `str` | `""` | 页面的 CSS |
| `OAS_UI_SWAGGER_CDN_URL` | `str` | `cdnjs.cloudflare.com` 上的 `swagger-ui` | Swagger UI 的地址，不含版本号 |
| `OAS_UI_SWAGGER_VERSION` | `str` | `"4.10.3"` | Swagger UI 的版本 |
| `OAS_UI_SWAGGER_HTML_TITLE` | `str` | `"OpenAPI Swagger"` | 页面的标题 |
| `OAS_UI_SWAGGER_CUSTOM_CSS` | `str` | `""` | 页面的 CSS |
| `OAS_UI_SWAGGER_OAUTH2_REDIRECT` | `str` | `"/oauth2-redirect.html"` | OAuth 2 服务器把浏览器送回的地址 |
| `SWAGGER_UI_CONFIGURATION` | `dict` | 见[配置](configuration.md#swagger_ui_configuration) | Swagger UI 的[参数](https://swagger.io/docs/open-source-tools/swagger-ui/usage/configuration/) |
| `OAS_PATH_TO_REDOC_HTML` | `Optional[str]` | `None` | Redoc 页面所用的 HTML 文件，由你自己提供 |
| `OAS_PATH_TO_SWAGGER_HTML` | `Optional[str]` | `None` | Swagger UI 页面所用的 HTML 文件，由你自己提供 |
| `OAS_CUSTOM_FILE` | `Optional[str]` | `None` | 用作描述的 JSON 文件，代替自动生成的描述 |
| `OAS_IGNORE_HEAD` | `bool` | `True` | 是否在描述中略去 `HEAD` |
| `OAS_IGNORE_OPTIONS` | `bool` | `True` | 是否在描述中略去 `OPTIONS` |

`API_TITLE`、`API_VERSION` 与 `API_DESCRIPTION` 见 [OpenAPI](openapi-basics.md#标题版本与描述)。

<!-- source: en/sanic-ext/openapi-ui.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/openapi/ui.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
