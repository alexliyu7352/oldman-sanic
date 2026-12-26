# Health monitor

A worker whose event loop is blocked answers no requests. The [worker manager](../running/manager.md) notices this and replaces the worker, if you set how long that may last:

```python
app.config.WORKER_HEALTH_TIMEOUT = 30
```

Every worker reports from its event loop. Code that does not give control back, such as a long computation or a library that waits without `await`, stops the reports. After `WORKER_HEALTH_TIMEOUT` seconds the manager

1. writes to the log which worker is silent, and has the worker write the line of code that it is at,
2. ends the worker at once, with the requests that it has, and
3. starts a new one.

The other workers go on meanwhile. The time has to be longer than the longest computation that is normal for your application. There is no monitor with `single_process=True`, as there is no manager.

This is a function of the server and needs no extension.

## Diagnostics endpoint

The extension adds an address that shows the [state of the workers](../running/manager.md#worker-state):

```python
app.config.HEALTH = True
app.config.HEALTH_ENDPOINT = True
```

```
$ curl http://localhost:8000/__health__
{
  "Sanic-Main": {"pid": 99997},
  "Sanic-Server-0-0": {
    "server": true,
    "state": "ACKED",
    "pid": 99999,
    "start_at": "2026-12-26T12:08:35.867218+00:00",
    "starts": 1,
    "serving": true
  }
}
```

> [!CAUTION]
> Everybody can read this address. In production, restrict the access to it in your proxy, or leave it off.

| Key | Type | Default | Description |
|---|---|---|---|
| `HEALTH` | `bool` | `False` | Whether to use the extension |
| `HEALTH_ENDPOINT` | `bool` | `False` | Whether there is the diagnostics endpoint |
| `HEALTH_URL_PREFIX` | `str` | `"/__health__"` | The first part of its address |
| `HEALTH_URI_TO_INFO` | `str` | `""` | The rest of its address |

## Settings of Sanic Extensions

With `HEALTH = True` workers are monitored too, unless `WORKER_HEALTH_TIMEOUT` is set or `HEALTH_MONITOR` is `False`. These settings are for programs that were written for Sanic Extensions. They are deprecated, and the server says so at the start.

| Key | Default | Use instead |
|---|---|---|
| `HEALTH_MAX_MISSES` | `3` | `WORKER_HEALTH_TIMEOUT`, which is the product of the two: 30 seconds |
| `HEALTH_MISSED_THRESHHOLD` | `10` | |
| `HEALTH_REPORT_INTERVAL` | `5` | Nothing: it has no effect |

> [!NOTE]
> **Different from Sanic**
>
> Sanic Extensions start a process of their own that watches the workers. It asks a blocked worker to stop, so that one goes on until its code is done, next to the new one. If the time was shorter than the interval between two reports, it restarted workers that were not blocked.

<!-- from: guide/content/en/plugins/sanic-ext/health-monitor.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
