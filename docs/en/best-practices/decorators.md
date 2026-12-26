# Decorators

A good way to keep a web API consistent and free of repetition is to move shared functionality out of the handlers into decorators, which can then be applied to any view.

It is therefore common to see a view handler with several decorators on it.

```python
@app.get("/orders")
@authorized("view_order")
@validate_list_params()
@inject_user()
async def get_order_details(request, params, user):
    ...
```

## Example

Here is a starting point for your own decorators.

Suppose that you want to check that a user is authorized to access a particular endpoint. You can create a decorator that wraps the handler function, checks whether the client is authorized to access the resource, and sends the appropriate response.
```python
from functools import wraps
from sanic.response import json

def authorized():
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):
            # run some method that checks the request
            # for the client's authorization status
            is_authorized = await check_request_for_authorization_status(request)

            if is_authorized:
                # the user is authorized.
                # run the handler method and return the response
                response = await f(request, *args, **kwargs)
                return response
            else:
                # the user is not authorized.
                return json({"status": "not_authorized"}, 403)
        return decorated_function
    return decorator

@app.route("/")
@authorized()
async def test(request):
    return json({"status": "authorized"})
```

## Templates

Decorators are fundamental to building applications with the framework. They make your code easier to reuse and to maintain.

Here are three templates that you can copy.

They need the following imports. `@wraps` is not required, but it keeps some of the metadata of your function intact; see the [Python documentation](https://docs.python.org/3/library/functools.html#functools.wraps). The `isawaitable` pattern allows the route handlers to be regular or asynchronous functions.

```python
from inspect import isawaitable
from functools import wraps
```

### With args

A decorator that always needs arguments is always called when it is applied.

```python
@app.get("/")
@foobar(1, 2)
async def handler(request: Request):
    return text("hi")
```

```python
def foobar(arg1, arg2):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):

            response = f(request, *args, **kwargs)
            if isawaitable(response):
                response = await response

            return response

        return decorated_function

    return decorator
```

### Without args

A decorator that takes no arguments can be applied without being called.

```python
@app.get("/")
@foobar
async def handler(request: Request):
    return text("hi")
```

```python
def foobar(func):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):

            response = f(request, *args, **kwargs)
            if isawaitable(response):
                response = await response

            return response

        return decorated_function

    return decorator(func)
```

### With or Without args

For a decorator that can be used with or without a call, follow this pattern. Keyword-only arguments are not required, but they keep the implementation simple.

```python
@app.get("/")
@foobar(arg1=1, arg2=2)
async def handler(request: Request):
    return text("hi")
```

```python
@app.get("/")
@foobar
async def handler(request: Request):
    return text("hi")
```

```python
def foobar(maybe_func=None, *, arg1=None, arg2=None):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request, *args, **kwargs):

            response = f(request, *args, **kwargs)
            if isawaitable(response):
                response = await response

            return response

        return decorated_function

    return decorator(maybe_func) if maybe_func else decorator
```

<!-- from: guide/content/en/guide/best-practices/decorators.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
