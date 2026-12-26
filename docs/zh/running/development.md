# 开发

开发时运行应用的服务器，与生产时运行应用的服务器是同一个。调试模式与自动重新加载器只在开发时开启。

## 调试模式

调试模式下，日志更详细，错误页面会显示回溯信息，并关闭一些优化。

```python
# server.py
from sanic import Sanic
from sanic.response import json

app = Sanic(__name__)

@app.route("/")
async def hello_world(request):
    return json({"hello": "world"})
```
```sh
sanic server:app --host=0.0.0.0 --port=1234 --debug
```

> [!CAUTION]
> 不要在生产环境中使用调试模式。它会让服务器变慢，而且错误页面会显示部分源代码。

## 自动重新加载器

使用 `--reload` 时，每当 Python 文件有变化，服务器就重新启动应用。

```sh
sanic path.to:app --reload
```
短写形式是
```sh
sanic path.to:app -r
```

> [!NOTE]
> 重新加载器是[进程管理器](manager.md)中的一个进程。使用 `--single-process` 时不可用。

如果其他目录中的文件变化也要重新加载，例如 HTML 模板，用 `--reload-dir` 指定这些目录。

```sh
sanic path.to:app --reload --reload-dir=/path/to/templates
```
这个选项可以给多次。短写形式是 `-R`。
```sh
sanic path.to:app -r -R /path/to/one -R /path/to/two
```

这样的目录下的所有文件都会被监视，所以只指定够用的最小目录。

## 开发模式

`--dev` 同时启用调试模式与重新加载器。

```sh
sanic path.to:app --dev
```
短写形式是
```sh
sanic path.to:app -d
```

如果程序自己启动服务器，传入 `dev=True`。

```python
if __name__ == "__main__":
    app.run(dev=True)
```

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，`--dev` 还会启动交互式 shell。这里接受 `--repl` 与 `--no-repl` 选项，但它们不起任何作用。

## 交互式 shell

oldman-sanic 没有自己的交互式 shell。在 Python 的交互式界面中导入应用，然后用[测试客户端](../sanic-testing/clients.md)向它发送请求。测试客户端需要 `httpx`。每次调用都会在一个空闲端口上启动应用、发送请求，然后再停止应用，所以它的监听器也会运行。

```python
>>> from server import app
>>> request, response = app.test_client.get("/")
>>> response.status, response.json
(200, {'hello': 'world'})
```

在 shell 中添加的路由可以立即试用：

```python
>>> from sanic.response import json
>>> @app.get("/new-route")
... async def new_route(request):
...     return json({"new": True})
...
>>> request, response = app.test_client.get("/new-route")
>>> response.json
{'new': True}
```

`python -m asyncio` 会启动一个能理解 `await` 的 shell。在那里使用 `app.asgi_client`，它的方法相同。

```python
>>> from server import app
>>> request, response = await app.asgi_client.get("/")
```

## 本地开发时的 TLS

oldman-sanic 不提供 TLS，`--auto-tls` 会被拒绝并给出提示。如果你需要在自己的机器上使用 `https://`，例如某些 cookie 或浏览器功能要求 HTTPS，就在应用前面放一个代理。[Caddy](https://caddyserver.com/docs/quick-starts/reverse-proxy) 会自己创建并安装本地证书：

```sh
sanic path.to:app --dev --port=8000
caddy reverse-proxy --from localhost --to 127.0.0.1:8000
```

之后应用在 `https://localhost` 上响应。生产环境的证书见[配置 TLS](../how-to/tls.md)。

<!-- source: en/running/development.md @ 659c8cf9 -->
<!-- from: guide/content/en/guide/running/development.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
