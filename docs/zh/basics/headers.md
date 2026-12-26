# 标头

请求标头和响应标头分别可以在 `Request` 和 `HTTPResponse` 对象上获取。两者都是 [`multidict` 包](https://multidict.readthedocs.io/en/stable/multidict.html#cimultidict)的映射，同一个键可以有多个值。

> [!NOTE]
> **与 Sanic 不同**
> `request.headers` 是 `multidict.MultiMapping`，而不是像 Sanic 中那样的 `CIMultiDict` 实例。`response.headers` 则是一个 CIMultiDict。

> [!TIP]
> 解析时，标头的键会转换为*小写*。标头名不区分大小写。

## 请求

请求标头在代码看到之前会被规范化，其中一些常用的值也会被提取出来。

#### 令牌

形如 `Token <token>` 或 `Bearer <token>` 的授权令牌，会被提取到请求对象的 `request.token` 中。没有认证方案前缀的值会被当作令牌。

> [!NOTE]
> **与 Sanic 不同**
> 认证方案的比较不区分大小写。若是其他方案（例如 `Basic`），或者 `Bearer`、`Token` 后面没有内容，`request.token` 为 `None`。Sanic 区分方案名的大小写，遇到其他方案时返回整个标头。

```python
@app.route("/")
async def handler(request):
    return text(request.token)
```

```sh
curl localhost:8000 \
    -H "Authorization: Token ABCDEF12345679"
ABCDEF12345679
```

```sh
curl localhost:8000 \
    -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
```

### 代理标头

代理标头会被特别处理。详见[代理标头](../advanced/proxy-headers.md)一节。

### Host 标头与动态 URL 构造

*有效主机*可以通过 `request.host` 获取。它不一定与 Host 标头相同，因为它优先采用代理转发的主机，并且可以由服务器名称设置强制指定。

Web 应用通常应当使用这个访问器，这样无论以何种方式部署，它的行为都一样。如果确实需要实际的 Host 标头，可以通过 `request.headers` 获取。

有效主机也用于通过 `request.url_for` 进行的动态 URL 构造。它借助请求来确定处理函数的外部地址。

> [!TIP]
> **警惕恶意客户端**
>
> 这些 URL 可能被伪造的 Host 标头篡改。如果对此有顾虑，应改用 `app.url_for`。

```python
app.config.SERVER_NAME = "https://example.com"

@app.route("/hosts", name="foo")
async def handler(request):
    return json(
        {
            "effective host": request.host,
            "host header": request.headers.get("host"),
            "forwarded host": request.forwarded.get("host"),
            "you are here": request.url_for("foo"),
        }
    )
```

```sh
curl localhost:8000/hosts | jq
{
  "effective host": "example.com",
  "host header": "localhost:8000",
  "forwarded host": null,
  "you are here": "https://example.com/hosts"
}
```

### 其他标头

所有请求标头都可以通过 `request.headers` 获取，并以字典的形式访问。标头名不区分大小写，可以用大写或小写的键访问。

```python
@app.route("/headers")
async def handler(request):
    return json(
        {
            "foo_weakref": request.headers["foo"],
            "foo_get": request.headers.get("Foo"),
            "foo_getone": request.headers.getone("FOO"),
            "foo_getall": request.headers.getall("fOo"),
            "all": list(request.headers.items()),
        }
    )
```

```sh
curl localhost:9999/headers -H "Foo: one" -H "FOO: two"|jq
{
  "foo_weakref": "one",
  "foo_get": "one",
  "foo_getone": "one",
  "foo_getall": [
    "one",
    "two"
  ],
  "all": [
    [
      "host",
      "localhost:9999"
    ],
    [
      "user-agent",
      "curl/7.76.1"
    ],
    [
      "accept",
      "*/*"
    ],
    [
      "foo",
      "one"
    ],
    [
      "foo",
      "two"
    ]
  ]
}
```

> [!TIP]
> `request.headers` 对象是少数几种类型之一：它是一个字典，每个值都是 list。这是因为 HTTP 允许同一个键被重复使用，以发送多个值。
>
> 大多数时候你要用 `.get()` 或 `.getone()` 方法取得第一个元素，而不是 list。如果确实需要包含所有元素的 list，可以使用 `.getall()`。

### 请求 ID

通过 `X-Request-ID` 标头追踪请求，往往既方便又必要。你可以这样访问它：`request.id`。

```python
@app.route("/")
async def handler(request):
    return text(str(request.id))
```

```sh
curl localhost:8000 \
    -H "X-Request-ID: ABCDEF12345679"
ABCDEF12345679
```

## 响应

服务器会在适用的情况下替你设置下列响应标头：

- `content-length`
- `content-type`
- `connection`
- `transfer-encoding`

在大多数情况下，你不需要关心这些标头的设置。

其他任何你想设置的标头，既可以在路由处理函数中设置，也可以在响应中间件中设置。

```python
@app.route("/")
async def handler(request):
    return text("Done.", headers={"content-language": "en-US"})

@app.middleware("response")
async def add_csp(request, response):
    response.headers["content-security-policy"] = "default-src 'none'; script-src 'self'; connect-src 'self'; img-src 'self'; style-src 'self';base-uri 'self';form-action 'self'"
```

一个常用的[中间件](middleware.md)，是给每个响应都加上 `X-Request-ID` 标头。如上所述，`request.id` 会提供传入请求中的 ID。如果请求中没有这个标头，就会为它生成一个 ID，类型为 `uuid.UUID`。

```python
@app.route("/")
async def handler(request):
    return text(str(request.id))

@app.on_response
async def add_request_id_header(request, response):
    response.headers["X-Request-ID"] = request.id
```

```sh
curl localhost:8000 -i
HTTP/1.1 200 OK
X-Request-ID: 805a958e-9906-4e7a-8fe0-cbe83590431b
content-type: text/plain; charset=utf-8
Content-Length: 36
Connection: keep-alive

805a958e-9906-4e7a-8fe0-cbe83590431b
```

<!-- source: en/basics/headers.md @ 52344407 -->
<!-- from: guide/content/en/guide/basics/headers.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
