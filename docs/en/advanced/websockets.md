# Websockets

oldman-sanic provides an easy-to-use abstraction on top of [websockets](https://websockets.readthedocs.io/en/stable/).

## Routing

WebSocket handlers are attached to the router in the same way as regular handlers.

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

## Handler

Typically, a websocket handler will want to hold open a loop.

It can then use the `send()` and `recv()` methods on the second object injected into the handler.

This example sends a greeting, waits for a message from the client, prints it and starts again.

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

You can simplify the loop by iterating over the `Websocket` object. This endpoint sends every message it receives back to the client.

```python
from sanic import Request, Websocket

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    async for msg in ws:
        await ws.send(msg)
```

When the client closes the connection, the loop ends and the code after it runs. If the connection is lost without being closed, the loop raises `WebsocketClosed`. `recv()` and `send()` raise it in both cases. A handler does not have to catch it, but can:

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

`WebsocketClosed` is a `SanicException`. If a loop catches `SanicException` around `recv()`, to go on after a message that it cannot use, catch `WebsocketClosed` before it and leave the loop there. Otherwise the loop never ends and takes up most of a CPU core.

> [!NOTE]
> **Different from Sanic**
> In Sanic, the closing of the connection cancels the handler while it waits for a message: neither the code after the loop nor `except WebsocketClosed` runs.

## Closing

When the handler returns, the connection is closed with the code 1000, a normal closure. When it raises an exception, the code is 1011, an internal error, so the client can tell the two apart. The client does not get the text of the exception, which is in the log.

To close the connection with another code, call `close()`.

```python
from sanic import Request, Websocket

@app.websocket("/feed")
async def feed(request: Request, ws: Websocket):
    if "token" not in request.args:
        await ws.close(4001, "token is missing")
        return
    await ws.send("hello!")
```

[Exception handlers](../best-practices/exceptions.md#websocket-handlers) are called for a WebSocket handler only if the application says so in its configuration.

> [!NOTE]
> **Different from Sanic**
> Sanic closes the connection with 1000 also when the handler has raised an exception.

## Configuration

See [configuration section](../running/configuration.md) for more details, however the defaults are shown below.

```python
app.config.WEBSOCKET_MAX_SIZE = 2 ** 20
app.config.WEBSOCKET_PING_INTERVAL = 20
app.config.WEBSOCKET_PING_TIMEOUT = 20
```

<!-- from: guide/content/en/guide/advanced/websockets.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
