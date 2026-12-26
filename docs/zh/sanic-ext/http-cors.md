# CORS

浏览器不允许一个来源的页面读取另一个来源的响应，除非后者通过*跨来源资源共享*（*Cross-Origin Resource Sharing*，CORS）标头允许。例如，应用的页面位于 `https://portal.example.com`，而 API 位于 `https://api.example.com` 时，就需要这些标头。MDN 有[一篇入门介绍](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)。

设置的名称与 [sanic-cors](https://github.com/ashleysommer/sanic-cors) 相同，因此应用通常无需改动配置即可迁移过来。

## 基本用法

扩展默认处理 CORS，但在设置 `CORS_ORIGINS` 之前，不允许任何来源。

```python
from sanic import Sanic, text

app = Sanic("MyApp")
app.config.CORS_ORIGINS = "http://foobar.com,http://bar.com"

@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

对来自允许来源的请求，响应带有该标头：

```
$ curl localhost:8000 -i -H "Origin: http://bar.com"
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Access-Control-Allow-Origin: http://bar.com
Vary: Origin
Content-Length: 13
Connection: keep-alive

Hello, world.
```

有些请求，浏览器会先用 `OPTIONS` 询问，这称为预检请求（preflight request）：

```
$ curl localhost:8000 -i -X OPTIONS -H "Origin: http://bar.com" -H "Access-Control-Request-Method: GET"
HTTP/1.1 204 No Content
Access-Control-Allow-Methods: GET, HEAD, POST, PUT, PATCH, DELETE
Access-Control-Allow-Headers: *
Access-Control-Max-Age: 5
Access-Control-Allow-Origin: http://bar.com
Vary: Origin
Connection: keep-alive
```

对不允许的来源的响应，除 `Vary` 外没有这些标头。处理函数仍会被调用，是浏览器阻止页面读取该响应。

标头由 oldman-server（oldman-sanic 底下的服务器）添加。应用启动时，它把设置转换为完整的标头行，附加到它写出的每个响应上，不运行任何 Python 代码。错误响应也带有这些标头，但服务器在读完请求标头之前就拒绝请求的情况除外，例如 URL 过长的请求。预检请求在中间件之前响应，因此认证中间件不会误拒它们。你为 `OPTIONS` 写的处理函数同样看不到预检请求。设置 `CORS_AUTOMATIC_OPTIONS = False` 后，它才能看到。

若处理函数或中间件自己为设置不允许的来源写入 `Access-Control-Allow-Origin`，该标头会被保留，`CORS_EXPOSE_HEADERS` 与 `CORS_SUPPORTS_CREDENTIALS` 也同样作用于该响应。

## 配置

| 键 | 类型 | 默认值 | 说明 |
|--|--|--|--|
| `CORS` | `bool` | `True` | 扩展是否处理 CORS |
| `CORS_ORIGINS` | `str`、`List[str]`、`re.Pattern` | `""` | 允许的来源。`"*"` 允许所有来源。 |
| `CORS_ALLOW_HEADERS` | `str` 或 `List[str]` | `"*"` | 允许的请求标头：`access-control-allow-headers` |
| `CORS_METHODS` | `str` 或 `List[str]` | `""` | 允许的方法：`access-control-allow-methods`。为空时允许全部方法。 |
| `CORS_EXPOSE_HEADERS` | `str` 或 `List[str]` | `""` | 页面可以读取的响应标头：`access-control-expose-headers` |
| `CORS_MAX_AGE` | `str`、`int`、`timedelta` | `5` | 浏览器可以把预检请求的响应缓存多少秒：`access-control-max-age`。为 `0` 时不发送该标头。 |
| `CORS_SUPPORTS_CREDENTIALS` | `bool` | `False` | 是否允许带 cookie 的请求：`access-control-allow-credentials`。不能与来源 `"*"` 同用。 |
| `CORS_AUTOMATIC_OPTIONS` | `bool` | `True` | 是否响应预检请求。为 `False` 时由应用自己响应。 |
| `CORS_SEND_WILDCARD` | `bool` | `False` | 在允许所有来源并使用 `@cors(supports_credentials=True)` 的地方，是否也回应 `*`。对带 cookie 的请求，浏览器不接受这样的响应。 |
| `CORS_ALWAYS_SEND`、`CORS_VARY_HEADER` | `bool` | `True` | 已弃用：没有作用。 |

`List[str]` 可以是 `list`、`set`、`frozenset` 或 `tuple`。字符串可以是以逗号分隔的列表。

对于带 cookie 的请求，浏览器把允许的标头和方法中的 `*` 当作一个普通名称，而不是通配符。因此，设置了 `CORS_SUPPORTS_CREDENTIALS` 时，预检请求的响应因此改用浏览器询问的标头和该路由的方法，所以 `"*"` 在那里也能允许全部。Sanic Extensions 发送的是 `*`，浏览器会拒绝该请求。

> [!CAUTION]
> 设为 `"*"` 时，每个网站都能在访问者的浏览器中读取应用的响应。只用于公开数据。

> [!NOTE]
> 没有 CORS 设置的应用会使用服务器的设置（`OLDMAN_SERVER_CORS_*`），前提是你设置了这些[环境变量](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/configuration.md#cors)。

### 何时由 Python 添加标头

在以下情况下，与 Sanic Extensions 一样，由 Python 编写的中间件会为整个应用添加标头。每个请求会多花一些时间，预检请求也会经过应用的中间件。带有 [`cors=`](#corsoldman-server-的接口) 的路由不受影响：服务器无论如何都会为它们添加标头，并且在所有中间件之后添加。

- 应用还有其他响应中间件，它可能会删除标头，或允许的来源更少。
- 它以另一种方式看到响应：有针对信号 `http.lifecycle.response`、`http.middleware.before` 或 `http.middleware.after` 的处理函数；有覆盖 `dispatch()` 的自定义类，或覆盖 `Sanic` 中运行响应中间件的方法；或有覆盖 `respond()` 的请求类。
- 来源是正则表达式。它必须匹配来源的开头，因此要以 `$` 结尾。子域名不需要它，见下文的 `cors=`。
- 来源不是 `scheme://host[:port]` 的形式，例如 `"null"`。
- 在 `supports_credentials=True` 的路由上使用每个来源（`"*"`），或在带凭据时在 `CORS_METHODS` 或 `CORS_EXPOSE_HEADERS` 中使用 `"*"`。
- `CORS_AUTOMATIC_OPTIONS = False`。

在这些情况下，若响应中间件引发异常，该错误响应没有 CORS 标头，因为之后不再运行其他响应中间件。

调用 `await request.respond()` 的处理函数，在任何情况下拿到的响应都已带有标头。它可以在发送响应之前修改这些标头。

> [!NOTE]
> 有两种少见的响应方式，应用代码看不到服务器要添加的标头：直接调用的 `request.stream.respond()`，以及自己的 `send()` 或 `processed_headers` 会读取标头的响应类。服务器在写出这些响应时才添加标头。若有人在类中直接替换 `Request.respond`，原生主机不会为处理函数返回的响应调用这个替换的函数。

## 路由的设置

装饰器 `cors` 替换单个路由的设置。它的参数有 `origin`、`expose_headers`、`allow_headers`、`allow_methods`、`supports_credentials` 和 `max_age`。

```python
from sanic_ext import cors

app.config.CORS_ORIGINS = "https://foo.com"

@app.get("/", host="bar.com")
@cors(origin="https://bar.com")
async def hello_world(request):
    return text("Hello, world.")
```

> [!CAUTION]
> 若 `origin="*"` 且 `supports_credentials=True`，每个网站都能读取登录访问者在该路由得到的内容。它们带 cookie 的请求只能携带 `allow_headers` 所列的附加标头，因此默认会拒绝 `Content-Type: application/json`。如果知道来源，就把它们列出来。

## `cors=`，oldman-server 的接口

路由可以在声明中指定自己的 CORS 策略。新代码优先使用这种写法：`@cors` 是为从 Sanic Extensions 迁移过来的应用保留的。

```python
from oldman_server import CORS

@app.get("/report", cors=CORS(origins="https://*.example.com", credentials=True))
async def report(request):
    return text("Report")

@app.get("/internal", cors=False)
async def internal(request):
    return text("Internal")
```

`https://*.example.com` 允许 `example.com` 的每个子域名。`CORS` 的参数有 `origins`、`credentials`、`methods`、`headers`、`expose` 和 `max_age`。省略的参数使用应用设置的值。若 `CORS` 无法使用该值（例如来源是正则表达式），应用无法启动，错误信息会指出应补充哪个参数。`cors=False` 为该路由关闭 CORS。

服务器总会为这些路由添加标头，不论应用有什么中间件。中间件无法改变它们。

蓝图和静态文件也有这个参数。若路由同时有 `cors=` 与 `@cors`，以 `cors=` 为准。

<!-- source: en/sanic-ext/http-cors.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/http/cors.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
