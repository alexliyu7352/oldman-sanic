# CORS

A browser does not let a page of one origin read the answers of another one, unless that one allows it with *Cross-Origin Resource Sharing* (CORS) headers. An application needs them if its pages are at `https://portal.example.com`, for example, and its API is at `https://api.example.com`. MDN has [an introduction](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS).

The names of the settings are those of [sanic-cors](https://github.com/ashleysommer/sanic-cors), so an application can often change over without changing its configuration.

## Basic use

The extensions handle CORS by default, but no origin is allowed until you set `CORS_ORIGINS`.

```python
from sanic import Sanic, text

app = Sanic("MyApp")
app.config.CORS_ORIGINS = "http://foobar.com,http://bar.com"

@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

A request from an allowed origin is answered with the header:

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

For some requests the browser first asks with `OPTIONS`, which is called a preflight request:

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

The answer to an origin that is not allowed has none of these headers except `Vary`. The handler is called nevertheless: it is the browser that keeps the answer from the page.

The headers are added by oldman-server, the server under oldman-sanic. When the application starts, it turns the settings into the finished header lines, and appends them to each response that it writes, without running any Python code. Error responses have them as well, except where the server refuses a request before it has read its headers, such as one with a very long URL. Preflight requests are answered before the middleware, so an authentication middleware cannot refuse them by mistake. A handler of your own for `OPTIONS` does not see them either. With `CORS_AUTOMATIC_OPTIONS = False` it does.

If a handler or a middleware writes `Access-Control-Allow-Origin` itself, for an origin that the settings do not allow, it is kept, and `CORS_EXPOSE_HEADERS` and `CORS_SUPPORTS_CREDENTIALS` apply to that response too.

## Configuration

| Key | Type | Default | Description |
|--|--|--|--|
| `CORS` | `bool` | `True` | Whether the extensions handle CORS |
| `CORS_ORIGINS` | `str`, `List[str]`, `re.Pattern` | `""` | The origins that are allowed. `"*"` allows all of them. |
| `CORS_ALLOW_HEADERS` | `str` or `List[str]` | `"*"` | The request headers that are allowed: `access-control-allow-headers` |
| `CORS_METHODS` | `str` or `List[str]` | `""` | The methods that are allowed: `access-control-allow-methods`. If empty, all of them. |
| `CORS_EXPOSE_HEADERS` | `str` or `List[str]` | `""` | The response headers that a page can read: `access-control-expose-headers` |
| `CORS_MAX_AGE` | `str`, `int`, `timedelta` | `5` | For how many seconds the browser may keep the answer to a preflight request: `access-control-max-age`. With `0` the header is not sent. |
| `CORS_SUPPORTS_CREDENTIALS` | `bool` | `False` | Whether requests with cookies are allowed: `access-control-allow-credentials`. Not together with the origin `"*"`. |
| `CORS_AUTOMATIC_OPTIONS` | `bool` | `True` | Whether preflight requests are answered. With `False`, the application does it. |
| `CORS_SEND_WILDCARD` | `bool` | `False` | Whether to answer with `*` also where `@cors(supports_credentials=True)` is used while every origin is allowed. Browsers refuse such an answer to a request with cookies. |
| `CORS_ALWAYS_SEND`, `CORS_VARY_HEADER` | `bool` | `True` | Deprecated: they have no effect. |

`List[str]` can be a `list`, `set`, `frozenset` or `tuple`. A string can be a list with commas.

For requests with cookies, a browser takes `*` in the allowed headers and methods for a name. With `CORS_SUPPORTS_CREDENTIALS`, the answer to a preflight request therefore has the headers that the browser asked for and the methods of the route in its place, so `"*"` allows all of them there too. Sanic Extensions sends `*`, and the browser refuses the request.

> [!CAUTION]
> With `"*"`, every website can read the answers of the application in the browsers of its visitors. Use it for public data only.

> [!NOTE]
> An application without CORS settings gets those of the server, `OLDMAN_SERVER_CORS_*`, if you set these [environment variables](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/configuration.md#cors).

### When Python adds the headers

In the following cases a middleware written in Python adds the headers of the whole application, as in Sanic Extensions. Each request takes more time, and preflight requests pass through the middleware of the application. Routes with [`cors=`](#cors-the-interface-of-oldman-server) are not concerned: the server adds their headers in any case, and after all middleware.

- The application has other response middleware, which may remove the headers or allow fewer origins.
- It sees the responses in another way: it has a handler for the signal `http.lifecycle.response`, `http.middleware.before` or `http.middleware.after`, a class of its own that overrides `dispatch()` or the method of `Sanic` that runs the response middleware, or a request class that overrides `respond()`.
- A regular expression as an origin. It has to match the beginning of the origin, so end it with `$`. Subdomains do not need one: see `cors=` below.
- An origin that is not of the form `scheme://host[:port]`, such as `"null"`.
- Every origin (`"*"`) on a route with `supports_credentials=True`, and `"*"` in `CORS_METHODS` or `CORS_EXPOSE_HEADERS` together with credentials.
- `CORS_AUTOMATIC_OPTIONS = False`.

If response middleware raises an exception, the error response has no CORS headers in these cases: no other response middleware runs for it.

A handler that calls `await request.respond()` gets a response that has the headers already, in all cases. It can change them before it sends the response.

> [!NOTE]
> Two rare ways to respond do not have the headers of the server in sight: `request.stream.respond()`, called directly, and a response class whose own `send()` or `processed_headers` reads them. The server adds the headers to these responses when it writes them. If a function replaces `Request.respond` in the class itself, the native host does not call it for the responses that handlers return.

## Settings of a route

The decorator `cors` replaces settings for one route. Its arguments are `origin`, `expose_headers`, `allow_headers`, `allow_methods`, `supports_credentials` and `max_age`.

```python
from sanic_ext import cors

app.config.CORS_ORIGINS = "https://foo.com"

@app.get("/", host="bar.com")
@cors(origin="https://bar.com")
async def hello_world(request):
    return text("Hello, world.")
```

> [!CAUTION]
> With `origin="*"` and `supports_credentials=True`, every website can read what the route returns to the visitor who is logged in. Its requests with cookies can have only those additional headers that `allow_headers` names, so `Content-Type: application/json` is refused by default. List the origins if you know them.

## `cors=`, the interface of oldman-server

A route can have its CORS policy in its declaration. Prefer this in new code: `@cors` is there for applications that were written for Sanic Extensions.

```python
from oldman_server import CORS

@app.get("/report", cors=CORS(origins="https://*.example.com", credentials=True))
async def report(request):
    return text("Report")

@app.get("/internal", cors=False)
async def internal(request):
    return text("Internal")
```

`https://*.example.com` allows every subdomain of `example.com`. The arguments of `CORS` are `origins`, `credentials`, `methods`, `headers`, `expose` and `max_age`. One that you leave out has the value of the application's setting. If `CORS` cannot have that value, such as a regular expression for the origins, the application does not start, and the message names the argument to add. `cors=False` switches CORS off for the route.

The server always adds the headers of these routes, whatever middleware the application has. Middleware cannot change them.

Blueprints and static files have the argument too. If a route has both `cors=` and `@cors`, `cors=` applies.

<!-- from: guide/content/en/plugins/sanic-ext/http/cors.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
