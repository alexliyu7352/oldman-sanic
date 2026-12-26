# 从文档字符串生成

路由的描述可以写在处理函数的文档字符串中。

## 摘要与描述

第一行是摘要，其余部分是描述。允许使用 Markdown。

```python
@app.get("/foo")
async def handler(request):
    """This is a simple foo handler

    It is helpful to know that you could also use **markdown** inside your
    docstrings.

    - one
    - two
    - three"""
    return text(">>>")
```
```json
"paths": {
  "/foo": {
    "get": {
      "operationId": "get~handler",
      "summary": "This is a simple foo handler",
      "description": "It is helpful to know that you could also use **markdown** inside your<br>docstrings.<br><br>- one<br>- two<br>- three",
      "responses": {
        "default": {
          "description": "OK"
        }
      }
    }
  }
}
```

没有文档字符串时，摘要由路由的名称生成。

## YAML

要写更多内容，可以在一行 `openapi:` 之后用 YAML 写 OpenAPI。`---` 那一行可以省略，它只是让这一段更容易看清。

```python
@app.get("/foo")
async def handler(request):
    """This is a simple foo handler

    Now we will add some more details

    openapi:
    ---
    operationId: fooDots
    tags:
      - one
      - two
    parameters:
      - name: limit
        in: query
        description: How many items to return at one time (max 100)
        required: false
        schema:
          type: integer
          format: int32
    responses:
      '200':
        description: Just some dots
    """
    return text("...")
```
```json
"paths": {
  "/foo": {
    "get": {
      "operationId": "fooDots",
      "summary": "This is a simple foo handler",
      "description": "Now we will add some more details",
      "tags": [
        "one",
        "two"
      ],
      "parameters": [
        {
          "name": "limit",
          "in": "query",
          "description": "How many items to return at one time (max 100)",
          "required": false,
          "schema": {
            "type": "integer",
            "format": "int32"
          }
        }
      ],
      "responses": {
        "200": {
          "description": "Just some dots"
        }
      }
    }
  }
}
```

> [!NOTE]
> 如果处理函数两者都有，来自[装饰器](openapi-decorators.md)的值会取代文档字符串中的值。

## 不作为文档的文档字符串

如果文档字符串不是写给文档读者看的，可以为这个处理函数关闭它：

```python
from sanic_ext import openapi

@app.get("/foo")
@openapi.no_autodoc
async def handler(request):
    """This is a docstring about internal info only. Do not parse it."""
    return text("...")
```

或者为整个应用关闭：

```python
app.config.OAS_AUTODOC = False
```

<!-- source: en/sanic-ext/openapi-autodoc.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/openapi/autodoc.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
