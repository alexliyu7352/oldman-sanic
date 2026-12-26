# 校验

装饰器 `validate` 会按一个类检查请求的数据。数据不符合时，客户端会得到状态码 400 和一条信息。符合时，处理函数会得到该类的一个对象。

这个类可以是 [dataclass](https://docs.python.org/3/library/dataclasses.html)，也可以是 [attrs](https://www.attrs.org/)、[msgspec](https://jcristharif.com/msgspec/) 或 [pydantic](https://docs.pydantic.dev/) 的模型（需要已安装相应的包）。

## 使用 dataclass

```python
from dataclasses import asdict, dataclass

from sanic import json
from sanic_ext import validate

@dataclass
class SearchParams:
    q: str

@app.route("/search")
@validate(query=SearchParams)
async def handler(request, query: SearchParams):
    return json(asdict(query))
```

```
$ curl "localhost:8000/search?q=python"
{"q":"python"}
```
```
$ curl localhost:8000/search
{"description":"Bad Request","status":400,"message":"Invalid request body: SearchParams. Error: missing a required argument: 'q'"}
```

dataclass 与 attrs 类不接受没有对应字段的数据：`?q=python&page=2` 同样会得到 400。pydantic 与 msgspec 会忽略它，除非模型另有规定。

## 使用 attrs、msgspec 或 pydantic

```python
from pydantic import BaseModel

class Person(BaseModel):
    name: str
    age: int

@app.post("/person")
@validate(json=Person)
async def handler(request, body: Person):
    return json(body.model_dump())
```

```
$ curl localhost:8000/person -d '{"name": "Alice", "age": 21}'
{"name":"Alice","age":21}
```

其他类的写法相同：可以是带 `@attrs.define` 的类，也可以是继承 `msgspec.Struct` 的类。

## 可以校验什么

| `validate` 的参数 | 数据 | 处理函数的参数 |
|---|---|---|
| `json` | JSON 正文，即 `request.json` | `body` |
| `form` | 表单，即 `request.form` | `body` |
| `query` | 查询参数，即 `request.args` | `query` |

`query` 可以与另外两者之一合用：

```python
@validate(json=ModelA, query=ModelB)
async def handler(request, body: ModelA, query: ModelB):
    ...
```

`body_argument` 与 `query_argument` 用于改变处理函数参数的名字。

## 文字与其他类型

表单与查询参数都是文字。如果字段是其他类型，文字会被转换：`int` 对应 `?n=3`，`bool` 对应 `?flag=false`，列表对应 `?tag=a&tag=b`，或只有 `?tag=a`。无法转换的文字会得到 400。

对于 dataclass 或 attrs 类中的 `bool`，`false`、`no`、`off`、`0` 和空文字为假，其他文字都为真，例如复选框的值。pydantic 有自己的规则。

JSON 有自己的类型，`int` 不接受 `"21"`。对于 pydantic 与 msgspec 的模型，`validate(json=Person, strict=False)` 允许这样做。

## 使用函数

可以传入一个函数代替类，它会在每个请求时被调用。数据不可接受时，它会引发 `ValidationError`，并且可以把参数添加到 `handler_kwargs` 中，供处理函数使用。

```python
from sanic_ext.exceptions import ValidationError

def even(request, data, handler_kwargs):
    if data["n"] % 2:
        raise ValidationError("n has to be even")
    handler_kwargs["n"] = data["n"]

@app.post("/even")
@validate(json=even)
async def handler(request, n: int):
    return json(n)
```

## 与文档一起使用

[`openapi.body(..., validate=True)`](openapi-decorators.md#正文的校验) 既描述正文，也校验它。

<!-- source: en/sanic-ext/validation.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/validation.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
