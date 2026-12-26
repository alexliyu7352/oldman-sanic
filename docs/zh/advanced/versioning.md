# 版本控制

为 API 的端点添加版本号是常见做法，这样与早先版本不兼容的端点就能区分开来。

添加版本后，端点会带上 `/v{version}` 形式的 URL 前缀。

版本号可以是 `int`、`float` 或 `str`。可接受的值：

- `1`、`2`、`3`
- `1.1`、`2.25`、`3.0`
- `"1"`、`"v1"`、`"v1.1"`

## 按路由指定

可以直接把版本号传给路由。

```python
# /v1/text
@app.route("/text", version=1)
def handle_request(request):
    return response.text("Hello world! Version 1")

# /v2/text
@app.route("/text", version=2)
def handle_request(request):
    return response.text("Hello world! Version 2")
```

## 按蓝图指定

也可以把版本号传给蓝图，它会应用于该蓝图中的所有路由。

```python
bp = Blueprint("test", url_prefix="/foo", version=1)

# /v1/foo/html
@bp.route("/html")
def handle_request(request):
    return response.html("<p>Hello world!</p>")
```

## 按蓝图组指定

要统一管理带版本的蓝图，可以给蓝图组指定版本号。组中的所有蓝图都会继承该版本号，除非蓝图自己有版本号。

路由的版本号取自下列第一个设置了版本号的位置：

1. 路由级别的配置
2. 蓝图级别的配置
3. 蓝图组级别的配置

```python
from sanic.blueprints import Blueprint
from sanic.response import json

bp1 = Blueprint(
    name="blueprint-1",
    url_prefix="/bp1",
    version=1.25,
)
bp2 = Blueprint(
    name="blueprint-2",
    url_prefix="/bp2",
)

group = Blueprint.group(
    [bp1, bp2],
    url_prefix="/bp-group",
    version="v2",
)

# GET /v1.25/bp-group/bp1/endpoint-1
@bp1.get("/endpoint-1")
async def handle_endpoint_1_bp1(request):
    return json({"Source": "blueprint-1/endpoint-1"})

# GET /v2/bp-group/bp2/endpoint-1
@bp2.get("/endpoint-1")
async def handle_endpoint_1_bp2(request):
    return json({"Source": "blueprint-2/endpoint-1"})

# GET /v1/bp-group/bp2/endpoint-2
@bp2.get("/endpoint-2", version=1)
async def handle_endpoint_2_bp2(request):
    return json({"Source": "blueprint-2/endpoint-2"})

app.blueprint(group)
```

## 版本前缀

版本号**始终**是生成路径的第一部分。若要在它之前放置路径段，请在传入 `version` 的同一处传入 `version_prefix`。

`version_prefix` 参数可以在以下位置定义：

- `app.route` 和 `bp.route` 装饰器（所有便捷装饰器也一样）
- `Blueprint` 实例化时
- `Blueprint.group` 构造函数
- `BlueprintGroup` 实例化时
- `app.blueprint` 注册时

如果在多处定义，以下列第一个为准：

1. 路由装饰器
2. `app.blueprint` 注册单个蓝图时
3. `Blueprint` 实例化时
4. `Blueprint.group` 或 `BlueprintGroup`
5. `app.blueprint` 注册蓝图组时

`version_prefix` 的默认值是 `/v`。

人们常希望把带版本的路由挂在 `/api` 下，`version_prefix` 可以做到。

```python
# /api/v1/my/path
@app.route("/my/path", version=1, version_prefix="/api/v")
def handle_request(request):
    return text("OK")
```

另一种做法是把所有 `/api` 路由放进一个 `BlueprintGroup`。

```python
app = Sanic(__name__)
v2ip = Blueprint("v2ip", url_prefix="/ip", version=2)
api = Blueprint.group(v2ip, version_prefix="/api/version")

# /api/version2/ip
@v2ip.get("/")
async def handler(request):
    return text(request.ip)

app.blueprint(api)
```

因此，路由的路径为：

```
version_prefix + version + url_prefix + URI definition
```

> [!TIP]
> 与 `url_prefix` 一样，`version_prefix` 中也可以定义路径参数。这样做完全合理，只是要记住，每个路由的处理函数都会接收到这个参数。
>
> ```python
> version_prefix="/<foo:str>/v"
> ```

<!-- source: en/advanced/versioning.md @ dc027618 -->
<!-- from: guide/content/en/guide/advanced/versioning.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
