# Configuration

## Basics

The settings are in the `config` attribute of the application. They are read and changed as attributes or as in a dictionary.

```python
app = Sanic("myapp")
app.config.DB_NAME = "appdb"
app.config["DB_USER"] = "appuser"
```

`update()` works as with a dictionary.

```python
db_settings = {
    'DB_HOST': 'localhost',
    'DB_NAME': 'appdb',
    'DB_USER': 'appuser'
}
app.config.update(db_settings)
```

> [!NOTE]
> Write the names of settings in uppercase letters. Several ways of loading settings ignore all others.

## Loading

### Environment variables

An environment variable whose name begins with `SANIC_` becomes a setting. `SANIC_REQUEST_TIMEOUT`, for example, sets `REQUEST_TIMEOUT`.

```bash
$ export SANIC_REQUEST_TIMEOUT=10
```
```python
>>> print(app.config.REQUEST_TIMEOUT)
10
```

The prefix can be changed.

```bash
$ export MYAPP_REQUEST_TIMEOUT=10
```
```python
>>> app = Sanic(__name__, env_prefix='MYAPP_')
>>> print(app.config.REQUEST_TIMEOUT)
10
```

An empty prefix switches the loading off.

```python
app = Sanic(__name__, env_prefix="")
```

### Using `app.update_config`

`app.update_config()` takes settings from a file, a dictionary, a class or another object.

#### From a file

The file is Python:

```python
# my_config.py
A = 1
B = 2
```

Pass its path:

```python
>>> app.update_config("/path/to/my_config.py")
>>> print(app.config.A)
1
```

The path may contain environment variables.

```bash
$ export my_path="/path/to"
```
```python
app.update_config("${my_path}/my_config.py")
```

> [!NOTE]
> The form is `${environment_variable}`. `$environment_variable`, without the braces, is not replaced.

#### From a dict

```python
app.update_config({"A": 1, "B": 2})
```

#### From a class or object

```python
class MyConfig:
    A = 1
    B = 2

app.update_config(MyConfig)
```

An instance works too.

```python
app.update_config(MyConfig())
```

### Type casting

The values of environment variables are converted, if they look like one of these types:

- `int`
- `float`
- `bool`

For `bool`, these values are recognized, in uppercase or lowercase letters:

- **`True`**: `y`, `yes`, `yep`, `yup`, `t`, `true`, `on`, `enable`, `enabled`, `1`
- **`False`**: `n`, `no`, `f`, `nope`, `false`, `off`, `disable`, `disabled`, `0`

Every other value stays a `str`.

For other types, pass converters: callables that return the value, or raise `ValueError` if it is not theirs.

```python
app = Sanic(..., config=Config(converters=[UUID]))
```

#### Advanced Type Converters

A subclass of `DetailedConverter` also receives the name of the variable and the default settings. It can convert a value to the type of its default, or check values by their name.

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

The `DetailedConverter.__call__` method receives four parameters:

- `full_key`: the name of the variable, such as `"SANIC_DATABASE_URL"`
- `config_key`: the name without the prefix, such as `"DATABASE_URL"`
- `value`: the text of the variable
- `defaults`: the default settings

```python
class ValidationConverter(DetailedConverter):
    def __call__(self, full_key: str, config_key: str, value: str, defaults: dict):
        if config_key.endswith('_PORT'):
            port = int(value)
            if not 1 <= port <= 65535:
                raise ValueError(f"Invalid port: {port}")
            return port
        raise ValueError  # Leave it to the other converters
```

## Builtin values

| Setting | Default | Description |
|---|---|---|
| `ACCESS_LOG` | `False` | Log each request. Debug mode switches it on |
| `AUTO_EXTEND` | `True` | Load [Sanic Extensions](../sanic-ext/getting-started.md) if they are installed |
| `AUTO_RELOAD` | `False` | Restart the application when a file changes |
| `EVENT_AUTOREGISTER` | `False` | `app.event()` creates a signal that does not exist, instead of raising an exception |
| `FALLBACK_ERROR_FORMAT` | `"auto"` | [Format of error pages](../best-practices/exceptions.md): `"auto"`, `"html"`, `"text"` or `"json"` |
| `FORM_KEEP_BLANK_VALUES` | `False` | `request.form` has the empty fields of a form too, see [Form](../basics/request.md#form) |
| `FORWARDED_FOR_HEADER` | `"X-Forwarded-For"` | Name of the header with the addresses of the client and the proxies |
| `FORWARDED_SECRET` | `None` | Identifies a proxy that may be trusted; see [Proxy headers](../advanced/proxy-headers.md) |
| `GRACEFUL_SHUTDOWN_TIMEOUT` | `15.0` | How long requests in progress may take when the server stops, in seconds |
| `GRACEFUL_TCP_CLOSE_TIMEOUT` | `5.0` | Added to `KEEP_ALIVE_TIMEOUT`, this is how long a client may take none of a response before its connection is closed, in seconds |
| `HTTP_AUTO_HEAD` | `True` | Every route with `GET` answers `HEAD` too |
| `HTTP_AUTO_OPTIONS` | `True` | Every path answers `OPTIONS` with the methods that it allows |
| `KEEP_ALIVE` | `True` | Keep the connection open after a response |
| `KEEP_ALIVE_TIMEOUT` | `120` | How long a connection may wait for its next request, in seconds |
| `NOISY_EXCEPTIONS` | `False` | Log all exceptions, also those that are [quiet](../best-practices/exceptions.md) |
| `NO_COLOR` | `False` | Log without colors |
| `PROXIES_COUNT` | `None` | Number of proxies in front of the application; see [Proxy headers](../advanced/proxy-headers.md) |
| `REAL_IP_HEADER` | `None` | Name of the header with the address of the client, such as `"X-Real-IP"` |
| `REQUEST_BUFFER_SIZE` | `65536` | How much of a request body is kept until the handler reads it, in bytes |
| `REQUEST_ID_HEADER` | `"X-Request-ID"` | Name of the header with the ID of the request |
| `REQUEST_MAX_HEADER_SIZE` | `8192` | Largest size of the headers of a request, in bytes |
| `REQUEST_MAX_SIZE` | `100000000` | Largest size of a request body, in bytes |
| `REQUEST_TIMEOUT` | `60` | How long a request may take to arrive, in seconds |
| `RESPONSE_TIMEOUT` | `60` | How long a handler may take until its response starts, in seconds |
| `UNIX_SOCKET_MODE` | `0o666` | Permissions of the unix socket that the server creates |
| `USE_UVLOOP` | on, except on Windows | Use `uvloop` as the event loop |
| `WEBSOCKET_EXCEPTION_HANDLERS` | `False` | Call the [exception handlers](../best-practices/exceptions.md#websocket-handlers) for the exceptions of WebSocket handlers too |
| `WEBSOCKET_HANDLER_GRACE` | `10` | A WebSocket handler that lets another task read the messages is cancelled so many seconds after the connection has ended and that task has finished; `0`: never |
| `WEBSOCKET_MAX_SIZE` | `1048576` | Largest size of a WebSocket message, in bytes |
| `WEBSOCKET_PING_INTERVAL` | `20` | A ping is sent to the client every so many seconds |
| `WEBSOCKET_PING_TIMEOUT` | `20` | The connection is closed if the answer to a ping takes longer, in seconds |
| `WORKER_HEALTH_TIMEOUT` | `None` | A worker whose event loop does not respond for so many seconds is restarted; `None`: not watched |

> [!NOTE]
> **Different from Sanic**
> `FORM_KEEP_BLANK_VALUES`, `HTTP_AUTO_HEAD`, `HTTP_AUTO_OPTIONS`, `UNIX_SOCKET_MODE`, `WEBSOCKET_EXCEPTION_HANDLERS`, `WEBSOCKET_HANDLER_GRACE` and `WORKER_HEALTH_TIMEOUT` exist in oldman-sanic only. The settings of the startup banner (`MOTD`, `MOTD_DISPLAY`), the inspector (`INSPECTOR` and those that begin with `INSPECTOR_`) and TLS (`LOCALHOST`, `TLS_CERT_PASSWORD` and those that begin with `LOCAL_`) are accepted and do nothing.

The server under oldman-sanic has more settings, whose names begin with `NATIVE_`: the number of its threads, the CPUs that it uses, its limits, and io_uring. [oldman-server's documentation](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/configuration.md#native-host-settings) lists them. They are set like the others, for example with the environment variable `SANIC_NATIVE_REACTOR_BACKEND=io_uring`.

## Timeouts

### REQUEST_TIMEOUT

The time from the first byte of a request until its headers have arrived. A request that takes longer is answered with `408 Request Timeout`, and the connection is closed. Raise it if clients send their requests very slowly.

### RESPONSE_TIMEOUT

The time from the arrival of the request until the handler's response starts. A handler that takes longer is cancelled, and the client gets `503 Service Unavailable`. Raise it if handlers wait for slow work; `0` or `None` is no limit. The time ends with the start of the response: a [streamed response](../advanced/streaming.md) may go on for as long as it takes.

> [!NOTE]
> **Different from Sanic**
> In Sanic the limit also applies to the pauses within a streamed response, and ends one that sends nothing for so long. With `0` Sanic answers 503 to every request that is not answered at once.

### KEEP_ALIVE_TIMEOUT

HTTP/1.1 leaves the connection open after a response, so that the client can send its next request without connecting again. `KEEP_ALIVE_TIMEOUT` is how long the server waits for that next request before it closes the connection: 120 seconds by default. With `KEEP_ALIVE = False` every connection is closed after its first response.

If a proxy stands in front of the application, let the server wait longer than the proxy keeps its connections. Otherwise the proxy may send a request on a connection that the server is closing. The default suits nginx, which keeps connections to an application for 60 seconds.

## Proxy configuration

See [Proxy headers](../advanced/proxy-headers.md).

<!-- from: guide/content/en/guide/running/configuration.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
