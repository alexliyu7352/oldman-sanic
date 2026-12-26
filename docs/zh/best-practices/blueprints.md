# 蓝图

## 概述

蓝图是可用于应用内子路由的对象。它不把路由直接加到应用实例上，而是提供同样的方法来添加路由。蓝图再注册到应用上，因此应用的各部分可以分开编写，再接入应用。

蓝图对大型应用尤其有用，此时逻辑可以按职责划分成若干组。

## 创建与注册

先创建蓝图。它的接口与 `Sanic` 应用非常相似，也有许多相同的装饰器。

```python
# ./my_blueprint.py
from sanic.response import json
from sanic import Blueprint

bp = Blueprint("my_blueprint")

@bp.route("/")
async def bp_root(request):
    return json({"my": "blueprint"})
```

接着把它注册到应用实例上。

```python
from sanic import Sanic
from my_blueprint import bp

app = Sanic(__name__)
app.blueprint(bp)
```

蓝图也有相同的 `websocket()` 装饰器和 `add_websocket_route` 方法，用来实现 WebSocket。

蓝图可以在向它添加对象之前或之后注册。

```python
app.blueprint(bp)

@bp.route("/")
async def bp_root(request):
    ...
```

## 复制

蓝图及挂在它上面的所有内容，都可以用 `copy()` 方法复制成新的实例。唯一必需的参数是新的 `name`。其他参数会覆盖旧蓝图的值。

```python
v1 = Blueprint("Version1", version=1)

@v1.route("/something")
def something(request):
    pass

v2 = v1.copy("Version2", version=2)

app.blueprint(v1)
app.blueprint(v2)
```

```text
可用路由：
/v1/something
/v2/something
```

## 蓝图组

蓝图也可以放在列表或元组中注册，其中嵌套的序列同样会被注册。`Blueprint.group` 方法简化了这一做法，让代码的目录结构与 URL 的结构保持一致。看下面的例子：

```text
api/
├──content/
│ ├──authors.py
│ ├──static.py
│ └──__init__.py
├──info.py
└──__init__.py
app.py
```

#### 第一个蓝图

```python
# api/content/authors.py
from sanic import Blueprint

authors = Blueprint("content_authors", url_prefix="/authors")
```

#### 第二个蓝图

```python
# api/content/static.py
from sanic import Blueprint

static = Blueprint("content_static", url_prefix="/static")
```

#### 蓝图组

```python
# api/content/__init__.py
from sanic import Blueprint
from .static import static
from .authors import authors

content = Blueprint.group(static, authors, url_prefix="/content")
```

#### 第三个蓝图

```python
# api/info.py
from sanic import Blueprint

info = Blueprint("info", url_prefix="/info")
```

#### 另一个蓝图组

```python
# api/__init__.py
from sanic import Blueprint
from .content import content
from .info import info

api = Blueprint.group(content, info, url_prefix="/api")
```

#### 主服务器

到这里，所有蓝图都已注册。

```python
# app.py
from sanic import Sanic
from api import api

app = Sanic(__name__)
app.blueprint(api)
```

### 蓝图组前缀与可组合性

如上面的代码所示，创建蓝图组时，可以把 `url_prefix` 参数传给 `Blueprint.group` 方法，为组内所有蓝图的 URL 前缀加上一段。这样 API 的 URL 就能像目录一样分层。

此外，`name_prefix` 参数可以让蓝图能够复用、能够组合。当同一个蓝图要应用到多个组上时，这个参数尤其必要。它让蓝图在每个组中都以唯一的名字注册，因此蓝图可以多次注册，每条路由也都有各自唯一的名字。

看下面的例子。生成的路由名称如下：
- `TestApp.group-a_bp1.route1`
- `TestApp.group-a_bp2.route2`
- `TestApp.group-b_bp1.route1`
- `TestApp.group-b_bp2.route2`

```python
bp1 = Blueprint("bp1", url_prefix="/bp1")
bp2 = Blueprint("bp2", url_prefix="/bp2")

bp1.add_route(lambda _: ..., "/", name="route1")
bp2.add_route(lambda _: ..., "/", name="route2")

group_a = Blueprint.group(
    bp1, bp2, url_prefix="/group-a", name_prefix="group-a"
)
group_b = Blueprint.group(
    bp1, bp2, url_prefix="/group-b", name_prefix="group-b"
)

app = Sanic("TestApp")
app.blueprint(group_a)
app.blueprint(group_b)
```

## 中间件

蓝图也可以有中间件，它只注册到该蓝图的端点上。

```python
@bp.middleware
async def print_on_request(request):
    print("I am a spy")

@bp.middleware("request")
async def halt_request(request):
    return text("I halted the request")

@bp.middleware("response")
async def halt_response(request, response):
    return text("I halted the response")
```

同样，使用蓝图组时，可以把中间件应用到整组嵌套的蓝图上。

```python
bp1 = Blueprint("bp1", url_prefix="/bp1")
bp2 = Blueprint("bp2", url_prefix="/bp2")

@bp1.middleware("request")
async def bp1_only_middleware(request):
    print("applied on Blueprint : bp1 Only")

@bp1.route("/")
async def bp1_route(request):
    return text("bp1")

@bp2.route("/<param>")
async def bp2_route(request, param):
    return text(param)

group = Blueprint.group(bp1, bp2)

@group.middleware("request")
async def group_middleware(request):
    print("common middleware applied for both bp1 and bp2")

# 把蓝图组注册到应用下
app.blueprint(group)
```

## 异常

与其他[异常处理](exceptions.md)一样，你可以为蓝图定义专用的处理函数。

```python
@bp.exception(NotFound)
def ignore_404s(request, exception):
    return text("Yep, I totally found the page: {}".format(request.url))
```

## 静态文件

蓝图也可以有自己的静态文件处理函数。

```python
bp = Blueprint("bp", url_prefix="/bp")
bp.static("/web/path", "/folder/to/serve")
bp.static("/uploads", "/folder/to/uploads", name="uploads")
```

之后可以用 `url_for()` 取得这些 URL。更多信息参见[路由](../basics/routing.md)。

```python
>>> print(app.url_for("static", name="bp.uploads", filename="file.txt"))
'/bp/uploads/file.txt'
```

## 监听器

蓝图也可以实现[监听器](../basics/listeners.md)。

```python
@bp.listener("before_server_start")
async def before_server_start(app):
    ...

@bp.listener("after_server_stop")
async def after_server_stop(app):
    ...
```

## 版本管理

如[版本管理一节](../advanced/versioning.md)所述，蓝图可以用来实现 Web API 的不同版本。

`version` 会以 `/v1`、`/v2` 等形式放在路由前面。

```python
auth1 = Blueprint("auth1", url_prefix="/auth", version=1)
auth2 = Blueprint("auth2", url_prefix="/auth", version=2)
```

把蓝图注册到应用上后，路由 `/v1/auth` 和 `/v2/auth` 分别指向两个蓝图，让每个 API 版本都有自己的站点部分。注册到同一应用的两个蓝图必须有不同的名字。

```python
from auth_blueprints import auth1, auth2

app = Sanic(__name__)
app.blueprint(auth1)
app.blueprint(auth2)
```

多个蓝图也可以放进一个组（`BlueprintGroup`），一起设置版本。

```python
auth = Blueprint("auth", url_prefix="/auth")
metrics = Blueprint("metrics", url_prefix="/metrics")

group = Blueprint.group(auth, metrics, version="v1")

# 这会提供以下 URL 路径的 API
# /v1/auth/ 和 /v1/metrics
```

## 可组合

一个 `Blueprint` 可以属于多个组，而组本身也可以注册，并继续嵌套，因此蓝图能以多种方式组合。

在这个例子中，两个处理函数被挂载为五条不同的路由。每条路由都需要自己的名字，因此两个组都设置了 `name_prefix`。

```python
app = Sanic(__name__)
blueprint_1 = Blueprint("blueprint_1", url_prefix="/bp1")
blueprint_2 = Blueprint("blueprint_2", url_prefix="/bp2")
group = Blueprint.group(
    blueprint_1,
    blueprint_2,
    version=1,
    version_prefix="/api/v",
    url_prefix="/grouped",
    strict_slashes=True,
    name_prefix="grouped",
)
primary = Blueprint.group(group, url_prefix="/primary", name_prefix="primary")

@blueprint_1.route("/")
def blueprint_1_default_route(request):
    return text("BP1_OK")

@blueprint_2.route("/")
def blueprint_2_default_route(request):
    return text("BP2_OK")

app.blueprint(group)
app.blueprint(primary)
app.blueprint(blueprint_1)

# 挂载后的路径：
# /api/v1/grouped/bp1/
# /api/v1/grouped/bp2/
# /api/v1/primary/grouped/bp1
# /api/v1/primary/grouped/bp2
# /bp1
```

## 生成 URL

用 `url_for()` 生成 URL 时，端点名称的形式为：

```text
{blueprint_name}.{handler_name}
```

<!-- source: en/best-practices/blueprints.md @ 580c712b -->
<!-- from: guide/content/en/guide/best-practices/blueprints.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
