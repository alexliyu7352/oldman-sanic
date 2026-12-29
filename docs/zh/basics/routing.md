# 路由

到目前为止，我们已经在不同场合见过这个装饰器的多种形式。

它到底是什么？又该怎样使用？

```python
@app.route("/users")
    ...

@app.get("/users/<user_id>")
    ...

@app.post("/users")
    ...
```

## 添加路由

把处理函数连接到端点，最基本的方式是 `app.add_route()`。

```python
async def handler(request):
    return text("OK")

app.add_route(handler, "/test")
```

路由默认响应 HTTP `GET` 请求。你可以让处理函数响应一个或多个 HTTP 方法。

```python
app.add_route(
    handler,
    '/test',
    methods=["POST", "PUT"],
)
```

使用装饰器语法时，上面的例子等同于下面这样。

```python
@app.route('/test', methods=["POST", "PUT"])
async def handler(request):
    return text('OK')
```

## HTTP 方法

每个标准 HTTP 方法都有对应的便捷装饰器。

### GET

```python
@app.get('/test')
async def handler(request):
    return text('OK')
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/GET)

### POST

```python
@app.post('/test')
async def handler(request):
    return text('OK')
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/POST)

### PUT

```python
@app.put('/test')
async def handler(request):
    return text('OK')
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/PUT)

### PATCH

```python
@app.patch('/test')
async def handler(request):
    return text('OK')
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/PATCH)

### DELETE

```python
@app.delete('/test')
async def handler(request):
    return text('OK')
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/DELETE)

### HEAD

```python
@app.head('/test')
async def handler(request):
    return empty()
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/HEAD)

### OPTIONS

```python
@app.options('/test')
async def handler(request):
    return empty()
```

[MDN 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/OPTIONS)

即使没有为它们注册路由，`HEAD` 和 `OPTIONS` 请求也会得到响应。对 `GET` 路由发出的 `HEAD` 请求，由该路由处理，响应没有正文。对已有路由的路径发出的 `OPTIONS` 请求，会得到状态码 204 和一个列出各方法的 `Allow` 标头。如果你为 `HEAD` 或 `OPTIONS` 注册了路由，则以你的路由为准。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 对这两者都返回 405，除非为它们注册了路由。

> [!WARNING]
> 默认情况下，服务器**只**会在非安全的 HTTP 方法上读取请求正文：`POST`、`PUT`、`PATCH`、`DELETE`。如果你想在其他任何方法的 HTTP 请求中接收数据，需要采用下面两种做法之一：
>
> **做法一：用 `ignore_body` 读取正文**
> ```python
> @app.route("/path", ignore_body=False)
> async def handler(_):
>     ...
> ```
>
> **做法二：在处理函数中用 `receive_body` 手动读取正文**
> ```python
> @app.get("/path")
> async def handler(request: Request):
>     await request.receive_body()
> ```

## 路径参数

路由器可以匹配模式，并从 URL 路径中提取值。这些参数会以关键字参数的形式注入路由处理函数。

```python
@app.get("/tag/<tag>")
async def tag_handler(request, tag):
    return text("Tag - {}".format(tag))
```

你可以为参数声明类型。匹配时会强制检查该类型，并对变量做类型转换。

```python
@app.get("/foo/<foo_id:uuid>")
async def uuid_handler(request, foo_id: UUID):
    return text("UUID - {}".format(foo_id))
```

对于 `str`、`int` 和 `UUID` 等常见类型，路由器可以从函数签名推断路径参数的类型。因此，路径参数的定义中不一定要写出类型。

```python
@app.get("/foo/<foo_id>")  # 注意路径参数中没有 :uuid
async def uuid_handler(request, foo_id: UUID):
    return text("UUID - {}".format(foo_id))
```

### 支持的类型

### `str`

**应用的正则表达式**：`r"[^/]+"`<br>
**转换类型**：`str`<br>
**匹配示例**：

- `/path/to/Bob`
- `/path/to/Python%203`

`str` *不*匹配空字符串。要匹配空字符串，请使用 `strorempty`。

```python
@app.route("/path/to/<foo:str>")
async def handler(request, foo: str):
    ...
```

### `strorempty`

**应用的正则表达式**：`r"[^/]*"`<br>
**转换类型**：`str`<br>
**匹配示例**：

- `/path/to/Bob`
- `/path/to/Python%203`
- `/path/to/`

与 `str` 路径参数类型不同，`strorempty` 也能匹配空的路径段。

```python
@app.route("/path/to/<foo:strorempty>")
async def handler(request, foo: str):
    ...
```

### `int`

**应用的正则表达式**：`r"-?\d+"`<br>
**转换类型**：`int`<br>
**匹配示例**：

- `/path/to/10`
- `/path/to/-10`

_不匹配浮点数、十六进制、八进制等_

```python
@app.route("/path/to/<foo:int>")
async def handler(request, foo: int):
    ...
```

### `float`

**应用的正则表达式**：`r"-?(?:\d+(?:\.\d*)?|\.\d+)"`<br>
**转换类型**：`float`<br>
**匹配示例**：

- `/path/to/10`
- `/path/to/-10`
- `/path/to/1.5`

```python
@app.route("/path/to/<foo:float>")
async def handler(request, foo: float):
    ...
```

### `alpha`

**应用的正则表达式**：`r"[A-Za-z]+"`<br>
**转换类型**：`str`<br>
**匹配示例**：

- `/path/to/Bob`
- `/path/to/Python`

_不匹配数字、空格或其他特殊字符_

```python
@app.route("/path/to/<foo:alpha>")
async def handler(request, foo: str):
    ...
```

### `slug`

**应用的正则表达式**：`r"[a-z0-9]+(?:-[a-z0-9]+)*"`<br>
**转换类型**：`str`<br>
**匹配示例**：

- `/path/to/some-news-story`
- `/path/to/or-has-digits-123`

```python
@app.route("/path/to/<article:slug>")
async def handler(request, article: str):
    ...
```

### `path`

**应用的正则表达式**：`r"[^/]?.*?"`<br>
**转换类型**：`str`<br>
**匹配示例**：
- `/path/to/hello`
- `/path/to/hello.txt`
- `/path/to/hello/world.txt`

```python
@app.route("/path/to/<foo:path>")
async def handler(request, foo: str):
    ...
```

> [!WARNING]
> 由于它会匹配 `/`，使用 `path` 的模式必须仔细测试，确保它不会截获本应由其他端点处理的请求。此外，根据你使用它的方式，可能会在应用中造成路径穿越漏洞。如何保护端点，由你负责。

### `ymd`

**应用的正则表达式**：`r"^([12]\d{3}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))"`<br>
**转换类型**：`datetime.date`<br>
**匹配示例**：

- `/path/to/2021-03-28`

```python
@app.route("/path/to/<foo:ymd>")
async def handler(request, foo: datetime.date):
    ...
```

### `uuid`

**应用的正则表达式**：`r"[A-Fa-f0-9]{8}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{12}"`<br>
**转换类型**：`UUID`<br>
**匹配示例**：

- `/path/to/123a123a-a12a-1a1a-a1a1-1a12a1a12345`

```python
@app.route("/path/to/<foo:uuid>")
async def handler(request, foo: UUID):
    ...
```

### ext

**应用的正则表达式**：无<br>
**转换类型**：*视情况而定*<br>
**匹配示例**：

```python
@app.route("/path/to/<foo:ext>")
async def handler(request, foo: str, ext: str):
    ...
```

| 定义                              | 示例        | 文件名      | 扩展名     |
| --------------------------------- | ----------- | ----------- | ---------- |
| \<file:ext>                       | page.txt    | `"page"`    | `"txt"`    |
| \<file:ext=jpg>                   | cat.jpg     | `"cat"`     | `"jpg"`    |
| \<file:ext=jpg\|png\|gif\|svg>    | cat.jpg     | `"cat"`     | `"jpg"`    |
| \<file=int:ext>                   | 123.txt     | `123`       | `"txt"`    |
| \<file=int:ext=jpg\|png\|gif\|svg> | 123.svg     | `123`       | `"svg"`    |
| \<file=float:ext=tar.gz>          | 3.14.tar.gz | `3.14`      | `"tar.gz"` |

文件扩展名可以用特殊的 `ext` 参数类型来匹配。它使用一种特殊格式，允许你把其他类型的参数作为文件名，并指定一个或多个具体的扩展名，如上面的示例表所示。

它*不*支持 `path` 参数类型。

### regex

**应用的正则表达式**：_你插入的任何内容_<br>
**转换类型**：`str`<br>
**匹配示例**：

- `/path/to/2021-01-01`

这让你可以为自己的场景定义具体的匹配模式。

在示例中，我们要匹配 `YYYY-MM-DD` 格式的日期。

```python
@app.route(r"/path/to/<foo:[12]\d{3}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])>")
async def handler(request, foo: str):
    ...
```

### 正则表达式匹配

上面的例子很简单。本节更详细地说明正则表达式匹配。

有时你只想匹配路由的一部分：

```text
/image/123456789.jpg
```

要匹配文件名，但只捕获数字，可以使用具名分组：

```python
app.route(r"/image/<img_id:(?P<img_id>\d+)\.jpg>")
```

此外，下面这些写法都可以接受：

```python
@app.get(r"/<foo:[a-z]{3}.txt>")                # 匹配整个模式
@app.get(r"/<foo:([a-z]{3}).txt>")              # 定义一个普通分组
@app.get(r"/<foo:(?P<foo>[a-z]{3}).txt>")       # 定义一个具名分组
@app.get(r"/<foo:(?P<foo>[a-z]{3}).(?:txt)>")   # 定义一个具名分组，并带有一个或多个非捕获分组
```

另外，如果使用具名分组，其名称必须与路径段的标签相同。

```python
@app.get(r"/<foo:(?P<foo>\d+).jpg>")  # 正确
@app.get(r"/<foo:(?P<bar>\d+).jpg>")  # 不正确
```

更多常规用法，请参阅[正则表达式操作](https://docs.python.org/3/library/re.html)。

## 生成 URL

`app.url_for()` 方法可以根据处理函数的名称生成 URL。借助它，你无需在应用中写死 URL 路径，只需按名称引用处理函数。

```python
@app.route('/')
async def index(request):
    # 为端点 `post_handler` 生成 URL
    url = app.url_for('post_handler', post_id=5)

    # 重定向到 `/posts/5`
    return redirect(url)

@app.route('/posts/<post_id>')
async def post_handler(request, post_id):
    ...
```

你可以传入任意数量的关键字参数。凡是_不是_请求参数的，都会成为查询字符串的一部分。

```python
assert app.url_for(
    "post_handler",
    post_id=5,
    arg_one="one",
    arg_two="two",
) == "/posts/5?arg_one=one&arg_two=two"
```

同一个查询键也可以传入多个值。

```python
assert app.url_for(
    "post_handler",
    post_id=5,
    arg_one=["one", "two"],
) == "/posts/5?arg_one=one&arg_one=two"
```

> [!NOTE]
> **与 Sanic 不同**
> 路径参数的值中的 `?` 或 `#` 会变成 `%3F` 或 `%23`，使它仍是路径的一部分。在 Sanic 中，路径会在那里截断。查询字符串请以关键字参数传入，片段请用 `_anchor`。

### 特殊的关键字参数

```python
app.url_for("post_handler", post_id=5, arg_one="one", _anchor="anchor")
# '/posts/5?arg_one=one#anchor'

# _external 需要 _server 参数，或 app.config 中的 SERVER_NAME；两者都没有时，主机部分会被省略（'http:///posts/...'）
# 设置 app.config.SERVER_NAME = "server" 之后：
app.url_for("post_handler", post_id=5, arg_one="one", _external=True)
# 'http://server/posts/5?arg_one=one'

# 指定 _scheme 时，_external 必须为 True
app.url_for("post_handler", post_id=5, arg_one="one", _scheme="http", _external=True)
# 'http://server/posts/5?arg_one=one'

# 可以一次传入所有特殊参数
app.url_for("post_handler", post_id=5, arg_one=["one", "two"], arg_two=2, _anchor="anchor", _scheme="http", _external=True, _server="another_server:8888")
# 'http://another_server:8888/posts/5?arg_one=one&arg_one=two&arg_two=2#anchor'
```

### 自定义路由名称

注册路由时传入 `name` 参数，即可使用自定义的路由名称。

```python
@app.get("/get", name="get_handler")
def handler(request):
    return text("OK")
```

现在，用这个自定义名称取得 URL

```python
assert app.url_for("get_handler", foo="bar") == "/get?foo=bar"
```

## WebSocket 路由

WebSocket 路由的工作方式与 HTTP 方法类似。

```python
async def handler(request, ws):
    message = "Start"
    while True:
        await ws.send(message)
        message = await ws.recv()

app.add_websocket_route(handler, "/test")
```

它也有对应的便捷装饰器。

```python
@app.websocket("/test")
async def handler(request, ws):
    message = "Start"
    while True:
        await ws.send(message)
        message = await ws.recv()
```

若想进一步了解它的工作方式，请阅读 [WebSocket 一节](../advanced/websockets.md)。

## 严格斜杠

路由可以配置为严格匹配末尾是否有斜杠 `/`。这项配置可以在几个层级设置，优先级顺序如下：

1. 路由
2. 蓝图
3. 蓝图组
4. 应用

```python
# 为所有路由提供默认的 strict_slashes 值
app = Sanic(__name__, strict_slashes=True)
```

```python
# 为某个特定路由覆盖 strict_slashes 值
@app.get("/get", strict_slashes=False)
def handler(request):
    return text("OK")
```

```python
# 蓝图同样适用
bp = Blueprint(__name__, strict_slashes=True)

@bp.get("/bp/get", strict_slashes=False)
def handler(request):
    return text("OK")
```

```python
bp1 = Blueprint(name="bp1", url_prefix="/bp1")
bp2 = Blueprint(
    name="bp2",
    url_prefix="/bp2",
    strict_slashes=False,
)

# 这会对 bp1 下的路由执行严格斜杠检查，
# 但忽略 bp2，
# 因为 bp2 明确把严格斜杠检查设为 false
group = Blueprint.group([bp1, bp2], strict_slashes=True)
```

## 静态文件

要提供静态文件，使用 `app.static()`。

参数的顺序很重要：

1. 提供文件的路由
2. 服务器上文件的路径

```python
app.static("/static/", "/path/to/directory/")
```

> [!TIP]
> 通常最好的做法是让目录路径以斜杠结尾（`/this/is/a/directory/`）。这样更明确，也不会产生歧义。

你也可以只提供单个文件。

```python
app.static("/", "/path/to/index.html")
```

为端点命名有时也很有帮助。

```python
app.static(
    "/user/uploads/",
    "/path/to/uploads/",
    name="uploads",
)
```

获取这些 URL 的方式与处理函数类似。不过，当需要目录中的某个特定文件时，我们还可以加上 `filename` 参数。

```python
assert app.url_for(
    "static",
    name="static",
    filename="file.txt",
) == "/static/file.txt"
```
```python
assert app.url_for(
    "static",
    name="uploads",
    filename="image.png",
) == "/user/uploads/image.png"

```

> [!TIP]
> 如果有多个 `static()` 路由，请为它们命名。两个未命名的静态路由会导致服务无法启动，并报错 `Duplicate route names detected`。
>
> ```python
> app.static("/user/uploads/", "/path/to/uploads/", name="uploads")
> app.static("/user/profile/", "/path/to/profile/", name="profile_pics")
> ```

#### 自动提供索引页

如果某个静态文件目录应由索引页提供，可以指定索引文件的文件名。之后访问该目录的 URL 时，就会返回索引页。

```python
app.static("/foo/", "/path/to/foo/", index="index.html")
```

对没有索引文件的目录的请求，会返回 404。

客户端若已有索引文件，会收到 `304 Not Modified`，与其他任何文件一样。`use_modified_since=False` 可以关闭这一行为。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 对没有索引文件的目录的请求返回 500。对于 `304 Not Modified`，它看的是目录的时间而不是文件的时间，因此客户端不会察觉索引文件被原地修改。

#### 文件浏览

oldman-sanic 没有目录的文件浏览功能，`app.static()` 遇到 `directory_view=True` 会报错。请提供索引文件，或者让应用前面的代理（例如 nginx）列出目录。

```python
app.static("/uploads/", "/path/to/dir", index="index.html")
```

#### 符号链接控制

出于安全考虑，服务器默认不会跟随指向静态根目录之外的符号链接。你可以分别用 `follow_external_symlink_files` 和 `follow_external_symlink_dirs` 为文件和目录启用外部符号链接。

```python
# 允许指向静态根目录之外的文件符号链接
app.static(
    "/static",
    "/var/www/static",
    follow_external_symlink_files=True,
)

# 允许指向静态根目录之外的目录符号链接
app.static(
    "/static",
    "/var/www/static",
    follow_external_symlink_dirs=True,
)
```

静态根目录内的符号链接无论这些设置如何都能正常工作。损坏的符号链接返回 404。

## 路由上下文

定义路由时，可以添加任意数量带 `ctx_` 前缀的关键字参数。这些值会被注入路由的 `ctx` 对象。

```python
@app.get("/1", ctx_label="something")
async def handler1(request):
    ...

@app.get("/2", ctx_label="something")
async def handler2(request):
    ...

@app.get("/99")
async def handler99(request):
    ...

@app.on_request
async def do_something(request):
    if request.route and getattr(request.route.ctx, "label", None) == "something":
        ...
```

未带该关键字参数声明的路由没有这个属性；没有路由匹配时，`request.route` 为 `None`。

<!-- source: en/basics/routing.md @ fe58b37b -->
<!-- from: guide/content/en/guide/basics/routing.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
