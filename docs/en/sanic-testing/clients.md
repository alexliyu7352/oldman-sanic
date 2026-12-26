# Test Clients

There are three clients. All of them start the application on a local port and send real HTTP requests to it.

| Client | For |
|---|---|
| [`SanicTestClient`](#regular-sync-client-sanictestclient) | ordinary tests; the server runs for one request |
| [`SanicASGITestClient`](#asgi-async-client-sanicasgitestclient) | `async` tests |
| [`ReusableClient`](#persistent-service-client-reusableclient) | several requests to the same running server |

## Regular sync client: `SanicTestClient`

Each call starts the application, sends the request with `httpx`, and stops the application again. The listeners for the start and the stop of the server run each time; those of the main process do not, because there is no main process.

```python
request, response = app.test_client.get("/path/to/endpoint")
```

You can also create the client yourself.

```python
from sanic_testing.testing import SanicTestClient

test_client = SanicTestClient(app)
test_client.get("/path/to/endpoint")
```

A `TestManager` creates this client and the one for `async` tests.

```python
from sanic_testing import TestManager

mgr = TestManager(app)
app.test_client.get("/path/to/endpoint")
# or
mgr.test_client.get("/path/to/endpoint")
```

These are the methods for requests:

- `SanicTestClient.get`
- `SanicTestClient.post`
- `SanicTestClient.put`
- `SanicTestClient.patch`
- `SanicTestClient.delete`
- `SanicTestClient.options`
- `SanicTestClient.head`
- `SanicTestClient.websocket`
- `SanicTestClient.request`

They take the arguments of the `httpx` functions with the same names, such as `params`, `headers`, `json`, `data`, `files` and `cookies`.

```python
request, response = app.test_client.post("/items", json={"name": "foo"}, headers={"X-Key": "1"})

assert response.status == 201
assert response.json == {"id": 1}
```

`SanicTestClient.request` takes the HTTP method as `http_method`:

```python
test_client.request("/path/to/endpoint", http_method="get")
```

### WebSockets

A function that is passed as `mimic` acts as the client of the WebSocket.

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

## ASGI async client: `SanicASGITestClient`

This client has the same methods. They are awaited, inside of a running event loop.

```python
request, response = await app.asgi_client.get("/path/to/endpoint")
```

> [!NOTE]
> **Different from Sanic**
> The name comes from Sanic, whose client calls the application through ASGI, without a server. The client of oldman-sanic starts the application's server for each call, as `SanicTestClient` does.

## Persistent service client: `ReusableClient`

With this client, the server starts once and answers several requests. The application keeps its state between them, and the tests take less time.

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

The server starts at the beginning of the `with` block and stops at its end.

<!-- from: guide/content/en/plugins/sanic-testing/clients.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
