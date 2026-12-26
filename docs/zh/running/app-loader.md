# 动态应用

[`sanic` 命令](running.md#通过命令运行)服务的是模块中的一个全局变量，即应用：

```sh
sanic path.to.server:app
```
```python
# server.py
app = Sanic("TestApp")

@app.get("/")
async def handler(request: Request):
    return json({"foo": "bar"})
```

它也可以服务工厂函数的返回值，即创建应用的函数：

```sh
sanic path.to.server:create_app --factory
```
```python
# server.py
def create_app():
    app = Sanic("TestApp")

    @app.get("/")
    async def handler(request: Request):
        return json({"foo": "bar"})

    return app
```

如果工厂函数需要参数，就在 Python 中用 `AppLoader` 启动服务器。每个[工作进程](manager.md#进程如何启动)都自己创建应用，`AppLoader` 告诉它如何创建。它接收一个可调用对象，该对象返回应用。

```python
import sys
from functools import partial

from sanic import Request, Sanic, json
from sanic.worker.loader import AppLoader

def attach_endpoints(app: Sanic):
    @app.get("/")
    async def handler(request: Request):
        return json({"app_name": request.app.name})

def create_app(app_name: str) -> Sanic:
    app = Sanic(app_name)
    attach_endpoints(app)
    return app

if __name__ == "__main__":
    app_name = sys.argv[-1]
    loader = AppLoader(factory=partial(create_app, app_name))
    app = loader.load()
    app.prepare(port=9999, dev=True)
    Sanic.serve(primary=app, app_loader=loader)
```
```sh
python path/to/server.py MyTestAppName
```

像上面这样把加载器传给 `Sanic.serve()`。`app.run()` 会自己创建一个加载器，而它不知道这些参数。

<!-- source: en/running/app-loader.md @ 66eb9726 -->
<!-- from: guide/content/en/guide/running/app-loader.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
