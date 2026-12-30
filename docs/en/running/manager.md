# Worker manager

You do not need this page to run an application. It explains the processes that belong to one, and how to add your own.

`sanic path.to.server:app` starts several processes, also with a single worker: the main process, which contains the worker manager, and the processes that it starts and supervises. Development and production, one worker and many, therefore work in the same way.

```mermaid
flowchart TD
    M[Main process: worker manager] --> S1[Server process: Sanic-Server-0-0]
    M --> S2[Server process: Sanic-Server-1-0]
    M --> R[Reloader, if switched on]
    M --> C[Processes of your own]
```

The manager runs two kinds of processes: server processes, which answer requests, and others. In this documentation, "worker" and "worker process" mean a server process.

## How processes are started

Processes are started with Python's method [spawn](https://docs.python.org/3/library/multiprocessing.html#contexts-and-start-methods): each one is a new Python that imports your application again. A script that starts the server itself therefore has to do so inside of a name-main block, so that only the main process does it.

```python
if __name__ == "__main__":
    app.run()
```

Without the block, the start ends with this message:

```text
The server could not start: worker process failed.

This may have happened if you are running the server in the global scope and not inside of a `if __name__ == "__main__"` block.
```

With the `sanic` command, no block is needed.

### Starting a worker

If a worker raises an exception while it starts, the server ends with the exit code `1`.

A worker that starts reports to the main process. If the report does not come within 30 seconds, the main process ends the server. The time covers the import of your application and its `before_server_start` listeners. Work that takes longer belongs in an `after_server_start` [listener](../basics/listeners.md), which runs after the report.

### Worker ack

This report is called ack, for acknowledgement. The time that the main process waits for it can be changed. The value is in tenths of a second, so this is one minute:

```python
from sanic.worker.manager import WorkerManager

WorkerManager.THRESHOLD = 600
```

Set it at the top level of your application. Once the main process has started its workers, it is too late.

### Zero downtime restarts

When a worker is restarted, its process is stopped first and a new one is started after it. With `zero_downtime`, the new process starts first. The old one is stopped when the new one has [reported](#worker-ack). A process that you have added with `app.manager.manage()` does not report, so it is still stopped first.

```python
app.m.restart(zero_downtime=True)
```

If the new process does not report within the time for a [start](#worker-ack), an ERROR says so and the old one goes on serving. It is stopped if the report comes later. If the new process hangs or has failed, solve the problem and restart again. With `zero_downtime` this stops the process that hangs, and the old one serves until the next one has started. Without it, both are stopped first; the new process may be waiting for something that the old one holds. A process that blocks its event loop, in a call without `await` that does not return, cannot stop: it ends when that call returns, or with the server.

> [!NOTE]
> **Different from Sanic**
> In Sanic, the old process stays for good if the report comes too late: it goes on answering, with the old code, beside the new processes of this and of later restarts.

### Workers that end by themselves

The main process replaces a worker that ends without having been told to: the system has killed it for lack of memory, it has crashed, the application has called `os._exit()`, or a stop signal was sent to this one process. The new worker has the same name, and the log says how the old one ended:

```text
Sanic-Server-1-0 [99999] ended unexpectedly (SIGKILL): its replacement starts in 0s
```

- The first replacement starts at once. If it ends too, or fails as it starts, the next one follows after 1 second, then after 2, 4 and so on up to 30 seconds. The other workers go on serving meanwhile.
- A replacement that hangs as it starts, for example because a database does not answer, is killed after the time for a [start](#worker-ack), without running its listeners for the stop, and counts as one that has failed. Each further one is given more time, up to 30 seconds more.
- `app.stop(terminate=False)` stops only the worker that calls it. That worker is replaced too. To run fewer workers, use `app.m.scale()`.
- In [single process mode](#single-process-mode) there is no main process that could do this. Let systemd or your container manager start the server again.

A worker that still runs but no longer answers is replaced if you switch on the [health monitor](../sanic-ext/health-monitor.md).

> [!NOTE]
> **Different from Sanic**
> Sanic does not replace such a worker and does not log that it has ended. The server goes on with one worker less. If it was the only one, requests get no answer.

## Using shared context between worker processes

Workers are separate processes, and a change of a variable in one is not seen in the others. Python has objects that processes can share, such as queues, locks and shared memory: see [exchanging objects](https://docs.python.org/3/library/multiprocessing.html#exchanging-objects-between-processes), [synchronization](https://docs.python.org/3/library/multiprocessing.html#synchronization-between-processes) and [sharing state](https://docs.python.org/3/library/multiprocessing.html#sharing-state-between-processes) in its documentation. `app.shared_ctx` is the place to put them, as `app.ctx` is for [everything else](../basics/app.md#application-context).

Create such an object in the main process, in a `main_process_start` listener:

```python
from multiprocessing import Queue

@app.main_process_start
async def main_process_start(app):
    app.shared_ctx.queue = Queue()
```

It is then available in every worker, wherever the application is.

```python
@app.get("/")
async def handler(request):
    request.app.shared_ctx.queue.put(1)
    ...
```

- An ordinary object, such as an `int`, a `dict` or a `list`, is not shared by being put there. Each worker has a copy of its own, and a warning is logged.
- The objects are shared by the workers of one server on one machine, not by several machines.
- `shared_ctx` cannot be changed later. In a worker, `app.shared_ctx.x = ...` raises a `RuntimeError`.

## Access to the multiplexer

In a worker, `app.m` (the short form of `app.multiplexer`) gives access to the manager and to the other processes.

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

It also restarts workers, changes their number, and stops the server.

```python
# restart this worker
app.m.restart()

# restart certain workers
app.m.restart("Sanic-Server-4-0,Sanic-Server-7-0")

# restart all workers
app.m.restart(all_workers=True)

# run three workers from now on
app.m.scale(3)

# stop the server with all its processes
app.m.terminate()
```

## Worker state

`app.m.workers` has the state of all processes, by their names.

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

The possible states are:

- `NONE`: the worker exists, but has no process yet
- `IDLE`: the process exists, but does not run yet
- `STARTING`: the process starts
- `STARTED`: the process has started
- `ACKED`: the process has started and reported; usually only server processes do
- `JOINED`: the process has ended, and the main process has taken note of it
- `TERMINATED`: the process was told to end
- `RESTARTING`: the process is being restarted
- `FAILED`: the process ended with an exception
- `COMPLETED`: the process has done its work and ended

## Built-in non-server processes

One is built in: the [automatic reloader](development.md#automatic-reloader), which watches the files and restarts the workers when one changes.

Sanic has a second one, the inspector. oldman-sanic does not; see [Inspector](inspector.md) for what takes its place.

## Running custom processes

The manager can run a process of your own beside the workers. It is a function. When the server stops, the process gets SIGINT, which Python turns into a `KeyboardInterrupt`:

```python
from time import sleep

def my_process(foo):
    try:
        while True:
            sleep(1)
    except KeyboardInterrupt:
        print("done")
```

A program that already handles SIGINT, such as many bots, needs nothing more.

Register the function in a `main_process_ready` listener. [Shared objects](#using-shared-context-between-worker-processes) are created earlier, in `main_process_start`.

```python
@app.main_process_ready
async def ready(app: Sanic, _):
#   app.manager.manage(<name>, <callable>, <kwargs>)
    app.manager.manage("MyProcess", my_process, {"foo": "bar"})
```

For work that belongs to a request and needs no process of its own, see [Background tasks](../basics/tasks.md).

### Transient v. durable processes

By default a process is durable: it goes on when the automatic reloader restarts the workers. A transient process is restarted with them.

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

### Tracked v. untracked processes

The manager keeps the [state](#worker-state) of each process, also after it has ended as `COMPLETED` or `FAILED`. For a process that does something once and ends, pass `tracked=False`. It then disappears from the list when it has ended.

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

### Restartable custom processes

A transient process can be restarted by its name at any time. A durable one can be started again if it was registered with `restartable=True`, but only after it has ended, as `COMPLETED` or `FAILED`. While it runs, the restart is refused with an error in the log.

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

### On the fly process management

A worker can start a process as well, through the multiplexer. The arguments are the same.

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

### Processes without the manager

A process that you start with `multiprocessing` yourself is not in the manager's list, and the manager does not end it. Python does so when the server has stopped: it ends the daemon processes (`daemon=True`) that still run, and waits for all others. If a daemon process has work to finish, wait for it in a listener:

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
> **Different from Sanic**
> In Sanic, a daemon process with the [start method](#start-methods-in-python) `fork` is not ended. The server waits until its work is done, and never stops if the work has no end. This also concerns [single process mode](#single-process-mode), where `fork` is the default on Linux before Python 3.14. On Alpine Linux and macOS, where the server has no compiled extension, such a process can still hold up the stop.

## Single process mode

With `--single-process` the server runs in one process, without the manager. Automatic reload, processes of your own and `app.m` do not exist then.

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

## The manager and multiprocessing

The manager uses Python's [`multiprocessing`](https://docs.python.org/3/library/multiprocessing.html) and sets its start method. Your application should not set it too.

### Start methods in Python

Python can start a process in three ways: `fork`, `spawn` and `forkserver`. `fork` copies the running process with its memory. `spawn` starts a new Python, which imports the application again. `spawn` is the only one on Windows and the safest one on Linux, because a copy can contain locks and connections that were in use. The [Python documentation](https://docs.python.org/3/library/multiprocessing.html#contexts-and-start-methods) explains the differences.

### The manager's start method

The manager uses `spawn`. To use `fork` on Linux or macOS, set it at the top of your application, before other imports:

```python
from sanic import Sanic

Sanic.start_method = "fork"
```

> [!NOTE]
> **Different from Sanic**
> [Processes of your own](#running-custom-processes) get the `KeyboardInterrupt` with `fork` too. In Sanic they do not get it, and the manager kills them.

### Overcoming a `RuntimeError`

```text
RuntimeError: Start method 'spawn' was requested, but 'fork' was already set.
```

This message means that something in your program has called `multiprocessing.set_start_method()`. In the order of preference:

1. Remove that call, and let the manager set the method.
2. Make the call ask for `spawn`: `multiprocessing.set_start_method("spawn")`.
3. If the program needs `fork`, tell the manager to use it: `Sanic.start_method = "fork"`.

> [!NOTE]
> Creating objects of `multiprocessing` at the top level of a module can have the same effect. Create them in a listener:
>
> ```python
> # Not at the top level
> from multiprocessing import Queue
>
> q = Queue()
> ```
>
> ```python
> # But in a listener. All workers find the queue in shared_ctx.
> from multiprocessing import Queue
>
> @app.main_process_start
> async def main_process_start(app):
>     app.shared_ctx.q = Queue()
> ```

<!-- from: guide/content/en/guide/running/manager.md, Sanic 25.12.1; verified with oldman-sanic 0.2.4 -->
