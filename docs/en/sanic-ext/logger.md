# Background logger

Writing log records takes time in the worker that serves the requests. With the background logger the workers put their records into a queue, and one process of its own writes them. It is off by default:

```python
app.config.LOGGING = True
```

The logging is [configured](../best-practices/logging.md) as usual. The records look the same, with the name of the worker that they come from. Handlers that write to the output or to a file work in the background, also those that rotate files. With several workers, this has only one process write to such a file. Other handlers, such as `SysLogHandler`, and handlers with a filter or a formatter that cannot be pickled, stay in the workers.

Records are written by the worker itself, as without the extension,

- if the queue is full, with a warning for the first one, and
- when the worker stops.

> [!NOTE]
> **Different from Sanic**
>
> With sanic-ext 25.12.0, the logging ended with the first record of a logger below one of these, or did not start at all with a handler for a file. The last records before the stop were lost, a full queue answered requests with 500, and the access log went to the error output.

There is no background logger with [`single_process=True`](../running/manager.md#single-process-mode). The setting has no effect there, and the server logs a warning.

| Key | Type | Default | Description |
|---|---|---|---|
| `LOGGING` | `bool` | `False` | Whether to use the extension |
| `LOGGING_QUEUE_MAX_SIZE` | `int` | `4096` | The number of records that the queue can hold |
| `LOGGERS` | `list[str]` | the loggers of the framework: `sanic.root`, `sanic.server`, `sanic.access`, `sanic.error`, `sanic.websockets` | The names of the loggers whose records are written in the background, with those of the loggers below them |

To add a logger of your own:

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

It needs handlers of its own. Records that it leaves to the root logger of Python are written in the worker.

<!-- from: guide/content/en/plugins/sanic-ext/logger.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
