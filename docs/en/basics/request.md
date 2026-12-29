# Request

The `sanic.request.Request` instance holds the information about a request. This page describes the parts of it that are used most.

As we saw in the section on [handlers](handlers.md), the first argument in a route handler is usually the `sanic.request.Request` object. The handler runs inside an [`asyncio.Task`](https://docs.python.org/3/library/asyncio-task.html#asyncio.Task) which is scheduled by the event loop. The handler is therefore executed in a context of its own, and the request object belongs to that handler's task.

> [!NOTE]
> **Different from Sanic**
> Every request has its own context. In Sanic, the requests of one connection share it, so that a [context variable](https://docs.python.org/3/library/contextvars.html) set in one is still set in the next.

By convention, the argument is named `request`, but you can name it whatever you want. The name of the argument is not important. Both of the following handlers are valid.

```python
@app.get("/foo")
async def typical_use_case(request):
    return text("I said foo!")
```

```python
@app.get("/foo")
async def atypical_use_case(req):
    return text("I said foo!")
```

A request argument can be annotated.

```python
from sanic.request import Request
from sanic.response import text

@app.get("/typed")
async def typed_handler(request: Request):
    return text("Done.")
```

> [!TIP]
> For your convenience, assuming you are using a modern IDE, you should leverage type annotations to help with code completion and documentation. This is especially helpful when using the `request` object, as it has many properties and methods. Editors need [Sanic's own package](app.md#custom-typed-application) for this.

## Body

The `Request` object allows you to access the content of the request body in a few different ways.

### JSON

**Parameter**: `request.json`<br>
**Description**: The parsed JSON object

```bash
$ curl localhost:8000 -d '{"foo": "bar"}'
```

```python
>>> print(request.json)
{'foo': 'bar'}
```

### Raw

**Parameter**: `request.body`<br>
**Description**: The raw bytes from the request body

```bash
$ curl localhost:8000 -d '{"foo": "bar"}'
```

```python
>>> print(request.body)
b'{"foo": "bar"}'
```

### Form

**Parameter**: `request.form`<br>
**Description**: The form data

> [!TIP]
> The `request.form` object is one of a few types that is a dictionary with each value being a list. This is because HTTP allows a single key to be reused to send multiple values.
>
> Most of the time you will want to use the `.get()` method to access the first element and not a list. If you do want a list of all items, you can use `.getlist()`.

```bash
$ curl localhost:8000 -d 'foo=bar'
```

```python
>>> print(request.body)
b'foo=bar'

>>> print(request.form)
{'foo': ['bar']}

>>> print(request.form.get("foo"))
bar

>>> print(request.form.getlist("foo"))
['bar']
```

A field that is sent empty, as in `foo=bar&name=`, is left out, unless the form is sent as `multipart/form-data`. With `app.config.FORM_KEEP_BLANK_VALUES = True` it is there, as an empty text: a field that the user has cleared can then be told from one that the form does not have. `request.get_form(keep_blank_values=True)` does it for one request.

> [!NOTE]
> **Different from Sanic**
> Sanic has `get_form(keep_blank_values=True)` only, and not the setting.

### Uploaded

**Parameter**: `request.files`<br>
**Description**: The files uploaded to the server

> [!TIP]
> The `request.files` object is one of a few types that is a dictionary with each value being a list. This is because HTTP allows a single key to be reused to send multiple values.
>
> Most of the time you will want to use the `.get()` method to access the first element and not a list. If you do want a list of all items, you can use `.getlist()`.

```bash
$ curl -F 'my_file=@/path/to/TEST' http://localhost:8000
```

```python
>>> print(request.body)
b'--------------------------cb566ad845ad02d3\r\nContent-Disposition: form-data; name="my_file"; filename="TEST"\r\nContent-Type: application/octet-stream\r\n\r\nhello\n\r\n--------------------------cb566ad845ad02d3--\r\n'

>>> print(request.files)
{'my_file': [File(type='application/octet-stream', body=b'hello\n', name='TEST')]}

>>> print(request.files.get("my_file"))
File(type='application/octet-stream', body=b'hello\n', name='TEST')

>>> print(request.files.getlist("my_file"))
[File(type='application/octet-stream', body=b'hello\n', name='TEST')]
```

## Context

### Request context

The `request.ctx` object is the place to store any information about the request. It lives as long as the request and belongs to it alone.

The `app.ctx` object, in contrast, is shared by all requests. Do not confuse the two.

The `request.ctx` object by default is a `SimpleNamespace` object on which you can set any attribute. The framework does not use this object for anything, so there are no names to avoid.

### Typical use case

It is often used to store things like the details of the authenticated user. Here is a simple example with [middleware](middleware.md).

```python
@app.on_request
async def run_before_handler(request):
    request.ctx.user = await fetch_user_by_token(request.token)

@app.route('/hi')
async def hi_my_name_is(request):
    if not request.ctx.user:
        return text("Hmm... I don't know you")
    return text(f"Hi, my name is {request.ctx.user.name}")
```

`request.ctx` is a good place for information that several handlers need, which keeps the code free of repetition. It can also carry information from one middleware to another, as the [middleware section](middleware.md) shows.

### Connection context

An API often serves several requests of the same client, at the same time or one after another. Progressive web apps, for example, query several endpoints to get their data.

HTTP can keep a connection open for further requests, which saves the time needed to set up a new one. See [keep alive](../running/configuration.md#keep_alive_timeout).

The requests that share a connection also share a context object, `request.conn_info.ctx`.

```python
@app.on_request
async def increment_foo(request):
    if not hasattr(request.conn_info.ctx, "foo"):
        request.conn_info.ctx.foo = 0
    request.conn_info.ctx.foo += 1

@app.get("/")
async def count_foo(request):
    return text(f"request.conn_info.ctx.foo={request.conn_info.ctx.foo}\n")
```

```bash
$ curl localhost:8000 localhost:8000 localhost:8000
request.conn_info.ctx.foo=1
request.conn_info.ctx.foo=2
request.conn_info.ctx.foo=3
```

> [!WARNING]
> While this looks like a convenient place to store information between requests by a single HTTP connection, do not assume that all requests on a single connection came from a single end user. This is because HTTP proxies and load balancers can multiplex multiple connections into a single connection to your server.
>
> Do not use it to store information about a single user. Use the `request.ctx` object for that.

### Custom Request Objects

As discussed in [application customization](app.md#custom-requests), you can create a subclass of `sanic.request.Request` to add additional functionality to the request object. This is useful for adding additional attributes or methods that are specific to your application.

For example, imagine your application sends a custom header that contains a user ID. You can create a custom request object that will parse that header and store the user ID for you.

```python
from sanic import Sanic, Request, text

class CustomRequest(Request):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_id = self.headers.get("X-User-ID")

app = Sanic("Example", request_class=CustomRequest)
```

Now, in your handlers, you can access the `user_id` attribute.

```python
@app.route("/")
async def handler(request: CustomRequest):
    return text(f"User ID: {request.user_id}")
```

### Custom Request Context

By default, the request context (`request.ctx`) is a [`SimpleNamespace`](https://docs.python.org/3/library/types.html#types.SimpleNamespace) object on which you can set any attribute. This is convenient for sharing logic across the application, but an IDE cannot know which attributes exist.

To help with this, you can create a custom request context object that will be used instead of the default `SimpleNamespace`. This allows you to add type hints to the context object and have them be available in your IDE.

Subclass `sanic.request.Request` to create a custom request type, and give it a `make_context()` method that returns an instance of your context object. `make_context` should be a static method.

```python
from dataclasses import dataclass

from sanic import Sanic, Request

@dataclass
class CustomContext:
    user_id: str = None

class CustomRequest(Request):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ctx.user_id = self.headers.get("X-User-ID")

    @staticmethod
    def make_context() -> CustomContext:
        return CustomContext()

app = Sanic("Example", request_class=CustomRequest)
```

> [!NOTE]
> Typed request context objects are optional. They are helpful mainly in large codebases.

## Parameters

Values that are extracted from the path parameters are passed to the handler as keyword arguments. The [routing section](routing.md) has more detail about this.

```python
@app.route('/tag/<tag>')
async def tag_handler(request, tag):
    return text("Tag - {}".format(tag))

# or, explicitly as keyword arguments
@app.route('/tag/<tag>')
async def tag_handler(request, *, tag):
    return text("Tag - {}".format(tag))
```

## Arguments

There are two attributes on the `request` instance to get query parameters:

- `request.args`
- `request.query_args`

These allow you to access the query parameters from the request path (the part after the `?` in the URL).

### Typical use case

In most use cases, you will want to use the `request.args` object to access the query parameters. This will be the parsed query string as a dictionary.

This is by far the most common pattern.

Consider the example where we have a `/search` endpoint with a `q` parameter that we want to use to search for something.

```python
@app.get("/search")
async def search(request):
    query = request.args.get("q")
    if not query:
        return text("No query string provided")
    return text(f"Searching for: {query}")
```

### Parsing the query string

Sometimes, however, you may want to access the query string as a raw string or as a list of tuples. For this, you can use the `request.query_string` and `request.query_args` attributes.

It also should be noted that HTTP allows multiple values for a single key. Although `request.args` may seem like a regular dictionary, it is actually a special type that allows for multiple values for a single key. You can access this by using the `request.args.getlist()` method.

- `request.query_string` - The raw query string
- `request.query_args` - The parsed query string as a list of tuples
- `request.args` - The parsed query string as a *special* dictionary
  - `request.args.get()` - Get the first value for a key (behaves like a regular dictionary)
  - `request.args.getlist()` - Get all values for a key

```sh
curl "http://localhost:8000?key1=val1&key2=val2&key1=val3"
```

```python
>>> print(request.args)
{'key1': ['val1', 'val3'], 'key2': ['val2']}

>>> print(request.args.get("key1"))
val1

>>> print(request.args.getlist("key1"))
['val1', 'val3']

>>> print(request.query_args)
[('key1', 'val1'), ('key2', 'val2'), ('key1', 'val3')]

>>> print(request.query_string)
key1=val1&key2=val2&key1=val3

```

> [!TIP]
> The `request.args` object is one of a few types that is a dictionary with each value being a list. This is because HTTP allows a single key to be reused to send multiple values.
>
> Most of the time you will want to use the `.get()` method to access the first element and not a list. If you do want a list of all items, you can use `.getlist()`.

## Current request getter

Sometimes you need the current request in a place that it is not passed to. A typical example is a `logging` format. You can use `Request.get_current()` to fetch the current request (if any).

The current request is known only in the [`asyncio.Task`](https://docs.python.org/3/library/asyncio-task.html#asyncio.Task) that runs the handler, and in tasks started from it. Elsewhere there is no request object, and `Request.get_current()` raises a `SanicException`.

```python
import logging

from sanic import Request, Sanic, json
from sanic.exceptions import SanicException
from sanic.log import LOGGING_CONFIG_DEFAULTS

LOGGING_FORMAT = (
    "%(asctime)s - (%(name)s)[%(levelname)s][%(host)s]: "
    "%(request_id)s %(request)s %(message)s %(status)d %(byte)d"
)

old_factory = logging.getLogRecordFactory()

def record_factory(*args, **kwargs):
    record = old_factory(*args, **kwargs)
    record.request_id = ""

    try:
        request = Request.get_current()
    except SanicException:
        ...
    else:
        record.request_id = str(request.id)

    return record

logging.setLogRecordFactory(record_factory)


LOGGING_CONFIG_DEFAULTS["formatters"]["access"] = {
    "class": "logging.Formatter",
    "format": LOGGING_FORMAT,
}
app = Sanic("Example", log_config=LOGGING_CONFIG_DEFAULTS)
```

This example adds `request.id` to every access log message. The access log is off by default; turn it on with `--access-log` or `app.run(access_log=True)`.

<!-- from: guide/content/en/guide/basics/request.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
