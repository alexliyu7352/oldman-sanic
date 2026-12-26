# 认证

> 如何控制认证与授权？

这个主题太大，几段代码说不完，下面展示其中一种做法。示例使用 [JWT](https://jwt.io/) 和 [PyJWT](https://pyjwt.readthedocs.io/)（`pip install pyjwt`）。同样的思路也适用于会话（session）或其他方案。

## `server.py`

```python
from sanic import Sanic, text

from auth import protected
from login import login

app = Sanic("AuthApp")
app.config.SECRET = "KEEP_IT_SECRET_KEEP_IT_SAFE_AND_LONG"
app.blueprint(login)

@app.get("/secret")
@protected
async def secret(request):
    return text("To go fast, you must be fast.")
```

## `login.py`

```python
import jwt
from sanic import Blueprint, text

login = Blueprint("login", url_prefix="/login")

@login.post("/")
async def do_login(request):
    token = jwt.encode({}, request.app.config.SECRET)
    return text(token)
```

## `auth.py`

```python
from functools import wraps

import jwt
from sanic import text

def check_token(request):
    if not request.token:
        return False

    try:
        jwt.decode(
            request.token, request.app.config.SECRET, algorithms=["HS256"]
        )
    except jwt.exceptions.InvalidTokenError:
        return False
    else:
        return True

def protected(wrapped):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):
            is_authenticated = check_token(request)

            if is_authenticated:
                response = await f(request, *args, **kwargs)
                return response
            else:
                return text("You are unauthorized.", 401)

        return decorated_function

    return decorator(wrapped)
```

这个装饰器的写法取自[装饰器一页](../best-practices/decorators.md)。

---

用 `sanic server:app --port=9999` 启动应用，然后向它发送一些请求：

```bash
$ curl localhost:9999/secret -i
HTTP/1.1 401 Unauthorized
content-type: text/plain; charset=utf-8
Content-Length: 21
Connection: keep-alive

You are unauthorized.


$ curl localhost:9999/login -X POST
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.Je2U6rX0TWpkGS4Tai9E8CmEmsgXqrzGrTnOif6Xpak


$ curl localhost:9999/secret -i -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.Je2U6rX0TWpkGS4Tai9E8CmEmsgXqrzGrTnOif6Xpak"
HTTP/1.1 200 OK
content-type: text/plain; charset=utf-8
Content-Length: 29
Connection: keep-alive

To go fast, you must be fast.


$ curl localhost:9999/secret -i -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.BAD"
HTTP/1.1 401 Unauthorized
content-type: text/plain; charset=utf-8
Content-Length: 21
Connection: keep-alive

You are unauthorized.
```

社区中还有一些资源可以参考：

- Awesome Sanic：[授权](https://github.com/mekicha/awesome-sanic/blob/master/README.md#authentication)与[会话](https://github.com/mekicha/awesome-sanic/blob/master/README.md#session)
- [EuroPython 2020 演讲：Overcoming access control in web APIs](https://www.youtube.com/watch?v=Uqgoj43ky6A)

<!-- source: en/how-to/authentication.md @ 580c712b -->
<!-- from: guide/content/en/guide/how-to/authentication.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
