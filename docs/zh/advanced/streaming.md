# 流式传输

## 请求流式传输

你可以边接收客户端发来的数据，边处理已经到达的字节。

在端点上启用后，就可以用 `await request.stream.read()` 读取请求正文。

正文全部读完时，该方法返回 `None`。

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

也可以在装饰器中用关键字参数启用……

```python
@app.post("/stream", stream=True)
async def handler(request):
        ...
        body = await request.stream.read()
        ...
```

……或者用 `add_route()` 方法启用。

```python
bp.add_route(
    bp_handler,
    "/bp_stream",
    methods=["POST"],
    stream=True,
)
```

> [!TIP]
> 所有方法装饰器，例如 `post`、`get` 和 `delete`，都带有 `stream` 参数。

> [!NOTE]
> **与 Sanic 不同**
> `@stream` 作用于它所装饰的方法，`stream=True` 作用于它所传入的路由。在 Sanic 中，视图里的一个流式方法会让该视图的每个方法都变成流式，这些方法的 `request.body` 为空。这里，其他方法从 `request.body` 中取得正文，而在这些方法中 `request.stream.read()` 返回 `None`。

## 响应流式传输

你可以向客户端流式发送内容。

```python
@app.route("/")
async def test(request):
    response = await request.respond(content_type="text/csv")
    await response.send("foo,")
    await response.send("bar")

    # 可选：也可以像这样显式结束流
    await response.eof()
```

当内容来自外部服务（例如数据库），并且希望边取边发给客户端时，这种方式很有用。例如，你可以用 `asyncpg` 提供的异步游标，把数据库记录流式发给客户端。

```python
@app.route("/")
async def index(request):
    response = await request.respond()
    conn = await asyncpg.connect(database='test')
    async with conn.transaction():
        async for record in conn.cursor('SELECT generate_series(0, 10)'):
            await response.send(str(record[0]))
```

你可以调用 `await response.eof()` 显式结束流。它是一个便利方法，等同于 `await response.send("", True)`。在处理函数确定已经没有内容要发回客户端之后，**只调用一次**。调用它是*可选的*：处理函数返回时，响应同样会结束。

## 文件流式传输

当要发送大文件时，`sanic.response.file_stream` 函数很有用。它返回一个 `ResponseStream` 对象，默认使用分块传输编码，因此响应中不会加入 `Content-Length` 标头。

典型用法是流式传输视频文件。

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

如果要使用 `Content-Length` 标头，可以关闭分块传输编码，然后手动添加 `Content-Length` 标头。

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

<!-- source: en/advanced/streaming.md @ 6a93353b -->
<!-- from: guide/content/en/guide/advanced/streaming.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
