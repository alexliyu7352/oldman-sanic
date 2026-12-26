# 装饰器

装饰器在代码中描述路由。它们的名称与参数与 [OpenAPI 3.0 规范](https://swagger.io/specification/v3/)接近。

路由的装饰器（例如 `@app.get`）排在最前，其后是这些装饰器：

```python
from sanic_ext import openapi

@app.get("/path/to/<something>")
@openapi.summary("This is a summary")
@openapi.description("This is a description")
async def handler(request, something: str):
    ...
```

本页的示例都使用这个类。它可以是任何带类型注解的类：dataclass，或 attrs、msgspec 或 pydantic 的模型。

```python
class UserProfile:
    name: str
    age: int
    email: str
```

`RequestBody` 与 `Response` 等对象从 `sanic_ext.extensions.openapi.definitions` 导入。

## 一次全部设置：`openapi.definition`

`openapi.definition` 可以完成其他装饰器能做的所有事情。使用哪种写法取决于个人风格。

| 字段 | 类型 |
|---|---|
| `body` | `dict`、`RequestBody`、你自己的模型 |
| `validate` | `bool`：见[正文的校验](#正文的校验) |
| `deprecated` | `bool` |
| `description` | `str` |
| `document` | `str`、`ExternalDocumentation` |
| `exclude` | `bool` |
| `operation` | `str` |
| `parameter` | `str`、`dict`、`Parameter`，或它们的列表 |
| `response` | `dict`、`Response`、你自己的模型，或由 `dict` 与 `Response` 组成的列表 |
| `summary` | `str` |
| `tag` | `str`、`Tag`，或它们的列表 |
| `secured` | `str`、`dict` |

```python
from sanic_ext.extensions.openapi.definitions import RequestBody, Response

@app.post("/user")
@openapi.definition(
    body=RequestBody(UserProfile, required=True),
    summary="User profile update",
    tag="one",
    response=[Response(Success), Response(Failure, status=400)],
)
async def update_user(request):
    ...
```

## 逐项设置

### body

内容可以是一个模型，也可以是以媒体类型为键、模型为值的字典。单独一个模型用媒体类型 `*/*` 描述。

```python
@openapi.body(UserProfile)
```

```python
@openapi.body({"application/json": UserProfile})
```

```python
@openapi.body(RequestBody({"application/json": UserProfile}, required=True))
```

也可以不用类，直接写出字段：

```python
@openapi.body({"application/json": {"name": str, "tags": [str]}})
```

带示例的写法：

```python
@openapi.body(
    {
        "application/json": {
            "schema": UserProfile,
            "examples": {
                "alice": {"value": {"name": "Alice", "age": 21, "email": "a@b.c"}}
            },
        }
    }
)
```

#### 正文的校验

设为 `validate=True` 时，正文同样会被校验，处理函数会得到该对象，与 [`validate`](validation.md) 相同：

```python
@app.post("/user")
@openapi.body({"application/json": UserProfile}, validate=True)
async def create_user(request, body: UserProfile):
    ...
```

这里的类必须是 dataclass，或 attrs、msgspec 或 pydantic 的模型，并且所有媒体类型都要使用同一个类。不是 JSON 的正文会按表单读取。`body_argument` 用于改变参数的名字。

### deprecated

```python
@openapi.deprecated
```

### description

```python
@openapi.description(
    """This is a **description**.

## You can use `markdown`

- And
- make
- lists.
"""
)
```

### document

指向其他地方文档的链接。

```python
@openapi.document("http://example.com/docs", "The description of the link")
```

### exclude

使路由不出现在文档中，也可以使蓝图的所有路由都不出现。

```python
@openapi.exclude()
```

```python
openapi.exclude(bp=some_blueprint)
```

### operation

设置 `operationId`，生成客户端的程序会用它作为名称。默认由方法与路由的名称组成：`get~handler`。

```python
@openapi.operation("doNothing")
```

### parameter

| 字段 | 类型 | 默认值 |
|---|---|---|
| `name` | `str` | |
| `schema` | 一个类型 | `str` |
| `location` | `"query"`、`"header"`、`"path"` 或 `"cookie"` | `"query"` |

规范中的其他字段作为关键字参数传入：`description`、`required`、`deprecated`、`allowEmptyValue`、`example`、`examples`、`style`、`explode`、`allowReserved` 与 `content`。

```python
@openapi.parameter("thing")
```

```python
@openapi.parameter("Authorization", str, "header")
```

```python
@openapi.parameter("limit", int, required=True, example=20)
```

```python
@openapi.parameter("size", openapi.Integer(enum=[0, 1, 2]))
```

```python
@openapi.parameter(parameter=Parameter("foobar", deprecated=True))
```

对于 JSON 参数，`content` 代替 `schema`，例如：

```python
@openapi.parameter("filter", content={"application/json": {"ids": [int]}})
```

路径参数无需装饰器，直接从路径中得出描述。

### response

| 字段 | 类型 | 默认值 |
|---|---|---|
| `status` | `int` 或 `"default"` | `"default"` |
| `content` | 一个类型、你自己的模型、`dict` | `str` |
| `description` | `str` | `"Default Response"` |
| `response` | `Response`，代替其他字段 | |

`headers` 与 `links` 是关键字参数。

```python
@openapi.response(200, {"text/plain": str}, "The text")
```

```python
@openapi.response(200, {"application/json": UserProfile}, "The user")
```

```python
@openapi.response(
    200,
    {"application/json": UserProfile},
    "The user",
    headers={"X-Total": {"schema": {"type": "integer"}}},
)
```

```python
@openapi.response(
    response=Response(
        {"application/json": UserProfile},
        description="Created",
        status=201,
    )
)
```

每个状态码使用一个装饰器。

### summary

```python
@openapi.summary("This is an endpoint")
```

### tag

标签用于在文档中为路由分组。蓝图中的路由以蓝图名称作为标签，除非它另有标签。

```python
@openapi.tag("foo")
```

```python
@openapi.tag("foo", Tag("bar", description="About bar"))
```

### secured

指定路由使用的[安全方案](openapi-security.md)。

```python
@openapi.secured("foo")
```

```python
@openapi.secured({"my_api_key": []})
```

## 组件

在多处使用的模型可以只写一次，放在文档的 `components` 部分，其他地方用引用指向它：

```python
from dataclasses import dataclass

@openapi.component
@dataclass
class Location:
    city: str

@openapi.component
@dataclass
class Person:
    name: str
    home: Location

@app.post("/person")
@openapi.body({"application/json": Person})
async def create_person(request):
    ...
```

先声明组件，再声明使用它的模型。

不是类的模式需要一个名称：

```python
openapi.component({"type": "string", "format": "uuid"}, name="UserId")
```

`openapi.Component(Location)` 返回引用本身，用于装饰器中。

## pydantic 的模型

pydantic 的模型可以像其他类一样使用。pydantic 也能自己生成模式，其中包含只有它知道的细节，例如取值限制。作为组件时，模型按这种方式描述：

```python
from pydantic import BaseModel, Field

@openapi.component
class Item(BaseModel):
    name: str
    price: float = Field(gt=0)

@openapi.component
class ItemList(BaseModel):
    items: list[Item]

@app.post("/items")
@openapi.body({"application/json": ItemList})
async def create_items(request):
    ...
```

不作为组件时，传入 `model_json_schema()` 的输出。`ref_template` 是必需的：否则 pydantic 写出的引用适用于另一种文档。

```python
@app.post("/items")
@openapi.body(
    {
        "application/json": ItemList.model_json_schema(
            ref_template="#/components/schemas/{model}"
        )
    }
)
async def create_items(request):
    ...
```

<!-- source: en/sanic-ext/openapi-decorators.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/openapi/decorators.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
