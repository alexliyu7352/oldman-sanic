# Streaming

## Request streaming

You can stream the data sent by the client and begin processing it as the bytes arrive.

When enabled on an endpoint, you can stream the request body using `await request.stream.read()`.

That method will return `None` when the body is completed.

```python
from sanic.views import stream

class SimpleView(HTTPMethodView):
    @stream
    async def post(self, request):
        result = ""
        while True:
            body = await request.stream.read()
            if body is None:
                break
            result += body.decode("utf-8")
        return text(result)
```

It also can be enabled with a keyword argument in the decorator...

```python
@app.post("/stream", stream=True)
async def handler(request):
        ...
        body = await request.stream.read()
        ...
```

... or the `add_route()` method.

```python
bp.add_route(
    bp_handler,
    "/bp_stream",
    methods=["POST"],
    stream=True,
)
```

> [!TIP]
> All the method decorators, such as `post`, `get` and `delete`, have the `stream` argument.

> [!NOTE]
> **Different from Sanic**
> `@stream` concerns the method it is written on, and `stream=True` the route it is given to. In Sanic, one streaming method turns every method of its view into one, and their `request.body` is empty. Here the other methods find the body in `request.body`, and `request.stream.read()` returns `None` in them.

## Response streaming

You can stream content to the client.

```python
@app.route("/")
async def test(request):
    response = await request.respond(content_type="text/csv")
    await response.send("foo,")
    await response.send("bar")

    # Optionally, you can explicitly end the stream by calling:
    await response.eof()
```

This is useful in situations where you want to stream content to the client that originates in an external service, like a database. For example, you can stream database records to the client with the asynchronous cursor that `asyncpg` provides.

```python
@app.route("/")
async def index(request):
    response = await request.respond()
    conn = await asyncpg.connect(database='test')
    async with conn.transaction():
        async for record in conn.cursor('SELECT generate_series(0, 10)'):
            await response.send(str(record[0]))
```

You can explicitly end a stream by calling `await response.eof()`. It is a convenience method that replaces `await response.send("", True)`. It should be called **one time** *after* your handler has determined that it has nothing left to send back to the client. Calling it is *optional*: the response is also completed when the handler returns.

## File streaming

The `sanic.response.file_stream` function is useful when you want to send a large file. It returns a `ResponseStream` object and uses chunked transfer encoding by default, so no `Content-Length` header is added to the response.

A typical use case is streaming a video file.

```python
from sanic.response import file_stream

@app.route("/mp4")
async def handler_file_stream(request):
    return await file_stream(
        "/path/to/sample.mp4",
        chunk_size=1024,
        mime_type="video/mp4",
        headers={"Content-Disposition": 'Attachment; filename="nicer_name.mp4"'},
    )
```

If you want to use the `Content-Length` header, you can disable chunked transfer encoding and add it manually simply by adding the `Content-Length` header.

```python
from aiofiles import os as async_os
from sanic.response import file_stream

@app.route("/")
async def index(request):
    file_path = "/srv/www/whatever.png"

    file_stat = await async_os.stat(file_path)
    headers = {"Content-Length": str(file_stat.st_size)}

    return await file_stream(
        file_path,
        headers=headers,
    )
```

<!-- from: guide/content/en/guide/advanced/streaming.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
