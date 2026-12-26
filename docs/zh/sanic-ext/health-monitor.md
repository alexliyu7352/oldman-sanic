# 健康监视

事件循环被阻塞的工作进程不会响应请求。若设定了最长允许时长，[工作进程管理器](../running/manager.md)会发现这种情况，并替换该工作进程：

```python
app.config.WORKER_HEALTH_TIMEOUT = 30
```

每个工作进程都从其事件循环中汇报。长时间的计算，或不用 `await` 而等待的库，这类不把控制权交还的代码会让汇报中断。超过 `WORKER_HEALTH_TIMEOUT` 秒后，管理器会：

1. 在日志中写明哪个工作进程静止，并让该工作进程写出它所在的代码行，
2. 立即结束该工作进程，包括它手上的请求，然后
3. 启动一个新的。

其他工作进程同时照常运行。这个时间必须长于你的应用正常的最长计算时间。使用 `single_process=True` 时没有健康监视，因为那里没有管理器。

这是服务器的功能，不需要扩展。

## 诊断端点

扩展会添加一个地址，显示[工作进程的状态](../running/manager.md#工作进程状态)：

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
> 任何人都能读取该地址。在生产环境中，请在代理中限制对它的访问，或直接关闭它。

| 键 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `HEALTH` | `bool` | `False` | 是否使用该扩展 |
| `HEALTH_ENDPOINT` | `bool` | `False` | 是否提供诊断端点 |
| `HEALTH_URL_PREFIX` | `str` | `"/__health__"` | 地址的第一部分 |
| `HEALTH_URI_TO_INFO` | `str` | `""` | 地址的其余部分 |

## Sanic Extensions 的设置

设置 `HEALTH = True` 时，工作进程也会被监视，除非设置了 `WORKER_HEALTH_TIMEOUT`，或 `HEALTH_MONITOR` 为 `False`。这些设置供为 Sanic Extensions 编写的程序使用。它们已弃用，服务器启动时会说明。

| 键 | 默认值 | 改用 |
|---|---|---|
| `HEALTH_MAX_MISSES` | `3` | `WORKER_HEALTH_TIMEOUT`，即两者的乘积，30 秒 |
| `HEALTH_MISSED_THRESHHOLD` | `10` | |
| `HEALTH_REPORT_INTERVAL` | `5` | 无：没有作用 |

> [!NOTE]
> **与 Sanic 不同**
>
> Sanic Extensions 会启动一个独立进程来监视工作进程。它要求被阻塞的工作进程停止，但让它在代码执行完之前继续运行，与新的工作进程并存。若该时间短于两次汇报的间隔，它会重启并未被阻塞的工作进程。

<!-- source: en/sanic-ext/health-monitor.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/health-monitor.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
