# 信号

信号让应用的一部分告诉另一部分：某件事发生了。

```python
@app.signal("user.registration.created")
async def send_registration_email(**context):
    await send_email(context["email"], template="registration")

@app.post("/register")
async def handle_registration(request):
    await do_registration(request)
    await request.app.dispatch(
        "user.registration.created",
        context={"email": request.json["email"]}
    )
    return text("Registered")
```

## 添加信号

添加信号的 API 与添加路由非常相似。

```python
async def my_signal_handler():
    print("something happened")

app.add_signal(my_signal_handler, "something.happened.ohmy")
```

不过，更方便的做法可能是使用内置的装饰器。

```python
@app.signal("something.happened.ohmy")
async def my_signal_handler():
    print("something happened")
```

如果信号需要满足条件，添加处理函数时要一并加上条件。

```python
async def my_signal_handler1():
    print("something happened")

app.add_signal(
    my_signal_handler1,
    "something.happened.ohmy1",
    condition={"some_condition": "value"}
)

@app.signal("something.happened.ohmy2", condition={"some_condition": "value"})
async def my_signal_handler2():
    print("something happened")
```

信号也可以声明在蓝图上。

```python
bp = Blueprint("foo")

@bp.signal("something.happened.ohmy")
async def my_signal_handler():
    print("something happened")
```

## 内置信号

除了你自己创建的信号，应用还会分发一批内置信号。借助它们，你可以在请求和服务生命周期的更多节点运行代码。

内置信号与其他信号一样，可以挂接到应用或蓝图实例上。

```python
@app.signal("http.lifecycle.response")
async def my_signal_handler(request, response):
    print("The response is ready")
```

下表列出可用的信号、处理函数的参数，以及挂接时的条件（如有）。

| 事件名                     | 参数                            | 条件                                                      |
| -------------------------- | ------------------------------- | --------------------------------------------------------- |
| `http.routing.before`      | request                         |                                                           |
| `http.routing.after`       | request, route, kwargs, handler |                                                           |
| `http.handler.before`      | request                         |                                                           |
| `http.handler.after`       | request                         |                                                           |
| `http.lifecycle.begin`     | conn_info                       |                                                           |
| `http.lifecycle.read_head` | head                            |                                                           |
| `http.lifecycle.request`   | request                         |                                                           |
| `http.lifecycle.handle`    | request                         |                                                           |
| `http.lifecycle.read_body` | body                            |                                                           |
| `http.lifecycle.exception` | request, exception              |                                                           |
| `http.lifecycle.response`  | request, response               |                                                           |
| `http.lifecycle.send`      | data                            |                                                           |
| `http.lifecycle.complete`  | conn_info                       |                                                           |
| `http.middleware.before`   | request, response               | `{"attach_to": "request"}` 或 `{"attach_to": "response"}` |
| `http.middleware.after`    | request, response               | `{"attach_to": "request"}` 或 `{"attach_to": "response"}` |
| `server.exception.report`  | exception                       |                                                           |
| `server.init.before`       | app, loop                       |                                                           |
| `server.init.after`        | app, loop                       |                                                           |
| `server.shutdown.before`   | app, loop                       |                                                           |
| `server.shutdown.after`    | app, loop                       |                                                           |
| `websocket.handler.before`    | request, websocket            |                                                           |
| `websocket.handler.after`     | request, websocket            |                                                           |
| `websocket.handler.exception` | request, websocket, exception |                                                           |

`http.lifecycle.begin`、`http.lifecycle.read_head`、`http.lifecycle.read_body`、`http.lifecycle.send` 和 `http.lifecycle.complete` 这五个信号，默认不会由运行应用的服务器分发。为它们注册的处理函数可以添加，但永远不会被调用。使用 `SANIC_NATIVE_SERVER=false` 选择的 Python 服务器会分发它们。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 总会分发这五个信号。

应用启动时，没有处理函数的 `http.*` 信号会从处理请求的代码中移除。之后用 `app.amend()` 为其中某个信号添加的处理函数不会被调用。Sanic 也是如此。只有 `http.routing.after` 例外：在 Sanic 中，如果安装了 Sanic Extensions，之后添加的处理函数会被调用，因为扩展在每个应用中都为它登记了自己的处理函数。

还有一个包含所有内置信号的 `Enum`，编辑器可以补全名称，你也无需把它们当作字符串记住。

```python
from sanic.signals import Event

@app.signal(Event.HTTP_LIFECYCLE_RESPONSE)
async def my_signal_handler(request, response):
    print("The response is ready")
```

## 事件

信号基于一个_事件_。事件是符合下列格式的字符串：

```
namespace.reference.action
```

> [!TIP]
> **事件由三部分组成；只有两部分或四部分的名称会被拒绝。如果不知道该用什么，可以试试下面的格式：**
>
> - `my_app.something.happened`
> - `sanic.notice.hello`

### 事件参数

事件可以是“动态”的，声明方式与[路径参数](../basics/routing.md#路径参数)相同，因此可以按任意值匹配。

```python
@app.signal("foo.bar.<thing>")
async def signal_handler(thing):
    print(f"[signal_handler] {thing=}")

@app.get("/")
async def trigger(request):
    await app.dispatch("foo.bar.baz")
    return response.text("Done.")
```

允许的类型定义，参见[路径参数](../basics/routing.md#路径参数)。

> [!NOTE]
> **只有事件的第三部分（动作）可以是动态的：**
>
> - `foo.bar.<thing>` 会被接受
> - `foo.<bar>.baz` 会被拒绝

### 等待

除了执行信号处理函数，你的应用还可以等待某个事件被触发。事件必须先注册了信号，否则 `app.event` 会引发 `NotFound`。

```python
await app.event("foo.bar.baz")
```

在事件被分发之前，这个调用不会返回。因此通常要把它放在[后台任务](../basics/tasks.md)中运行。

```python
async def wait_for_event(app):
    while True:
        print("> waiting")
        await app.event("foo.bar.baz")
        print("> event found\n")

@app.after_server_start
async def after_server_start(app, loop):
    app.add_task(wait_for_event(app))
```

如果事件是用动态路径定义的，可以用 `*` 捕获任意动作。

```python
@app.signal("foo.bar.<thing>")

...

await app.event("foo.bar.*")
```

你也可以只等待一个具体的值：`await app.event("foo.bar.baz")` 会在且仅在这个事件被分发时返回。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，等待动态事件的某个具体值会引发 `NotFound`。

## 分发

分发一个事件会做两件事：

1. 执行该事件上定义的所有信号处理函数，
2. 让所有“等待”该事件完成的调用继续。

```python
@app.signal("foo.bar.<thing>")
async def foo_bar(thing):
    print(f"{thing=}")

await app.dispatch("foo.bar.baz")
```
```
thing=baz
```

### 上下文

有时需要把额外的信息传入信号处理函数。在上面的第一个例子中，我们希望邮件注册流程能拿到用户的邮箱地址。

```python
@app.signal("user.registration.created")
async def send_registration_email(**context):
    print(context)

await app.dispatch(
    "user.registration.created",
    context={"hello": "world"}
)
```
```
{'hello': 'world'}
```

> [!TIP]
> `app.dispatch` 是协程，必须等待。等待它会在后台任务中启动各处理函数，但不会等待它们执行完毕。

服务器停止时，仍在运行的处理函数可以在 `GRACEFUL_SHUTDOWN_TIMEOUT`（默认 15 秒）内结束。超过这段时间的会被取消，日志会列出它们。因此，永远不会自行结束的处理函数，每次停止都会占满这段时间。这类工作请用 [`app.add_task()`](../basics/tasks.md) 运行，它的任务会立即被取消。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，服务器停止时，这些处理函数停在哪里就在哪里结束。唯一的痕迹是 asyncio 的一行 `Task was destroyed but it is pending!`，它不会指出是哪些处理函数。

### 蓝图

分发蓝图的信号，概念上与[中间件](../basics/middleware.md)相似：应用级别做的事情会向下传递到蓝图。但在蓝图上分发时，只会执行该蓝图上定义的信号。

下面用一个例子说明：

```python
bp = Blueprint("bp")

app_counter = 0
bp_counter = 0

@app.signal("foo.bar.baz")
def app_signal():
    global app_counter
    app_counter += 1

@bp.signal("foo.bar.baz")
def bp_signal():
    global bp_counter
    bp_counter += 1
```

运行 `app.dispatch("foo.bar.baz")` 会执行两个信号。

```python
await app.dispatch("foo.bar.baz")
assert app_counter == 1
assert bp_counter == 1
```

运行 `bp.dispatch("foo.bar.baz")` 只会执行蓝图上的信号。

```python
await bp.dispatch("foo.bar.baz")
assert app_counter == 1
assert bp_counter == 2
```

<!-- source: en/advanced/signals.md @ 0bff670a -->
<!-- from: guide/content/en/guide/advanced/signals.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
