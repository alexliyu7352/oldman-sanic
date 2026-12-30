# WebSocket

oldman-sanic 在 [websockets](https://websockets.readthedocs.io/en/stable/) 之上提供了易用的封装。

## 路由

WebSocket 处理函数与普通处理函数一样挂接到路由器上。

```python
from sanic import Request, Websocket

async def feed(request: Request, ws: Websocket):
    pass

app.add_websocket_route(feed, "/feed")
```
```python
from sanic import Request, Websocket

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    pass
```

## 处理函数

WebSocket 处理函数通常会保持一个循环。

它可以使用注入到处理函数中的第二个对象的 `send()` 和 `recv()` 方法。

下面的例子发送一句问候，等待客户端的消息，打印它，然后重新开始。

```python
from sanic import Request, Websocket

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    while True:
        data = "hello!"
        print("Sending: " + data)
        await ws.send(data)
        data = await ws.recv()
        print("Received: " + data)
```

你可以对 `Websocket` 对象做迭代，让循环更简短。下面的端点会把收到的每条消息原样发回客户端。

```python
from sanic import Request, Websocket

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    async for msg in ws:
        await ws.send(msg)
```

客户端关闭连接时，循环结束，循环之后的代码随即运行。如果连接未经关闭就断开，循环会引发 `WebsocketClosed`。两种情况下，`recv()` 与 `send()` 都会引发它。处理函数不必捕获它，但也可以捕获：

```python
from sanic.exceptions import WebsocketClosed

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    try:
        while True:
            await ws.send(await ws.recv())
    except WebsocketClosed:
        print("the client is gone")
```

`WebsocketClosed` 是 `SanicException` 的一种。如果循环为了在无法处理的消息之后继续运行，在 `recv()` 外面捕获了 `SanicException`，就应当先捕获 `WebsocketClosed`，并在那里结束循环。否则循环永远不会结束，并一直占用将近一个 CPU 核心。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，连接关闭会在处理函数等待消息时取消它：循环之后的代码和 `except WebsocketClosed` 都不会运行。

## 关闭

处理函数返回时，连接以代码 1000 关闭，表示正常关闭。处理函数引发异常时，代码为 1011，表示内部错误，客户端借此可以分辨两者。客户端收不到异常的文本，文本记录在日志中。

要以其他代码关闭连接，请调用 `close()`。

```python
from sanic import Request, Websocket

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    if "token" not in request.args:
        await ws.close(4001, "token is missing")
        return
    await ws.send("hello!")
```

只有应用在配置中作了设定，才会为 WebSocket 处理函数调用[异常处理函数](../best-practices/exceptions.md#websocket-处理函数)。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 在处理函数引发异常时，同样以 1000 关闭连接。

## 配置

详见[配置一节](../running/configuration.md)。默认值如下所示。

```python
app.config.WEBSOCKET_MAX_SIZE = 2 ** 20
app.config.WEBSOCKET_PING_INTERVAL = 20
app.config.WEBSOCKET_PING_TIMEOUT = 20
```

<!-- source: en/advanced/websockets.md @ 0bff670a -->
<!-- from: guide/content/en/guide/advanced/websockets.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
