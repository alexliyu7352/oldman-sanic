# 请求

`sanic.request.Request` 实例保存了一个请求的信息。本页介绍其中最常用的部分。

正如在[处理函数](handlers.md)一节中所见，路由处理函数的第一个参数通常是 `sanic.request.Request` 对象。处理函数运行在一个 [`asyncio.Task`](https://docs.python.org/3/library/asyncio-task.html#asyncio.Task) 中，由事件循环调度。因此，每个处理函数都有自己的上下文，请求对象属于该处理函数的任务。

> [!NOTE]
> **与 Sanic 不同**
> 每个请求都有自己的上下文。在 Sanic 中，同一连接上的请求共享上下文，因此在一个请求中设置的[上下文变量](https://docs.python.org/3/library/contextvars.html)，在下一个请求中依然存在。

按照惯例，这个参数叫 `request`，但你可以取任何名字。参数名并不重要。下面两个处理函数都是有效的。

```python
@app.get("/foo")
async def typical_use_case(request):
    return text("I said foo!")
```

```python
@app.get("/foo")
async def atypical_use_case(req):
    return text("I said foo!")
```

请求参数可以加类型注解。

```python
from sanic.request import Request
from sanic.response import text

@app.get("/typed")
async def typed_handler(request: Request):
    return text("Done.")
```

> [!TIP]
> 为了方便，如果你使用的是现代 IDE，应当利用类型注解来辅助代码补全和文档。这对 `request` 对象尤其有帮助，因为它有很多属性和方法。编辑器需要 [Sanic 官方的包](app.md#自定义带类型的应用) 才能做到这一点。

## 请求正文

`Request` 对象提供了几种方式来访问请求正文的内容。

### JSON

**参数**：`request.json`<br>
**说明**：解析后的 JSON 对象

```bash
$ curl localhost:8000 -d '{"foo": "bar"}'
```

```python
>>> print(request.json)
{'foo': 'bar'}
```

### 原始数据

**参数**：`request.body`<br>
**说明**：请求正文中的原始字节

```bash
$ curl localhost:8000 -d '{"foo": "bar"}'
```

```python
>>> print(request.body)
b'{"foo": "bar"}'
```

### 表单

**参数**：`request.form`<br>
**说明**：表单数据

> [!TIP]
> `request.form` 对象是少数几种类型之一：它是一个字典，每个值都是 list。这是因为 HTTP 允许同一个键被重复使用，以发送多个值。
>
> 大多数时候你要用 `.get()` 方法取得第一个元素，而不是 list。如果确实需要包含所有元素的 list，可以使用 `.getlist()`。

```bash
$ curl localhost:8000 -d 'foo=bar'
```

```python
>>> print(request.body)
b'foo=bar'

>>> print(request.form)
{'foo': ['bar']}

>>> print(request.form.get("foo"))
bar

>>> print(request.form.getlist("foo"))
['bar']
```

发送时为空的字段，例如 `foo=bar&name=`，会被略去，但以 `multipart/form-data` 发送的表单除外。设置 `app.config.FORM_KEEP_BLANK_VALUES = True` 后，空字段会以空文本的形式保留，这样就能区分用户清空的字段与表单中原本没有的字段。`request.get_form(keep_blank_values=True)` 只对单个请求生效。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 只有 `get_form(keep_blank_values=True)`，没有这个设置。

### 上传的文件

**参数**：`request.files`<br>
**说明**：上传到服务器的文件

> [!TIP]
> `request.files` 对象是少数几种类型之一：它是一个字典，每个值都是 list。这是因为 HTTP 允许同一个键被重复使用，以发送多个值。
>
> 大多数时候你要用 `.get()` 方法取得第一个元素，而不是 list。如果确实需要包含所有元素的 list，可以使用 `.getlist()`。

```bash
$ curl -F 'my_file=@/path/to/TEST' http://localhost:8000
```

```python
>>> print(request.body)
b'--------------------------cb566ad845ad02d3\r\nContent-Disposition: form-data; name="my_file"; filename="TEST"\r\nContent-Type: application/octet-stream\r\n\r\nhello\n\r\n--------------------------cb566ad845ad02d3--\r\n'

>>> print(request.files)
{'my_file': [File(type='application/octet-stream', body=b'hello\n', name='TEST')]}

>>> print(request.files.get("my_file"))
File(type='application/octet-stream', body=b'hello\n', name='TEST')

>>> print(request.files.getlist("my_file"))
[File(type='application/octet-stream', body=b'hello\n', name='TEST')]
```

## 上下文

### 请求上下文

`request.ctx` 对象用来保存与请求有关的任何信息。它与请求同生同灭，只属于这一个请求。

`app.ctx` 对象则相反，所有请求都共享它。不要把两者混淆。

默认情况下，`request.ctx` 对象是一个 `SimpleNamespace` 对象，你可以在上面设置任何属性。框架不会使用这个对象，因此没有需要避开的名称。

### 典型用法

它常用来保存已认证用户的信息等。下面是一个结合[中间件](middleware.md)的简单例子。

```python
@app.on_request
async def run_before_handler(request):
    request.ctx.user = await fetch_user_by_token(request.token)

@app.route('/hi')
async def hi_my_name_is(request):
    if not request.ctx.user:
        return text("Hmm... I don't know you")
    return text(f"Hi, my name is {request.ctx.user.name}")
```

`request.ctx` 适合存放多个处理函数都需要的信息，这样代码就不会重复。它也可以在中间件之间传递信息，[中间件一节](middleware.md)会展示这一点。

### 连接上下文

一个 API 往往会同时或先后为同一个客户端提供多个请求。例如，渐进式 Web 应用会查询多个端点来获取数据。

HTTP 可以让连接保持打开，以处理后续的请求，从而省去建立新连接的时间。参见[保持连接](../running/configuration.md#keep_alive_timeout)。

同一连接上的请求还共享一个上下文对象，即 `request.conn_info.ctx`。

```python
@app.on_request
async def increment_foo(request):
    if not hasattr(request.conn_info.ctx, "foo"):
        request.conn_info.ctx.foo = 0
    request.conn_info.ctx.foo += 1

@app.get("/")
async def count_foo(request):
    return text(f"request.conn_info.ctx.foo={request.conn_info.ctx.foo}\n")
```

```bash
$ curl localhost:8000 localhost:8000 localhost:8000
request.conn_info.ctx.foo=1
request.conn_info.ctx.foo=2
request.conn_info.ctx.foo=3
```

> [!WARNING]
> 虽然这看起来是在同一个 HTTP 连接的多个请求之间保存信息的便利场所，但不要假设同一连接上的所有请求都来自同一个终端用户。HTTP 代理和负载均衡器可能会把多个连接复用为一个连接，发到你的服务器。
>
> 不要用它来保存某个用户的信息。为此请使用 `request.ctx` 对象。

### 自定义请求对象

正如[应用的自定义](app.md#自定义请求)一节所述，你可以继承 `sanic.request.Request`，为请求对象添加功能。这适合添加只属于你的应用的属性或方法。

例如，假设你的应用会发送一个包含用户 ID 的自定义标头。你可以创建一个自定义请求对象，由它解析该标头，并替你保存用户 ID。

```python
from sanic import Sanic, Request, text

class CustomRequest(Request):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_id = self.headers.get("X-User-ID")

app = Sanic("Example", request_class=CustomRequest)
```

现在，在处理函数中就可以访问 `user_id` 属性了。

```python
@app.route("/")
async def handler(request: CustomRequest):
    return text(f"User ID: {request.user_id}")
```

### 自定义请求上下文

默认情况下，请求上下文（`request.ctx`）是一个 [`SimpleNamespace`](https://docs.python.org/3/library/types.html#types.SimpleNamespace) 对象，你可以在上面设置任何属性。这便于在整个应用中共享逻辑，但 IDE 无法知道存在哪些属性。

为此，你可以创建一个自定义的请求上下文对象，用来代替默认的 `SimpleNamespace`。这样你就可以为上下文对象加上类型提示，让 IDE 识别它们。

继承 `sanic.request.Request` 来创建自定义的请求类型，并给它一个 `make_context()` 方法，返回你的上下文对象的实例。`make_context` 应当是静态方法。

```python
from dataclasses import dataclass

from sanic import Sanic, Request

@dataclass
class CustomContext:
    user_id: str = None

class CustomRequest(Request):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ctx.user_id = self.headers.get("X-User-ID")

    @staticmethod
    def make_context() -> CustomContext:
        return CustomContext()

app = Sanic("Example", request_class=CustomRequest)
```

> [!NOTE]
> 带类型的请求上下文对象是可选的。它主要在大型代码库中有用。

## 路径参数

从路径参数中提取出的值，会以关键字参数的形式传给处理函数。[路由一节](routing.md)对此有更详细的说明。

```python
@app.route('/tag/<tag>')
async def tag_handler(request, tag):
    return text("Tag - {}".format(tag))

# 或者，显式地使用关键字参数
@app.route('/tag/<tag>')
async def tag_handler(request, *, tag):
    return text("Tag - {}".format(tag))
```

## 查询参数

`request` 实例上有两个属性可以获取查询参数：

- `request.args`
- `request.query_args`

它们让你访问请求路径中的查询参数，也就是 URL 中 `?` 之后的部分。

### 典型用法

大多数情况下，你会想用 `request.args` 对象来访问查询参数。它是解析后的查询字符串，以字典的形式呈现。

这是目前最常见的写法。

设想有一个 `/search` 端点，它的 `q` 参数用来搜索某些内容。

```python
@app.get("/search")
async def search(request):
    query = request.args.get("q")
    if not query:
        return text("No query string provided")
    return text(f"Searching for: {query}")
```

### 解析查询字符串

不过，有时你可能需要把查询字符串当作原始字符串，或者当作由元组组成的列表来访问。为此，可以使用 `request.query_string` 和 `request.query_args` 属性。

还要注意，HTTP 允许同一个键有多个值。虽然 `request.args` 看起来像普通字典，但它实际上是一种特殊类型，允许同一个键对应多个值。你可以用 `request.args.getlist()` 方法访问这些值。

- `request.query_string` - 原始查询字符串
- `request.query_args` - 解析后的查询字符串，为由元组组成的列表
- `request.args` - 解析后的查询字符串，为一个*特殊的*字典
  - `request.args.get()` - 取得某个键的第一个值（与普通字典的行为相同）
  - `request.args.getlist()` - 取得某个键的所有值

```sh
curl "http://localhost:8000?key1=val1&key2=val2&key1=val3"
```

```python
>>> print(request.args)
{'key1': ['val1', 'val3'], 'key2': ['val2']}

>>> print(request.args.get("key1"))
val1

>>> print(request.args.getlist("key1"))
['val1', 'val3']

>>> print(request.query_args)
[('key1', 'val1'), ('key2', 'val2'), ('key1', 'val3')]

>>> print(request.query_string)
key1=val1&key2=val2&key1=val3

```

> [!TIP]
> `request.args` 对象是少数几种类型之一：它是一个字典，每个值都是 list。这是因为 HTTP 允许同一个键被重复使用，以发送多个值。
>
> 大多数时候你要用 `.get()` 方法取得第一个元素，而不是 list。如果确实需要包含所有元素的 list，可以使用 `.getlist()`。

## 获取当前请求

有时你需要在没有传入请求的地方取得当前请求。典型的例子是 `logging` 的格式。你可以用 `Request.get_current()` 取得当前请求（如果有的话）。

只有运行处理函数的 [`asyncio.Task`](https://docs.python.org/3/library/asyncio-task.html#asyncio.Task)，以及从它启动的任务，才知道当前请求。在其他地方没有请求对象，`Request.get_current()` 会引发 `SanicException`。

```python
import logging

from sanic import Request, Sanic, json
from sanic.exceptions import SanicException
from sanic.log import LOGGING_CONFIG_DEFAULTS

LOGGING_FORMAT = (
    "%(asctime)s - (%(name)s)[%(levelname)s][%(host)s]: "
    "%(request_id)s %(request)s %(message)s %(status)d %(byte)d"
)

old_factory = logging.getLogRecordFactory()

def record_factory(*args, **kwargs):
    record = old_factory(*args, **kwargs)
    record.request_id = ""

    try:
        request = Request.get_current()
    except SanicException:
        ...
    else:
        record.request_id = str(request.id)

    return record

logging.setLogRecordFactory(record_factory)


LOGGING_CONFIG_DEFAULTS["formatters"]["access"] = {
    "class": "logging.Formatter",
    "format": LOGGING_FORMAT,
}
app = Sanic("Example", log_config=LOGGING_CONFIG_DEFAULTS)
```

这个例子会把 `request.id` 加入每条访问日志。访问日志默认关闭，可以用 `--access-log` 或 `app.run(access_log=True)` 打开。

<!-- source: en/basics/request.md @ 0bff670a -->
<!-- from: guide/content/en/guide/basics/request.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
