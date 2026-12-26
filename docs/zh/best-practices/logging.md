# 日志

oldman-sanic 通过 [Python logging API](https://docs.python.org/3/howto/logging.html) 写入访问日志、错误日志以及它自己的消息。若要编写自己的配置，你需要一些 Python 日志的基础知识。

默认配置可以直接使用。`AutoFormatter` 会根据调试模式是否开启来格式化消息。如何固定格式，见下文。

## 快速开始

这个例子展示本地开发时的日志，使用默认配置，并处于开发模式。

```python
from sanic import Sanic
from sanic.log import logger
from sanic.response import text

app = Sanic('logging_example')

@app.route('/')
async def test(request):
    logger.info('Here is your log')
    return text('Hello World!')
```

以开发模式运行：

```sh
sanic path.to.server:app --dev
```

服务器启动时会输出类似下面的日志：

```text
Main  19:52:14 INFO: oldman-server 0.1.4: logging_example on http://127.0.0.1:8000 (debug mode, 1 worker)
Main  19:52:14 DEBUG: Creating multiprocessing context using 'spawn'
Main  19:52:14 DEBUG: Starting a process: Sanic-Server-0-0
Main  19:52:14 DEBUG: Starting a process: Sanic-Reloader-0
Srv 0 19:52:14 INFO: Starting native worker [2456266]
Srv 0 19:52:14 DEBUG: Process ack: Sanic-Server-0-0 [2456266]
Srv 0 19:52:14 INFO: The native host serves logging_example without its fast path: TOUCHUP is off (debug mode turns it off)
Srv 0 19:52:14 INFO: Worker ready [2456266]
```

请求服务器时，会多出处理函数的消息和一行访问日志：

```text
Srv 0 19:52:17 INFO: Here is your log
Srv 0 19:52:17 ACCESS: 127.0.0.1:46380 GET http://localhost:8000/ 200 12  0.5ms
```

需要注意的几点：

- **生产**模式下的默认日志级别是 `INFO`。
- **调试**模式下的默认日志级别是 `DEBUG`。
- **调试**模式下，日志行只显示时间，不显示日期和时区。
- 写入终端时，日志会带颜色。如果你在 Docker 中用 docker-compose 运行，可能需要在 `docker-compose.yml` 中设置 `tty: true` 才能看到颜色。

## 日志记录器

共有五个日志记录器，名称与 Sanic 使用的相同：

| **日志记录器名称** | **用途**                      |
|-------------------|-------------------------------|
| `sanic.root`      | 用于记录内部消息。              |
| `sanic.error`     | 用于记录错误日志。              |
| `sanic.access`    | 用于记录访问日志。              |
| `sanic.server`    | 用于记录服务器日志。            |
| `sanic.websockets`| 用于记录 WebSocket 日志。       |

如果你想自己使用这些日志记录器，可以从 `sanic.log` 导入。

```python
from sanic.log import logger, error_logger, access_logger, server_logger, websockets_logger

logger.info('This is a root logger message')
```

> [!WARNING]
> 你可以自由使用根日志记录器和错误日志记录器。但你大概不应该直接使用访问日志记录器、服务器日志记录器或 WebSocket 日志记录器。它们由框架内部使用，并已配置为以特定方式记录。若想改变这些日志记录器的记录方式，应修改日志配置。

## 默认日志配置

你没有提供自己的配置时，会使用默认的日志配置。它保存在 `sanic.log.LOGGING_CONFIG_DEFAULTS` 中。

> [!NOTE]
> **与 Sanic 不同**
> 输出流以字符串给出，因此字典可以用 `copy.deepcopy` 复制。在 Sanic 中，字典保存的是流对象本身，复制会失败。

```python
{
    'version': 1,
    'disable_existing_loggers': False,
    'loggers': {
        'sanic.root': {'level': 'INFO', 'handlers': ['console']},
        'sanic.error': {
            'level': 'INFO',
            'handlers': ['error_console'],
            'propagate': True,
            'qualname': 'sanic.error'
        },
        'sanic.access': {
            'level': 'INFO',
            'handlers': ['access_console'],
            'propagate': True,
            'qualname': 'sanic.access'
        },
        'sanic.server': {
            'level': 'INFO',
            'handlers': ['console'],
            'propagate': True,
            'qualname': 'sanic.server'
        },
        'sanic.websockets': {
            'level': 'INFO',
            'handlers': ['console'],
            'propagate': True,
            'qualname': 'sanic.websockets'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'generic',
            'stream': 'ext://sys.stdout'
        },
        'error_console': {
            'class': 'logging.StreamHandler',
            'formatter': 'generic',
            'stream': 'ext://sys.stderr'
        },
        'access_console': {
            'class': 'logging.StreamHandler',
            'formatter': 'access',
            'stream': 'ext://sys.stdout'
        }
    },
    'formatters': {
        'generic': {'class': 'sanic.logging.formatter.AutoFormatter'},
        'access': {'class': 'sanic.logging.formatter.AutoAccessFormatter'}
    }
}
```

## 修改日志记录器

要使用自己的配置，可以在创建应用时把它作为 `log_config` 传入，也可以在创建应用后调用 `logging.config.dictConfig`。之前的调用会被默认配置覆盖。

```python
app = Sanic('logging_example', log_config=LOGGING_CONFIG)

if __name__ == "__main__":
    app.run(access_log=False)
```

如果只想修改其中一部分，例如格式器，可以修改默认配置。下面的例子始终使用 `ProdFormatter`：

```python
from sanic.log import LOGGING_CONFIG_DEFAULTS

LOGGING_CONFIG_DEFAULTS['formatters']['generic']['class'] = 'sanic.logging.formatter.ProdFormatter'
LOGGING_CONFIG_DEFAULTS['formatters']['access']['class'] = 'sanic.logging.formatter.ProdAccessFormatter'

app = Sanic('logging_example', log_config=LOGGING_CONFIG_DEFAULTS)
```

> [!TIP]
> Python 的日志记录本身开销不大，但请求量高时，访问日志花费的时间会累积起来。
>
> 访问日志在生产模式下默认关闭，调试模式下默认开启；`sanic` 命令的 `--access-logs` 选项可以把它打开。如果生产环境需要访问日志，可以考虑在应用前面的代理（例如 nginx）中记录。
>
> 要在生产环境中获得最佳性能，请以 `debug` 关闭、`access_log` 关闭的方式运行：`app.run(debug=False, access_log=False)`

## 访问日志记录器的附加参数

访问日志记录器的记录带有以下附加参数。它的消息为空，因此你自己的格式字符串必须引用这些参数，例如 `%(request)s`。

| 日志上下文参数 | 参数值                                 | 数据类型 |
|---------------|---------------------------------------|----------|
| `host`        | 对端的地址与端口：`request.ip`、`request.port` | `str` |
| `request`     | `request.method + " " + request.url`  | `str`    |
| `status`      | `response.status`                     | `int`    |
| `byte`        | 响应的 `Content-Length`；流式响应为 `"chunked"` | `int` 或 `str` |
| `duration`    | 耗时，例如 `" 0.2ms"`                   | `str`    |

## 旧版日志格式

如果你偏好 Sanic 较早的日志格式，请使用 `sanic.logging.formatter.LegacyFormatter` 和 `sanic.logging.formatter.LegacyAccessFormatter` 格式器。

<!-- source: en/best-practices/logging.md @ 66eb9726 -->
<!-- from: guide/content/en/guide/best-practices/logging.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
