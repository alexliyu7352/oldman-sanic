# Response

All [handlers](handlers.md) *usually* return a response object, and [middleware](middleware.md) may optionally return a response object.

To clarify that statement:
- unless the handler is a streaming endpoint handling its own pattern for sending bytes to the client, the return value must be an instance of `sanic.response.HTTPResponse` (to learn more about this exception see [streaming responses](../advanced/streaming.md#response-streaming)). In **most** use cases, you will need to return a response.
- if a middleware does return a response object, that will be used instead of whatever the handler would do (see [middleware](middleware.md) to learn more).

A very basic handler looks like the following. With an `HTTPResponse` object you set the status, body, and headers that are returned to the client.

```python
from sanic import HTTPResponse, Sanic

app = Sanic("TestApp")

@app.route("")
def handler(_):
    return HTTPResponse()
```

However, usually it is easier to use one of the convenience methods discussed below.

## Methods

The easiest way to generate a response object is to use one of the convenience functions.

### Text

**Default Content-Type**: `text/plain; charset=utf-8`<br>
**Description**: Returns plain text

```python
from sanic import text

@app.route("/")
async def handler(request):
    return text("Hi")
```

### HTML

**Default Content-Type**: `text/html; charset=utf-8`<br>
**Description**: Returns an HTML document

```python
from sanic import html

@app.route("/")
async def handler(request):
    return html('<!DOCTYPE html><html lang="en"><meta charset="UTF-8"><div>Hi</div>')
```

### JSON

**Default Content-Type**: `application/json`<br>
**Description**: Returns a JSON document

```python
from sanic import json

@app.route("/")
async def handler(request):
    return json({"foo": "bar"})
```

The default encoder is [`orjson`](https://github.com/ijl/orjson). What it does not take, such as integers beyond 64 bits, named tuples and the argument `indent`, is encoded with [`ujson`](https://github.com/ultrajson/ultrajson). Both are installed with oldman-sanic.

> [!NOTE]
> **Different from Sanic**
> Sanic encodes with `ujson` only. Here, characters outside ASCII are sent as UTF-8, not as `\u` escapes, and NaN and infinity are sent as `null`. Sanic writes `NaN` and `Infinity`, which are not valid JSON.

You can use another encoder.

```python
from sanic import json
from orjson import dumps

json({"foo": "bar"}, dumps=dumps)
```

You may additionally declare which implementation to use globally across your application at initialization:

```python
from orjson import dumps

app = Sanic(..., dumps=dumps)
```

### File

**Default Content-Type**: N/A<br>
**Description**: Returns a file

```python
from sanic import file

@app.route("/")
async def handler(request):
    return await file("/path/to/whatever.png")
```

The MIME type of the file is guessed and used as the content type. You can also set it yourself:

```python
await file("/path/to/whatever.png", mime_type="image/png")
```

You can also choose to override the file name:

```python
await file("/path/to/whatever.png", filename="super-awesome-incredible.png")
```

### File Streaming

**Default Content-Type**: N/A<br>
**Description**: Streams a file to a client, useful when streaming large files, like a video

```python
from sanic.response import file_stream

@app.route("/")
async def handler(request):
    return await file_stream("/path/to/whatever.mp4")
```

Like the `file()` method, `file_stream()` will attempt to determine the mime type of the file.

### Raw

**Default Content-Type**: `application/octet-stream`<br>
**Description**: Send raw bytes without encoding the body

```python
from sanic import raw

@app.route("/")
async def handler(request):
    return raw(b"raw bytes")
```

### Redirect

**Default Content-Type**: `text/html; charset=utf-8`<br>
**Description**: Send a `302` response to redirect the client to a different path

```python
from sanic import redirect

@app.route("/")
async def handler(request):
    return redirect("/login")
```

### Empty

**Default Content-Type**: N/A<br>
**Description**: For responding with an empty message as defined by [RFC 2616](https://tools.ietf.org/search/rfc2616#section-7.2.1)

```python
from sanic import empty

@app.route("/")
async def handler(request):
    return empty()
```

Defaults to a `204` status.

## Default status

The default HTTP status code for the response is `200`. If you need to change it, it can be done by the response method.

```python
@app.post("/")
async def create_new(request):
    new_thing = await do_create(request)
    return json({"created": True, "id": new_thing.thing_id}, status=201)
```

## Returning JSON data

The `sanic.json` convenience method returns a subclass of `HTTPResponse` called `sanic.response.types.JSONResponse`. It has methods to modify the JSON body.

```python
from sanic import json

resp = json(...)
```

- `resp.set_body(<raw_body>)` - Set the body of the JSON object to the value passed; keyword arguments, such as `indent=2`, go to the function that encodes it
- `resp.append(<value>)` - Append a value to the body like `list.append` (only works if the root JSON is an array)
- `resp.extend(<value>)` - Extend a value to the body like `list.extend` (only works if the root JSON is an array)
- `resp.update(<value>)` - Update the body with a value like `dict.update` (only works if the root JSON is an object)
- `resp.pop(<key>)` - Remove and return the value at a key of an object, or at an index of an array, like `dict.pop` or `list.pop` (the argument is required)

> [!WARNING]
> The raw Python object is stored on the `JSONResponse` object as `raw_body`. While it is safe to overwrite this value with a new one, you should **not** attempt to mutate it. You should instead use the methods listed above.

> [!NOTE]
> **Different from Sanic**
> Sanic ignores the keyword arguments of `set_body()`. Here they take effect, and one that the encoding function does not know raises `TypeError`.

```python
resp = json({"foo": "bar"})

# This is okay
resp.raw_body = {"foo": "bar", "something": "else"}

# This is better
resp.set_body({"foo": "bar", "something": "else"})

# This also works well
resp.update({"something": "else"})

# This is not okay
resp.raw_body.update({"something": "else"})
```

```python
# Or, even treat it like a list
resp = json(["foo", "bar"])

# This is okay
resp.raw_body = ["foo", "bar", "something", "else"]

# This is better
resp.extend(["something", "else"])

# This also works well
resp.append("something")
resp.append("else")

# This is not okay
resp.raw_body.append("something")
```

<!-- from: guide/content/en/guide/basics/response.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
