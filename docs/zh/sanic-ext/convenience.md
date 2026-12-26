# 便利功能

## 路由的序列化器

若处理函数总是返回同一种响应，可以用装饰器 `serializer` 来生成响应。此后处理函数只需返回内容。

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

它也可以设置状态码：

```python
@app.post("/")
@serializer(text, status=202)
async def create_something(request):
    return "accepted"
```

## 自定义序列化器

序列化器可以是自己写的函数，返回一个响应。它以处理函数的返回值调用，同时以关键字参数接收请求、路径参数和状态码。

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

## 请求计数器

把 `CountedRequest` 用作请求的类时，每个工作进程各自统计其请求数。

```python
from sanic import Sanic, json
from sanic_ext import CountedRequest

app = Sanic("MyApp", request_class=CountedRequest)

@app.get("/")
async def handler(request: CountedRequest):
    return json({"count": request.count})
```

该数字也在[工作进程的状态](../running/manager.md#工作进程状态)中，名为 `request_count`。

<!-- source: en/sanic-ext/convenience.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/convenience.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
