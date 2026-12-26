# 处理函数

下一个重要的构件是*处理函数*（handler），有时也叫"视图"（view）。

处理函数是任何可调用对象，它至少接收一个 `sanic.request.Request` 实例作为参数，并返回一个 `sanic.response.HTTPResponse` 实例，或者返回一个能得到该实例的协程。

实际上它就是一个函数，可以是同步的，也可以是异步的。

处理函数负责回答某个端点的请求。应用的大部分逻辑都写在这里。

```python
from sanic.response import HTTPResponse

def i_am_a_handler(request):
    return HTTPResponse()

async def i_am_also_a_handler(request):
    return HTTPResponse()
```

还有两点要注意：

1. 你很少会直接使用 `sanic.response.HTTPResponse`。使用[便捷方法](response.md#方法)之一要简单得多。

    - `from sanic import json`
    - `from sanic import html`
    - `from sanic import redirect`
    - 等等

1. 正如我们在[流式传输一节](../advanced/streaming.md#响应流式传输)中将看到的，你并不总是需要返回一个对象。如果使用这种更底层的 API，就可以在处理函数内部控制响应的流程，此时不会用到返回的对象。

> [!TIP]
> 如果想进一步了解如何封装逻辑，见[类视图](../advanced/class-based-views.md)。本页其余部分只使用基于函数的视图。

### 一个简单的基于函数的处理函数

创建路由处理函数最常见的方式是装饰函数。这样路由的定义很容易看清。关于这一点，参见[路由](routing.md)。

我们来看一个实际的例子。

- 我们在应用实例上使用一个便捷装饰器：`@app.get()`
- 并使用一个便捷方法来创建响应对象：`text()`

```python
from sanic import text

@app.get("/foo")
async def foo_handler(request):
    return text("I said foo!")
```

---

## 关于 _async_

处理函数可以是同步的。

这个例子用*阻塞*的 `time.sleep()` 代表 100 毫秒的工作，例如查询数据库，或者请求另一个网站。

```python
import time

from sanic import text

@app.get("/sync")
def sync_handler(request):
    time.sleep(0.1)
    return text("Done.")
```

这个处理函数睡眠期间，它所在的工作进程什么也做不了。因此，一个工作进程每秒最多只能回答 10 个这样的请求。同一时刻发给一个工作进程的 20 个请求，总共要花 2 秒。

异步的替代做法是 `asyncio.sleep()`。

```python
import asyncio

@app.get("/async")
async def async_handler(request):
    await asyncio.sleep(0.1)
    return text("Done.")
```

一个请求等待时，工作进程会去处理下一个请求。同样的 20 个请求只需 0.1 到 0.2 秒。

`async` 和 `await` 不会让单个请求的工作变快。它们让工作进程在等待时能同时处理许多请求，因此每秒能处理的请求更多。让处理器持续忙碌的处理函数，或者调用阻塞函数的处理函数，从中得不到任何好处。

> [!TIP]
> **一个常见错误**
>
> 在处理函数中请求另一个网站时，不要用阻塞的客户端库。使用支持 `async`/`await` 的客户端，总体上也应优先选用这类库。如果需要推荐，可以看看 [Awesome Sanic](https://github.com/mekicha/awesome-sanic)。
>
> [测试客户端](../sanic-testing/clients.md)就是基于这类客户端构建的，它使用的是 [httpx](https://www.python-httpx.org/)。

---

## 一个带完整注解的处理函数

带类型注解的写法：

```python
from sanic.response import HTTPResponse, text
from sanic.request import Request

@app.get("/typed")
async def typed_handler(request: Request) -> HTTPResponse:
    return text("Done.")
```

## 为处理函数命名

所有处理函数都会自动获得名称。这对调试和在模板中生成 URL 都有用。未指定时，使用的名称是函数名。

例如，下面这个处理函数的名称是 `foo_handler`。

```python
# 处理函数名为 "foo_handler"
@app.get("/foo")
async def foo_handler(request):
    return text("I said foo!")
```

不过，你可以向装饰器传入 `name` 参数来覆盖它。

```python
# 处理函数名为 "foo"
@app.get("/foo", name="foo")
async def foo_handler(request):
    return text("I said foo!")
```

有时必须提供名称。例如，同一个函数上用两个路径不同的装饰器时，其中至少一个需要名称。

如果不提供，会报错，应用也无法启动。名称在应用内必须唯一。

```python
# 两个处理函数指向同一个函数，
# 名称不同：
# - "foo_arg"
# - "foo"
@app.get("/foo/<arg>", name="foo_arg")
@app.get("/foo")
async def foo(request, arg=None):
    return text("I said foo!")
```

<!-- source: en/basics/handlers.md @ 52344407 -->
<!-- from: guide/content/en/guide/basics/handlers.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
