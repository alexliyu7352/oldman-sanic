# 配置

## 基础

设置保存在应用的 `config` 属性中。可以像属性一样读取和修改，也可以像字典一样操作。

```python
app = Sanic("myapp")
app.config.DB_NAME = "appdb"
app.config["DB_USER"] = "appuser"
```

`update()` 的用法与字典相同。

```python
db_settings = {
    'DB_HOST': 'localhost',
    'DB_NAME': 'appdb',
    'DB_USER': 'appuser'
}
app.config.update(db_settings)
```

> [!NOTE]
> 设置的名称要用大写字母书写。有几种加载方式会忽略其他所有设置。

## 加载

### 环境变量

名称以 `SANIC_` 开头的环境变量会成为一个设置。例如，`SANIC_REQUEST_TIMEOUT` 设置的是 `REQUEST_TIMEOUT`。

```bash
$ export SANIC_REQUEST_TIMEOUT=10
```
```python
>>> print(app.config.REQUEST_TIMEOUT)
10
```

前缀可以改。

```bash
$ export MYAPP_REQUEST_TIMEOUT=10
```
```python
>>> app = Sanic(__name__, env_prefix='MYAPP_')
>>> print(app.config.REQUEST_TIMEOUT)
10
```

前缀为空时，关闭这种加载。

```python
app = Sanic(__name__, env_prefix="")
```

### 使用 `app.update_config`

`app.update_config()` 可以从文件、字典、类或其他对象读取设置。

#### 从文件加载

文件是 Python 代码：

```python
# my_config.py
A = 1
B = 2
```

传入文件的路径：

```python
>>> app.update_config("/path/to/my_config.py")
>>> print(app.config.A)
1
```

路径中可以含有环境变量。

```bash
$ export my_path="/path/to"
```
```python
app.update_config("${my_path}/my_config.py")
```

> [!NOTE]
> 写法是 `${environment_variable}`。不带花括号的 `$environment_variable` 不会被替换。

#### 从字典加载

```python
app.update_config({"A": 1, "B": 2})
```

#### 从类或对象加载

```python
class MyConfig:
    A = 1
    B = 2

app.update_config(MyConfig)
```

实例也可以。

```python
app.update_config(MyConfig())
```

### 类型转换

如果环境变量的值看起来是下列类型之一，就会被转换：

- `int`
- `float`
- `bool`

对于 `bool`，下列值会被识别（大小写均可）：

- **`True`**：`y`、`yes`、`yep`、`yup`、`t`、`true`、`on`、`enable`、`enabled`、`1`
- **`False`**：`n`、`no`、`f`、`nope`、`false`、`off`、`disable`、`disabled`、`0`

其他值仍是 `str`。

对于其他类型，传入转换器：它是返回转换结果的可调用对象；如果值不属于它处理的范围，就引发 `ValueError`。

```python
app = Sanic(..., config=Config(converters=[UUID]))
```

#### 高级类型转换器

`DetailedConverter` 的子类还会收到变量名与默认设置。它可以把值转换成默认值的类型，也可以根据变量名检查值。

```python
from sanic.config import DetailedConverter

class DefaultsTypeCastingConverter(DetailedConverter):
    def __call__(self, full_key: str, config_key: str, value: str, defaults: dict):
        try:
            if config_key in defaults:
                return type(defaults[config_key])(value)
        except (ValueError, TypeError) as e:
            raise TypeError(f"Configuration environment variable '{full_key}' type mismatch: expected"
                            f" {type(defaults[config_key]).__name__}, got {type(value).__name__}") from e

app = Sanic(..., config=Config(converters=[DefaultsTypeCastingConverter()]))
```

`DetailedConverter.__call__` 方法接收四个参数：

- `full_key`：变量的名称，例如 `"SANIC_DATABASE_URL"`
- `config_key`：去掉前缀后的名称，例如 `"DATABASE_URL"`
- `value`：变量的文本
- `defaults`：默认设置

```python
class ValidationConverter(DetailedConverter):
    def __call__(self, full_key: str, config_key: str, value: str, defaults: dict):
        if config_key.endswith('_PORT'):
            port = int(value)
            if not 1 <= port <= 65535:
                raise ValueError(f"Invalid port: {port}")
            return port
        raise ValueError  # 交给其他转换器处理
```

## 内置设置

| 设置 | 默认值 | 说明 |
|---|---|---|
| `ACCESS_LOG` | `False` | 记录每个请求。调试模式下开启 |
| `AUTO_EXTEND` | `True` | 安装了 [Sanic Extensions](../sanic-ext/getting-started.md) 时加载它 |
| `AUTO_RELOAD` | `False` | 文件变化时重新启动应用 |
| `EVENT_AUTOREGISTER` | `False` | `app.event()` 遇到不存在的信号时创建它，而不是引发异常 |
| `FALLBACK_ERROR_FORMAT` | `"auto"` | [错误页面的格式](../best-practices/exceptions.md)：`"auto"`、`"html"`、`"text"` 或 `"json"` |
| `FORM_KEEP_BLANK_VALUES` | `False` | `request.form` 也包含表单中的空字段，参见[表单](../basics/request.md#表单) |
| `FORWARDED_FOR_HEADER` | `"X-Forwarded-For"` | 标头的名称，其中是客户端与代理的地址 |
| `FORWARDED_SECRET` | `None` | 标识可以信任的代理；参见[代理标头](../advanced/proxy-headers.md) |
| `GRACEFUL_SHUTDOWN_TIMEOUT` | `15.0` | 服务器停止时，进行中的请求最多可以用的时间，单位为秒 |
| `GRACEFUL_TCP_CLOSE_TIMEOUT` | `5.0` | 与 `KEEP_ALIVE_TIMEOUT` 相加后，表示客户端在连接关闭前最多可以多久收不到任何响应数据，单位为秒 |
| `HTTP_AUTO_HEAD` | `True` | 每个带 `GET` 的路由也响应 `HEAD` |
| `HTTP_AUTO_OPTIONS` | `True` | 每个路径都以它允许的方法响应 `OPTIONS` |
| `KEEP_ALIVE` | `True` | 响应之后保持连接打开 |
| `KEEP_ALIVE_TIMEOUT` | `120` | 连接等待下一个请求的最长时间，单位为秒 |
| `NOISY_EXCEPTIONS` | `False` | 记录所有异常，包括平时[不记录的](../best-practices/exceptions.md)异常 |
| `NO_COLOR` | `False` | 日志不使用颜色 |
| `PROXIES_COUNT` | `None` | 应用前面的代理数量；参见[代理标头](../advanced/proxy-headers.md) |
| `REAL_IP_HEADER` | `None` | 标头的名称，其中是客户端的地址，例如 `"X-Real-IP"` |
| `REQUEST_BUFFER_SIZE` | `65536` | 在处理函数读取之前，保留的请求正文的大小，单位为字节 |
| `REQUEST_ID_HEADER` | `"X-Request-ID"` | 标头的名称，其中是请求的 ID |
| `REQUEST_MAX_HEADER_SIZE` | `8192` | 请求标头的最大大小，单位为字节 |
| `REQUEST_MAX_SIZE` | `100000000` | 请求正文的最大大小，单位为字节 |
| `REQUEST_TIMEOUT` | `60` | 请求到达所用的最长时间，单位为秒 |
| `RESPONSE_TIMEOUT` | `60` | 处理函数在开始响应之前所用的最长时间，单位为秒 |
| `UNIX_SOCKET_MODE` | `0o666` | 服务器创建的 unix socket 的权限 |
| `USE_UVLOOP` | 默认开启，Windows 除外 | 使用 `uvloop` 作为事件循环 |
| `WEBSOCKET_EXCEPTION_HANDLERS` | `False` | 为 WebSocket 处理函数引发的异常也调用[异常处理函数](../best-practices/exceptions.md#websocket-处理函数) |
| `WEBSOCKET_HANDLER_GRACE` | `10` | 让另一个任务读取消息的 WebSocket 处理函数，会在连接结束且该任务完成之后的这么多秒被取消；`0`：从不取消 |
| `WEBSOCKET_MAX_SIZE` | `1048576` | WebSocket 消息的最大大小，单位为字节 |
| `WEBSOCKET_PING_INTERVAL` | `20` | 每隔这么多秒向客户端发送一次 ping |
| `WEBSOCKET_PING_TIMEOUT` | `20` | 如果 ping 的回应超过这么多秒，就关闭连接 |
| `WORKER_HEALTH_TIMEOUT` | `None` | 工作进程的事件循环这么多秒没有响应，就重启它；`None`：不监视 |

> [!NOTE]
> **与 Sanic 不同**
> `FORM_KEEP_BLANK_VALUES`、`HTTP_AUTO_HEAD`、`HTTP_AUTO_OPTIONS`、`UNIX_SOCKET_MODE`、`WEBSOCKET_EXCEPTION_HANDLERS`、`WEBSOCKET_HANDLER_GRACE` 与 `WORKER_HEALTH_TIMEOUT` 只存在于 oldman-sanic 中。启动横幅（`MOTD`、`MOTD_DISPLAY`）、检查器（`INSPECTOR` 以及以 `INSPECTOR_` 开头的设置）与 TLS（`LOCALHOST`、`TLS_CERT_PASSWORD` 以及以 `LOCAL_` 开头的设置）的设置会被接受，但不起作用。

oldman-sanic 下的服务器还有更多设置，名称以 `NATIVE_` 开头：线程数、所用的 CPU、各项限制，以及 io_uring。[oldman-server 的文档](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/configuration.md#原生主机的设置)列出了它们。它们的设置方式与其他设置相同，例如用环境变量 `SANIC_NATIVE_REACTOR_BACKEND=io_uring`。

## 超时

### REQUEST_TIMEOUT

从请求的第一个字节开始，到标头全部到达为止的时间。超过这个时间的请求会收到 `408 Request Timeout`，并且连接会被关闭。如果客户端发送请求很慢，就调高它。

### RESPONSE_TIMEOUT

从请求到达，到处理函数开始响应为止的时间。超过这个时间的处理函数会被取消，客户端收到 `503 Service Unavailable`。如果处理函数要等待较慢的工作，就调高它；`0` 或 `None` 表示不限时。这个时间在响应开始时结束：[流式响应](../advanced/streaming.md)可以持续任意长的时间。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，这个限制也适用于流式响应中的停顿：超过时间不发送任何内容的响应会被结束。设为 `0` 时，Sanic 会对每个没有立即得到响应的请求回答 503。

### KEEP_ALIVE_TIMEOUT

HTTP/1.1 在响应之后保持连接打开，这样客户端无需重新连接就能发送下一个请求。`KEEP_ALIVE_TIMEOUT` 是服务器等待下一个请求的时间，超过后关闭连接，默认 120 秒。设置 `KEEP_ALIVE = False` 时，每个连接在第一个响应之后都会关闭。

如果应用前面有代理，就让服务器等待的时间长于代理保持连接的时间。否则代理可能会在服务器正在关闭的连接上发送请求。默认值适合 nginx，nginx 对应用的连接保持 60 秒。

## 代理配置

参见[代理标头](../advanced/proxy-headers.md)。

<!-- source: en/running/configuration.md @ 50601dc3 -->
<!-- from: guide/content/en/guide/running/configuration.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
