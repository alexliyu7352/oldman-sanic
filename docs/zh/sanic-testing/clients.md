# 测试客户端

共有三种客户端。它们都会在本地端口上启动应用，并向它发送真正的 HTTP 请求。

| 客户端 | 用途 |
|---|---|
| [`SanicTestClient`](#普通同步客户端sanictestclient) | 普通测试；服务器只为一个请求运行 |
| [`SanicASGITestClient`](#异步-asgi-客户端sanicasgitestclient) | 用于 `async` 测试 |
| [`ReusableClient`](#持久服务客户端reusableclient) | 对同一个正在运行的服务器发送多个请求 |

## 普通同步客户端：`SanicTestClient`

每次调用都会启动应用，用 `httpx` 发送请求，然后再停止应用。服务器启动和停止的监听器每次都会运行；主进程的监听器则不会运行，因为这里没有主进程。

```python
request, response = app.test_client.get("/path/to/endpoint")
```

你也可以自己创建客户端。

```python
from sanic_testing.testing import SanicTestClient

test_client = SanicTestClient(app)
test_client.get("/path/to/endpoint")
```

`TestManager` 会创建这个客户端，以及用于 `async` 测试的客户端。

```python
from sanic_testing import TestManager

mgr = TestManager(app)
app.test_client.get("/path/to/endpoint")
# 或
mgr.test_client.get("/path/to/endpoint")
```

以下是发送请求的方法：

- `SanicTestClient.get`
- `SanicTestClient.post`
- `SanicTestClient.put`
- `SanicTestClient.patch`
- `SanicTestClient.delete`
- `SanicTestClient.options`
- `SanicTestClient.head`
- `SanicTestClient.websocket`
- `SanicTestClient.request`

它们接受同名 `httpx` 函数的参数，例如 `params`、`headers`、`json`、`data`、`files` 和 `cookies`。

```python
request, response = app.test_client.post("/items", json={"name": "foo"}, headers={"X-Key": "1"})

assert response.status == 201
assert response.json == {"id": 1}
```

`SanicTestClient.request` 以 `http_method` 参数接收 HTTP 方法：

```python
test_client.request("/path/to/endpoint", http_method="get")
```

### WebSocket

以 `mimic` 传入的函数扮演 WebSocket 的客户端。

```python
@app.websocket("/echo")
async def echo(request, ws):
    await ws.send(await ws.recv())

def test_echo(app):
    async def client(ws):
        await ws.send("hello")
        assert await ws.recv() == "hello"

    app.test_client.websocket("/echo", mimic=client)
```

## 异步 ASGI 客户端：`SanicASGITestClient`

这个客户端的方法相同，但需要在运行中的事件循环内 await。

```python
request, response = await app.asgi_client.get("/path/to/endpoint")
```

> [!NOTE]
> **与 Sanic 不同**
> 这个名字来自 Sanic，它的客户端通过 ASGI 直接调用应用，不经过服务器。oldman-sanic 的客户端则像 `SanicTestClient` 一样，每次调用都启动应用的服务器。

## 持久服务客户端：`ReusableClient`

使用这个客户端时，服务器只启动一次，并回应多个请求。应用的状态会在这些请求之间保留，测试也因此更快。

```python
from sanic_testing.reusable import ReusableClient

def test_multiple_endpoints_on_same_server(app):
    client = ReusableClient(app)
    with client:
        _, response = client.get("/path/to/1")
        assert response.status == 200

        _, response = client.get("/path/to/2")
        assert response.status == 200
```

服务器在 `with` 代码块开始时启动，在结束时停止。

<!-- source: en/sanic-testing/clients.md @ c7300eda -->
<!-- from: guide/content/en/plugins/sanic-testing/clients.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
