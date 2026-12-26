# 中间件

监听器让你把功能挂接到工作进程的生命周期上，中间件则让你把功能挂接到 HTTP 流的生命周期上。

```python
@app.on_request
async def example(request):
    print("I execute before the handler.")
```

中间件既可以在处理函数_之前_执行，也可以在它_之后_执行。

```python
@app.on_response
async def example(request, response):
    print("I execute after the handler.")
```

```mermaid
sequenceDiagram
autonumber
participant Worker
participant Middleware
participant MiddlewareHandler
participant RouteHandler
Worker->>Worker: 收到 HTTP 请求
loop
    Worker->>Middleware: @app.on_request
    Middleware->>MiddlewareHandler: 调用中间件处理函数
    MiddlewareHandler-->>Worker: 返回响应（可选）
end
Worker->>RouteHandler: 调用路由处理函数
RouteHandler->>Worker: 返回响应
loop
    Worker->>Middleware: @app.on_response
    Middleware->>MiddlewareHandler: 调用中间件处理函数
    MiddlewareHandler-->>Worker: 返回响应（可选）
end
Note over Worker: 发送响应
```

## 挂接中间件

声明中间件在何时运行：在 `request` 上，还是在 `response` 上。

```python
async def extract_user(request):
    request.ctx.user = await extract_user_from_request(request)

app.register_middleware(extract_user, "request")
```

`Sanic` 实例也有对应的装饰器。

```python
@app.middleware("request")
async def extract_user(request):
    request.ctx.user = await extract_user_from_request(request)
```

响应中间件同时接收 `request` 和 `response` 两个参数。

```python
@app.middleware('response')
async def prevent_xss(request, response):
    response.headers["x-xss-protection"] = "1; mode=block"
```

还有更简短的装饰器 `on_request` 和 `on_response`，编辑器可以自动补全。这是推荐的用法。

```python
@app.on_request
async def extract_user(request):
    ...

@app.on_response
async def prevent_xss(request, response):
    ...
```

## 修改

中间件可以修改它收到的 request 或 response 参数，_只要不把它返回_。

#### 执行顺序

1. 请求中间件：`add_key`
2. 路由处理函数：`index`
3. 响应中间件：`prevent_xss`
4. 响应中间件：`custom_banner`

```python
@app.on_request
async def add_key(request):
    # 可以把任意数据存入请求的上下文：
    request.ctx.foo = "bar"

@app.on_response
async def custom_banner(request, response):
    response.headers["Server"] = "Fake-Server"

@app.on_response
async def prevent_xss(request, response):
    response.headers["x-xss-protection"] = "1; mode=block"

@app.get("/")
async def index(request):
    return text(request.ctx.foo)

```

你还可以修改 `request.match_info`，例如在中间件中把 `a-slug` 转换为 `a_slug`。

```python
@app.on_request
def convert_slug_to_underscore(request: Request):
    request.match_info["slug"] = request.match_info["slug"].replace("-", "_")

@app.get("/<slug:slug>")
async def handler(request, slug):
    return text(slug)
```
```
$ curl localhost:9999/foo-bar-baz
foo_bar_baz
```

## 提前响应

如果中间件返回一个 `HTTPResponse` 对象，该响应就会返回给客户端。如果请求中间件这样做，之后的请求中间件和路由处理函数**都不会**被调用，但响应中间件仍然会运行。如果响应中间件这样做，之后的响应中间件则不会运行。

> [!TIP]
> 中间件函数可以返回 `None`，此时不提前结束，请求照常继续。

```python
@app.on_request
async def halt_request(request):
    return text("I halted the request")

@app.on_response
async def halt_response(request, response):
    return text("I halted the response")
```

响应中间件中抛出的异常会交给错误处理函数，与路由处理函数中抛出的异常一样。如果你没有为它提供处理函数，客户端会收到状态码 500。这个错误响应不会再经过响应中间件。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 只记录异常，并发送原来的响应。

## 执行顺序

请求中间件按声明的顺序执行。响应中间件按**相反的顺序**执行。

用下面的设置，对 `/handler` 的请求会打印其下方所示的各行。

```python
@app.on_request
async def middleware_1(request):
    print("middleware_1")

@app.on_request
async def middleware_2(request):
    print("middleware_2")

@app.on_response
async def middleware_3(request, response):
    print("middleware_3")

@app.on_response
async def middleware_4(request, response):
    print("middleware_4")

@app.get("/handler")
async def handler(request):
    print("~ handler ~")
    return text("Done.")
```

```text
middleware_1
middleware_2
~ handler ~
middleware_4
middleware_3
```

### 中间件优先级

你可以在声明中间件时指定优先级，以改变它们的执行顺序。默认优先级为 `0`。优先级数值较大的请求中间件先运行。由于响应中间件按相反顺序运行，优先级数值较大的响应中间件则后运行。

```python
@app.on_request
async def low_priority(request):
    ...

@app.on_request(priority=99)
async def high_priority(request):
    ...
```

<!-- source: en/basics/middleware.md @ dc027618 -->
<!-- from: guide/content/en/guide/basics/middleware.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
