# 异常

## 使用内置异常

要停止处理函数并返回状态码，引发 `SanicException`。由框架生成错误响应。

`status_code` 参数可以省略。省略时，`SanicException` 的响应状态码为 500（Internal Server Error）。

```python
from sanic.exceptions import SanicException

@app.route("/youshallnotpass")
async def no_no(request):
    raise SanicException("Something went wrong.", status_code=501)
```

`sanic.exceptions` 模块有许多标准异常，每个都对应自己的 HTTP 状态码。下面是你最可能自己引发的几个：

- `BadRequest`（400）
- `Unauthorized`（401）
- `Forbidden`（403）
- `NotFound`（404）
- `ServerError`（500）

```python
from sanic import exceptions

@app.route("/login")
async def login(request):
    user = await some_login_func(request)
    if not user:
        raise exceptions.NotFound(
            f"Could not find user with username={request.json.username}"
        )
```

## 异常的属性

框架的 HTTP 异常都继承自 `SanicException`。这个类有几个属性，可以帮助你在整个应用中一致地报告错误。

- `message`
- `status_code`
- `quiet`
- `headers`
- `context`
- `extra`

以上属性都可以在创建异常时传入。其中前四个还可以写成类变量。

### `message`

`message` 属性是异常的消息，与 Python 中的任何异常一样。你也可以在类定义中设置它，这样整个应用的措辞都保持一致。

```python
class CustomError(SanicException):
    message = "Something bad happened"

raise CustomError
# 或
raise CustomError("Override the default message with something else")
```

### `status_code`

这个属性设置响应的状态码。对于你自己定义的 400 系列异常特别有用，它们通常用来回应客户端的错误输入。

```python
class TeapotError(SanicException):
    status_code = 418
    message = "Sorry, I cannot brew coffee"

raise TeapotError
# 或
raise TeapotError(status_code=400)
```

### `quiet`

默认情况下，异常会写入 `error_logger`。`BadRequest`、`Unauthorized`、`Forbidden` 和 `NotFound` 等客户端错误的内置异常是安静的，不会记录日志。你自己的异常也可能不需要日志记录，例如它们只用来触发异常处理函数（参见[处理异常一节](exceptions.md#处理异常)）。`quiet=True` 会隐藏这些日志。

```python
class SilentError(SanicException):
    message = "Something happened, but not shown in logs"
    quiet = True

raise SilentError
# 或
raise InvalidUsage("blah blah", quiet=True)
```

调试时，你可能想记录所有异常，包括安静的异常。设置 `NOISY_EXCEPTIONS` 即可做到。

```python
app.config.NOISY_EXCEPTIONS = True
```

### `headers`

异常除了设置 `status_code`，还可以设置响应标头。

```python
class MyException(SanicException):
    headers = {
      "X-Foo": "bar"
    }

raise MyException
# 或
raise InvalidUsage("blah blah", headers={
    "X-Foo": "bar"
})
```

### `extra`

参见[上下文异常](exceptions.md#上下文异常)。

```python
raise SanicException(..., extra={"name": "Adam"})
```

### `context`

参见[上下文异常](exceptions.md#上下文异常)。

```python
raise SanicException(..., context={"foo": "bar"})
```

## 处理异常

框架会用错误页面回应异常，所以大多数情况下你不需要自己处理。若想更细致地控制结果，可以编写处理函数。

为此，装饰器适用于标准异常，也适用于应用引发的任何其他异常。

添加处理函数最简单的方法是使用 `@app.exception()`，并传入一个或多个异常。

```python
from sanic.exceptions import NotFound

@app.exception(NotFound, SomeCustomException)
async def ignore_404s(request, exception):
    return text("Yep, I totally found the page: {}".format(request.url))
```

你也可以捕获 `Exception`，建立一个兜底的处理函数。

```python
@app.exception(Exception)
async def catch_anything(request, exception):
    ...
```

你也可以用 `app.error_handler.add()` 添加错误处理函数。

```python
async def server_error_handler(request, exception):
    return text("Oops, server error", status=500)

app.error_handler.add(Exception, server_error_handler)
```

### WebSocket 处理函数

[WebSocket 处理函数](../advanced/websockets.md)引发的异常会被记录到日志，并发送给[信号](../advanced/signals.md) `websocket.handler.exception`。默认不会为此调用异常处理函数。要让它们也被调用，请在应用启动之前设置 `WEBSOCKET_EXCEPTION_HANDLERS`。

```python
app.config.WEBSOCKET_EXCEPTION_HANDLERS = True

@app.exception(Exception)
async def report(request, exception):
    print(f"{request.path}: {exception!r}")
    return text("Oops, server error", status=500)

@app.websocket("/feed")
async def feed(request, ws):
    raise ValueError("no data")
```

- 处理函数的选择方式与其他请求相同：按异常的类匹配，蓝图的处理函数先于应用的处理函数。
- 这条连接已不再承载 HTTP。处理函数返回的响应会被丢弃，`request.respond()` 会引发 `RuntimeError`。客户端看到的是连接以代码 1011 关闭。
- 应用为 `websocket.handler.exception` 信号添加的处理函数先运行。其中一个返回真值或引发异常时，不再调用异常处理函数。

在 WebSocket 打开之前引发的异常（例如中间件引发的），无论这项设置如何，都与其他请求的异常一样处理。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 从不为 WebSocket 处理函数调用异常处理函数。已经从信号中报告这些异常的应用会报告两次，因此这一项默认关闭。

## 内置错误处理

错误响应有三种内置格式：HTML、JSON 和文本。它们的示例见下方的[后备处理函数](#后备处理函数)一节。

你可以用 `error_format` 关键字参数，为每条路由单独指定使用哪种格式。

```python
@app.route("/", error_format="text")
async def handler(request):
    ...
```

## 自定义错误处理

若想在默认的错误处理上增加功能，可以继承默认的错误处理器：

```python
from sanic import Request, HTTPResponse
from sanic.handlers import ErrorHandler
from sanic.response import json

class CustomErrorHandler(ErrorHandler):
    def default(self, request: Request, exception: Exception) -> HTTPResponse:
        ''' handles errors that have no error handlers assigned '''
        # 你自己的错误处理逻辑……
        status_code = getattr(exception, "status_code", 500)
        return json({
          "error": str(exception),
          "foo": "bar"
        }, status=status_code)

app.error_handler = CustomErrorHandler()
```

## 后备处理函数

后备异常处理函数有三种：

1. HTML
2. 文本
3. JSON

它们显示的细节多少，取决于应用是否处于[调试模式](../running/development.md)。调试模式可以用 `app.run(debug=True)` 或 `sanic` 命令的 `--debug` 选项开启；只设置 `app.config.DEBUG` 不会开启它。

默认值为 `"auto"`：格式由请求及对应的处理函数决定。浏览器会得到 HTML 错误页面。用 curl 访问时，你可能会看到 JSON 或纯文本。

### HTML

```python
app.config.FALLBACK_ERROR_FORMAT = "html"
```

```python
app.run(debug=True)
```

![错误（调试模式）](../../images/error-display-html-debug.png)

```python
app.run(debug=False)
```

![错误（生产模式）](../../images/error-display-html-prod.png)

### 文本

```python
app.config.FALLBACK_ERROR_FORMAT = "text"
```

```python
app.run(debug=True)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: text/plain; charset=utf-8
Content-Length: 627
Connection: keep-alive

⚠️ 500 — Internal Server Error
==============================
That time when that thing broke that other thing? That happened.

ServerError: That time when that thing broke that other thing? That happened. while handling path /exc
Traceback of TestApp (most recent call last):

  ServerError: That time when that thing broke that other thing? That happened.
    File /path/to/oldman_server/app.py, line 1507, in handle_request
    response = await response

    File /path/to/server.py, line 10, in handler
    do_something(cause_error=True)

    File /path/to/something.py, line 6, in do_something
    raise ServerError(
```

```python
app.run(debug=False)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: text/plain; charset=utf-8
Content-Length: 134
Connection: keep-alive

⚠️ 500 — Internal Server Error
==============================
That time when that thing broke that other thing? That happened.
```

### JSON

```python
app.config.FALLBACK_ERROR_FORMAT = "json"
```

正文以紧凑的 JSON 发送。这里为便于阅读做了格式化。

```python
app.run(debug=True)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: application/json
Content-Length: 579
Connection: keep-alive

{
  "description": "Internal Server Error",
  "status": 500,
  "message": "That time when that thing broke that other thing? That happened.",
  "path": "/exc",
  "args": {},
  "exceptions": [
    {
      "type": "ServerError",
      "exception": "That time when that thing broke that other thing? That happened.",
      "frames": [
        {
          "file": "/path/to/oldman_server/app.py",
          "line": 1507,
          "name": "handle_request",
          "src": "response = await response"
        },
        {
          "file": "/path/to/server.py",
          "line": 10,
          "name": "handler",
          "src": "do_something(cause_error=True)"
        },
        {
          "file": "/path/to/something.py",
          "line": 6,
          "name": "do_something",
          "src": "raise ServerError("
        }
      ]
    }
  ]
}
```

```python
app.run(debug=False)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: application/json
Content-Length: 129
Connection: keep-alive

{
  "description": "Internal Server Error",
  "status": 500,
  "message": "That time when that thing broke that other thing? That happened."
}
```

### 自动（Auto）

`"auto"` 格式是默认值，它会在三种格式中猜测该用哪一种。

```python
app.config.FALLBACK_ERROR_FORMAT = "auto"
```

## 上下文异常

异常类上的默认消息，让你能在整个应用中一致地引发异常。

```python
class TeapotError(SanicException):
    status_code = 418
    message = "Sorry, I cannot brew coffee"

raise TeapotError
```

但这种写法缺少两样东西：

1. 动态且可预期的消息格式
2. 为错误消息附加更多上下文的能力（稍后详述）

框架的异常有两种方式，可以在运行时添加细节：

```python
raise TeapotError(extra={"foo": "bar"}, context={"foo": "bar"})
```

两者有什么区别？什么时候该用哪一个？

- `extra`：这个对象**绝不会**发送给生产环境的客户端，仅供内部使用。它可以用来：
  - 生成动态的错误消息（马上就会看到）
  - 向日志记录器提供运行时细节
  - 调试信息（调试模式下会显示）
- `context`：这个对象**总会**发送给生产环境的客户端。它通常用来补充事件发生时的上下文信息。它可以用来：
  - 在 `BadRequest` 的校验问题中提供可选的值
  - 提供有用的细节，让客户能据此提交支持工单
  - 显示状态信息，例如当前登录用户的信息

### 用 `extra` 生成动态且可预期的消息

`extra` 参数会把附加信息挂到引发的异常上。

```python
class TeapotError(SanicException):
    status_code = 418

    @property
    def message(self):
        return f"Sorry {self.extra['name']}, I cannot make you coffee"

raise TeapotError(extra={"name": "Adam"})
```

这里 `extra` 提供了消息所需的数据。在生产模式下，`extra` 对象本身不会出现在响应中；在调试模式下则会显示。

**开发环境**

![图片](../../images/error-extra-debug.png)

**生产环境**

![图片](../../images/error-extra-prod.png)

### 为错误消息附加 `context`

`context` 参数把事件的相关信息传给客户端。这在微服务和以 JSON 回应错误的 API 中特别有用，因为客户端需要的不只是一条错误消息。

```python
raise TeapotError(extra={"name": "Adam"}, context={"foo": "bar"})
```

两种模式下，context 都是错误响应的一部分：

**生产环境**

```json
{
  "description": "I'm a teapot",
  "status": 418,
  "message": "Sorry Adam, I cannot make you coffee",
  "context": {
    "foo": "bar"
  }
}
```

**开发环境**

```json
{
  "description": "I'm a teapot",
  "status": 418,
  "message": "Sorry Adam, I cannot make you coffee",
  "context": {
    "foo": "bar"
  },
  "extra": {
    "name": "Adam"
  },
  "path": "/",
  "args": {},
  "exceptions": [
    {
      "type": "TeapotError",
      "exception": "Sorry Adam, I cannot make you coffee",
      "frames": [
        {
          "file": "/path/to/oldman_server/app.py",
          "line": 1507,
          "name": "handle_request",
          "src": "response = await response"
        },
        {
          "file": "/path/to/server.py",
          "line": 23,
          "name": "teapot",
          "src": "raise TeapotError(extra={\"name\": \"Adam\"}, context={\"foo\": \"bar\"})"
        }
      ]
    }
  ]
}
```

## 错误报告

[信号](../advanced/signals.md#内置信号)可以让你介入异常的报告过程，例如把异常发送到 Sentry 或 Rollbar 等服务。按下面的方式添加错误报告处理函数：

```python
@app.report_exception
async def catch_any_exception(app: Sanic, exception: Exception):
    print("Caught exception:", exception)
```

> [!NOTE]
> 这个处理函数会被派发到后台任务中运行，不用于修改任何响应数据。它只用于记录日志或报告，不应影响应用把错误响应返回给客户端的能力。

<!-- source: en/best-practices/exceptions.md @ fe58b37b -->
<!-- from: guide/content/en/guide/best-practices/exceptions.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
