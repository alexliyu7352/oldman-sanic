# Routing

So far we have seen a lot of this decorator in different forms.

But what is it? And how do we use it?

```python
@app.route("/users")
    ...

@app.get("/users/<user_id>")
    ...

@app.post("/users")
    ...
```

## Adding a route

The most basic way to wire up a handler to an endpoint is with `app.add_route()`.

```python
async def handler(request):
    return text("OK")

app.add_route(handler, "/test")
```

By default, routes are available as an HTTP `GET` call. You can change a handler to respond to one or more HTTP methods.

```python
app.add_route(
    handler,
    '/test',
    methods=["POST", "PUT"],
)
```

Using the decorator syntax, the previous example is identical to this.

```python
@app.route('/test', methods=["POST", "PUT"])
async def handler(request):
    return text('OK')
```

## HTTP methods

Each of the standard HTTP methods has a convenience decorator.

### GET

```python
@app.get('/test')
async def handler(request):
    return text('OK')
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/GET)

### POST

```python
@app.post('/test')
async def handler(request):
    return text('OK')
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/POST)

### PUT

```python
@app.put('/test')
async def handler(request):
    return text('OK')
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/PUT)

### PATCH

```python
@app.patch('/test')
async def handler(request):
    return text('OK')
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/PATCH)

### DELETE

```python
@app.delete('/test')
async def handler(request):
    return text('OK')
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/DELETE)

### HEAD

```python
@app.head('/test')
async def handler(request):
    return empty()
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/HEAD)

### OPTIONS

```python
@app.options('/test')
async def handler(request):
    return empty()
```

[MDN Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/OPTIONS)

`HEAD` and `OPTIONS` requests are answered even without routes of their own. A `HEAD` request for a `GET` route is handled by that route, and the response has no body. An `OPTIONS` request for a path that has routes gets status 204 with an `Allow` header listing the methods. A route that you register for `HEAD` or `OPTIONS` takes precedence.

> [!NOTE]
> **Different from Sanic**
> Sanic answers both with 405 unless a route is registered for them.

> [!WARNING]
> By default, the server will **only** consume the incoming request body on non-safe HTTP methods: `POST`, `PUT`, `PATCH`, `DELETE`. If you want to receive data in the HTTP request on any other method, you will need to do one of the following two options:
>
> **Option #1 - Consume the body with `ignore_body`**
> ```python
> @app.route("/path", ignore_body=False)
> async def handler(_):
>     ...
> ```
>
> **Option #2 - Manually consume the body in the handler using `receive_body`**
> ```python
> @app.get("/path")
> async def handler(request: Request):
>     await request.receive_body()
> ```

## Path parameters

The router can match patterns and extract values from URL paths. These parameters are then injected as keyword arguments in the route handler.

```python
@app.get("/tag/<tag>")
async def tag_handler(request, tag):
    return text("Tag - {}".format(tag))
```

You can declare a type for the parameter. This will be enforced when matching, and also will type cast the variable.

```python
@app.get("/foo/<foo_id:uuid>")
async def uuid_handler(request, foo_id: UUID):
    return text("UUID - {}".format(foo_id))
```

For some standard types like `str`, `int`, and `UUID`, the router can infer the path parameter type from the function signature. This means that it may not always be necessary to include the type in the path parameter definition.

```python
@app.get("/foo/<foo_id>")  # Notice there is no :uuid in the path parameter
async def uuid_handler(request, foo_id: UUID):
    return text("UUID - {}".format(foo_id))
```

### Supported types

### `str`

**Regular expression applied**: `r"[^/]+"`<br>
**Cast type**: `str`<br>
**Example matches**:

- `/path/to/Bob`
- `/path/to/Python%203`

`str` does *not* match an empty string. Use `strorempty` for that.

```python
@app.route("/path/to/<foo:str>")
async def handler(request, foo: str):
    ...
```

### `strorempty`

**Regular expression applied**: `r"[^/]*"`<br>
**Cast type**: `str`<br>
**Example matches**:

- `/path/to/Bob`
- `/path/to/Python%203`
- `/path/to/`

Unlike the `str` path parameter type, `strorempty` can also match on an empty string path segment.

```python
@app.route("/path/to/<foo:strorempty>")
async def handler(request, foo: str):
    ...
```

### `int`

**Regular expression applied**: `r"-?\d+"`<br>
**Cast type**: `int`<br>
**Example matches**:

- `/path/to/10`
- `/path/to/-10`

_Does not match float, hex, octal, etc_

```python
@app.route("/path/to/<foo:int>")
async def handler(request, foo: int):
    ...
```

### `float`

**Regular expression applied**: `r"-?(?:\d+(?:\.\d*)?|\.\d+)"`<br>
**Cast type**: `float`<br>
**Example matches**:

- `/path/to/10`
- `/path/to/-10`
- `/path/to/1.5`

```python
@app.route("/path/to/<foo:float>")
async def handler(request, foo: float):
    ...
```

### `alpha`

**Regular expression applied**: `r"[A-Za-z]+"`<br>
**Cast type**: `str`<br>
**Example matches**:

- `/path/to/Bob`
- `/path/to/Python`

_Does not match a digit, or a space or other special character_

```python
@app.route("/path/to/<foo:alpha>")
async def handler(request, foo: str):
    ...
```

### `slug`

**Regular expression applied**: `r"[a-z0-9]+(?:-[a-z0-9]+)*"`<br>
**Cast type**: `str`<br>
**Example matches**:

- `/path/to/some-news-story`
- `/path/to/or-has-digits-123`

```python
@app.route("/path/to/<article:slug>")
async def handler(request, article: str):
    ...
```

### `path`

**Regular expression applied**: `r"[^/]?.*?"`<br>
**Cast type**: `str`<br>
**Example matches**:
- `/path/to/hello`
- `/path/to/hello.txt`
- `/path/to/hello/world.txt`

```python
@app.route("/path/to/<foo:path>")
async def handler(request, foo: str):
    ...
```

> [!WARNING]
> Because this will match on `/`, you should be careful and thoroughly test your patterns that use `path` so they do not capture traffic intended for another endpoint. Additionally, depending on how you use this type, you may be creating a path traversal vulnerability in your application. It is your job to protect your endpoint against this.

### `ymd`

**Regular expression applied**: `r"^([12]\d{3}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))"`<br>
**Cast type**: `datetime.date`<br>
**Example matches**:

- `/path/to/2021-03-28`

```python
@app.route("/path/to/<foo:ymd>")
async def handler(request, foo: datetime.date):
    ...
```

### `uuid`

**Regular expression applied**: `r"[A-Fa-f0-9]{8}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{12}"`<br>
**Cast type**: `UUID`<br>
**Example matches**:

- `/path/to/123a123a-a12a-1a1a-a1a1-1a12a1a12345`

```python
@app.route("/path/to/<foo:uuid>")
async def handler(request, foo: UUID):
    ...
```

### ext

**Regular expression applied**: n/a
**Cast type**: *varies*
**Example matches**:

```python
@app.route("/path/to/<foo:ext>")
async def handler(request, foo: str, ext: str):
    ...
```

| definition                        | example     | filename    | extension  |
| --------------------------------- | ----------- | ----------- | ---------- |
| \<file:ext>                       | page.txt    | `"page"`    | `"txt"`    |
| \<file:ext=jpg>                   | cat.jpg     | `"cat"`     | `"jpg"`    |
| \<file:ext=jpg\|png\|gif\|svg>    | cat.jpg     | `"cat"`     | `"jpg"`    |
| \<file=int:ext>                   | 123.txt     | `123`       | `"txt"`    |
| \<file=int:ext=jpg\|png\|gif\|svg> | 123.svg     | `123`       | `"svg"`    |
| \<file=float:ext=tar.gz>          | 3.14.tar.gz | `3.14`      | `"tar.gz"` |

File extensions can be matched using the special `ext` parameter type. It uses a special format that allows you to specify other types of parameter types as the file name, and one or more specific extensions as shown in the example table above.

It does *not* support the `path` parameter type.

### regex

**Regular expression applied**: _whatever you insert_<br>
**Cast type**: `str`<br>
**Example matches**:

- `/path/to/2021-01-01`

This gives you the freedom to define specific matching patterns for your use case.

In the example shown, we are looking for a date that is in `YYYY-MM-DD` format.

```python
@app.route(r"/path/to/<foo:[12]\d{3}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])>")
async def handler(request, foo: str):
    ...
```

### Regex Matching

The example above is simple. This section describes regular expression matching in more detail.

Sometimes, you want to match a part of a route:

```text
/image/123456789.jpg
```

To match the file name but capture only the number, use a named group:

```python
app.route(r"/image/<img_id:(?P<img_id>\d+)\.jpg>")
```

Further, these should all be acceptable:

```python
@app.get(r"/<foo:[a-z]{3}.txt>")                # matching on the full pattern
@app.get(r"/<foo:([a-z]{3}).txt>")              # defining a single matching group
@app.get(r"/<foo:(?P<foo>[a-z]{3}).txt>")       # defining a single named matching group
@app.get(r"/<foo:(?P<foo>[a-z]{3}).(?:txt)>")   # defining a single named matching group, with one or more non-matching groups
```

Also, if using a named matching group, it must be the same as the segment label.

```python
@app.get(r"/<foo:(?P<foo>\d+).jpg>")  # OK
@app.get(r"/<foo:(?P<bar>\d+).jpg>")  # NOT OK
```

For more regular usage methods, please refer to [Regular expression operations](https://docs.python.org/3/library/re.html)

## Generating a URL

The method `app.url_for()` generates a URL from the name of a handler. With it you can avoid writing URL paths into your application and refer to the handler by name.

```python
@app.route('/')
async def index(request):
    # generate a URL for the endpoint `post_handler`
    url = app.url_for('post_handler', post_id=5)

    # Redirect to `/posts/5`
    return redirect(url)

@app.route('/posts/<post_id>')
async def post_handler(request, post_id):
    ...
```

You can pass any arbitrary number of keyword arguments. Anything that is _not_ a request parameter will be implemented as a part of the query string.

```python
assert app.url_for(
    "post_handler",
    post_id=5,
    arg_one="one",
    arg_two="two",
) == "/posts/5?arg_one=one&arg_two=two"
```

Also supported is passing multiple values for a single query key.

```python
assert app.url_for(
    "post_handler",
    post_id=5,
    arg_one=["one", "two"],
) == "/posts/5?arg_one=one&arg_one=two"
```

> [!NOTE]
> **Different from Sanic**
> A `?` or `#` in the value of a path parameter becomes `%3F` or `%23`, so that it stays a part of the path. In Sanic the path ends there. Pass a query string as keyword arguments, and a fragment as `_anchor`.

### Special keyword arguments

```python
app.url_for("post_handler", post_id=5, arg_one="one", _anchor="anchor")
# '/posts/5?arg_one=one#anchor'

# _external needs the _server argument or SERVER_NAME in app.config; without either, the host is left out ('http:///posts/...')
# with app.config.SERVER_NAME = "server":
app.url_for("post_handler", post_id=5, arg_one="one", _external=True)
# 'http://server/posts/5?arg_one=one'

# when specifying _scheme, _external must be True
app.url_for("post_handler", post_id=5, arg_one="one", _scheme="http", _external=True)
# 'http://server/posts/5?arg_one=one'

# you can pass all special arguments at once
app.url_for("post_handler", post_id=5, arg_one=["one", "two"], arg_two=2, _anchor="anchor", _scheme="http", _external=True, _server="another_server:8888")
# 'http://another_server:8888/posts/5?arg_one=one&arg_one=two&arg_two=2#anchor'
```

### Customizing a route name

A custom route name can be used by passing a `name` argument while registering the route.

```python
@app.get("/get", name="get_handler")
def handler(request):
    return text("OK")
```

Now, use this custom name to retrieve the URL

```python
assert app.url_for("get_handler", foo="bar") == "/get?foo=bar"
```

## Websockets routes

Websocket routing works similar to HTTP methods.

```python
async def handler(request, ws):
    message = "Start"
    while True:
        await ws.send(message)
        message = await ws.recv()

app.add_websocket_route(handler, "/test")
```

It also has a convenience decorator.

```python
@app.websocket("/test")
async def handler(request, ws):
    message = "Start"
    while True:
        await ws.send(message)
        message = await ws.recv()
```

Read the [websockets section](../advanced/websockets.md) to learn more about how they work.

## Strict slashes

Routes can be configured to strictly match on whether or not there is a trailing slash: `/`. This can be configured at a few levels and follows this order of precedence:

1. Route
2. Blueprint
3. BlueprintGroup
4. Application

```python
# provide default strict_slashes value for all routes
app = Sanic(__name__, strict_slashes=True)
```

```python
# overwrite strict_slashes value for specific route
@app.get("/get", strict_slashes=False)
def handler(request):
    return text("OK")
```

```python
# it also works for blueprints
bp = Blueprint(__name__, strict_slashes=True)

@bp.get("/bp/get", strict_slashes=False)
def handler(request):
    return text("OK")
```

```python
bp1 = Blueprint(name="bp1", url_prefix="/bp1")
bp2 = Blueprint(
    name="bp2",
    url_prefix="/bp2",
    strict_slashes=False,
)

# This will enforce strict slashes check on the routes
# under bp1 but ignore bp2 as that has an explicitly
# set the strict slashes check to false
group = Blueprint.group([bp1, bp2], strict_slashes=True)
```

## Static files

To serve static files, use `app.static()`.

The order of arguments is important:

1. Route the files will be served from
2. Path to the files on the server

```python
app.static("/static/", "/path/to/directory/")
```

> [!TIP]
> It is generally best practice to end your directory paths with a trailing slash (`/this/is/a/directory/`). This removes ambiguity by being more explicit.

You can also serve individual files.

```python
app.static("/", "/path/to/index.html")
```

It is also sometimes helpful to name your endpoint

```python
app.static(
    "/user/uploads/",
    "/path/to/uploads/",
    name="uploads",
)
```

Retrieving the URLs works similar to handlers. But, we can also add the `filename` argument when we need a specific file inside a directory.

```python
assert app.url_for(
    "static",
    name="static",
    filename="file.txt",
) == "/static/file.txt"
```
```python
assert app.url_for(
    "static",
    name="uploads",
    filename="image.png",
) == "/user/uploads/image.png"

```

> [!TIP]
> If you have more than one `static()` route, name them. Two static routes without a name stop the server from starting with a `Duplicate route names detected` error.
>
> ```python
> app.static("/user/uploads/", "/path/to/uploads/", name="uploads")
> app.static("/user/profile/", "/path/to/profile/", name="profile_pics")
> ```

#### Auto index serving

If you have a directory of static files that should be served by an index page, you can provide the filename of the index. Now, when reaching that directory URL, the index page will be served.

```python
app.static("/foo/", "/path/to/foo/", index="index.html")
```

A request for a directory without an index file is answered with 404.

A client that already has the index file gets `304 Not Modified`, as for any other file. `use_modified_since=False` switches this off.

> [!NOTE]
> **Different from Sanic**
> Sanic answers a request for a directory without an index file with 500. For `304 Not Modified` it looks at the time of the directory and not of the file, so a client does not notice that the index file was edited in place.

#### File browser

oldman-sanic does not have a file browser for directories, and `app.static()` refuses `directory_view=True` with an error. Serve an index file, or let a proxy such as nginx in front of the application list the directory.

```python
app.static("/uploads/", "/path/to/dir", index="index.html")
```

#### Symlink control

By default, the server will not follow symlinks that point outside the static root directory for security reasons. You can enable external symlinks separately for files and directories using `follow_external_symlink_files` and `follow_external_symlink_dirs`.

```python
# Allow file symlinks pointing outside static root
app.static(
    "/static",
    "/var/www/static",
    follow_external_symlink_files=True,
)

# Allow directory symlinks pointing outside static root
app.static(
    "/static",
    "/var/www/static",
    follow_external_symlink_dirs=True,
)
```

Symlinks within the static root always work regardless of these settings. Broken symlinks return 404.

## Route context

When a route is defined, you can add any number of keyword arguments with a `ctx_` prefix. These values will be injected into the route `ctx` object.

```python
@app.get("/1", ctx_label="something")
async def handler1(request):
    ...

@app.get("/2", ctx_label="something")
async def handler2(request):
    ...

@app.get("/99")
async def handler99(request):
    ...

@app.on_request
async def do_something(request):
    if request.route and getattr(request.route.ctx, "label", None) == "something":
        ...
```

A route declared without the keyword argument does not have the attribute, and `request.route` is `None` when no route matches.

<!-- from: guide/content/en/guide/basics/routing.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
