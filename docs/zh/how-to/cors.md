# 跨源资源共享（CORS）

> 如何为应用配置 CORS？

> [!NOTE]
> 最好的办法是使用 [Sanic Extensions](../sanic-ext/http-cors.md)。
>
> 不过，如果你想自己实现一个版本，可以把下面这个有限的例子当作起点。

还有两种更简单的办法，都不需要 Sanic Extensions：由 oldman-sanic 下的服务器自己添加 CORS 标头。路由可以在声明中写明自己的策略：

```python
from oldman_server import CORS

@app.get("/report", cors=CORS(origins="https://mydomain.com", credentials=True))
async def report(request):
    return text("...")
```

也可以用环境变量为整个应用设置，无需修改代码：

```sh
OLDMAN_SERVER_CORS_ORIGINS="https://mydomain.com" \
OLDMAN_SERVER_CORS_ALLOW_CREDENTIALS=true \
sanic server:app
```

它会为来自指定源的请求添加标头，错误响应也会添加，并直接回应它们的预检请求。`app.config` 中的 `CORS_*` 值供 Sanic Extensions 使用，没有它就不起作用。所有设置见 [oldman-server 的配置说明](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/configuration.md#cors)。

### `server.py`

```python
from sanic import Sanic, text

from cors import add_cors_headers

app = Sanic("app")

@app.route("/", methods=["GET", "POST"])
async def do_stuff(request):
    return text("...")

# 填入 CORS 标头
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
        # OPTIONS 和 405 响应没有路由，但带有 Allow 标头
        allow = response.headers.get("allow")
        methods = allow.split(", ") if allow else []
    _add_cors_headers(response, methods)
```

## `options.py`

oldman-sanic 不需要这个文件。每条路由都会自行回应 `OPTIONS`，无需自己的处理函数。回应的状态码为 204，并带有列出该路径所有方法的 `Allow` 标头；响应中间件对这个响应同样生效。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 对没有处理函数的路径回应 `OPTIONS` 时返回 405，因此在 Sanic 中，应用必须自己为此添加处理函数。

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

社区中还有一些资源可以参考：

- [Awesome Sanic](https://github.com/mekicha/awesome-sanic/blob/master/README.md#frontend)

<!-- source: en/how-to/cors.md @ 13e4319e -->
<!-- from: guide/content/en/guide/how-to/cors.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
