# 入门

Sanic Extensions 为应用增加以下功能：

- 以 OpenAPI 格式生成的 API 文档，附 Redoc 与 Swagger
- 查询参数、表单和 JSON 正文的校验
- 把依赖注入到路由处理函数
- CORS 标头
- Jinja 模板渲染
- 端点响应的序列化器
- 自动的 `TRACE` 处理函数、显示工作进程状态的地址，以及后台日志

## 安装

```sh
pip install "oldman-sanic[ext]"
```

这会安装 `sanic-ext`，以及 Sanic 自己的包和 PyYAML。若环境中已有 `sanic-ext`，则无需再安装。

> [!NOTE]
> **与 Sanic 不同**
>
> `import sanic_ext` 加载的是 oldman-sanic 自带的副本，而不是已安装的包，无论已安装的是什么版本。已安装的包只表示程序需要扩展：没有它，`sanic_ext` 就不存在。环境中设了 `OLDMAN_SANIC=off` 时，程序在 Sanic 与已安装的扩展上运行。

Jinja、pydantic、attrs 与 msgspec 是可选的，安装你用到的即可。

## 扩展应用

应用会自行加载扩展。[入门](../getting-started.md)中的程序无需改动：

```python
from sanic import Sanic
from sanic.response import text

app = Sanic("MyHelloWorldApp")

@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

该应用的 API 文档位于 [http://localhost:8000/docs](http://localhost:8000/docs)。

扩展的对象是 `app.ext`。要[配置](configuration.md)它们，可以在 `app.config` 中设置值，或调用 `app.extend()`：

```python
app = Sanic("MyHelloWorldApp")
app.extend(config={"oas_url_prefix": "/apidocs"})
```

不应加载扩展的应用，即使安装了 `sanic-ext`，也可以设置 `AUTO_EXTEND`：

```python
app.config.AUTO_EXTEND = False
```

## 与 sanic-ext 25.12.0 的不同

为 sanic-ext 25.12.0 编写的应用无需改动。部分功能由 oldman-server（oldman-sanic 底下的服务器）完成，部分问题已修正。

**由服务器完成**

- `HEAD` 与 `OPTIONS` 请求[无需额外路由](http-methods.md)即可响应。`HTTP_AUTO_HEAD` 与 `HTTP_AUTO_OPTIONS` 仍可开关它们。
- [CORS](http-cors.md) 标头在处理函数之后添加，不运行 Python 代码，错误响应也带有。预检请求在中间件以及你为 `OPTIONS` 写的处理函数之前就已响应。若应用带有响应中间件，或使用某些设置，则需要[较慢的 Python 方式](http-cors.md#何时由-python-添加标头)。
- [健康监视](health-monitor.md)由工作进程管理器负责，它会立即结束被阻塞的工作进程。

**已弃用的设置**

它们仍被接受，日志会说明应改用什么：`HEALTH_MAX_MISSES`、`HEALTH_MISSED_THRESHHOLD`、`HEALTH_REPORT_INTERVAL`、`CORS_ALWAYS_SEND` 与 `CORS_VARY_HEADER`。

**整体修正**

- 扩展可以不装 `pydantic` 使用。
- 未安装 Jinja 时，`app.ext.template()` 的错误信息会说明缺少的是 Jinja。
- 设置可以[作为关键字参数传给 `app.extend()`](configuration.md#通过-extend-设置)。
- [后台日志](logger.md)可用于文件处理器、自己的日志记录器，并且会一直写出到最后一条记录。
- 未被使用的[依赖注入](injection.md#开销)不会拖慢请求。
- `HTTP_AUTO_TRACE` 支持多个路由，也支持带参数的路由。
- CORS 设置可以是用逗号分隔的字符串列表，逗号后可以带空格（`"X-One, X-Two"`），来源可以是元组或集合。
- `list[Client]` 这类类型可以[注入到另一个依赖](injection.md#泛型)中。

**校验修正**

- 在数据类或 attrs 类中，`?flag=false` 对 `bool` 为假。原先每个文本都为真。
- 每个接受多个值的字段都接受 `?tag=a`。裸 `list`、`Optional[list[str]]`、`set[str]` 以及带别名的字段，原先都会以 400 响应。
- `openapi.body(..., validate=True)` 接受用媒体类型描述或作为组件描述的正文。原先每个请求都以 400 响应。

**API 文档修正**

- Redoc 页面可以使用 Redoc 3（默认地址现在提供的版本），也可以使用 Redoc 2。
- 路由的每个方法都有自己的 `operationId`，如 `get~handler` 与 `post~handler`。原先它们都相同。改动之后，重新从文档生成的客户端，函数名可能与以前不同。
- 带有共同基类的视图各自有自己的描述。
- 文档字符串中的标签也可用于蓝图。蓝图的名称是没有其他标签的路由的标签。
- 装饰器可用于 WebSocket 处理函数。
- `openapi.exclude(bp=...)` 可在蓝图注册之前使用。
- `openapi.component()` 接受字典、响应和正文。用作组件的类，会在每个使用处被引用。
- 示例、标头与链接都是文档的一部分。原先它们会被无提示地略去。

<!-- source: en/sanic-ext/getting-started.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/getting-started.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
