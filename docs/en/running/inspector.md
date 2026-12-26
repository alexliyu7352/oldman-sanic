# Inspector

oldman-sanic does not have Sanic's inspector: the second HTTP server, on port 6457, which shows the state of the workers and restarts them. The rest of this page shows how to get the same from your own application.

An application that has the inspector switched on, with `inspector=True` or `INSPECTOR`, runs without it, and a warning is logged. The command `sanic inspect` ends with a message.

## What takes its place

Every worker can see the state of all processes, restart workers, change their number and stop the server. See [Access to the multiplexer](manager.md#access-to-the-multiplexer). A blueprint makes this available over HTTP:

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

| Inspector | This blueprint |
|---|---|
| `sanic inspect` | `GET /admin/workers` |
| `sanic inspect reload` | `POST /admin/reload` |
| `sanic inspect scale 4` | `POST /admin/scale/4` |
| `sanic inspect shutdown` | `POST /admin/shutdown` |
| a method of an `Inspector` subclass | another route of the blueprint |

> [!CAUTION]
> These URLs are on the same address as the rest of the application, and anyone who has the key can stop it. Keep them from the public, for example with a rule in the [proxy](../deployment/nginx.md) that refuses `/admin/`, and send the key only over HTTPS.

<!-- from: guide/content/en/guide/running/inspector.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
