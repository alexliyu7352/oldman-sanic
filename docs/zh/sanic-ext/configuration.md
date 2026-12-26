# 配置

扩展的设置位于 `app.config` 中，与[应用的设置](../running/configuration.md)放在一起，设置方式相同：

```python
app = Sanic("MyApp")
app.config.OAS_URL_PREFIX = "/apidocs"
```

在扩展加载之前设置它们。扩展在程序第一次使用 `app.ext` 或 `app.extend()` 时加载；若没有用到，则在服务器启动时加载。

## 通过 `extend()` 设置

`app.extend()` 会加载扩展，并接受同样的设置，只是名称用小写。设置可以是关键字参数、字典，或 `Config` 类的对象（其参数可由编辑器自动补全）：

```python
from sanic_ext import Config

app.extend(oas_url_prefix="/apidocs")
app.extend(config={"oas_url_prefix": "/apidocs"})
app.extend(config=Config(oas_url_prefix="/apidocs"))
```

每个应用只用其中一行即可。若 `app.config` 中已有某个设置，则以该值为准。

> [!NOTE]
> **与 Sanic 不同**
>
> `app.extend()` 的关键字参数会生效。Sanic Extensions 25.12.0 会忽略它们。

## 设置

各个扩展的页面有详细说明。

| 设置 | 页面 |
|---|---|
| `AUTO_EXTEND` | [入门](getting-started.md#扩展应用) |
| `CORS`、`CORS_*` | [HTTP：CORS](http-cors.md) |
| `HEALTH`、`HEALTH_*` | [健康监视](health-monitor.md) |
| `HTTP_AUTO_*`、`HTTP_ALL_METHODS`、`TRACE_EXCLUDED_HEADERS` | [HTTP：方法](http-methods.md) |
| `INJECTION_*` | [依赖注入](injection.md)，以及下文 |
| `LOGGING`、`LOGGING_QUEUE_MAX_SIZE`、`LOGGERS` | [后台日志](logger.md) |
| `OAS`、`OAS_*`、`SWAGGER_UI_CONFIGURATION` | [OpenAPI：UI](openapi-ui.md)，以及下文 |
| `TEMPLATING_*` | [模板：Jinja](templating-jinja.md#配置) |

以下设置没有单独的页面：

| 键 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `OAS` | `bool` | `True` | 是否生成 API 描述 |
| `OAS_AUTODOC` | `bool` | `True` | 处理函数的[文档字符串](openapi-autodoc.md)是否计入描述 |
| `INJECTION_SIGNAL` | `str` | `"http.routing.after"` | 在哪个[信号](../advanced/signals.md#内置信号)上创建参数，可以是 `"http.handler.before"` |
| `INJECTION_PRIORITY` | `int` | `-1000` | 在该信号的各处理函数之间的优先级 |
| `INJECTION_LOAD_CUSTOM_CONSTANTS` | `bool` | `False` | 应用自己的设置是否可以[作为常量注入](injection.md#常量) |

### `SWAGGER_UI_CONFIGURATION`

默认值为

```python
{
    "apisSorter": "alpha",
    "operationsSorter": "alpha",
    "docExpansion": "full",
}
```

自己的字典会整体替换默认值。

<!-- source: en/sanic-ext/configuration.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/configuration.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
