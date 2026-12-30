# Signals

Signals provide a way for one part of your application to tell another part that something happened.

```python
@app.signal("user.registration.created")
async def send_registration_email(**context):
    await send_email(context["email"], template="registration")

@app.post("/register")
async def handle_registration(request):
    await do_registration(request)
    await request.app.dispatch(
        "user.registration.created",
        context={"email": request.json["email"]}
    )
    return text("Registered")
```

## Adding a signal

The API for adding a signal is very similar to adding a route.

```python
async def my_signal_handler():
    print("something happened")

app.add_signal(my_signal_handler, "something.happened.ohmy")
```

But, perhaps a slightly more convenient method is to use the built-in decorators.

```python
@app.signal("something.happened.ohmy")
async def my_signal_handler():
    print("something happened")
```

If the signal requires conditions, make sure to add them while adding the handler.

```python
async def my_signal_handler1():
    print("something happened")

app.add_signal(
    my_signal_handler1,
    "something.happened.ohmy1",
    condition={"some_condition": "value"}
)

@app.signal("something.happened.ohmy2", condition={"some_condition": "value"})
async def my_signal_handler2():
    print("something happened")
```

Signals can also be declared on blueprints

```python
bp = Blueprint("foo")

@bp.signal("something.happened.ohmy")
async def my_signal_handler():
    print("something happened")
```

## Built-in signals

Besides the signals you create yourself, the application dispatches a number of built-in signals. With them you can run code at more points of the life of a request and of the server.

You can attach them just like any other signal to an application or blueprint instance.

```python
@app.signal("http.lifecycle.response")
async def my_signal_handler(request, response):
    print("The response is ready")
```

These signals are the signals that are available, along with the arguments that the handlers take, and the conditions that attach (if any).

| Event name                 | Arguments                       | Conditions                                                |
| -------------------------- | ------------------------------- | --------------------------------------------------------- |
| `http.routing.before`      | request                         |                                                           |
| `http.routing.after`       | request, route, kwargs, handler |                                                           |
| `http.handler.before`      | request                         |                                                           |
| `http.handler.after`       | request                         |                                                           |
| `http.lifecycle.begin`     | conn_info                       |                                                           |
| `http.lifecycle.read_head` | head                            |                                                           |
| `http.lifecycle.request`   | request                         |                                                           |
| `http.lifecycle.handle`    | request                         |                                                           |
| `http.lifecycle.read_body` | body                            |                                                           |
| `http.lifecycle.exception` | request, exception              |                                                           |
| `http.lifecycle.response`  | request, response               |                                                           |
| `http.lifecycle.send`      | data                            |                                                           |
| `http.lifecycle.complete`  | conn_info                       |                                                           |
| `http.middleware.before`   | request, response               | `{"attach_to": "request"}` or `{"attach_to": "response"}` |
| `http.middleware.after`    | request, response               | `{"attach_to": "request"}` or `{"attach_to": "response"}` |
| `server.exception.report`  | exception                       |                                                           |
| `server.init.before`       | app, loop                       |                                                           |
| `server.init.after`        | app, loop                       |                                                           |
| `server.shutdown.before`   | app, loop                       |                                                           |
| `server.shutdown.after`    | app, loop                       |                                                           |
| `websocket.handler.before`    | request, websocket            |                                                           |
| `websocket.handler.after`     | request, websocket            |                                                           |
| `websocket.handler.exception` | request, websocket, exception |                                                           |

The five signals `http.lifecycle.begin`, `http.lifecycle.read_head`, `http.lifecycle.read_body`, `http.lifecycle.send` and `http.lifecycle.complete` are not dispatched by the server that runs the application by default. A handler for one of them is accepted but never called. The server in Python, which is selected with `SANIC_NATIVE_SERVER=false`, dispatches them.

> [!NOTE]
> **Different from Sanic**
> Sanic always dispatches these five signals.

When the application starts, the `http.*` signals that have no handler are removed from the code that serves a request. A handler that is added for one of them later, with `app.amend()`, is not called. The same is true in Sanic. Only for `http.routing.after` it is different there if Sanic Extensions is installed, because that has a handler of its own in every application.

There is also an `Enum` with all the built-in signals, so that an editor can complete the names and you do not need to remember them as strings.

```python
from sanic.signals import Event

@app.signal(Event.HTTP_LIFECYCLE_RESPONSE)
async def my_signal_handler(request, response):
    print("The response is ready")
```

## Events

Signals are based on an _event_. An event is a string in the following pattern:

```
namespace.reference.action
```

> [!TIP]
> **Events have three parts; a name with two or four parts is refused. If you do not know what to use, try these patterns:**
>
> - `my_app.something.happened`
> - `sanic.notice.hello`

### Event parameters

An event can be "dynamic" and declared using the same syntax as [path parameters](../basics/routing.md#path-parameters). This allows matching based upon arbitrary values.

```python
@app.signal("foo.bar.<thing>")
async def signal_handler(thing):
    print(f"[signal_handler] {thing=}")

@app.get("/")
async def trigger(request):
    await app.dispatch("foo.bar.baz")
    return response.text("Done.")
```

Checkout [path parameters](../basics/routing.md#path-parameters) for more information on allowed type definitions.

> [!NOTE]
> **Only the third part of an event (the action) may be dynamic:**
>
> - `foo.bar.<thing>` is accepted
> - `foo.<bar>.baz` is refused

### Waiting

In addition to executing a signal handler, your application can wait for an event to be triggered. A signal must be registered for the event; otherwise `app.event` raises `NotFound`.

```python
await app.event("foo.bar.baz")
```

The call does not return until the event is dispatched. You will therefore usually run it in a [background task](../basics/tasks.md).

```python
async def wait_for_event(app):
    while True:
        print("> waiting")
        await app.event("foo.bar.baz")
        print("> event found\n")

@app.after_server_start
async def after_server_start(app, loop):
    app.add_task(wait_for_event(app))
```

If your event was defined with a dynamic path, you can use `*` to catch any action.

```python
@app.signal("foo.bar.<thing>")

...

await app.event("foo.bar.*")
```

You can also wait for one value only: `await app.event("foo.bar.baz")` returns when exactly this event is dispatched.

> [!NOTE]
> **Different from Sanic**
> In Sanic, waiting for a concrete value of a dynamic event raises `NotFound`.

## Dispatching

Dispatching an event will do two things:

1. execute any signal handlers defined on the event, and
2. resolve anything that is "waiting" for the event to complete.

```python
@app.signal("foo.bar.<thing>")
async def foo_bar(thing):
    print(f"{thing=}")

await app.dispatch("foo.bar.baz")
```
```
thing=baz
```

### Context

Sometimes you may find the need to pass extra information into the signal handler. In our first example above, we wanted our email registration process to have the email address for the user.

```python
@app.signal("user.registration.created")
async def send_registration_email(**context):
    print(context)

await app.dispatch(
    "user.registration.created",
    context={"hello": "world"}
)
```
```
{'hello': 'world'}
```

> [!TIP]
> `app.dispatch` is a coroutine and has to be awaited. Awaiting it starts the handlers in a background task and does not wait for them to finish.

When the server stops, the handlers that are still running may finish within `GRACEFUL_SHUTDOWN_TIMEOUT` (15 seconds by default). Those that take longer are cancelled, and the log names them. A handler that never ends by itself therefore holds every stop for that time: run such work with [`app.add_task()`](../basics/tasks.md), whose tasks are cancelled at once.

> [!NOTE]
> **Different from Sanic**
> In Sanic these handlers end where they have got to when the server stops. The only trace is the line `Task was destroyed but it is pending!` of asyncio, which does not name them.

### Blueprints

Dispatching blueprint signals is similar in concept to [middleware](../basics/middleware.md). Anything that is done from the app level, will trickle down to the blueprints. However, dispatching on a blueprint, will only execute the signals that are defined on that blueprint.

Perhaps an example is easier to explain:

```python
bp = Blueprint("bp")

app_counter = 0
bp_counter = 0

@app.signal("foo.bar.baz")
def app_signal():
    global app_counter
    app_counter += 1

@bp.signal("foo.bar.baz")
def bp_signal():
    global bp_counter
    bp_counter += 1
```

Running `app.dispatch("foo.bar.baz")` will execute both signals.

```python
await app.dispatch("foo.bar.baz")
assert app_counter == 1
assert bp_counter == 1
```

Running `bp.dispatch("foo.bar.baz")` will execute only the blueprint signal.

```python
await bp.dispatch("foo.bar.baz")
assert app_counter == 1
assert bp_counter == 2
```

<!-- from: guide/content/en/guide/advanced/signals.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
