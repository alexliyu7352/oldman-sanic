# 自定义扩展

自定义扩展会为每个使用它的应用添加路由、中间件或监听器。

## 示例

下面的扩展会为每个带有 `ctx_monitor=True` 的路由的请求打印一行：

```python
from sanic import Request, Sanic, json
from sanic_ext import Extend, Extension

app = Sanic("MyApp")
app.config.MONITOR = True

class AutoMonitor(Extension):
    name = "automonitor"

    def startup(self, bootstrap) -> None:
        if self.included():
            self.app.before_server_start(self.ensure_monitor_set)
            self.app.on_request(self.monitor)

    @staticmethod
    async def monitor(request: Request):
        if request.route and request.route.ctx.monitor:
            print("....")

    @staticmethod
    async def ensure_monitor_set(app: Sanic):
        for route in app.router.routes:
            if not hasattr(route.ctx, "monitor"):
                route.ctx.monitor = False

    def included(self):
        return self.app.config.MONITOR

Extend.register(AutoMonitor)

@app.get("/", ctx_monitor=True)
async def handler(request: Request):
    return json({"foo": "bar"})
```

## 成员

扩展是 `Extension` 的子类。

| 成员 | 必需 | 说明 |
|---|---|---|
| `name` | 是 | 只含字母的名称，且不与其他扩展重复 |
| `startup(self, bootstrap)` | 是 | 添加扩展时运行；`bootstrap` 为 `app.ext` |
| `included(self)` | 否 | 扩展是否开启，例如由设置决定 |
| `label(self)` | 否 | 带有详细信息的文本 |
| `app` | | 应用 |
| `config` | | [扩展的设置](configuration.md)；应用自己的设置位于 `app.config` |

`startup()` 在所有情况下都会被调用。若扩展可以关闭，它会像示例中那样自己调用 `included()` 检查。

> [!NOTE]
> **与 Sanic 不同**
>
> 服务器启动时不打印扩展列表。Sanic 则会显示 `label()` 返回的内容。

## 添加扩展

`Extend.register()` 为进程中的每个应用添加一个扩展。它接受类；若扩展有参数，则接受对象。在首次使用 `app.ext` 之前调用它：

```python
Extend.register(MyCustomExtension(limit=3))
```

只为一个应用添加：

```python
app.extend(extensions=[MyCustomExtension])
```

`built_in_extensions=False` 时，`extend()` 只添加你的扩展，不添加包内的扩展。

<!-- source: en/sanic-ext/custom.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/custom.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
