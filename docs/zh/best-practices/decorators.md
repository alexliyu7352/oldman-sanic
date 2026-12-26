# 装饰器

要让 Web API 保持一致、避免重复，一个好办法是把共用的功能从处理函数中移到装饰器里，再套用到任何视图上。

因此，常会看到一个视图处理函数上挂着好几个装饰器。

```python
@app.get("/orders")
@authorized("view_order")
@validate_list_params()
@inject_user()
async def get_order_details(request, params, user):
    ...
```

## 示例

下面是你自己编写装饰器的起点。

假设你想检查用户是否有权访问某个端点。你可以写一个装饰器，包住处理函数，检查客户端是否有权访问该资源，并返回适当的响应。
```python
from functools import wraps
from sanic.response import json

def authorized():
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):
            # 执行某个方法，检查请求中
            # 客户端的授权状态
            is_authorized = await check_request_for_authorization_status(request)

            if is_authorized:
                # 用户已授权。
                # 运行处理函数并返回响应
                response = await f(request, *args, **kwargs)
                return response
            else:
                # 用户未授权。
                return json({"status": "not_authorized"}, 403)
        return decorated_function
    return decorator

@app.route("/")
@authorized()
async def test(request):
    return json({"status": "authorized"})
```

## 模板

装饰器是用本框架构建应用的基础。它们让代码更容易复用，也更容易维护。

这里有三个模板，可以直接复制。

它们需要以下导入。`@wraps` 不是必需的，但它能保留函数的部分元数据，参见 [Python 文档](https://docs.python.org/3/library/functools.html#functools.wraps)。`isawaitable` 的写法让路由处理函数既可以是普通函数，也可以是异步函数。

```python
from inspect import isawaitable
from functools import wraps
```

### 带参数

总是需要参数的装饰器，在套用时总会被调用。

```python
@app.get("/")
@foobar(1, 2)
async def handler(request: Request):
    return text("hi")
```

```python
def foobar(arg1, arg2):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):

            response = f(request, *args, **kwargs)
            if isawaitable(response):
                response = await response

            return response

        return decorated_function

    return decorator
```

### 不带参数

不接受参数的装饰器，可以不加括号直接套用。

```python
@app.get("/")
@foobar
async def handler(request: Request):
    return text("hi")
```

```python
def foobar(func):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):

            response = f(request, *args, **kwargs)
            if isawaitable(response):
                response = await response

            return response

        return decorated_function

    return decorator(func)
```

### 带或不带参数

对于既能带括号、也能不带括号使用的装饰器，按下面的模式写。仅限关键字的参数不是必需的，但它们能让实现保持简单。

```python
@app.get("/")
@foobar(arg1=1, arg2=2)
async def handler(request: Request):
    return text("hi")
```

```python
@app.get("/")
@foobar
async def handler(request: Request):
    return text("hi")
```

```python
def foobar(maybe_func=None, *, arg1=None, arg2=None):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):

            response = f(request, *args, **kwargs)
            if isawaitable(response):
                response = await response

            return response

        return decorated_function

    return decorator(maybe_func) if maybe_func else decorator
```

<!-- source: en/best-practices/decorators.md @ 580c712b -->
<!-- from: guide/content/en/guide/best-practices/decorators.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
