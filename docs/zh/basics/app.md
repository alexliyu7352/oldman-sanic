# 应用

## 实例

应用的基本构件是 `Sanic` 实例。习惯上它创建在名为 `server.py` 的文件中，但这不是必需的。

```python
# /path/to/server.py

from sanic import Sanic

app = Sanic("MyHelloWorldApp")
```

## 应用上下文

大多数应用需要在代码的不同部分之间共享数据或对象。为此，应用实例有一个 `ctx` 对象。你可以把任何需要在应用存在期间一直存在的东西挂到上面。

最常见的做法是把数据库实例挂到应用上。

```python
app = Sanic("MyApp")
app.ctx.db = Database()
```

上面的例子能运行，也便于说明，但通常认为最好的做法是在两个应用启动[监听器](listeners.md)之一中挂载对象。

```python
app = Sanic("MyApp")

@app.before_server_start
async def attach_db(app, loop):
    app.ctx.db = Database()
```

## 应用注册表

`Sanic` 实例在创建时会登记到一个注册表中，之后可以从那里取回。这在无法直接访问实例的地方很有用。

```python
# ./path/to/server.py
from sanic import Sanic

app = Sanic("my_awesome_server")

# ./path/to/somewhere_else.py
from sanic import Sanic

app = Sanic.get_app("my_awesome_server")
```

如果对不存在的应用调用 `Sanic.get_app("non-existing")`，默认会抛出 `sanic.exceptions.SanicException`。你也可以让它改为返回一个以该名称新建的实例。

```python
app = Sanic.get_app(
    "non-existing",
    force_create=True,
)
```

如果注册表中**只有一个** `Sanic` 实例，那么不带参数调用 `Sanic.get_app()` 会返回这个实例。

```python
Sanic("My only app")

app = Sanic.get_app()
```

## 配置

配置保存在 `Sanic` 实例的 `config` 属性中。可以用点号的写法修改，也可以像字典一样修改。

```python
app = Sanic('myapp')

app.config.DB_NAME = 'appdb'
app.config['DB_USER'] = 'appuser'

db_settings = {
    'DB_HOST': 'localhost',
    'DB_NAME': 'appdb',
    'DB_USER': 'appuser'
}
app.config.update(db_settings)
```

> [!NOTE]
> 配置的键**应当**使用大写。但这主要是约定，小写在大多数情况下也能正常工作。
> ```python
> app.config.GOOD = "yay!"
> app.config.bad = "boo"
> ```

关于配置的更多细节，见[运行：配置](../running/configuration.md)。

## 工厂模式

许多示例都把 `Sanic` 实例创建在"全局作用域"的 `server.py` 中，也就是不放在函数里。对于很简单的"Hello World"式应用，这是常见的写法。但使用工厂模式通常更好。

"工厂"就是返回对象实例的函数。它把对象的创建过程封装起来，也可能让应用实例更容易隔离。

一个最简单的工厂模式可以这样写：

```python
# ./path/to/server.py
from sanic import Sanic
from path.to.config import MyConfig
from path.to.some.blueprint import bp


def create_app() -> Sanic:
    app = Sanic("MyApp", config=MyConfig())
    app.blueprint(bp)
    return app
```

`sanic` 命令会识别工厂函数，并调用它来获取应用。

```sh
sanic path.to.server:create_app
```

带参数的工厂会收到解析后的命令行参数。

## 自定义

创建应用实例时，可以用几种方式定制它。

### 自定义配置

最简单的自定义配置方式，是把你自己的对象传给应用实例。

如果你要创建自定义配置对象，**强烈建议**继承 `sanic.config.Config`，以沿用它的行为。你可以借此添加属性，或加入自己的逻辑。

```python
from sanic.config import Config

class MyConfig(Config):
    FOO = "bar"

app = Sanic(..., config=MyConfig())
```

一个有用的例子是：你想使用的配置文件格式，与[已支持的格式](../running/configuration.md#使用-appupdate_config)不同。

```python
from typing import Any, Dict

import toml
from sanic import Sanic, text
from sanic.config import Config

class TomlConfig(Config):
    def __init__(self, *args, path: str, **kwargs):
        super().__init__(*args, **kwargs)

        with open(path, "r") as f:
            self.apply(toml.load(f))

    def apply(self, config):
        self.update(self._to_uppercase(config))

    def _to_uppercase(self, obj: Dict[str, Any]) -> Dict[str, Any]:
        retval: Dict[str, Any] = {}
        for key, value in obj.items():
            upper_key = key.upper()
            if isinstance(value, list):
                retval[upper_key] = [
                    self._to_uppercase(item) if isinstance(item, dict) else item
                    for item in value
                ]
            elif isinstance(value, dict):
                retval[upper_key] = self._to_uppercase(value)
            else:
                retval[upper_key] = value
        return retval

toml_config = TomlConfig(path="/path/to/config.toml")
app = Sanic(toml_config.APP_NAME, config=toml_config)
```

### 自定义上下文

默认情况下，应用上下文是一个 [`SimpleNamespace()`](https://docs.python.org/3/library/types.html#types.SimpleNamespace)，可以在上面设置任何属性。你也可以传入任意对象来代替它。

```python
app = Sanic(..., ctx=1)
```

```python
app = Sanic(..., ctx={})
```

```python
class MyContext:
    ...

app = Sanic(..., ctx=MyContext())
```

> [!NOTE]
> **与 Sanic 不同**
> 即使传入的对象是空的，也会被使用。Sanic 会把空对象（例如 `{}`）替换成 `SimpleNamespace`。

### 自定义请求

有时需要自己的 `Request` 类，并让应用使用它，而不是默认的类。例如，你想修改默认的 `request.id` 生成方式。

> [!NOTE]
> 要记住，传入的是*类*，而不是类的实例。

```python
import time

from sanic import Request, Sanic, text

class NanoSecondRequest(Request):
    @classmethod
    def generate_id(*_):
        return time.time_ns()

app = Sanic(..., request_class=NanoSecondRequest)

@app.get("/")
async def handler(request):
    return text(str(request.id))
```

### 自定义错误处理函数

更多内容见[异常处理](../best-practices/exceptions.md#自定义错误处理)。

```python
from sanic.handlers import ErrorHandler

class CustomErrorHandler(ErrorHandler):
    def default(self, request, exception):
        ''' handles errors that have no error handlers assigned '''
        # 你自己的错误处理逻辑……
        return super().default(request, exception)

app = Sanic(..., error_handler=CustomErrorHandler())
```

### 自定义 dumps 函数

有时需要提供一个自定义函数，把对象序列化为 JSON 数据。这种需要可能是必要的，也可能只是更合用。

```python
from functools import partial

import ujson
from sanic import Sanic

dumps = partial(ujson.dumps, escape_forward_slashes=False)
app = Sanic(__name__, dumps=dumps)
```

也可以换用其他库，或者自己编写。

```python
from orjson import dumps

app = Sanic("MyApp", dumps=dumps)
```

### 自定义 loads 函数

与 `dumps` 类似，你也可以提供一个自定义函数，用来反序列化数据。

```python
from orjson import loads

app = Sanic("MyApp", loads=loads)
```

### 自定义带类型的应用

> [!NOTE]
> oldman-sanic 在被导入时会创建 `sanic` 模块。类型检查器与编辑器不会导入它，因此找不到它。请同时安装 Sanic 官方的包 `pip install sanic`，它们会读取那个包。运行应用时不会用到它。

默认应用实例的类型注解是：

```python
sanic.app.Sanic[sanic.config.Config, types.SimpleNamespace]
```

它引用了两个泛型类型：

1. 第一个是配置对象的类型。默认为 `sanic.config.Config`，但可以是它的任何子类。
2. 第二个是应用上下文的类型。默认为 [`SimpleNamespace()`](https://docs.python.org/3/library/types.html#types.SimpleNamespace)，但如上所示，可以是**任何对象**。

下面看几个类型如何变化的例子。

先看一个例子：传入 `sanic.config.Config` 的自定义子类，以及自定义的上下文对象。

```python
from sanic import Sanic
from sanic.config import Config

class CustomConfig(Config):
    pass

app = Sanic("test", config=CustomConfig())
reveal_type(app) # N: Revealed type is "sanic.app.Sanic[main.CustomConfig, types.SimpleNamespace]"
```
```
sanic.app.Sanic[main.CustomConfig, types.SimpleNamespace]
```

传入自定义的上下文对象时，类型也会相应变化。

```python
from sanic import Sanic

class Foo:
    pass

app = Sanic("test", ctx=Foo())
reveal_type(app)  # N: Revealed type is "sanic.app.Sanic[sanic.config.Config, main.Foo]"
```
```
sanic.app.Sanic[sanic.config.Config, main.Foo]
```

配置和上下文当然也可以同时是自定义类型。

```python
from sanic import Sanic
from sanic.config import Config

class CustomConfig(Config):
    pass

class Foo:
    pass

app = Sanic("test", config=CustomConfig(), ctx=Foo())
reveal_type(app)  # N: Revealed type is "sanic.app.Sanic[main.CustomConfig, main.Foo]"
```
```
sanic.app.Sanic[main.CustomConfig, main.Foo]
```

这种写法特别适合为应用实例建立自定义的类型别名，然后用它来标注监听器和处理函数。

```python
# ./path/to/types.py
from sanic.app import Sanic
from sanic.config import Config
from myapp.context import MyContext
from typing import TypeAlias

MyApp: TypeAlias = Sanic[Config, MyContext]
```

```python
# ./path/to/listeners.py
from myapp.types import MyApp

def add_listeners(app: MyApp):
    @app.before_server_start
    async def before_server_start(app: MyApp):
        # 用带完整类型的应用实例做事情
        await app.ctx.db.connect()
```

```python
# ./path/to/server.py
from myapp.types import MyApp
from myapp.context import MyContext
from myapp.config import MyConfig
from myapp.listeners import add_listeners

app = Sanic("myapp", config=MyConfig(), ctx=MyContext())
add_listeners(app)
```

### 自定义带类型的请求

你也可以自定义请求对象的类型。如果想给请求对象添加自定义属性，或者访问带类型的应用实例上的自定义属性，这会很有用。

请求实例的默认类型是：

```python
sanic.request.Request[
    sanic.app.Sanic[sanic.config.Config, types.SimpleNamespace],
    types.SimpleNamespace
]
```

它引用了两个泛型类型：

1. 第一个是应用实例的类型。默认为 `sanic.app.Sanic[sanic.config.Config, types.SimpleNamespace]`，但可以是它的任何子类。
2. 第二个是请求上下文的类型。默认为 `types.SimpleNamespace`，但如[自定义请求](#自定义请求)中所示，可以是**任何对象**。

下面看几个类型如何变化的例子。

接着上面的完整例子：应用实例已经有了类型别名，我们还可以创建自定义的请求类型，让它使用同样的类型注解。

当然，不用类型别名也可以。这里用别名只是为了减少代码量。

```python
from sanic import Request
from myapp.types import MyApp
from types import SimpleNamespace

def add_routes(app: MyApp):
    @app.get("/")
    async def handler(request: Request[MyApp, SimpleNamespace]):
        # 用带完整类型的应用实例做事情
        results = await request.app.ctx.db.query("SELECT * FROM foo")
```

你的自定义请求对象可能会生成自定义的上下文对象。可以像这样为它加上类型注解，让 IDE 正确识别这些属性。

```python
from sanic import Request, Sanic
from sanic.config import Config

class CustomConfig(Config):
    pass

class Foo:
    pass

class RequestContext:
    foo: Foo

class CustomRequest(Request[Sanic[CustomConfig, Foo], RequestContext]):
    @staticmethod
    def make_context() -> RequestContext:
        ctx = RequestContext()
        ctx.foo = Foo()
        return ctx

app = Sanic(
    "test", config=CustomConfig(), ctx=Foo(), request_class=CustomRequest
)

@app.get("/")
async def handler(request: CustomRequest):
    # 可以完整访问带类型的：
    # - 自定义的应用配置对象
    # - 自定义的应用上下文对象
    # - 自定义的请求上下文对象
    pass
```

更多信息见[请求](request.md#自定义请求上下文)一节中的自定义请求上下文。

<!-- source: en/basics/app.md @ 66eb9726 -->
<!-- from: guide/content/en/guide/basics/app.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
