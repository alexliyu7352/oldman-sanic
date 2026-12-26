# Background tasks

## Creating Tasks
It is often useful to make use of [tasks](https://docs.python.org/3/library/asyncio-task.html#asyncio.create_task) in async Python. The `app.add_task` method adds a task to the **running** event loop. It is similar to `asyncio.create_task`. For adding tasks before the application is running, see the next section.

```python
async def notify_server_started_after_five_seconds():
    await asyncio.sleep(5)
    print('Server successfully started!')

app.add_task(notify_server_started_after_five_seconds())
```

If you pass a function that accepts an argument, without calling it, the application is passed to it.

```python
async def auto_inject(app):
    await asyncio.sleep(5)
    print(app.name)

app.add_task(auto_inject)
```

Or you can pass the `app` argument explicitly.

```python
async def explicit_inject(app):
    await asyncio.sleep(5)
    print(app.name)

app.add_task(explicit_inject(app))
```

In a running application, `add_task` returns the created `asyncio.Task` object, so you can await it or check its result later.
```python
task = app.add_task(some_coroutine())
# Later...
result = await task
```

When the server stops, the tasks that are still running are cancelled, and the server waits for them to end, their `finally` blocks included, before the `after_server_stop` listeners run. It waits for at most `GRACEFUL_SHUTDOWN_TIMEOUT` seconds.

> [!NOTE]
> **Different from Sanic**
> Sanic does not cancel tasks without a name when the server stops, so their cleanup code does not run to the end.

## Adding tasks before `app.run`

Background tasks can be added before the application runs, that is, before `app.run`. In that case it is recommended to pass the function itself, not a coroutine object (one created by calling the `async` function); the coroutine object is then created in **each worker**. Tasks added this way are started when each worker starts. They therefore run in every worker process, and not in the main process.

To add work on the main process, consider adding work to [`@app.main_process_start`](listeners.md). The workers do not start until this work is completed.

Example of adding tasks before `app.run`:

```python
async def slow_work():
   ...

async def even_slower(num):
   ...

app = Sanic(...)
app.add_task(slow_work) # the function itself, not a coroutine object ...
app.add_task(even_slower(10)) # ... or call the function and pass the coroutine.
app.run(...)
```

## Named tasks

When creating a task, you can give it a `name`, under which the application keeps track of it.

```python
app.add_task(slow_work, name="slow_task")
```

You can now retrieve that task instance from anywhere in your application using `get_task`.

```python
task = app.get_task("slow_task")
```

If that task needs to be cancelled, you can do that with `cancel_task`. Make sure that you `await` it.

```python
await app.cancel_task("slow_task")
```

Iterating the `app.tasks` property gives the tasks of the application, those without a name included. To keep cancelled tasks from accumulating, call `app.purge_tasks`, which removes completed and cancelled tasks.

> [!NOTE]
> **Different from Sanic**
> In Sanic, `app.tasks` gives only the named tasks.

```python
app.purge_tasks()
```

This pattern can be particularly useful with WebSockets:

```python
async def receiver(ws):
    while True:
        message = await ws.recv()
        if not message:
            break
        print(f"Received: {message}")

@app.signal("my.custom.event")
async def custom_event():
    pass

@app.websocket("/feed")
async def feed(request, ws):
    task_name = f"receiver:{request.id}"
    request.app.add_task(receiver(ws), name=task_name)
    try:
        while True:
            await request.app.event("my.custom.event")
            await ws.send("A message")
    finally:
        # When the handler ends, stop the receiver as well
        await request.app.cancel_task(task_name)
        request.app.purge_tasks()
```

> [!NOTE]
> **Different from Sanic**
> When the client closes the WebSocket, the end reaches the task that waits in `ws.recv()`, here `receiver`. The handler above learns of it at its next `ws.send()`. If it sends nothing, it is cancelled 10 seconds after the task has ended; [`WEBSOCKET_HANDLER_GRACE`](../running/configuration.md) is this time. Sanic cancels the handler at the close.

<!-- from: guide/content/en/guide/basics/tasks.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
