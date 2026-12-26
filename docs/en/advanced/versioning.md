# Versioning

It is common practice to add versions to the endpoints of an API, so that endpoints which are incompatible with earlier ones can be told apart.

Adding a version will add a `/v{version}` url prefix to your endpoints.

The version can be an `int`, `float`, or `str`. Acceptable values:

- `1`, `2`, `3`
- `1.1`, `2.25`, `3.0`
- `"1"`, `"v1"`, `"v1.1"`

## Per route

You can pass a version number to the routes directly.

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

## Per Blueprint

You can also pass a version number to the blueprint, which will apply to all routes in that blueprint.

```python
bp = Blueprint("test", url_prefix="/foo", version=1)

# /v1/foo/html
@bp.route("/html")
def handle_request(request):
    return response.html("<p>Hello world!</p>")
```

## Per Blueprint Group

To manage versioned blueprints together, you can give a version number to a blueprint group. All blueprints in the group
inherit it, unless a blueprint has a version of its own.

The version of a route is taken from the first of these that sets one:

1. Route Level configuration
2. Blueprint level configuration
3. Blueprint Group level configuration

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

## Version prefix

The version is **always** the first part of the generated path. To put path segments before it, pass `version_prefix` wherever you pass `version`.

The `version_prefix` argument can be defined in:

- `app.route` and `bp.route` decorators (and all the convenience decorators also)
- `Blueprint` instantiation
- `Blueprint.group` constructor
- `BlueprintGroup` instantiation
- `app.blueprint` registration

If it is defined in several places, the first of these applies:

1. The route decorator
2. `app.blueprint` registration of a single blueprint
3. `Blueprint` instantiation
4. `Blueprint.group` or `BlueprintGroup`
5. `app.blueprint` registration of a group

The default value of `version_prefix` is `/v`.

A common wish is to mount versioned routes under `/api`, which `version_prefix` does.

```python
# /api/v1/my/path
@app.route("/my/path", version=1, version_prefix="/api/v")
def handle_request(request):
    return text("OK")
```

Another way is to put all `/api` routes into one `BlueprintGroup`.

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

The path of a route is therefore:

```
version_prefix + version + url_prefix + URI definition
```

> [!TIP]
> Just like with `url_prefix`, it is possible to define path parameters inside a `version_prefix`. It is perfectly legitimate to do this. Just remember that every route will have that parameter injected into the handler.
>
> ```python
> version_prefix="/<foo:str>/v"
> ```

<!-- from: guide/content/en/guide/advanced/versioning.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
