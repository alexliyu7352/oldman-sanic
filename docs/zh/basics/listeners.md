# 监听器

监听器会在服务生命周期中的固定时刻运行你的代码：服务启动时、停止前，以及重新加载时。[信号](../advanced/signals.md)提供了更多的时机，细到单个请求。

下面三个事件**只**发生在主进程中，每次启动服务时各发生一次。

- `main_process_start`：工作进程创建之前
- `main_process_ready`：[进程管理器](../running/manager.md)设置完成、可以通过 `app.manager` 使用时
- `main_process_stop`：所有工作进程都结束之后

另外四个事件在服务进程启动或停止时发生，每个工作进程各发生一次。

- `before_server_start`
- `after_server_start`
- `before_server_stop`
- `after_server_stop`

开启自动重新加载时，还有四个事件。前两个发生在监视文件的进程中，各一次。另外两个在每次重新加载前后发生。

- `reload_process_start`
- `reload_process_stop`
- `before_reload_trigger`
- `after_reload_trigger`：它的监听器还会收到一组已改变的文件，即 `async def changed(app, changed)`

工作进程的生命周期如下图所示：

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
    Listener->>Handler: 调用事件处理函数
end
Process->>Worker: 运行工作进程
loop 逐个启动工作进程
    loop
        Worker->>Listener: @app.before_server_start
        Listener->>Handler: 调用事件处理函数
    end
    Note over Worker: 服务状态：已启动
    loop
        Worker->>Listener: @app.after_server_start
        Listener->>Handler: 调用事件处理函数
    end
    Note over Worker: 服务状态：就绪
end
Process->>Worker: 优雅停止
loop 逐个停止工作进程
    loop
        Worker->>Listener: @app.before_server_stop
        Listener->>Handler: 调用事件处理函数
    end
    Note over Worker: 服务状态：已停止
    loop
        Worker->>Listener: @app.after_server_stop
        Listener->>Handler: 调用事件处理函数
    end
    Note over Worker: 服务状态：已关闭
end
loop
    Process->>Listener: @app.main_process_stop
    Listener->>Handler: 调用事件处理函数
end
Note over Process: 退出
```

重新加载器是与工作进程并列的独立进程。看下面的例子：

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

开启自动重新加载时，`reload_start` 在重新加载器进程启动时调用一次，`main_start` 在主进程启动时调用一次。`before_start` 在每个工作进程启动时调用，之后每次保存文件、工作进程重启时都会再次调用。

## 注册监听器

监听器会收到正在运行的 `Sanic` 实例。

```python
async def setup_db(app):
    app.ctx.db = await db_setup()

app.register_listener(setup_db, "before_server_start")
```

用装饰器的写法相同：

```python
@app.listener("before_server_start")
async def setup_db(app):
    app.ctx.db = await db_setup()
```

带第二个参数的监听器还会收到事件循环。这种写法已弃用，启动时会记录一条警告。请改为在监听器中调用 `asyncio.get_running_loop()`。

```python
@app.listener("before_server_start")
async def setup_db(app, loop):
    app.ctx.db = await db_setup()
```

每个事件都有对应的装饰器，编辑器可以自动补全。

```python
@app.before_server_start
async def setup_db(app):
    app.ctx.db = await db_setup()
```

## 执行顺序

启动时，监听器按声明的顺序执行；停止时，则按相反的顺序执行。

| 事件                  | 阶段     | 顺序     |
|-----------------------|----------|----------|
| `main_process_start`  | 主进程启动 | 按声明顺序 |
| `before_server_start` | 工作进程启动 | 按声明顺序 |
| `after_server_start`  | 工作进程启动 | 按声明顺序 |
| `before_server_stop`  | 工作进程停止 | 逆序 |
| `after_server_stop`   | 工作进程停止 | 逆序 |
| `main_process_stop`   | 主进程停止 | 逆序 |

下面的监听器在两个工作进程中运行，输出如下。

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

每个工作进程都是独立的进程，因此两个进程的输出行可能交错。在同一个工作进程内，顺序总是相同的。

> [!TIP]
> 如果第一个 `before_server_start` 监听器打开了数据库连接，而第一个 `after_server_stop` 监听器将它关闭，那么在启动和停止时，之后声明的所有监听器都可以使用这个连接。

### 优先级

`priority` 参数会改变顺序，默认值为 `0`。规则依次为：

1. 优先级高的在前
2. 应用的监听器排在蓝图的监听器之前
3. 按注册的顺序

例如，下面的程序会输出：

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

## 监听器失败时

服务的监听器成对运行。如果某个 `before_server_start` 监听器引发异常，服务不会启动，但 `after_server_stop` 监听器仍会运行。如果某个 `after_server_start` 监听器引发异常，服务会照常停止，即运行 `before_server_stop` 和 `after_server_stop` 监听器。如果某个停止事件的监听器引发异常，该事件的其他监听器仍会运行，停止的后续步骤也照常进行（oldman-server 0.2.4 及以上版本）；每个异常都会记录到日志，最后再引发第一个异常。因此，启动时打开的资源，停止时总能可靠地关闭。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 在启动失败后不运行任何停止监听器。停止监听器失败时，Sanic 会跳过该事件剩下的监听器；`before_server_stop` 监听器失败后，还会跳过 `after_server_stop` 的监听器。它还按声明顺序而不是逆序运行 `main_process_stop` 监听器。

## ASGI

oldman-sanic 不在 uvicorn 或 hypercorn 等 ASGI 服务器下运行，因此 Sanic 为这些服务器设定的监听器特殊规则不适用。应用通过 `sanic` 命令或 `app.run()` 启动，上面列出的所有事件都会发生。

<!-- source: en/basics/listeners.md @ 8512f9c5 -->
<!-- from: guide/content/en/guide/basics/listeners.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
