# Authentication

> How do I control authentication and authorization?

This subject is too large for a few snippets, but the following shows one way to approach it. The example uses [JWTs](https://jwt.io/) with [PyJWT](https://pyjwt.readthedocs.io/) (`pip install pyjwt`). The same ideas apply to sessions or other schemes.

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
This decorator pattern is taken from the [decorators page](../best-practices/decorators.md).

---

Start the application with `sanic server:app --port=9999`, then send it some requests:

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

Also, check out some resources from the community:

- Awesome Sanic - [Authorization](https://github.com/mekicha/awesome-sanic/blob/master/README.md#authentication) & [Session](https://github.com/mekicha/awesome-sanic/blob/master/README.md#session)
- [EuroPython 2020 - Overcoming access control in web APIs](https://www.youtube.com/watch?v=Uqgoj43ky6A)

<!-- from: guide/content/en/guide/how-to/authentication.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
