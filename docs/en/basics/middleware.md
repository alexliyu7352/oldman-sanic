# Middleware

Whereas listeners allow you to attach functionality to the lifecycle of a worker process, middleware allows you to attach functionality to the lifecycle of an HTTP stream.

```python
@app.on_request
async def example(request):
    print("I execute before the handler.")
```

You can execute middleware either _before_ the handler is executed, or _after_.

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
Worker->>Worker: Incoming HTTP request
loop
    Worker->>Middleware: @app.on_request
    Middleware->>MiddlewareHandler: Invoke middleware handler
    MiddlewareHandler-->>Worker: Return response (optional)
end
Worker->>RouteHandler: Invoke route handler
RouteHandler->>Worker: Return response
loop
    Worker->>Middleware: @app.on_response
    Middleware->>MiddlewareHandler: Invoke middleware handler
    MiddlewareHandler-->>Worker: Return response (optional)
end
Note over Worker: Deliver response
```

## Attaching middleware

Declare when the middleware is to run: on the `request` or on the `response`.

```python
async def extract_user(request):
    request.ctx.user = await extract_user_from_request(request)

app.register_middleware(extract_user, "request")
```

The `Sanic` instance also has a decorator for this.

```python
@app.middleware("request")
async def extract_user(request):
    request.ctx.user = await extract_user_from_request(request)
```

Response middleware receives both the `request` and `response` arguments.

```python
@app.middleware('response')
async def prevent_xss(request, response):
    response.headers["x-xss-protection"] = "1; mode=block"
```

There are also the shorter decorators `on_request` and `on_response`, which an editor can complete. This is the preferred usage.

```python
@app.on_request
async def extract_user(request):
    ...

@app.on_response
async def prevent_xss(request, response):
    ...
```

## Modification

Middleware can modify the request or response parameter it is given, _as long as it does not return it_.

#### Order of execution

1. Request middleware: `add_key`
2. Route handler: `index`
3. Response middleware: `prevent_xss`
4. Response middleware: `custom_banner`

```python
@app.on_request
async def add_key(request):
    # Arbitrary data may be stored in request context:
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

You can also modify `request.match_info`, for example to convert `a-slug` to `a_slug` in middleware.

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

## Responding early

If middleware returns an `HTTPResponse` object, that response is returned to the client. If request middleware does so, the remaining request middleware and the route handler are **not** called, but the response middleware still runs. If response middleware does so, the remaining response middleware does not run.

> [!TIP]
> A middleware function can return `None` to end early and let the request continue as normal.

```python
@app.on_request
async def halt_request(request):
    return text("I halted the request")

@app.on_response
async def halt_response(request, response):
    return text("I halted the response")
```

An exception raised in response middleware goes to the error handler, like one raised in the route handler. Without a handler of your own for it, the client receives status 500. The error response does not pass through the response middleware.

> [!NOTE]
> **Different from Sanic**
> Sanic only logs the exception and sends the original response.

## Order of execution

Request middleware is executed in the order declared. Response middleware is executed in **reverse order**.

With the following setup, a request to `/handler` prints the lines shown below it.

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

### Middleware priority

You can change the order of middleware by giving it a priority in its declaration. The default priority is `0`. Request middleware with a higher value runs earlier. Because response middleware runs in reverse order, response middleware with a higher value runs later.

```python
@app.on_request
async def low_priority(request):
    ...

@app.on_request(priority=99)
async def high_priority(request):
    ...
```

<!-- from: guide/content/en/guide/basics/middleware.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
