# Convenience

## Serializer of a route

If a handler always returns the same kind of response, the decorator `serializer` can make it. The handler then returns only the content.

```python
from sanic import text
from sanic_ext import serializer

@app.get("/<name>")
@serializer(text)
async def hello_world(request, name: str):
    if name.isnumeric():
        return "hello " * int(name)
    return f"Hello, {name}"
```

It can set the status too:

```python
@app.post("/")
@serializer(text, status=202)
async def create_something(request):
    return "accepted"
```

## Your own serializer

The serializer can be a function of your own that returns a response. It is called with the return value of the handler, and with the request, the path parameters and the status as keyword arguments.

```python
def message(retval, request, action, status):
    return json(
        {
            "request_id": str(request.id),
            "action": action,
            "message": retval,
        },
        status=status,
    )

@app.post("/<action>")
@serializer(message)
async def do_action(request, action: str):
    return "This is a message"
```

```
$ curl localhost:8000/eat_cookies -X POST
{"request_id":"0b8dbc25-825e-460c-af19-caa863485f6a","action":"eat_cookies","message":"This is a message"}
```

## Request counter

With `CountedRequest` as the class of the requests, each worker process counts its requests.

```python
from sanic import Sanic, json
from sanic_ext import CountedRequest

app = Sanic("MyApp", request_class=CountedRequest)

@app.get("/")
async def handler(request: CountedRequest):
    return json({"count": request.count})
```

The number is also in the [state of the worker](../running/manager.md#worker-state), as `request_count`.

<!-- from: guide/content/en/plugins/sanic-ext/convenience.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
