# HTTP 方法

## 自动处理函数

每个 `GET` 路由都会响应 `HEAD` 请求，每个路由都会响应 `OPTIONS` 请求。这些由 oldman-server 自己完成，因此无需为它们添加额外的路由。若开启，还会添加 `TRACE` 处理函数。你自己写的处理函数不会被替换。

### HEAD

- **配置**：`HTTP_AUTO_HEAD`（默认 `True`）
- **MDN**：[HEAD](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/HEAD)

对 `HEAD` 的响应带有与 `GET` 响应相同的标头，但没有正文。

```python
@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

```
$ curl localhost:8000 --head
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Content-Length: 13
Connection: keep-alive
```

### OPTIONS

- **配置**：`HTTP_AUTO_OPTIONS`（默认 `True`）
- **MDN**：[OPTIONS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/OPTIONS)

对 `OPTIONS` 的响应列出该路由的方法。

```
$ curl localhost:8000 -X OPTIONS -i
HTTP/1.1 204 No Content
Allow: GET, HEAD, OPTIONS
Connection: keep-alive
```

浏览器会在某些跨来源请求之前发送这种请求。见 [CORS](http-cors.md)。

在中间件中，`request.route` 是一个单独的路由，其名称以 `_options` 结尾。它的 `ctx` 为空，因此检查路由 `ctx` 中标记（例如登录检查）的代码不会拦住浏览器的请求。对于 `HEAD`，`request.route` 是 `GET` 路由：它的名称末尾没有 `_head`，而在 Sanic Extensions 中则有。

设置 `HTTP_AUTO_OPTIONS = False` 后，此类请求得到 405 状态码。允许来源的应用还需要设置 `CORS_AUTOMATIC_OPTIONS = False`，并自己响应预检请求。否则应用无法启动。

### TRACE

- **配置**：`HTTP_AUTO_TRACE`（默认 `False`）。它需要 `HTTP_ALL_METHODS`，该设置默认开启。
- **MDN**：[TRACE](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/TRACE)

对 `TRACE` 的响应就是服务器收到的请求。经过代理时，它会显示代理做了哪些改动。

```python
from sanic_ext import Config

app.extend(config=Config(http_auto_trace=True))
```

```
$ curl localhost:8000 -X TRACE
TRACE / HTTP/1.1
Host: localhost:8000
User-Agent: curl/7.68.0
Accept: */*
```

`TRACE_EXCLUDED_HEADERS` 中的标头会被略去，默认为 `authorization` 和 `cookie`。

## TRACE 与 CONNECT

不使用扩展时，路由可用的方法有 [GET](../basics/routing.md#get)、[POST](../basics/routing.md#post)、[PUT](../basics/routing.md#put)、[HEAD](../basics/routing.md#head)、[OPTIONS](../basics/routing.md#options)、[PATCH](../basics/routing.md#patch) 和 [DELETE](../basics/routing.md#delete)。使用扩展后，`TRACE` 与 `CONNECT` 也可用。没有 `@app.trace` 或 `@app.connect`，请使用 `@app.route`。

```python
from sanic.response import empty

app.extend()  # 要写在第一个这样的路由之前

@app.route("/", methods=["trace", "connect"])
async def handler(_):
    return empty()
```

`HTTP_ALL_METHODS = False` 可关闭此功能。

<!-- source: en/sanic-ext/http-methods.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/http/methods.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
