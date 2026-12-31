# Listeners

Listeners run your code at fixed points in the life of the server: when it starts, before it stops, and when it reloads. The [signals](../advanced/signals.md) offer more points, down to the single request.

Three events happen **only** in the main process, once for each start of the server.

- `main_process_start`: before the worker processes are created
- `main_process_ready`: when the [worker manager](../running/manager.md) is set up, as `app.manager`
- `main_process_stop`: after all worker processes have ended

Four happen when a server process starts or stops, in each worker.

- `before_server_start`
- `after_server_start`
- `before_server_stop`
- `after_server_stop`

Four more exist when automatic reload is on. The first two happen in the process that watches the files, once each. The other two happen around each reload.

- `reload_process_start`
- `reload_process_stop`
- `before_reload_trigger`
- `after_reload_trigger`: its listeners also receive the set of changed files, `async def changed(app, changed)`

The life cycle of a worker process looks like this:

```mermaid
sequenceDiagram
autonumber
participant Process
participant Worker
participant Listener
participant Handler
Process->>Process: sanic server:app
loop
    Process->>Listener: @app.main_process_start
    Listener->>Handler: Invoke event handler
end
Process->>Worker: Run workers
loop Start each worker
    loop
        Worker->>Listener: @app.before_server_start
        Listener->>Handler: Invoke event handler
    end
    Note over Worker: Server status: started
    loop
        Worker->>Listener: @app.after_server_start
        Listener->>Handler: Invoke event handler
    end
    Note over Worker: Server status: ready
end
Process->>Worker: Graceful shutdown
loop Stop each worker
    loop
        Worker->>Listener: @app.before_server_stop
        Listener->>Handler: Invoke event handler
    end
    Note over Worker: Server status: stopped
    loop
        Worker->>Listener: @app.after_server_stop
        Listener->>Handler: Invoke event handler
    end
    Note over Worker: Server status: closed
end
loop
    Process->>Listener: @app.main_process_stop
    Listener->>Handler: Invoke event handler
end
Note over Process: exit
```

The reloader is a process of its own beside the workers. Consider the following example:

```python
@app.reload_process_start
async def reload_start(*_):
    print(">>>>>> reload_start <<<<<<")

@app.main_process_start
async def main_start(*_):
    print(">>>>>> main_start <<<<<<")

@app.before_server_start
async def before_start(*_):
    print(">>>>>> before_start <<<<<<")
```

With automatic reload on, `reload_start` is called once, when the reloader process starts, and `main_start` once, when the main process starts. `before_start` is called in each worker process when it starts, and again every time a file is saved and the workers are restarted.

## Attaching a listener

A listener receives the running `Sanic` instance.

```python
async def setup_db(app):
    app.ctx.db = await db_setup()

app.register_listener(setup_db, "before_server_start")
```

The same as a decorator:

```python
@app.listener("before_server_start")
async def setup_db(app):
    app.ctx.db = await db_setup()
```

A listener with a second parameter also receives the event loop. This form is deprecated and logs a warning at startup; call `asyncio.get_running_loop()` in the listener instead.

```python
@app.listener("before_server_start")
async def setup_db(app, loop):
    app.ctx.db = await db_setup()
```

There is a decorator for each event, which an editor can complete.

```python
@app.before_server_start
async def setup_db(app):
    app.ctx.db = await db_setup()
```

## Order of execution

At the start, listeners run in the order in which they were declared; at the stop, in the reverse of it.

| Event                 | Phase           | Order   |
|-----------------------|-----------------|---------|
| `main_process_start`  | main startup    | as declared |
| `before_server_start` | worker startup  | as declared |
| `after_server_start`  | worker startup  | as declared |
| `before_server_stop`  | worker shutdown | reverse |
| `after_server_stop`   | worker shutdown | reverse |
| `main_process_stop`   | main shutdown   | reverse |

With the following listeners and two workers, the output is as shown below them.

```python
@app.listener("before_server_start")
async def listener_1(app, loop):
    print("listener_1")

@app.before_server_start
async def listener_2(app, loop):
    print("listener_2")

@app.listener("after_server_start")
async def listener_3(app, loop):
    print("listener_3")

@app.after_server_start
async def listener_4(app, loop):
    print("listener_4")

@app.listener("before_server_stop")
async def listener_5(app, loop):
    print("listener_5")

@app.before_server_stop
async def listener_6(app, loop):
    print("listener_6")

@app.listener("after_server_stop")
async def listener_7(app, loop):
    print("listener_7")

@app.after_server_stop
async def listener_8(app, loop):
    print("listener_8")
```

```text
listener_1
listener_2
listener_3
listener_4
listener_1
listener_2
listener_3
listener_4
listener_6
listener_5
listener_8
listener_7
listener_6
listener_5
listener_8
listener_7
```

Each worker is a process of its own, so the lines of the two may be mixed. Within one worker the order is always the same.

> [!TIP]
> If the first `before_server_start` listener opens a database connection and the first `after_server_stop` listener closes it, all listeners declared after them can use the connection, both at the start and at the stop.

### Priority

The `priority` argument changes the order. The default is `0`. The rules are, in this order:

1. A higher priority first
2. Listeners of the application before those of a blueprint
3. The order of registration

For example, the program below prints:

```text
third
bp_third
second
bp_second
first
fourth
bp_first
```

```python
@app.before_server_start
async def first(app):
    print("first")

@app.listener("before_server_start", priority=2)
async def second(app):
    print("second")

@app.before_server_start(priority=3)
async def third(app):
    print("third")

@bp.before_server_start
async def bp_first(app):
    print("bp_first")

@bp.listener("before_server_start", priority=2)
async def bp_second(app):
    print("bp_second")

@bp.before_server_start(priority=3)
async def bp_third(app):
    print("bp_third")

@app.before_server_start
async def fourth(app):
    print("fourth")

app.blueprint(bp)
```

## When a listener fails

The listeners of the server run in pairs. If a `before_server_start` listener raises, the server does not start, but the `after_server_stop` listeners still run. If an `after_server_start` listener raises, the server stops as usual, with the `before_server_stop` and `after_server_stop` listeners. If a listener of a stop event raises, the other listeners of that event still run, and so do the later steps of the stop (with oldman-server 0.2.4 or later); each failure is logged, and the first one is raised in the end. What was opened at the start can therefore be closed reliably at the stop.

> [!NOTE]
> **Different from Sanic**
> Sanic runs none of the stop listeners after a failed start. When a stop listener fails, it skips the remaining listeners of that event and, after a failed `before_server_stop` listener, those of `after_server_stop`. It also runs `main_process_stop` listeners in the order of declaration, not in reverse.

## ASGI

oldman-sanic does not run under an ASGI server such as uvicorn or hypercorn, so the special rules that Sanic has for listeners there do not apply. The application is started with the `sanic` command or `app.run()`, and all events above happen.

<!-- from: guide/content/en/guide/basics/listeners.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
