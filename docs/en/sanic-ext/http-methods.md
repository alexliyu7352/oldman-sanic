# HTTP Methods

## Automatic handlers

`HEAD` requests are answered for every `GET` route, and `OPTIONS` requests for every route. oldman-server does this itself, so there are no additional routes for them. `TRACE` handlers are added if you switch them on. A handler that you write yourself is not replaced.

### HEAD

- **Configuration**: `HTTP_AUTO_HEAD` (default `True`)
- **MDN**: [HEAD](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/HEAD)

The answer to `HEAD` has the headers that the answer to `GET` has, and no body.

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

- **Configuration**: `HTTP_AUTO_OPTIONS` (default `True`)
- **MDN**: [OPTIONS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/OPTIONS)

The answer to `OPTIONS` names the methods of the route.

```
$ curl localhost:8000 -X OPTIONS -i
HTTP/1.1 204 No Content
Allow: GET, HEAD, OPTIONS
Connection: keep-alive
```

Browsers send such a request before some cross-origin requests. See [CORS](http-cors.md).

In middleware, `request.route` is a route of its own, whose name ends with `_options`. Its `ctx` is empty, so that a check for a mark in the `ctx` of your route, such as one for the login, does not stop the browser's request. For `HEAD`, `request.route` is the `GET` route: its name has no `_head` at the end, as it has with Sanic Extensions.

With `HTTP_AUTO_OPTIONS = False`, such requests get the status 405. An application that allows origins needs `CORS_AUTOMATIC_OPTIONS = False` as well, and answers preflight requests itself. Without it, the application does not start.

### TRACE

- **Configuration**: `HTTP_AUTO_TRACE` (default `False`). It needs `HTTP_ALL_METHODS`, which is on by default.
- **MDN**: [TRACE](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/TRACE)

The answer to `TRACE` is the request as the server received it. Behind a proxy it shows what the proxy changes.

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

The headers in `TRACE_EXCLUDED_HEADERS` are left out, by default `authorization` and `cookie`.

## TRACE and CONNECT

Without the extensions, routes can have the methods [GET](../basics/routing.md#get), [POST](../basics/routing.md#post), [PUT](../basics/routing.md#put), [HEAD](../basics/routing.md#head), [OPTIONS](../basics/routing.md#options), [PATCH](../basics/routing.md#patch) and [DELETE](../basics/routing.md#delete). With them, `TRACE` and `CONNECT` are allowed too. There is no `@app.trace` or `@app.connect`: use `@app.route`.

```python
from sanic.response import empty

app.extend()  # before the first of these routes

@app.route("/", methods=["trace", "connect"])
async def handler(_):
    return empty()
```

`HTTP_ALL_METHODS = False` switches this off.

<!-- from: guide/content/en/plugins/sanic-ext/http/methods.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
