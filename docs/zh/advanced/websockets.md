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

客户端关闭连接时，循环结束，循环之后的代码随即运行。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，连接关闭会取消正在循环中等待的处理函数，因此循环之后的代码不会运行。

## 配置

详见[配置一节](../running/configuration.md)。默认值如下所示。

```python
app.config.WEBSOCKET_MAX_SIZE = 2 ** 20
app.config.WEBSOCKET_PING_INTERVAL = 20
app.config.WEBSOCKET_PING_TIMEOUT = 20
```

<!-- source: en/advanced/websockets.md @ dc027618 -->
<!-- from: guide/content/en/guide/advanced/websockets.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
