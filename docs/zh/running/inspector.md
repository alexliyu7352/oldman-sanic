# 检查器

oldman-sanic 没有 Sanic 的检查器。检查器是第二个 HTTP 服务器，监听 6457 端口，用来显示工作进程的状态并重启它们。本页其余部分说明如何在自己的应用中得到同样的功能。

开启了检查器（`inspector=True` 或 `INSPECTOR`）的应用可以照常运行，但不会启动检查器，并会记录一条警告。`sanic inspect` 命令会以一条消息结束。

## 替代方案

每个工作进程都能查看所有进程的状态、重启工作进程、改变它们的数量并停止服务。参见[访问多路复用器](manager.md#访问多路复用器)。下面的蓝图通过 HTTP 提供这些功能：

```python
# admin.py
from os import environ
from secrets import compare_digest

from sanic import Blueprint, Request, json, text
from sanic.exceptions import Unauthorized

admin = Blueprint("admin", url_prefix="/admin")

@admin.on_request
async def check_key(request: Request):
    if not compare_digest(request.token or "", environ["ADMIN_KEY"]):
        raise Unauthorized("Wrong or missing key", scheme="Bearer")

@admin.get("/workers")
async def workers(request: Request):
    return json(request.app.m.workers, default=str)

@admin.post("/reload")
async def reload(request: Request):
    request.app.m.restart(all_workers=True)
    return text("ok")

@admin.post("/scale/<replicas:int>")
async def scale(request: Request, replicas: int):
    request.app.m.scale(replicas)
    return text("ok")

@admin.post("/shutdown")
async def shutdown(request: Request):
    request.app.m.terminate()
    return text("ok")
```
```python
# server.py
from sanic import Sanic

from admin import admin

app = Sanic("TestApp")
app.blueprint(admin)
```

```sh
export ADMIN_KEY=Super-Secret-200
sanic server:app --workers=2
```
```sh
curl http://localhost:8000/admin/workers -H "Authorization: Bearer Super-Secret-200"
curl -X POST http://localhost:8000/admin/reload -H "Authorization: Bearer Super-Secret-200"
```

| 检查器 | 这个蓝图 |
|---|---|
| `sanic inspect` | `GET /admin/workers` |
| `sanic inspect reload` | `POST /admin/reload` |
| `sanic inspect scale 4` | `POST /admin/scale/4` |
| `sanic inspect shutdown` | `POST /admin/shutdown` |
| `Inspector` 子类的一个方法 | 蓝图的另一条路由 |

> [!CAUTION]
> 这些 URL 与应用的其他部分位于同一个地址上，任何持有密钥的人都能停止服务。不要让它们暴露在公网上，例如在[代理](../deployment/nginx.md)中加一条拒绝 `/admin/` 的规则，并且只通过 HTTPS 发送密钥。

<!-- source: en/running/inspector.md @ 659c8cf9 -->
<!-- from: guide/content/en/guide/running/inspector.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
