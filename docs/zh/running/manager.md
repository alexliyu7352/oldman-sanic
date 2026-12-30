# 进程管理器

你不需要这一页也能运行应用。本页说明应用所属的进程，以及如何添加你自己的进程。

`sanic path.to.server:app` 会启动几个进程，即使只有一个工作进程也是如此：主进程（其中包含进程管理器），以及它启动并监管的进程。因此，开发与生产、单个工作进程与多个工作进程，都以同样的方式运行。

```mermaid
flowchart TD
    M[主进程：进程管理器] --> S1[服务进程：Sanic-Server-0-0]
    M --> S2[服务进程：Sanic-Server-1-0]
    M --> R[自动重新加载器（开启时）]
    M --> C[你自己的进程]
```

进程管理器运行两类进程：处理请求的服务进程，以及其他进程。本文中，“worker”和“工作进程”均指服务进程。

## 进程如何启动

进程用 Python 的 [spawn](https://docs.python.org/3/library/multiprocessing.html#contexts-and-start-methods) 方式启动：每个进程都是一个新的 Python，会重新导入你的应用。因此，负责启动服务的脚本必须把启动代码放在 name-main 块中，这样只有主进程会执行它。

```python
if __name__ == "__main__":
    app.run()
```

如果没有这个块，启动会以下面的消息结束：

```text
The server could not start: worker process failed.

This may have happened if you are running the server in the global scope and not inside of a `if __name__ == "__main__"` block.
```

使用 `sanic` 命令时不需要这个块。

### 启动工作进程

如果工作进程在启动时引发异常，服务会以退出码 `1` 结束。

工作进程启动后会向主进程报告。如果 30 秒内没有收到报告，主进程就结束服务。这段时间包括导入你的应用以及 `before_server_start` 监听器的运行。耗时更长的工作应放在 `after_server_start` [监听器](../basics/listeners.md) 中，它在报告之后运行。

### 工作进程确认（ack）

这个报告称为 ack，即 acknowledgement（确认）。主进程等待它的时间可以修改。数值单位是十分之一秒，所以下面的例子是一分钟：

```python
from sanic.worker.manager import WorkerManager

WorkerManager.THRESHOLD = 600
```

在应用顶层设置。主进程启动工作进程之后再改就太晚了。

### 零停机重启

重启工作进程时，先停止旧进程，再启动新进程。使用 `zero_downtime` 时，新进程先启动，等新进程[完成报告](#工作进程确认ack)后，才停止旧进程。用 `app.manager.manage()` 添加的进程不会报告，所以仍然先停止旧的。

```python
app.m.restart(zero_downtime=True)
```

如果新进程在[启动](#工作进程确认ack)的时限内没有报告，会记录一条 ERROR 日志，旧进程继续服务。之后收到报告时，旧进程随即停止。新进程挂起或启动失败时，请先解决问题，再重启一次。使用 `zero_downtime` 时，这会停止挂起的那个进程，旧进程在下一个新进程启动之前继续服务。不使用它时，两个进程会先都被停止，因为新进程可能在等待旧进程持有的东西。事件循环被阻塞的进程（卡在一个不带 `await` 且迟迟不返回的调用中）无法停止：要等该调用返回，或服务器结束，它才会结束。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，如果报告来得太晚，旧进程会永久保留：它继续用旧代码回应请求，与本次及之后重启出来的新进程并存。

### 自行结束的工作进程

没有人要求工作进程停止，它却结束了，主进程就会替换它：例如系统因内存不足把它杀掉、它自己崩溃、应用调用了 `os._exit()`，或停止信号只发给了这一个进程。新进程与旧进程同名，日志会写明旧进程如何结束：

```text
Sanic-Server-1-0 [99999] ended unexpectedly (SIGKILL): its replacement starts in 0s
```

- 第一个替代进程立即启动。如果它也结束，或在启动时失败，下一个会在 1 秒后启动，再之后是 2、4 秒，依此类推，最长间隔 30 秒。其间其他工作进程照常服务。
- 启动时挂起的替代进程（例如数据库没有回应），会在[启动](#工作进程确认ack)的时限之后被强制结束，不会执行停止时的监听器，并计为一次失败。之后每一个的时限都会延长，最多延长 30 秒。
- `app.stop(terminate=False)` 只停止调用它的那个工作进程，该进程同样会被替换。要减少工作进程，请使用 `app.m.scale()`。
- 在[单进程模式](#单进程模式)中没有可以做这件事的主进程。请让 systemd 或容器管理器重新启动服务器。

仍在运行但不再回应的工作进程，若开启了[健康监视](../sanic-ext/health-monitor.md)，也会被替换。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 不替换这类工作进程，也不记录它已经结束。服务器会少一个工作进程继续运行；如果它是唯一的一个，请求将得不到回应。

## 工作进程之间共享上下文

工作进程是独立的进程，一个进程中修改的变量，其他进程看不到。Python 提供了可供进程共享的对象，例如队列、锁和共享内存，参见 Python 文档中的 [交换对象](https://docs.python.org/3/library/multiprocessing.html#exchanging-objects-between-processes)、[同步](https://docs.python.org/3/library/multiprocessing.html#synchronization-between-processes)和[共享状态](https://docs.python.org/3/library/multiprocessing.html#sharing-state-between-processes)。`app.shared_ctx` 用来放这类对象，`app.ctx` 则用来放[其他所有内容](../basics/app.md#应用上下文)。

在主进程的 `main_process_start` 监听器中创建这类对象：

```python
from multiprocessing import Queue

@app.main_process_start
async def main_process_start(app):
    app.shared_ctx.queue = Queue()
```

之后每个工作进程都能访问它，无论应用的代码位于哪里。

```python
@app.get("/")
async def handler(request):
    request.app.shared_ctx.queue.put(1)
    ...
```

- 普通对象，例如 `int`、`dict` 或 `list`，放进去并不会被共享。每个工作进程都有自己的一份副本，并会记录一条警告。
- 这些对象在同一台机器上、同一个服务的工作进程之间共享，不能跨多台机器共享。
- `shared_ctx` 之后不能再修改。在工作进程中，`app.shared_ctx.x = ...` 会引发 `RuntimeError`。

## 访问多路复用器

在工作进程中，`app.m`（`app.multiplexer` 的简写）可访问进程管理器和其他进程。

```python
@app.get("/state")
async def state(request: Request):
    print(request.app.m.name)
    print(request.app.m.pid)
    print(request.app.m.state)
    return text("ok")
```
```text
Sanic-Server-0-0
99999
{'server': True, 'state': 'ACKED', 'pid': 99999, 'start_at': datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc), 'starts': 2, 'restart_at': datetime.datetime(2026, 12, 1, 0, 0, 12, 861332, tzinfo=datetime.timezone.utc)}
```

它还能重启工作进程、改变工作进程的数量，以及停止服务。

```python
# 重启本工作进程
app.m.restart()

# 重启指定的工作进程
app.m.restart("Sanic-Server-4-0,Sanic-Server-7-0")

# 重启所有工作进程
app.m.restart(all_workers=True)

# 从现在起运行三个工作进程
app.m.scale(3)

# 连同所有进程一起停止服务
app.m.terminate()
```

## 工作进程状态

`app.m.workers` 按进程名保存所有进程的状态。

```python
@app.get("/workers")
async def workers(request: Request):
    print(request.app.m.workers)
    return text("ok")
```
```text
{
    'Sanic-Main': {'pid': 99997},
    'Sanic-Server-0-0': {
        'server': True,
        'state': 'ACKED',
        'pid': 9999,
        'start_at': datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc),
        'starts': 2,
        'restart_at': datetime.datetime(2026, 12, 1, 0, 0, 12, 861332, tzinfo=datetime.timezone.utc)
    },
    'Sanic-Reloader-0': {
        'server': False,
        'state': 'STARTED',
        'pid': 99998,
        'start_at': datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc),
        'starts': 1
    }
}
```

状态可能是下列之一：

- `NONE`：工作进程已存在，但还没有进程
- `IDLE`：进程已存在，但尚未运行
- `STARTING`：进程正在启动
- `STARTED`：进程已启动
- `ACKED`：进程已启动并完成报告；通常只有服务进程会如此
- `JOINED`：进程已结束，主进程已记录下来
- `TERMINATED`：已通知进程结束
- `RESTARTING`：进程正在重启
- `FAILED`：进程因异常结束
- `COMPLETED`：进程已完成工作并结束

## 内置的非服务进程

内置的只有一个：[自动重新加载器](development.md#自动重新加载器)，它监视文件，文件变化时重启工作进程。

Sanic 还有第二个内置进程，即检查器（inspector）。oldman-sanic 没有这个进程；它的替代者见 [检查器](inspector.md)。

## 运行自定义进程

进程管理器还能在工作进程旁运行你自己的进程。进程就是一个函数。服务停止时，进程会收到 SIGINT，Python 会把它转成 `KeyboardInterrupt`：

```python
from time import sleep

def my_process(foo):
    try:
        while True:
            sleep(1)
    except KeyboardInterrupt:
        print("done")
```

已经自行处理 SIGINT 的程序（例如许多机器人）无需额外处理。

在 `main_process_ready` 监听器中注册这个函数。[共享对象](#工作进程之间共享上下文)要更早创建，即在 `main_process_start` 中。

```python
@app.main_process_ready
async def ready(app: Sanic, _):
#   app.manager.manage(<name>, <callable>, <kwargs>)
    app.manager.manage("MyProcess", my_process, {"foo": "bar"})
```

属于某个请求、不需要独立进程的工作，参见[后台任务](../basics/tasks.md)。

### 瞬时进程与持久进程

默认情况下进程是持久的：自动重新加载器重启工作进程时，它继续运行。瞬时进程会随工作进程一起重启。

```python
@app.main_process_ready
async def ready(app: Sanic, _):
    app.manager.manage(
        "MyProcess",
        my_process,
        {"foo": "bar"},
        transient=True,
    )
```

### 跟踪与不跟踪的进程

进程管理器记录每个进程的[状态](#工作进程状态)，进程以 `COMPLETED` 或 `FAILED` 结束后，记录仍然保留。对于只运行一次就结束的进程，传入 `tracked=False`。这样进程结束后，它会从列表中消失。

```python
@app.main_process_ready
async def ready(app: Sanic, _):
    app.manager.manage(
        "OneAndDone",
        do_once,
        {},
        tracked=False,
    )
```

### 可重新启动的自定义进程

瞬时进程随时可以按名字重新启动。持久进程若注册时带 `restartable=True`，也可以再次启动，但只能在它以 `COMPLETED` 或 `FAILED` 结束之后。进程运行期间重启会被拒绝，并在日志中记录一条错误。

```python
@app.main_process_ready
async def ready(app: Sanic, _):
    app.manager.manage(
        "OneAndDone",
        do_once,
        {},
        restartable=True,
    )
```

```python
@app.post("/again")
async def again_handler(request: Request):
    request.app.m.restart("Sanic-OneAndDone-0")
    return json({"foo": request.app.m.name})
```

### 运行时管理进程

工作进程也能通过多路复用器启动进程。参数相同。

```python
@app.post("/start")
async def start_handler(request: Request):
    request.app.m.manage(
        "MyProcess",
        my_process,
        {"foo": "bar"},
        workers=2,
    )
    return json({"foo": request.app.m.name})
```

### 不经进程管理器的进程

你自己用 `multiprocessing` 启动的进程，不在进程管理器的列表中，进程管理器也不会结束它。服务停止后，Python 会结束仍在运行的守护进程（daemon，即 `daemon=True` 的进程），并等待其他所有进程结束。若守护进程还有工作没完成，就在监听器中等它：

```python
import asyncio
from multiprocessing import Process

@app.main_process_ready
async def start_export(app: Sanic, _):
    app.ctx.export = Process(target=export, daemon=True)
    app.ctx.export.start()

@app.main_process_stop
async def wait_for_export(app: Sanic, _):
    await asyncio.to_thread(app.ctx.export.join)
```

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，以 `fork` [方式](#python-中的启动方式)启动的守护进程不会被结束：服务会等它完成工作；若工作没有终点，服务便永远不会停止。这也涉及[单进程模式](#单进程模式)，在 Python 3.14 之前的 Linux 上，`fork` 是它的默认方式。在 Alpine Linux 和 macOS 上服务没有编译好的扩展模块，这样的进程仍可能拖住停止。

## 单进程模式

使用 `--single-process` 时，服务在一个进程中运行，没有进程管理器。这时没有自动重新加载，不能添加自己的进程，也没有 `app.m`。

```sh
sanic path.to.server:app --single-process
```
```python
if __name__ == "__main__":
    app.run(single_process=True)
```
```python
if __name__ == "__main__":
    app.prepare(single_process=True)
    Sanic.serve_single()
```

## 进程管理器与 multiprocessing

进程管理器使用 Python 的 [`multiprocessing`](https://docs.python.org/3/library/multiprocessing.html) 并设置它的启动方式。你的应用不应再设置。

### Python 中的启动方式

Python 有三种启动进程的方式：`fork`、`spawn` 和 `forkserver`。`fork` 复制正在运行的进程，连同它的内存。`spawn` 启动一个新的 Python，并重新导入应用。`spawn` 是 Windows 上唯一的方式，也是 Linux 上最安全的方式，因为复制出的进程可能带着正在使用中的锁和连接。[Python 文档](https://docs.python.org/3/library/multiprocessing.html#contexts-and-start-methods)解释了它们之间的区别。

### 进程管理器的启动方式

进程管理器使用 `spawn`。若想在 Linux 或 macOS 上使用 `fork`，请在应用顶部、其他导入语句之前这样设置：

```python
from sanic import Sanic

Sanic.start_method = "fork"
```

> [!NOTE]
> **与 Sanic 不同**
> 在 `fork` 方式下，[自己的进程](#运行自定义进程)同样会收到 `KeyboardInterrupt`。在 Sanic 中它们收不到，而是由进程管理器直接终止。

### 解决 `RuntimeError`

```text
RuntimeError: Start method 'spawn' was requested, but 'fork' was already set.
```

这条消息表示程序中某处调用了 `multiprocessing.set_start_method()`。按优先顺序处理：

1. 删除该调用，让进程管理器设置启动方式。
2. 让调用请求 `spawn`：`multiprocessing.set_start_method("spawn")`。
3. 如果程序需要 `fork`，告诉进程管理器使用它：`Sanic.start_method = "fork"`。

> [!NOTE]
> 在模块顶层创建 `multiprocessing` 的对象，也可能产生同样的效果。请在监听器中创建：
>
> ```python
> # 不要放在顶层
> from multiprocessing import Queue
>
> q = Queue()
> ```
>
> ```python
> # 而是放在监听器中。所有工作进程都能通过 shared_ctx 找到这个队列。
> from multiprocessing import Queue
>
> @app.main_process_start
> async def main_process_start(app):
>     app.shared_ctx.q = Queue()
> ```

<!-- source: en/running/manager.md @ 0bff670a -->
<!-- from: guide/content/en/guide/running/manager.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
