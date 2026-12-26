# 安全

客户端如何认证，分两步描述：存在哪些安全方案，以及哪些路由使用它们。这只是文档。应用本身必须检查凭据，见[认证](../how-to/authentication.md)。

## 描述安全方案

```python
app.ext.openapi.add_security_scheme("<NAME>", "<TYPE>")
```

类型可以是 `"apiKey"`、`"http"`、`"oauth2"` 或 `"openIdConnect"`。其他参数取决于类型，与 [OpenAPI 规范](https://swagger.io/specification/v3/#security-scheme-object)中的相同。

```python
app.ext.openapi.add_security_scheme("api_key", "apiKey")
app.ext.openapi.add_security_scheme(
    "token",
    "http",
    scheme="bearer",
    bearer_format="JWT",
)
app.ext.openapi.add_security_scheme("token2", "http")
app.ext.openapi.add_security_scheme(
    "oldschool",
    "http",
    scheme="basic",
)
app.ext.openapi.add_security_scheme(
    "oa2",
    "oauth2",
    flows={
        "implicit": {
            "authorizationUrl": "http://example.com/auth",
            "scopes": {
                "on:two": "something",
                "three:four": "something else",
                "threefour": "something else...",
            },
        }
    },
)
```

没有给出其他参数时，`apiKey` 表示 `authorization` 标头中的一个密钥，`http` 使用的方案为 `Bearer`。

## 描述路由

对所有路由：

```python
app.ext.openapi.secured("token")
```

如果凭据是可选的，可以另外不带名称地调用一次：

```python
app.ext.openapi.secured()
app.ext.openapi.secured("token")
```

对某一个路由，写在文档字符串中或用装饰器：

```python
from sanic_ext import openapi

@app.route("/one")
async def handler1(request):
    """
    openapi:
    ---
    security:
        - foo: []
    """

@app.route("/two")
@openapi.secured("foo")
@openapi.secured({"bar": []})
@openapi.secured(baz=[])
async def handler2(request):
    ...

@app.route("/three")
@openapi.definition(secured="foo")
@openapi.definition(secured={"bar": []})
async def handler3(request):
    ...
```

像这里这样使用多个装饰器，表示其中一个方案即可。`@openapi.secured("foo", "bar")` 则表示两个方案都需要。

<!-- source: en/sanic-ext/openapi-security.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/openapi/security.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
