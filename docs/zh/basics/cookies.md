# Cookie

## 读取

可以通过 `Request` 对象的 `cookies` 字典访问 cookie。

```python
@app.route("/cookie")
async def test(request):
    test_cookie = request.cookies.get("test")
    return text(f"Test cookie: {test_cookie}")
```

> [!TIP]
> `request.cookies` 对象是少数几种类型之一：它是一个字典，每个值都是 `list`。这是因为 HTTP 允许同一个键被重复使用，以发送多个值。
>
> 大多数时候你要用 `.get()` 方法取得第一个元素，而不是 `list`。如果确实需要包含所有元素的 `list`，可以使用 `.getlist()`。

## 写入

返回响应时，可以用 `response.add_cookie()` 在响应对象上设置 cookie。响应的 cookie 保存在 `response.cookies` 中，它是一个 `CookieJar` 实例，会替你写入 `Set-Cookie` 标头。

```python
@app.route("/cookie")
async def test(request):
    response = text("There's a cookie up in this response")
    response.add_cookie(
        "test",
        "It worked!",
        domain=".yummy-yummy-cookie.com",
        httponly=True
    )
    return response
```

`add_cookie()` 接收 cookie 的名称和值，以及下列参数：

- `path: str` - 此 cookie 适用的 URL 范围。默认为 `/`。
- `domain: str` - 指定 cookie 有效的域名。前面的点可以省略。
- `max_age: int` - cookie 的存活秒数。
- `expires: datetime` - cookie 在客户端浏览器中过期的时间。通常最好用 `max_age`。
- `secure: bool` - 指定 cookie 是否只通过 HTTPS 发送。默认为 `True`。
- `httponly: bool` - 指定 cookie 是否不能被 JavaScript 读取。
- `samesite: str` - 可选值：Lax、Strict 和 None。默认为 `Lax`。
- `comment: str` - 注释（元数据）。
- `host_prefix: bool` - 是否给 cookie 加上 `__Host-` 前缀。
- `secure_prefix: bool` - 是否给 cookie 加上 `__Secure-` 前缀。
- `partitioned: bool` - 是否把 cookie 标记为分区的。它要求 `host_prefix=True`。

阅读 [MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies)中关于[设置 cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie)的内容，有助于理解这些值的含义和用法。

> [!TIP]
> `secure` 标志默认为 `True`，使 cookie 只通过 HTTPS 发送。这对本地开发通常没有影响，因为带 secure 标志的 cookie 在 HTTP 下仍会发送到 `localhost`。更多信息请阅读 [MDN 文档中的限制 cookie 访问一节](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#restrict_access_to_cookies)，以及[安全 cookie 的说明](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#Secure)。

## 删除

`delete_cookie` 删除一个 cookie。带 `max_age` 的 cookie 到时间后自行失效。

```python
@app.route("/cookie")
async def test(request):
    response = text("Time to eat some cookies muahaha")

    # 这个 cookie 会在 0 秒后过期
    response.delete_cookie("eat_me")

    # 这个 cookie 会在 5 秒后自毁
    response.add_cookie("fast_bake", "Be quick!", max_age=5)

    return response
```

*如果 cookie 设置时带了 `path` 或 `domain`，删除时也要加上。*

<!-- source: en/basics/cookies.md @ dc027618 -->
<!-- from: guide/content/en/guide/basics/cookies.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
