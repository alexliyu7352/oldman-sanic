# 运行服务器

oldman-sanic 有自己的 Web 服务器，开发与生产都用它。应用用 `sanic` 命令启动，或在 Python 中用 `app.run()` 启动。它不能在 uvicorn 或 gunicorn 等其他服务器下运行，参见 [ASGI](#asgi)。

## 服务器

常用的方式是 [`sanic` 命令](#通过命令运行)。

```sh
sanic path.to.server:app
```

这条命令导入 Python 模块 `path.to.server`，并服务其中的变量 `app`，它是 `Sanic(...)` 的一个实例。

```python
# ./path/to/server.py
from sanic import Sanic, Request, json

app = Sanic("TestApp")

@app.get("/")
async def handler(request: Request):
    return json({"foo": "bar"})
```

脚本也可以[调用 `app.run()`](#底层-apprun)。

### 工作进程

默认情况下，运行一个主进程和一个工作进程。关于它们，参见[进程管理器](manager.md)一页。增加工作进程会使用更多 CPU：

```sh
sanic server:app --host=0.0.0.0 --port=1337 --workers=4
```

操作系统会把连接分配给各个工作进程。如果处理函数的计算量很大，就启动与机器 CPU 数量相同的工作进程。`--fast` 会自动做到这一点：

```sh
sanic server:app --host=0.0.0.0 --port=1337 --fast
```

`--single-process` 让服务器在一个进程中运行，不使用进程管理器。此时自动重新加载以及管理器的其他功能都不可用。

```sh
sanic server:app --host=0.0.0.0 --port=1337 --single-process
```

### 通过命令运行

#### sanic 命令

`sanic --help` 显示所有选项。

<details>
<summary>sanic --help 的输出</summary>

```text
$ sanic --help
usage: sanic [-h] [--version] [--factory] [-H HOST] [-p PORT] [-u UNIX]
             [-w WORKERS | --fast | --single-process]
             [--access-logs | --no-access-logs] [--debug] [-r] [-R PATH] [-d]
             [-v] [--noisy-exceptions | --no-noisy-exceptions]
             target [{serve,exec}]

Run an application written for Sanic on oldman-server.

positional arguments:
  target                path.to.server:app, or a factory: path:create_app
  {serve,exec}          serve [default], or exec NAME: run a function of
                        app.command()

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
  --factory             target is a factory
  -H, --host HOST       address [default 127.0.0.1]
  -p, --port PORT       port [default 8000]
  -u, --unix UNIX       path of a unix socket instead
  -w, --workers WORKERS
  --fast                a worker per CPU
  --single-process
  --access-logs, --no-access-logs
  --debug
  -r, --reload, --auto-reload
  -R, --reload-dir PATH
                        watch this one as well
  -d, --dev             --debug and --auto-reload
  -v, --verbosity
  --noisy-exceptions, --no-noisy-exceptions
```

</details>

> [!NOTE]
> **与 Sanic 不同**
> 启动横幅的选项（`--motd`、`--coffee`）与交互式 shell 的选项（`--repl`）会被接受，但不起作用。TLS、HTTP/3、后台模式、检查器与简单文件服务器的选项会结束命令，并给出一条消息，指明替代的做法。

#### 作为模块运行

同一条命令，通过 Python 调用：

```bash
python -m sanic server:app --host=0.0.0.0 --port=1337 --workers=4
```

#### 使用工厂函数

工厂函数是返回 `Sanic(...)` 实例的函数，它代替全局变量的作用。

```python
# server.py
from sanic import Sanic

def create_app() -> Sanic:
    app = Sanic("MyApp")

    return app
```

命令能识别工厂函数。下面三条命令作用相同：

```sh
sanic server:create_app
```
```sh
sanic "server:create_app()"
```
```sh
sanic server:create_app --factory
```

[动态应用](app-loader.md)一页给出了带参数的工厂函数示例。

### 底层 `app.run`

调用 `app.run()` 的脚本与其他脚本一样启动，但调用必须放在 name-main 块中。

```python
# server.py
app = Sanic("MyApp")

if __name__ == "__main__":
    app.run()
```

> [!CAUTION]
> 只有启动服务器的代码应放在 `if __name__ == "__main__":` 块中。下面的写法是错误的：
>
> ```python
> from sanic import Sanic
> from my.other.module import bp
>
> app = Sanic("MyApp")
>
> if __name__ == "__main__":
>     app.blueprint(bp)
>     app.run()
> ```
>
> 服务器中缺少该[蓝图](../best-practices/blueprints.md)，它的 URL 会返回 404。这个块只在主进程中运行，而请求由重新导入模块的[工作进程](manager.md)处理。路由、监听器、信号与中间件也是如此。把它们都注册在块的外面：
>
> ```python
> from sanic import Sanic
> from my.other.module import bp
>
> app = Sanic("MyApp")
> app.blueprint(bp)
>
> if __name__ == "__main__":
>     app.run()
> ```

`app.run()` 接受以下关键字参数：

| 参数 | 默认值 | 说明 |
| :-------------------: | :--------------: | :---------------------------------------------------------------------------------------- |
| **host** | `"127.0.0.1"` | 服务的地址。 |
| **port** | `8000` | 服务的端口。`0` 表示由系统挑选一个空闲端口；日志会写出实际端口。 |
| **unix** | `None` | 服务所用的 unix socket 路径，代替地址与端口。 |
| **sock** | `None` | 用于接受连接的 socket。 |
| **backlog** | `2048` | 最多有多少连接可以排队等待接受。 |
| **dev** | `False` | 与 `debug=True` 和 `auto_reload=True` 相同。 |
| **debug** | `False` | 调试模式；会让服务器变慢。 |
| **auto_reload** | `None` | 源目录中的文件有变化时重新启动。 |
| **reload_dir** | `None` | 同时监视的一个目录，或一个目录列表。 |
| **workers** | `1` | 工作进程的数量。不能与 `fast` 同时使用。 |
| **fast** | `False` | 每个 CPU 一个工作进程。不能与 `workers` 同时使用。 |
| **single_process** | `False` | 全部在一个进程中运行。 |
| **access_log** | `None` | 记录每个请求。`None` 时由设置 `ACCESS_LOG` 决定，它默认关闭，调试模式下开启。 |
| **noisy_exceptions** | `None` | 记录所有异常，包括平时不记录的。`None` 时由 `NOISY_EXCEPTIONS` 决定。 |
| **verbosity** | `0` | 日志的详细程度，最高为 2。 |
| **protocol** | `None` | 你自己的协议类。应用随后由用 Python 编写的、较慢的服务器提供服务。 |
| **register_sys_signals** | `True` | 收到 SIGINT 与 SIGTERM 时停止。设为 `False` 时（需要 `single_process=True`），服务器把这两个信号交给程序自行处理。 |

`motd`、`motd_display` 与 `coffee` 会被接受，但不起作用。`ssl`、`auto_tls` 与 `version=3` 会引发异常。

> [!NOTE]
> **与 Sanic 不同**
> 在 Sanic 中，端口 `0` 就是端口 8000，`--port 0` 也一样。设置 `register_sys_signals=False` 时，Sanic 会忽略这两个信号。这里，两个信号按程序为它们设置的方式处理。如果程序什么都没有设置，SIGTERM 会立即结束进程，关闭时的监听器不会运行；Ctrl+C 则会运行这些监听器，之后 `app.run()` 引发 `KeyboardInterrupt`。

例如，在所有地址上运行，并开启访问日志：

```python
# server.py
app = Sanic("MyApp")

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=1337, access_log=True)
```

```sh
python server.py
```

`app.run()` 会调用 `app.prepare()` 与 `Sanic.serve()`。下面两种写法相同：

```python
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=1337)
```
```python
if __name__ == "__main__":
    app.prepare(host='0.0.0.0', port=1337)
    Sanic.serve()
```

用第二种写法，一次启动就能服务多个地址与多个应用：

```python
if __name__ == "__main__":
    app1.prepare(host='0.0.0.0', port=9990)
    app1.prepare(host='0.0.0.0', port=9991)
    app2.prepare(host='0.0.0.0', port=5555)
    Sanic.serve()
```

### 提供目录服务

oldman-sanic 没有 Sanic 的 `--simple` 选项。若只想查看本机上的一些文件，Python 自带一个服务器：

```sh
python -m http.server --directory ./path/to/dir
```

应用用 [`app.static()`](../basics/routing.md#静态文件) 提供目录服务。

### 在后台运行

oldman-sanic 没有 Sanic 的 `--daemon` 选项，也没有 `status`、`stop` 与 `restart` 命令。请在进程管理器下运行服务器，它还会在失败或重启后再次启动服务。下面是一个 systemd 的单元文件：

```ini
# /etc/systemd/system/myapp.service
[Unit]
Description=My application
After=network.target

[Service]
User=www-data
WorkingDirectory=/srv/myapp
ExecStart=/srv/myapp/.venv/bin/sanic path.to.server:app --host=127.0.0.1 --port=8000 --workers=4
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```sh
systemctl enable --now myapp     # 立即启动，并在每次开机时启动
systemctl status myapp
systemctl restart myapp
systemctl stop myapp
```

`ExecStart` 应填写虚拟环境中的程序，与上面一样，不要填 `uv run sanic …`。`uv run` 会留作父进程，并转发停止信号。systemd 默认也会把信号发给服务的每个进程，因此一次停止时主进程会收到两次信号，并可能把第二次当成要求立即结束：它会杀掉工作进程，进行中的请求被切断，停止监听器也不会运行。

`systemctl stop` 发送 SIGTERM。服务器随后不再接受新连接，在至多 `GRACEFUL_SHUTDOWN_TIMEOUT`（默认 15 秒）内完成进行中的请求，然后结束。最近一秒内打开过或用过的连接，要空闲满一秒才关闭，因为请求可能正在路上：停止可能因此多用大约一秒（oldman-server 0.2.3 起）。[Docker](../deployment/docker.md) 这类容器管理器也起同样的作用。

> 在 Sanic 中，这些连接会立即关闭，正在路上的请求得不到响应。

### HTTP/3

oldman-sanic 提供 HTTP/1.1 服务。若要在浏览器与站点之间使用 HTTP/2 或 HTTP/3，请在应用前面放一个支持它们的代理，例如 [Caddy](../deployment/caddy.md) 或 [nginx](../deployment/nginx.md)。代理与应用之间使用 HTTP/1.1。

## ASGI

oldman-sanic 的应用不是 ASGI 应用。`uvicorn myapp:app` 或 `hypercorn myapp:app` 这类命令会失败，并给出说明。请改用 `sanic` 命令或 `app.run()` 启动：随包的服务器用 C++ 编写，它就是速度快的原因。

Sanic 对 Trio 的支持需要 ASGI 服务器，这里同样不存在。

## Gunicorn

Gunicorn 通过 uvicorn 的工作进程类运行 Sanic，因此它不能运行 oldman-sanic。Gunicorn 所做的启动并监管多个进程的工作，由[进程管理器](manager.md)完成：

| Gunicorn | oldman-sanic |
|---|---|
| `--bind 0.0.0.0:1337` | `--host=0.0.0.0 --port=1337` |
| `--bind unix:/run/myapp.sock` | `--unix=/run/myapp.sock` |
| `--workers 4` | `--workers=4` |
| `--graceful-timeout 30` | 设置 `GRACEFUL_SHUTDOWN_TIMEOUT` |
| `--timeout 30` | 设置 `WORKER_HEALTH_TIMEOUT` 会重启挂起的工作进程，`RESPONSE_TIMEOUT` 会结束请求 |
| `--daemon` | 交给[进程管理器](#在后台运行) |

## 性能注意事项

- 生产环境中不要使用 `--debug` 或 `--dev`。
- 关闭访问日志，这是默认值。如果需要，前面的[代理](../deployment/nginx.md)写访问日志，比 Python 的开销更小。
- 处理函数计算量大时，用 `--workers` 或 `--fast` 启动与 CPU 数量相同的工作进程。默认情况下，工作进程会在它们之间分配机器的 CPU，避免相互干扰。
- 在 Linux 上，服务器可以用 io_uring 代替 epoll。设置环境变量 `SANIC_NATIVE_REACTOR_BACKEND=io_uring`，然后用你自己的应用比较：哪个更快取决于机器与内核。容器中通常不允许使用 io_uring。

oldman-sanic 下服务器的设置列在 [oldman-server 的文档](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/configuration.md#原生主机的设置)中。它们可以作为 `SANIC_NATIVE_...` 环境变量给出，也可以写在 `app.config` 中。

<!-- source: en/running/running.md @ 441125bf -->
<!-- from: guide/content/en/guide/running/running.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
