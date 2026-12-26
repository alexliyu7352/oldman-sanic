# 后台任务

## 创建任务

在 async Python 中，[任务](https://docs.python.org/3/library/asyncio-task.html#asyncio.create_task)常常很有用。`app.add_task` 方法会向**正在运行的**事件循环添加一个任务。它与 `asyncio.create_task` 相似。若要在应用运行之前添加任务，参见下一节。

```python
async def notify_server_started_after_five_seconds():
    await asyncio.sleep(5)
    print('Server successfully started!')

app.add_task(notify_server_started_after_five_seconds())
```

如果传入一个接受参数的函数（不调用它），应用会被传给它。

```python
async def auto_inject(app):
    await asyncio.sleep(5)
    print(app.name)

app.add_task(auto_inject)
```

也可以显式传入 `app` 参数。

```python
async def explicit_inject(app):
    await asyncio.sleep(5)
    print(app.name)

app.add_task(explicit_inject(app))
```

在运行中的应用里，`add_task` 会返回所创建的 `asyncio.Task` 对象，因此你之后可以等待它，或检查它的结果。
```python
task = app.add_task(some_coroutine())
# 稍后……
result = await task
```

服务停止时，仍在运行的任务会被取消。服务会等待它们结束（包括执行其中的 `finally` 代码块），然后才运行 `after_server_stop` 监听器。等待的时间最长为 `GRACEFUL_SHUTDOWN_TIMEOUT` 秒。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 在服务停止时不会取消没有名称的任务，因此它们的清理代码不会运行到底。

## 在 `app.run` 之前添加任务

后台任务可以在应用运行之前添加，即在 `app.run` 之前。这种情况下，建议传入函数本身，而不是协程对象（即调用 `async` 函数所得到的对象）。协程对象会在**每个工作进程**中各自创建。以这种方式添加的任务，会在每个工作进程启动时开始运行，因此它们在每个工作进程中都会运行，而不是在主进程中运行。

若要在主进程中执行工作，可以考虑把工作放到 [`@app.main_process_start`](listeners.md) 中。在这项工作完成之前，工作进程不会启动。

在 `app.run` 之前添加任务的示例：

```python
async def slow_work():
   ...

async def even_slower(num):
   ...

app = Sanic(...)
app.add_task(slow_work) # 传入函数本身，而不是协程对象……
app.add_task(even_slower(10)) # ……或者调用函数，传入协程。
app.run(...)
```

## 命名任务

创建任务时，可以为它指定 `name`，应用会用这个名字追踪该任务。

```python
app.add_task(slow_work, name="slow_task")
```

之后可以在应用的任何地方，用 `get_task` 取回这个任务实例。

```python
task = app.get_task("slow_task")
```

如果需要取消该任务，可以用 `cancel_task`。务必对它使用 `await`。

```python
await app.cancel_task("slow_task")
```

遍历 `app.tasks` 属性可以得到应用的任务，其中也包括没有名称的任务。为避免已取消的任务不断累积，可以调用 `app.purge_tasks`，它会删除已完成和已取消的任务。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，`app.tasks` 只包含命名任务。

```python
app.purge_tasks()
```

这种模式对 WebSocket 尤其有用：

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
        # 处理函数结束时，也要停止接收任务
        await request.app.cancel_task(task_name)
        request.app.purge_tasks()
```

> [!NOTE]
> **与 Sanic 不同**
> 客户端关闭 WebSocket 时，结束信号会到达正在 `ws.recv()` 中等待的任务，也就是这里的 `receiver`。上面的处理函数要到下一次调用 `ws.send()` 时才会察觉。如果它不再发送，那么在这个任务结束后 10 秒，处理函数会被取消；[`WEBSOCKET_HANDLER_GRACE`](../running/configuration.md) 就是这段时间。Sanic 则会在关闭时取消处理函数。

<!-- source: en/basics/tasks.md @ 13e4319e -->
<!-- from: guide/content/en/guide/basics/tasks.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
