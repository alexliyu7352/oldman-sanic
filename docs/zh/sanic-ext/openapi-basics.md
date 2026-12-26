# OpenAPI

Sanic Extensions 会按 [OpenAPI 3.0](https://swagger.io/specification/v3/) 格式生成 API 的描述，并提供展示它的页面。无需任何设置：

```python
from sanic import Sanic

app = Sanic("MyApp")

# 添加你的路由
```

- [http://localhost:8000/docs](http://localhost:8000/docs) 显示 Redoc
- [http://localhost:8000/docs/redoc](http://localhost:8000/docs/redoc)
- [http://localhost:8000/docs/swagger](http://localhost:8000/docs/swagger)
- [http://localhost:8000/docs/openapi.json](http://localhost:8000/docs/openapi.json) 即描述本身

地址以及各页面是否存在，都可以[配置](openapi-ui.md)。`app.config.OAS = False` 会全部关闭。

[Redoc](https://github.com/Redocly/redoc)：

![Redoc](../../images/sanic-ext-redoc.png)

[Swagger UI](https://github.com/swagger-api/swagger-ui)：

![Swagger UI](../../images/sanic-ext-swagger.png)

> [!NOTE]
> 浏览器会从公共服务器加载 Redoc、Swagger UI 及其字体。对于无法访问这些服务器的网络，请把 `OAS_UI_REDOC_CDN_URL` 与 `OAS_UI_SWAGGER_CDN_URL` 设为你自己的地址。

## 标题、版本与描述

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

不调用这个方法时，标题为 `API`，版本为 `1.0.0`。也可以在配置中设置，即 `API_TITLE`、`API_VERSION` 与 `API_DESCRIPTION`。

## 路由的描述从哪来

描述由三个来源合并而成。它们有不同时，列表中靠后的来源会取代靠前的：

1. 路由本身：它的路径、方法、路径参数与名称，以及它所属蓝图的名称（作为标签）
2. 处理函数的[文档字符串](openapi-autodoc.md)
3. 处理函数的[装饰器](openapi-decorators.md)

<!-- source: en/sanic-ext/openapi-basics.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/openapi/basics.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
