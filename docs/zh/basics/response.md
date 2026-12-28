# 响应

所有[处理函数](handlers.md)*通常*都返回一个响应对象，[中间件](middleware.md)也可以选择返回一个响应对象。

进一步说明：

- 除非处理函数是流式端点，即它按自己的方式向客户端发送字节，否则返回值必须是 `sanic.response.HTTPResponse` 的实例。关于这一例外，参见[流式响应](../advanced/streaming.md#响应流式传输)。**大多数**情况下，你需要返回一个响应。
- 如果中间件确实返回了响应对象，就会用它代替处理函数原本的结果。详见[中间件](middleware.md)。

一个最基本的处理函数如下。通过 `HTTPResponse` 对象，你可以设置返回给客户端的状态、正文和标头。

```python
from sanic import HTTPResponse, Sanic

app = Sanic("TestApp")

@app.route("")
def handler(_):
    return HTTPResponse()
```

不过，通常使用下面讨论的便捷方法会更简单。

## 方法

生成响应对象最简单的方式，是使用便捷函数之一。

### 文本

**默认 Content-Type**: `text/plain; charset=utf-8`<br>
**说明**：返回纯文本

```python
from sanic import text

@app.route("/")
async def handler(request):
    return text("Hi")
```

### HTML

**默认 Content-Type**: `text/html; charset=utf-8`<br>
**说明**：返回一个 HTML 文档

```python
from sanic import html

@app.route("/")
async def handler(request):
    return html('<!DOCTYPE html><html lang="en"><meta charset="UTF-8"><div>Hi</div>')
```

### JSON

**默认 Content-Type**: `application/json`<br>
**说明**：返回一个 JSON 文档

```python
from sanic import json

@app.route("/")
async def handler(request):
    return json({"foo": "bar"})
```

默认的编码器是 [`orjson`](https://github.com/ijl/orjson)。它不能处理的内容，例如超过 64 位的整数、命名元组和参数 `indent`，会改用 [`ujson`](https://github.com/ultrajson/ultrajson) 编码。两者都随 oldman-sanic 一同安装。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 只用 `ujson` 编码。这里，非 ASCII 字符以 UTF-8 发送，而不是 `\u` 转义；NaN 和无穷大则发送为 `null`。Sanic 会写出 `NaN` 和 `Infinity`，它们并不是合法的 JSON。

你也可以使用其他编码器。

```python
from sanic import json
from orjson import dumps

json({"foo": "bar"}, dumps=dumps)
```

初始化应用时，还可以在整个应用范围内指定使用哪种实现：

```python
from orjson import dumps

app = Sanic(..., dumps=dumps)
```

### 文件

**默认 Content-Type**: 不适用<br>
**说明**：返回一个文件

```python
from sanic import file

@app.route("/")
async def handler(request):
    return await file("/path/to/whatever.png")
```

文件的 MIME 类型会被推测出来，并用作内容类型。你也可以自己设置：

```python
await file("/path/to/whatever.png", mime_type="image/png")
```

你还可以选择覆盖文件名：

```python
await file("/path/to/whatever.png", filename="super-awesome-incredible.png")
```

### 文件流

**默认 Content-Type**: 不适用<br>
**说明**：把文件以流的方式发送给客户端，适合视频等大文件

```python
from sanic.response import file_stream

@app.route("/")
async def handler(request):
    return await file_stream("/path/to/whatever.mp4")
```

与 `file()` 方法一样，`file_stream()` 会尝试判断文件的 MIME 类型。

### 原始数据

**默认 Content-Type**: `application/octet-stream`<br>
**说明**：直接发送原始字节，不对正文进行编码

```python
from sanic import raw

@app.route("/")
async def handler(request):
    return raw(b"raw bytes")
```

### 重定向

**默认 Content-Type**: `text/html; charset=utf-8`<br>
**说明**：发送 `302` 响应，把客户端重定向到另一个路径

```python
from sanic import redirect

@app.route("/")
async def handler(request):
    return redirect("/login")
```

### 空响应

**默认 Content-Type**: 不适用<br>
**说明**：按 [RFC 2616](https://tools.ietf.org/search/rfc2616#section-7.2.1) 定义的空消息进行响应

```python
from sanic import empty

@app.route("/")
async def handler(request):
    return empty()
```

默认状态码为 `204`。

## 默认状态

响应的默认 HTTP 状态码是 `200`。如果需要更改，可以通过响应方法来设置。

```python
@app.post("/")
async def create_new(request):
    new_thing = await do_create(request)
    return json({"created": True, "id": new_thing.thing_id}, status=201)
```

## 返回 JSON 数据

`sanic.json` 便捷方法返回的是 `HTTPResponse` 的子类，名为 `sanic.response.types.JSONResponse`。它有修改 JSON 正文的方法。

```python
from sanic import json

resp = json(...)
```

- `resp.set_body(<raw_body>)` - 把 JSON 对象的正文设为传入的值；`indent=2` 等关键字参数会传给负责编码的函数
- `resp.append(<value>)` - 像 `list.append` 一样向正文追加一个值（仅当根 JSON 是数组时可用）
- `resp.extend(<value>)` - 像 `list.extend` 一样把一个值扩展进正文（仅当根 JSON 是数组时可用）
- `resp.update(<value>)` - 像 `dict.update` 一样用一个值更新正文（仅当根 JSON 是对象时可用）
- `resp.pop(<key>)` - 像 `dict.pop` 或 `list.pop` 一样，删除并返回对象某个键处或数组某个索引处的值（参数必填）

> [!WARNING]
> 原始的 Python 对象以 `raw_body` 的形式保存在 `JSONResponse` 对象上。用新的值覆盖它是安全的，但你**不应**试图修改它。应当改用上面列出的方法。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 忽略 `set_body()` 的关键字参数。这里它们会生效；编码函数不认识的参数会引发 `TypeError`。

```python
resp = json({"foo": "bar"})

# 可以
resp.raw_body = {"foo": "bar", "something": "else"}

# 更好
resp.set_body({"foo": "bar", "something": "else"})

# 同样可行
resp.update({"something": "else"})

# 不可以
resp.raw_body.update({"something": "else"})
```

```python
# 或者，把它当作列表来处理
resp = json(["foo", "bar"])

# 可以
resp.raw_body = ["foo", "bar", "something", "else"]

# 更好
resp.extend(["something", "else"])

# 同样可行
resp.append("something")
resp.append("else")

# 不可以
resp.raw_body.append("something")
```

<!-- source: en/basics/response.md @ 6a93353b -->
<!-- from: guide/content/en/guide/basics/response.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
