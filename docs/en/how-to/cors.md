# Cross-origin resource sharing (CORS)

> How do I configure my application for CORS?

> [!NOTE]
> The best solution is to use [Sanic Extensions](../sanic-ext/http-cors.md).
>
> However, if you would like to build your own version, you could use this limited example as a starting point.

There are two simpler ways without the extensions, in which the server under oldman-sanic adds the CORS headers itself. A route can have its policy in its declaration:

```python
from oldman_server import CORS

@app.get("/report", cors=CORS(origins="https://mydomain.com", credentials=True))
async def report(request):
    return text("...")
```

And environment variables set it for the whole application, without a change of its code:

```sh
OLDMAN_SERVER_CORS_ORIGINS="https://mydomain.com" \
OLDMAN_SERVER_CORS_ALLOW_CREDENTIALS=true \
sanic server:app
```

It adds the headers for requests from the named origins, also to error responses, and answers their preflight requests. `CORS_*` values in `app.config` are for the extensions, and have no effect without them. All settings are described in the [configuration of oldman-server](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/configuration.md#cors).

### `server.py`

```python
from sanic import Sanic, text

from cors import add_cors_headers

app = Sanic("app")

@app.route("/", methods=["GET", "POST"])
async def do_stuff(request):
    return text("...")

# Fill in CORS headers
app.register_middleware(add_cors_headers, "response")
```

## `cors.py`

```python
from typing import Iterable

def _add_cors_headers(response, methods: Iterable[str]) -> None:
    allow_methods = list(set(methods))
    if "OPTIONS" not in allow_methods:
        allow_methods.append("OPTIONS")
    headers = {
        "Access-Control-Allow-Methods": ",".join(allow_methods),
        "Access-Control-Allow-Origin": "https://mydomain.com",
        "Access-Control-Allow-Credentials": "true",
        "Access-Control-Allow-Headers": (
            "origin, content-type, accept, "
            "authorization, x-xsrf-token, x-request-id"
        ),
    }
    response.headers.extend(headers)

def add_cors_headers(request, response):
    if request.route:
        methods = request.route.methods
    else:
        # OPTIONS and 405 responses have no route, but an Allow header
        allow = response.headers.get("allow")
        methods = allow.split(", ") if allow else []
    _add_cors_headers(response, methods)
```

## `options.py`

oldman-sanic does not need this file. Every route answers `OPTIONS` without a handler of its own, with status 204 and an `Allow` header that lists the methods of the path, and the response middleware runs for that response too.

> [!NOTE]
> **Different from Sanic**
> Sanic answers `OPTIONS` with status 405 on a path that has no handler for it, so there the application has to add such handlers.

---

```text
$ curl localhost:9999/ -i
HTTP/1.1 200 OK
Access-Control-Allow-Methods: GET,POST,OPTIONS
Access-Control-Allow-Origin: https://mydomain.com
Access-Control-Allow-Credentials: true
Access-Control-Allow-Headers: origin, content-type, accept, authorization, x-xsrf-token, x-request-id
content-type: text/plain; charset=utf-8
Content-Length: 3
Connection: keep-alive

...

$ curl localhost:9999/ -i -X OPTIONS
HTTP/1.1 204 No Content
Allow: GET, HEAD, OPTIONS, POST
Access-Control-Allow-Methods: GET,HEAD,POST,OPTIONS
Access-Control-Allow-Origin: https://mydomain.com
Access-Control-Allow-Credentials: true
Access-Control-Allow-Headers: origin, content-type, accept, authorization, x-xsrf-token, x-request-id
Connection: keep-alive
```

Also, check out some resources from the community:

- [Awesome Sanic](https://github.com/mekicha/awesome-sanic/blob/master/README.md#frontend)

<!-- from: guide/content/en/guide/how-to/cors.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
