# Handlers

The next important building block is the _handler_, sometimes also called a "view".

A handler is any callable that takes at least a `sanic.request.Request` instance as an argument, and returns either a `sanic.response.HTTPResponse` instance or a coroutine that does so.

In practice it is a function, either synchronous or asynchronous.

The handler answers the requests to an endpoint. Most of your application's logic goes here.

```python
from sanic.response import HTTPResponse

def i_am_a_handler(request):
    return HTTPResponse()

async def i_am_also_a_handler(request):
    return HTTPResponse()
```

Two more important items to note:

1. You will rarely want to use `sanic.response.HTTPResponse` directly. It is much simpler to use one of the [convenience methods](response.md#methods).

    - `from sanic import json`
    - `from sanic import html`
    - `from sanic import redirect`
    - and so on

1. As we will see in [the streaming section](../advanced/streaming.md#response-streaming), you do not always need to return an object. If you use this lower-level API, you can control the flow of the response from within the handler, and a return object is not used.

> [!TIP]
> If you want to learn more about encapsulating your logic, see [class based views](../advanced/class-based-views.md). The rest of this page uses function-based views only.

### A simple function-based handler

The most common way to create a route handler is to decorate the function. The route definition is then easy to see. There is more about this in [routing](routing.md).

Let's look at a practical example.

- We use a convenience decorator on the application instance: `@app.get()`
- And a convenience method to create the response object: `text()`

```python
from sanic import text

@app.get("/foo")
async def foo_handler(request):
    return text("I said foo!")
```

---

## A word about _async_...

Handlers can be synchronous.

This example uses the _blocking_ `time.sleep()` to stand for 100 ms of work, such as a query to a database or a request to another website.

```python
import time

from sanic import text

@app.get("/sync")
def sync_handler(request):
    time.sleep(0.1)
    return text("Done.")
```

While this handler sleeps, its worker process does nothing else. A worker therefore answers at most 10 such requests per second, and 20 requests sent to one worker at the same moment take 2 seconds in total.

The asynchronous alternative is `asyncio.sleep()`.

```python
import asyncio

@app.get("/async")
async def async_handler(request):
    await asyncio.sleep(0.1)
    return text("Done.")
```

While one request is waiting, the worker goes on with the next one. The same 20 requests take 0.1 to 0.2 seconds in total.

`async` and `await` do not make the work of a single request faster. They let a worker handle many requests at the same time while they wait, which means more requests per second. A handler that keeps the processor busy, or that calls a blocking function, gains nothing.

> [!TIP]
> **A common mistake**
>
> To request another website from a handler, do not use a blocking client library. Use a client that supports `async`/`await`, and prefer such libraries in general. If you need recommendations, check out [Awesome Sanic](https://github.com/mekicha/awesome-sanic).
>
> The [test client](../sanic-testing/clients.md) is built on such a client, [httpx](https://www.python-httpx.org/).

---

## A fully annotated handler

With type annotations:

```python
from sanic.response import HTTPResponse, text
from sanic.request import Request

@app.get("/typed")
async def typed_handler(request: Request) -> HTTPResponse:
    return text("Done.")
```

## Naming your handlers

All handlers are named automatically. This is useful for debugging, and for generating URLs in templates. When not specified, the name that will be used is the name of the function.

For example, this handler will be named `foo_handler`.

```python
# Handler name will be "foo_handler"
@app.get("/foo")
async def foo_handler(request):
    return text("I said foo!")
```

However, you can override this by passing the `name` argument to the decorator.

```python
# Handler name will be "foo"
@app.get("/foo", name="foo")
async def foo_handler(request):
    return text("I said foo!")
```

Sometimes you have to supply a name. For example, if you use two decorators with different paths on the same function, at least one of them needs a name.

Without one, you get an error and the application does not start. Names must be unique within the application.

```python
# Two handlers, same function,
# different names:
# - "foo_arg"
# - "foo"
@app.get("/foo/<arg>", name="foo_arg")
@app.get("/foo")
async def foo(request, arg=None):
    return text("I said foo!")
```

<!-- from: guide/content/en/guide/basics/handlers.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
