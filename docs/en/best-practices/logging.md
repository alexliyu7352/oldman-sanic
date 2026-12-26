# Logging

oldman-sanic writes an access log, an error log and messages of its own through the [Python logging API](https://docs.python.org/3/howto/logging.html). To write a configuration of your own you need some basic knowledge of Python logging.

The defaults are usable as they are. An `AutoFormatter` formats the messages according to whether debug mode is on. How to fix the format is shown below.

## Quick Start

This example shows the log in local development, with the default configuration and in development mode.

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

Run it in development mode:

```sh
sanic path.to.server:app --dev
```

The server logs messages like these while it starts:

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

A request to the server adds the message of the handler and a line of the access log:

```text
Srv 0 19:52:17 INFO: Here is your log
Srv 0 19:52:17 ACCESS: 127.0.0.1:46380 GET http://localhost:8000/ 200 12  0.5ms
```

Some important points to note:

- The default log level in **production** mode is `INFO`.
- The default log level in **debug** mode is `DEBUG`.
- In **debug** mode, log lines carry the time only, without the date and the time zone.
- The logs are colored when they are written to a terminal. If you are running in Docker with docker-compose, you may need to set `tty: true` in your `docker-compose.yml` file to see the colors.

## Sanic's loggers

There are five loggers, with the names that Sanic uses:

| **Logger Name**   | **Use Case**                  |
|-------------------|-------------------------------|
| `sanic.root`      | Used to log internal messages. |
| `sanic.error`     | Used to log error logs.       |
| `sanic.access`    | Used to log access logs.      |
| `sanic.server`    | Used to log server logs.      |
| `sanic.websockets`| Used to log websocket logs.   |

If you want to use these loggers yourself, you can import them from `sanic.log`.

```python
from sanic.log import logger, error_logger, access_logger, server_logger, websockets_logger

logger.info('This is a root logger message')
```

> [!WARNING]
> Feel free to use the root logger and the error logger yourself. But, you probably don't want to use the access logger, server logger, or websockets logger directly. These are used internally by the framework and are configured to log in a specific way. If you want to change the way these loggers log, you should change the logging configuration.

## Default logging configuration

A default logging configuration is used when you do not provide your own. It is stored in `sanic.log.LOGGING_CONFIG_DEFAULTS`.

> [!NOTE]
> **Different from Sanic**
> The streams are given as strings, so the dictionary can be copied with `copy.deepcopy`. In Sanic it holds the stream objects themselves, and copying it fails.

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

## Changing Sanic loggers

To use your own configuration, pass it as `log_config` when you create the application, or call `logging.config.dictConfig` after you have created it. A call made before is overwritten by the defaults.

```python
app = Sanic('logging_example', log_config=LOGGING_CONFIG)

if __name__ == "__main__":
    app.run(access_log=False)
```

To change only a part, such as the formatter, modify the default configuration. This example uses the `ProdFormatter` at all times:

```python
from sanic.log import LOGGING_CONFIG_DEFAULTS

LOGGING_CONFIG_DEFAULTS['formatters']['generic']['class'] = 'sanic.logging.formatter.ProdFormatter'
LOGGING_CONFIG_DEFAULTS['formatters']['access']['class'] = 'sanic.logging.formatter.ProdAccessFormatter'

app = Sanic('logging_example', log_config=LOGGING_CONFIG_DEFAULTS)
```

> [!TIP]
> Logging in Python is relatively cheap, but with a high number of requests the time spent on the access log adds up.
>
> The access log is off by default in production mode and on in debug mode; the `--access-logs` option of the `sanic` command switches it on. If you need an access log in production, consider writing it in a proxy, such as nginx, in front of the application.
>
> For the best performance in production, run with `debug` and `access_log` disabled: `app.run(debug=False, access_log=False)`

## Access logger additional parameters

A record of the access logger has these additional parameters. Its message is empty, so a format string of your own has to name them, for example `%(request)s`.

| Log Context Parameter | Parameter Value                       | Datatype |
|-----------------------|---------------------------------------|----------|
| `host`                | address and port of the peer: `request.ip`, `request.port` | `str` |
| `request`             | `request.method + " " + request.url`  | `str`    |
| `status`              | `response.status`                     | `int`    |
| `byte`                | `Content-Length` of the response; `"chunked"` for a streamed response | `int` or `str` |
| `duration`            | the time taken, such as `" 0.2ms"`     | `str`    |

## Legacy logging

If you prefer the older log format of Sanic, use the `sanic.logging.formatter.LegacyFormatter` and `sanic.logging.formatter.LegacyAccessFormatter` formatters.

<!-- from: guide/content/en/guide/best-practices/logging.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
