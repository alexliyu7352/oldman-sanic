# Exceptions

## Using the built-in exceptions

To stop a handler and answer with a status code, raise a `SanicException`. The framework builds the error response.

The `status_code` argument is optional. Without it, a `SanicException` is answered with status 500 (Internal Server Error).

```python
from sanic.exceptions import SanicException

@app.route("/youshallnotpass")
async def no_no(request):
    raise SanicException("Something went wrong.", status_code=501)
```

The module `sanic.exceptions` has a number of standard exceptions, each of which is answered with its own HTTP status code. These are the ones you are most likely to raise yourself:

- `BadRequest` (400)
- `Unauthorized` (401)
- `Forbidden` (403)
- `NotFound` (404)
- `ServerError` (500)

```python
from sanic import exceptions

@app.route("/login")
async def login(request):
    user = await some_login_func(request)
    if not user:
        raise exceptions.NotFound(
            f"Could not find user with username={request.json.username}"
        )
```

## Exception properties

The HTTP exceptions of the framework derive from `SanicException`. That class has a few properties that help you report errors consistently across an application.

- `message`
- `status_code`
- `quiet`
- `headers`
- `context`
- `extra`

All of these properties can be passed to the exception when it is created, and the first four can also be set as class variables.

### `message`

The `message` property is the message of the exception, as for any exception in Python. You can also set it in the class definition, which keeps the wording the same across an application.

```python
class CustomError(SanicException):
    message = "Something bad happened"

raise CustomError
# or
raise CustomError("Override the default message with something else")
```

### `status_code`

This property sets the status code of the response. It is particularly useful for your own exceptions of the 400 series, which usually answer bad input from the client.

```python
class TeapotError(SanicException):
    status_code = 418
    message = "Sorry, I cannot brew coffee"

raise TeapotError
# or
raise TeapotError(status_code=400)
```

### `quiet`

By default, exceptions are written to the `error_logger`. The built-in exceptions for client errors, such as `BadRequest`, `Unauthorized`, `Forbidden` and `NotFound`, are quiet and are not logged. You may not want a log entry for your own exceptions either, for example when they only trigger an exception handler (see [the section on handling](exceptions.md#handling)). `quiet=True` suppresses it.

```python
class SilentError(SanicException):
    message = "Something happened, but not shown in logs"
    quiet = True

raise SilentError
# or
raise InvalidUsage("blah blah", quiet=True)
```

While debugging you may want to log all exceptions, quiet ones too. The setting `NOISY_EXCEPTIONS` does that.

```python
app.config.NOISY_EXCEPTIONS = True
```

### `headers`

An exception can set response headers as well as the `status_code`.

```python
class MyException(SanicException):
    headers = {
      "X-Foo": "bar"
    }

raise MyException
# or
raise InvalidUsage("blah blah", headers={
    "X-Foo": "bar"
})
```

### `extra`

See [contextual exceptions](exceptions.md#contextual-exceptions).

```python
raise SanicException(..., extra={"name": "Adam"})
```

### `context`

See [contextual exceptions](exceptions.md#contextual-exceptions).

```python
raise SanicException(..., context={"foo": "bar"})
```

## Handling

The framework answers an exception with an error page, so in many cases you do not need to handle it yourself. For more control over what happens, write a handler.

The decorator for this applies to the standard exceptions and to any other exception that your application raises.

The easiest way to add a handler is to use `@app.exception()` and pass it one or more exceptions.

```python
from sanic.exceptions import NotFound

@app.exception(NotFound, SomeCustomException)
async def ignore_404s(request, exception):
    return text("Yep, I totally found the page: {}".format(request.url))
```

You can also create a catchall handler by catching `Exception`.

```python
@app.exception(Exception)
async def catch_anything(request, exception):
    ...
```

You can also use `app.error_handler.add()` to add error handlers.

```python
async def server_error_handler(request, exception):
    return text("Oops, server error", status=500)

app.error_handler.add(Exception, server_error_handler)
```

### WebSocket handlers

An exception of a [WebSocket handler](../advanced/websockets.md) is logged and sent to the [signal](../advanced/signals.md) `websocket.handler.exception`. Exception handlers are not called for it by default. Set `WEBSOCKET_EXCEPTION_HANDLERS` before the application starts to have them called too.

```python
app.config.WEBSOCKET_EXCEPTION_HANDLERS = True

@app.exception(Exception)
async def report(request, exception):
    print(f"{request.path}: {exception!r}")
    return text("Oops, server error", status=500)

@app.websocket("/feed")
async def feed(request, ws):
    raise ValueError("no data")
```

- The handler is chosen as for any other request: by the class of the exception, and that of a blueprint before that of the application.
- The connection no longer carries HTTP. The response that the handler returns is dropped, and `request.respond()` raises a `RuntimeError`. The client sees that the connection is closed with the code 1011.
- The application's own handlers of `websocket.handler.exception` run first. If one of them returns a true value or raises an exception, the exception handler is not called.

An exception that is raised before the WebSocket is open, for example by middleware, is handled like that of any other request, whatever the setting.

> [!NOTE]
> **Different from Sanic**
> Sanic never calls exception handlers for WebSocket handlers. An application that already reports these exceptions from the signal would report them twice, so this is off by default.

## Built-in error handling

There are three built-in formats for error responses: HTML, JSON, and text. Examples of them are in the [Fallback handler](#fallback-handler) section below.

You can control _per route_ which format to use with the `error_format` keyword argument.

```python
@app.route("/", error_format="text")
async def handler(request):
    ...
```

## Custom error handling

To add to the default error handling, subclass the default error handler:

```python
from sanic import Request, HTTPResponse
from sanic.handlers import ErrorHandler
from sanic.response import json

class CustomErrorHandler(ErrorHandler):
    def default(self, request: Request, exception: Exception) -> HTTPResponse:
        ''' handles errors that have no error handlers assigned '''
        # Your custom error handling logic...
        status_code = getattr(exception, "status_code", 500)
        return json({
          "error": str(exception),
          "foo": "bar"
        }, status=status_code)

app.error_handler = CustomErrorHandler()
```

## Fallback handler

There are three fallback exception handlers:

1. HTML
2. Text
3. JSON

They show more or less detail depending on whether your application is in [debug mode](../running/development.md). Debug mode is switched on with `app.run(debug=True)` or the `--debug` option of the `sanic` command; setting `app.config.DEBUG` does not switch it on.

The default is `"auto"`: the format is chosen from the request and from the matching handler. A browser gets an HTML error page. With curl you may see JSON or plain text.

### HTML

```python
app.config.FALLBACK_ERROR_FORMAT = "html"
```

```python
app.run(debug=True)
```

![Error](../../images/error-display-html-debug.png)

```python
app.run(debug=False)
```

![Error](../../images/error-display-html-prod.png)

### Text

```python
app.config.FALLBACK_ERROR_FORMAT = "text"
```

```python
app.run(debug=True)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: text/plain; charset=utf-8
Content-Length: 627
Connection: keep-alive

⚠️ 500 — Internal Server Error
==============================
That time when that thing broke that other thing? That happened.

ServerError: That time when that thing broke that other thing? That happened. while handling path /exc
Traceback of TestApp (most recent call last):

  ServerError: That time when that thing broke that other thing? That happened.
    File /path/to/oldman_server/app.py, line 1507, in handle_request
    response = await response

    File /path/to/server.py, line 10, in handler
    do_something(cause_error=True)

    File /path/to/something.py, line 6, in do_something
    raise ServerError(
```

```python
app.run(debug=False)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: text/plain; charset=utf-8
Content-Length: 134
Connection: keep-alive

⚠️ 500 — Internal Server Error
==============================
That time when that thing broke that other thing? That happened.
```

### JSON

```python
app.config.FALLBACK_ERROR_FORMAT = "json"
```

The body is sent as compact JSON. It is formatted here for reading.

```python
app.run(debug=True)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: application/json
Content-Length: 579
Connection: keep-alive

{
  "description": "Internal Server Error",
  "status": 500,
  "message": "That time when that thing broke that other thing? That happened.",
  "path": "/exc",
  "args": {},
  "exceptions": [
    {
      "type": "ServerError",
      "exception": "That time when that thing broke that other thing? That happened.",
      "frames": [
        {
          "file": "/path/to/oldman_server/app.py",
          "line": 1507,
          "name": "handle_request",
          "src": "response = await response"
        },
        {
          "file": "/path/to/server.py",
          "line": 10,
          "name": "handler",
          "src": "do_something(cause_error=True)"
        },
        {
          "file": "/path/to/something.py",
          "line": 6,
          "name": "do_something",
          "src": "raise ServerError("
        }
      ]
    }
  ]
}
```

```python
app.run(debug=False)
```

```sh
curl localhost:8000/exc -i
HTTP/1.1 500 Internal Server Error
content-type: application/json
Content-Length: 129
Connection: keep-alive

{
  "description": "Internal Server Error",
  "status": 500,
  "message": "That time when that thing broke that other thing? That happened."
}
```

### Auto

The `"auto"` format, which is the default, guesses which of the three to use.

```python
app.config.FALLBACK_ERROR_FORMAT = "auto"
```

## Contextual Exceptions

Default messages on exception classes make it easy to raise exceptions consistently throughout an application.

```python
class TeapotError(SanicException):
    status_code = 418
    message = "Sorry, I cannot brew coffee"

raise TeapotError
```

But this lacks two things:

1. A dynamic and predictable message format
2. The ability to add additional context to an error message (more on this in a moment)

The exceptions of the framework have two ways to add details at runtime:

```python
raise TeapotError(extra={"foo": "bar"}, context={"foo": "bar"})
```

What's the difference and when should you decide to use each?

- `extra` - The object itself will **never** be sent to a production client. It is meant for internal use only. What could it be used for?
  - Generating (as we will see in a minute) a dynamic error message
  - Providing runtime details to a logger
  - Debug information (it is shown in debug mode)
- `context` - This object is **always** sent to production clients. It is generally meant to be used to send additional details about the context of what happened. What could it be used for?
  - Providing alternative values on a `BadRequest` validation issue
  - Responding with helpful details for your customers to open a support ticket
  - Displaying state information like current logged in user info

### Dynamic and predictable message using `extra`

The `extra` argument attaches additional information to the exception that is raised.

```python
class TeapotError(SanicException):
    status_code = 418

    @property
    def message(self):
        return f"Sorry {self.extra['name']}, I cannot make you coffee"

raise TeapotError(extra={"name": "Adam"})
```

Here `extra` supplies the data for the message. The `extra` object itself is left out of the response in production mode and shown in debug mode.

**DEVELOPMENT**

![image](../../images/error-extra-debug.png)

**PRODUCTION**

![image](../../images/error-extra-prod.png)

### Additional `context` to an error message

The `context` argument passes information about what happened to the client. This is particularly useful in microservices and APIs that answer errors as JSON, where the client needs more than an error message.

```python
raise TeapotError(extra={"name": "Adam"}, context={"foo": "bar"})
```

The context is part of the error response in both modes:

**PRODUCTION**

```json
{
  "description": "I'm a teapot",
  "status": 418,
  "message": "Sorry Adam, I cannot make you coffee",
  "context": {
    "foo": "bar"
  }
}
```

**DEVELOPMENT**

```json
{
  "description": "I'm a teapot",
  "status": 418,
  "message": "Sorry Adam, I cannot make you coffee",
  "context": {
    "foo": "bar"
  },
  "extra": {
    "name": "Adam"
  },
  "path": "/",
  "args": {},
  "exceptions": [
    {
      "type": "TeapotError",
      "exception": "Sorry Adam, I cannot make you coffee",
      "frames": [
        {
          "file": "/path/to/oldman_server/app.py",
          "line": 1507,
          "name": "handle_request",
          "src": "response = await response"
        },
        {
          "file": "/path/to/server.py",
          "line": 23,
          "name": "teapot",
          "src": "raise TeapotError(extra={\"name\": \"Adam\"}, context={\"foo\": \"bar\"})"
        }
      ]
    }
  ]
}
```

## Error reporting

A [signal](../advanced/signals.md#built-in-signals) lets you hook into the reporting of exceptions, for example to send them to a service such as Sentry or Rollbar. Attach an error reporting handler as shown below:

```python
@app.report_exception
async def catch_any_exception(app: Sanic, exception: Exception):
    print("Caught exception:", exception)
```

> [!NOTE]
> This handler will be dispatched into a background task and is not intended for use to manipulate any response data. It is intended to be used for logging or reporting purposes only, and should not impact the ability of your application to return the error response to the client.

<!-- from: guide/content/en/guide/best-practices/exceptions.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
