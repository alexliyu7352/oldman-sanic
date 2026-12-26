# 后台日志

工作进程写入日志记录会耗费处理请求的时间。使用后台日志时，工作进程把记录放入队列，由另一个独立进程写出。默认关闭：

```python
app.config.LOGGING = True
```

日志[照常配置](../best-practices/logging.md)。记录的样子不变，并带有产生它的工作进程的名称。写入输出或文件的处理器都在后台运行，包括会轮转文件的处理器。有多个工作进程时，只由一个进程写入这类文件。其他处理器（如 `SysLogHandler`），以及带有无法 pickle 的过滤器或格式化器的处理器，仍留在工作进程中。

记录由工作进程自己写出，与没有该扩展时相同，发生在以下情况：

- 队列已满时（第一条会给出警告），
- 工作进程停止时。

> [!NOTE]
> **与 Sanic 不同**
>
> 在 sanic-ext 25.12.0 中，日志会在某个位于上述日志记录器之下的记录器的第一条记录后结束，或者使用文件处理器时根本不启动。停止前的最后几条记录会丢失，队列满时请求得到 500 响应，访问日志则输出到错误输出。

使用 [`single_process=True`](../running/manager.md#单进程模式) 时没有后台日志。在那种模式下，这个设置无效，服务器会记录一条警告。

| 键 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `LOGGING` | `bool` | `False` | 是否使用该扩展 |
| `LOGGING_QUEUE_MAX_SIZE` | `int` | `4096` | 队列可容纳的记录数 |
| `LOGGERS` | `list[str]` | 框架的日志记录器：`sanic.root`、`sanic.server`、`sanic.access`、`sanic.error`、`sanic.websockets` | 在后台写入记录的日志记录器名称，包括它们之下的记录器 |

要添加自己的日志记录器：

```python
app.config.LOGGERS = [
    "sanic.root",
    "sanic.server",
    "sanic.access",
    "sanic.error",
    "sanic.websockets",
    "shop",
]
```

它需要自己的处理器。交给 Python 根日志记录器处理的记录，仍在工作进程中写出。

<!-- source: en/sanic-ext/logger.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/logger.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
