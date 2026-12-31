# Running a server

oldman-sanic has its own web server, for development and for production. The application is started with the `sanic` command or from Python with `app.run()`. It does not run under other servers, such as uvicorn or gunicorn; see [ASGI](#asgi).

## The server

The usual way is the [`sanic` command](#running-via-command).

```sh
sanic path.to.server:app
```

This imports the Python module `path.to.server` and serves the variable `app` in it, which is an instance of `Sanic(...)`.

```python
# ./path/to/server.py
from sanic import Sanic, Request, json

app = Sanic("TestApp")

@app.get("/")
async def handler(request: Request):
    return json({"foo": "bar"})
```

A script can also [call `app.run()`](#low-level-apprun).

### Workers

By default, a main process and one worker process run; the [worker manager](manager.md) is the page about them. More workers use more CPUs:

```sh
sanic server:app --host=0.0.0.0 --port=1337 --workers=4
```

The operating system distributes the connections among the workers. If your handlers compute much, start as many workers as the machine has CPUs. `--fast` does that:

```sh
sanic server:app --host=0.0.0.0 --port=1337 --fast
```

`--single-process` runs the server in one process, without the worker manager. Automatic reload and the other functions of the manager are not available then.

```sh
sanic server:app --host=0.0.0.0 --port=1337 --single-process
```

### Running via command

#### The sanic command

`sanic --help` shows all options.

<details>
<summary>The output of sanic --help</summary>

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
> **Different from Sanic**
> The options for the startup banner (`--motd`, `--coffee`) and the interactive shell (`--repl`) are accepted and do nothing. Those for TLS, HTTP/3, the background mode, the inspector and the simple file server end the command with a message that names a replacement.

#### As a module

The same command, called through Python:

```bash
python -m sanic server:app --host=0.0.0.0 --port=1337 --workers=4
```

#### Using a factory

A factory is a function that returns an instance of `Sanic(...)`. It takes the place of the global variable.

```python
# server.py
from sanic import Sanic

def create_app() -> Sanic:
    app = Sanic("MyApp")

    return app
```

The command recognizes a factory. These three do the same:

```sh
sanic server:create_app
```
```sh
sanic "server:create_app()"
```
```sh
sanic server:create_app --factory
```

[Dynamic applications](app-loader.md) shows a factory with arguments.

### Low level `app.run`

A script that calls `app.run()` is started like any other. The call must be inside of a name-main block.

```python
# server.py
app = Sanic("MyApp")

if __name__ == "__main__":
    app.run()
```

> [!CAUTION]
> Only the start of the server belongs in the `if __name__ == "__main__":` block. This is a mistake:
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
> The [blueprint](../best-practices/blueprints.md) is missing in the server, and its URLs answer 404. The block runs in the main process only, and the requests are served by [worker processes](manager.md), which import the module again. The same goes for routes, listeners, signals and middleware. Register them outside of the block:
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

`app.run()` takes these keyword arguments:

|       Parameter       |     Default      |                                           Description                                     |
| :-------------------: | :--------------: | :---------------------------------------------------------------------------------------- |
|  **host**             | `"127.0.0.1"`    | Address to serve on.                                                                      |
|  **port**             | `8000`           | Port to serve on. `0` is a free port that the system picks; the log names it.             |
|  **unix**             | `None`           | Path of a unix socket to serve on, instead of an address and a port.                      |
|  **sock**             | `None`           | A socket to accept connections from.                                                      |
|  **backlog**          | `2048`           | How many connections may wait to be accepted.                                             |
|  **dev**              | `False`          | The same as `debug=True` and `auto_reload=True`.                                          |
|  **debug**            | `False`          | Debug mode; it makes the server slower.                                                   |
|  **auto_reload**      | `None`           | Restart when a file of the source directory changes.                                      |
|  **reload_dir**       | `None`           | A directory, or a list of them, to watch as well.                                         |
|  **workers**          | `1`              | Number of worker processes. Not together with `fast`.                                     |
|  **fast**             | `False`          | One worker process for each CPU. Not together with `workers`.                             |
|  **single_process**   | `False`          | Run everything in one process.                                                            |
|  **access_log**       | `None`           | Log each request. `None` leaves it to the setting `ACCESS_LOG`, which is off by default, and switches it on in debug mode.  |
|  **noisy_exceptions** | `None`           | Log all exceptions, also those that are quiet. `None` leaves it to `NOISY_EXCEPTIONS`.    |
|  **verbosity**        | `0`              | Level of detail of the log, at most 2.                                                    |
|  **protocol**         | `None`           | A protocol class of your own. The application is then served by the slower server that is written in Python. |
|  **register_sys_signals** | `True`       | Stop on SIGINT and SIGTERM. With `False`, which needs `single_process=True`, the server leaves both to the program. |

`motd`, `motd_display` and `coffee` are accepted and do nothing. `ssl`, `auto_tls` and `version=3` raise an exception.

> [!NOTE]
> **Different from Sanic**
> In Sanic, port `0` is port 8000, also as `--port 0`. And with `register_sys_signals=False` the server ignores both signals there. Here they do what the program has set up for them. If it has set up nothing, SIGTERM ends the process at once, without the listeners of the shutdown; Ctrl+C runs them, and `app.run()` then raises `KeyboardInterrupt`.

For example, on all addresses and with an access log:

```python
# server.py
app = Sanic("MyApp")

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=1337, access_log=True)
```

```sh
python server.py
```

`app.run()` calls `app.prepare()` and `Sanic.serve()`. These are the same:

```python
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=1337)
```
```python
if __name__ == "__main__":
    app.prepare(host='0.0.0.0', port=1337)
    Sanic.serve()
```

With the second form one start can serve several addresses and several applications:

```python
if __name__ == "__main__":
    app1.prepare(host='0.0.0.0', port=9990)
    app1.prepare(host='0.0.0.0', port=9991)
    app2.prepare(host='0.0.0.0', port=5555)
    Sanic.serve()
```

### Serving a directory

oldman-sanic does not have Sanic's `--simple` option. For a look at some files on your own machine, Python has a server:

```sh
python -m http.server --directory ./path/to/dir
```

An application serves a directory with [`app.static()`](../basics/routing.md#static-files).

### Running in the background

oldman-sanic does not have Sanic's `--daemon` option and the commands `status`, `stop` and `restart`. Run the server under a process manager, which also starts it again after a failure or a reboot. A unit for systemd:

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
systemctl enable --now myapp     # start it, now and at each boot
systemctl status myapp
systemctl restart myapp
systemctl stop myapp
```

Give `ExecStart` the program in the virtual environment, as above, and not `uv run sanic …`. `uv run` stays as the parent process and passes the stop signal on. systemd by default sends the signal to every process of the service as well, so the main process gets it twice for one stop and may take the second for a request to end at once: it kills the workers, requests in progress are cut off and stop listeners do not run.

`systemctl stop` sends SIGTERM. The server then takes no new connections, finishes the requests in progress for at most `GRACEFUL_SHUTDOWN_TIMEOUT` (15 seconds by default), and ends. A connection that was opened or used within the last second stays open until it has been idle for a second, since a request may be on its way: a stop can take about a second longer because of it (oldman-server 0.2.3 or later). A container manager such as [Docker](../deployment/docker.md) serves the same purpose.

> In Sanic, these connections are closed at once, and a request on its way there gets no answer.

### HTTP/3

oldman-sanic serves HTTP/1.1. For HTTP/2 or HTTP/3 between the browser and your site, put a proxy that supports them in front of the application, such as [Caddy](../deployment/caddy.md) or [nginx](../deployment/nginx.md). The proxy talks HTTP/1.1 to the application.

## ASGI

An application of oldman-sanic is not an ASGI application. A command such as `uvicorn myapp:app` or `hypercorn myapp:app` fails with a message that says so. Start it with the `sanic` command or `app.run()` instead: the server that comes with it is written in C++ and is the reason for its speed.

Sanic's support for Trio needs an ASGI server and does not exist here either.

## Gunicorn

Gunicorn runs Sanic through uvicorn's worker class, so it cannot run oldman-sanic. What it does, starting and supervising several processes, is the job of the [worker manager](manager.md):

| Gunicorn | oldman-sanic |
|---|---|
| `--bind 0.0.0.0:1337` | `--host=0.0.0.0 --port=1337` |
| `--bind unix:/run/myapp.sock` | `--unix=/run/myapp.sock` |
| `--workers 4` | `--workers=4` |
| `--graceful-timeout 30` | the setting `GRACEFUL_SHUTDOWN_TIMEOUT` |
| `--timeout 30` | the setting `WORKER_HEALTH_TIMEOUT` restarts a worker that hangs, `RESPONSE_TIMEOUT` ends a request |
| `--daemon` | [a process manager](#running-in-the-background) |

## Performance considerations

- Do not use `--debug` or `--dev` in production.
- Leave the access log off, which is the default. If you need one, a [proxy](../deployment/nginx.md) in front writes it at less cost than Python.
- Start as many workers as there are CPUs when the handlers compute much, with `--workers` or `--fast`. By default, the workers share the machine's CPUs out among themselves, so that they do not disturb each other.
- On Linux the server can use io_uring instead of epoll. Set the environment variable `SANIC_NATIVE_REACTOR_BACKEND=io_uring` and compare with your own application: which one is faster depends on the machine and the kernel. Containers often do not allow io_uring.

The settings of the server under oldman-sanic are listed in [oldman-server's documentation](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/configuration.md#native-host-settings). They can be given as `SANIC_NATIVE_...` environment variables or in `app.config`.

<!-- from: guide/content/en/guide/running/running.md, Sanic 25.12.1; verified with oldman-sanic 0.2.3 -->
