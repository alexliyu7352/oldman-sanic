English | [简体中文](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.zh-CN.md)

# oldman-sanic

**Compatible with Sanic 25.12, at 3 to 4.5 times the throughput. The same imports, the same API, no code changes.**

| | |
|---|---|
| Build | [![CI](https://github.com/alexliyu7352/oldman-sanic/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alexliyu7352/oldman-sanic/actions/workflows/ci.yml) |
| Docs | [![User guide](https://img.shields.io/badge/user%20guide-oldman--sanic-blue)](https://oldman-sanic.go5.si) [![Differences](https://img.shields.io/badge/differences-from%20Sanic-blue)](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md) [![Benchmarks](https://img.shields.io/badge/benchmarks-vs%20Sanic-blue)](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/benchmarks.md) |
| Package | [![PyPI](https://img.shields.io/pypi/v/oldman-sanic.svg)](https://pypi.org/project/oldman-sanic/) [![Python versions](https://img.shields.io/pypi/pyversions/oldman-sanic.svg)](https://pypi.org/project/oldman-sanic/) [![Wheel](https://img.shields.io/pypi/wheel/oldman-sanic.svg)](https://pypi.org/project/oldman-sanic/) [![License](https://img.shields.io/pypi/l/oldman-sanic.svg)](https://github.com/alexliyu7352/oldman-sanic/blob/main/LICENSE) [![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://docs.astral.sh/ruff/) |
| Support | [![Issues](https://img.shields.io/github/issues/alexliyu7352/oldman-sanic.svg)](https://github.com/alexliyu7352/oldman-sanic/issues) |
| Stats | [![Monthly downloads](https://img.shields.io/pypi/dm/oldman-sanic.svg)](https://pepy.tech/project/oldman-sanic) [![Weekly downloads](https://img.shields.io/pypi/dw/oldman-sanic.svg)](https://pepy.tech/project/oldman-sanic) |

oldman-sanic is a **Python 3.12+** web server and web framework with `async`/`await` handlers. It runs applications written for [Sanic](https://github.com/sanic-org/sanic). An existing project installs it and starts as before: `from sanic import Sanic`, the `sanic` command, the settings and the extensions stay as they are.

It is maintained continuously, and problems that are still open in Sanic are fixed here.

[Source code](https://github.com/alexliyu7352/oldman-sanic) | [Documentation](https://oldman-sanic.go5.si) | [Issues](https://github.com/alexliyu7352/oldman-sanic/issues) | [Releases](https://github.com/alexliyu7352/oldman-sanic/releases)

## Performance

- **3 to 4.5 times the throughput of Sanic** on the same CPU cores, when the handler returns JSON or a page, echoes a body or takes parameters from the URL. Static files reach up to 4.8 times.
- **More than a million requests per second**: 36 workers on 18 cores answer 1.27 million small JSON requests per second, against 0.41 million for Sanic.
- **Low latency**: at full load the p99 latency of small JSON is 0.9 to 1.2 ms, against 4.1 to 5.7 ms for Sanic.
- **C++ core**: network I/O, HTTP parsing, route lookup, multipart form parsing and file reads are done in C++. In Sanic, HTTP parsing and route lookup run in Python.
- **epoll and io_uring**: epoll is the default. `OLDMAN_SERVER_NATIVE_REACTOR_BACKEND=io_uring` in the environment selects io_uring. Where the system does not allow it, epoll is used and a warning is logged.

Requests per second of oldman-sanic, and in brackets how many times those of Sanic 25.12.1. The same program ran on both, on the same CPUs:

| Request | Ryzen 7 3800X: 4 workers, 4 cores | Two Xeon Gold 6138: 36 workers, 18 cores | Xeon E5-1650 v4: 4 workers, 2 cores |
|---|---:|---:|---:|
| Small JSON | 343,593 (**3.09×**) | 1,268,395 (**3.10×**) | 210,893 (**4.00×**) |
| Echo of a 1 KiB body | 336,130 (**3.34×**) | 1,250,727 (**3.36×**) | 218,292 (**4.53×**) |
| A different URL in every request | 356,514 (**3.37×**) | 1,267,357 (**3.18×**) | 223,891 (**4.35×**) |
| Chinese page, 3 KB | 298,239 (**3.33×**) | 980,472 (**3.24×**) | 175,140 (**4.18×**) |
| Static file, 4 KiB | 35,585 (**4.77×**) | 114,638 (**4.31×**) | 16,057 (**2.88×**) |
| Signed-in visitor, JSON | 226,848 (**3.44×**) | 706,124 (**2.98×**) | 104,477 (**3.36×**) |
| Handler waits 1 ms | 225,096 (**1.99×**) | 717,951 (**2.05×**) | 140,169 (**2.84×**) |
| Signed-in visitor, page of orders | 78,147 (**1.60×**) | 234,368 (**1.51×**) | 35,702 (**1.71×**) |

- The requests of the signed-in visitor have a browser's headers and cookies and pass through two middleware.
- The event loop's timers and the application's own code cost the same under both servers, so the ratio is lower where they are the larger part. The page of orders waits twice for 1 ms, as for two database queries, and builds a table of 20 rows in Python.
- Throughput grows with the number of workers. On the Xeon Gold, small JSON goes from 46,053 requests per second with 1 worker to 841,913 with 18.
- Going through this package costs little: [oldman-server](https://github.com/alexliyu7352/oldman-server) used directly differs by less than 4% in all these tests. If the body of the request is JSON, the package adds about 10% to the instructions that the server runs.

Measured on 2027-01-01 with oldman-sanic 0.2.6 and oldman-server 0.2.4. The method, more layouts and the results with io_uring are in [Benchmarks](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/benchmarks.md#024-on-three-machines).

The server in C++ runs on Linux; see [Installation](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#installation) for other systems.

## Relation to Sanic

- **Derived from Sanic.** The framework is a fork of Sanic 25.12.1 under the same MIT license: the application, routes, blueprints, middleware, signals, listeners, requests and responses are Sanic's code, developed further. The HTTP server under it is another one, [oldman-server](https://github.com/alexliyu7352/oldman-server), written in C++.
- **Compatible with the official version.** The reference is the public interface of Sanic 25.12.1, which is also what `sanic.__version__` returns. Every change is tested with Sanic's own test suite: more than 1,400 of its tests pass, and those that do not are listed with the reason in [known.toml](https://github.com/alexliyu7352/oldman-sanic/blob/main/tests/upstream/known.toml).
- **Maintained on its own.** The issues and pull requests that are open in Sanic's repository are worked through step by step, and what applies is fixed in new versions of this package. See [Fixed problems of Sanic](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#fixed-problems-of-sanic).
- **Not an official project.** oldman-sanic is independent of the Sanic Community Organization and is not endorsed by it. Please report problems found with this package here, not to Sanic.

## Installation

```sh
pip install oldman-sanic
```

Python 3.12, 3.13 and 3.14 are supported. The server in C++ runs on Linux (x86_64 and aarch64, glibc 2.28 or later). On macOS, Windows and other Linux systems a server in Python is used.

With [Sanic Extensions](https://github.com/sanic-org/sanic-ext) (OpenAPI, validation, dependency injection, templates):

```sh
pip install "oldman-sanic[ext]"
```

Sanic's own package may stay installed; it is not used while oldman-sanic is there. Extensions such as sanic-ext require it, and type checkers and `importlib.metadata.version("sanic")` look at it.

## Hello World Example

```python
from sanic import Sanic
from sanic.response import json

app = Sanic("my-hello-world-app")


@app.route("/")
async def test(request):
    return json({"hello": "world"})
```

Saved as `hello.py`, it is run with `sanic hello.app`:

```
Main  2026-12-25 12:45:19 -0800 INFO: oldman-server 0.1.5: my-hello-world-app on http://127.0.0.1:8000 (production mode, 1 worker)
Srv 0 2026-12-25 12:45:19 -0800 INFO: Starting native worker [1436284]
```

`curl localhost:8000 -i` shows the response:

```
HTTP/1.1 200 OK
content-type: application/json
Content-Length: 17
Connection: keep-alive

{"hello":"world"}
```

## Migrating an existing project

1. Check the project. The command reads its Python files, Dockerfiles, systemd units and requirements, and lists what has to be changed and what behaves differently, each with its file and line. It runs and changes nothing.

   ```sh
   pip install oldman-sanic
   oldman-sanic check path/to/project
   ```

   The exit status is 1 if something has to be changed. `--json` prints the list for other programs.
2. Add `oldman-sanic` to the project's requirements and start it as before, with `python server.py` or `sanic server:app --workers 4`. The first line of the log names the server: `oldman-server 0.1.5: ...`.
3. To go back, run `pip uninstall oldman-sanic`, then `pip install --force-reinstall --no-deps sanic==<version>` if Sanic is installed: both packages have a `sanic` command under the same name, and uninstalling one removes it. To compare without uninstalling, set `OLDMAN_SANIC=off` in the environment: the program then runs on Sanic's own package.

## What works

- The modules `sanic`, `sanic_routing` and `sanic_testing` with Sanic's names, such as `SanicException` and `SanicTestClient`.
- The `sanic` command with its options for running an application, and `exec` for the functions of `@app.command`.
- Settings from `SANIC_*` variables, and logging configurations that name Sanic's loggers (`sanic.root`, `sanic.access`, ...).
- Sanic Extensions, loaded on their own as in Sanic, if `sanic-ext` is installed. The server answers `HEAD`, `OPTIONS` and CORS for them. This package has a copy of version 25.12.0 with [corrections](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#fixed-problems-of-sanic), which is used in place of the installed one, whatever version that is.
- sanic-cors, sanic-jwt and Sentry's integration.
- The processes of Sanic: the main process, one for each worker, and those started with `app.manager.manage()`.
- `json()` and `request.json`, with orjson in place of Sanic's ujson. ujson is used only for what orjson does not take: integers beyond 64 bits, named tuples, `__json__()`, `indent=`.
- `app.test_client`, `app.asgi_client` for async tests, and `mock.patch("sanic....")` in the tests of an application.

## What does not

| Feature | Instead |
|---|---|
| TLS (`ssl=`, `--cert`), HTTP/3 | A proxy such as nginx in front of the application |
| ASGI (`uvicorn server:app`) | `python server.py` or the `sanic` command |
| Directory listings (`directory_view=True`) | A proxy, or an index file |
| The inspector, `--daemon`, `sanic app status` | systemd or another process manager |
| The startup banner, the interactive shell | |

TLS, HTTP/3, ASGI, directory listings and the background mode are refused with a message that says why. The settings of the inspector and the options of the banner and the shell are accepted and have no effect.

Some things behave differently on purpose. The complete list is in [Differences from Sanic](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md). Those most likely to be noticed:

- Every route answers `HEAD` and `OPTIONS`.
- An error in response middleware is answered with status 500. Sanic logs it and sends the response as it was.
- In JSON, characters outside ASCII are sent as UTF-8, not as `\u` escapes. NaN and infinity become `null`, and a member of an Enum becomes its value even if the Enum has a `__json__()`.
- An application that passes its own `protocol=` class is served by the server in Python. If two applications in one process both pass one, only that of the first is used.
- `request.transport` and `request.protocol` stand in for a connection that belongs to the server in C++.
- `CORS_*`, `PRELOAD` and `TRUSTED_PROXIES` in the application's configuration belong to the application and its extensions. The server has settings of the same names, which are read from `OLDMAN_SERVER_*` variables only.

## Fixed problems of Sanic

Some of the problems of Sanic 25.12.1 that are fixed here:

- A task of `app.add_task()` without a name could disappear while it waited, collected by Python's garbage collector.
- `HEAD` for a file of `app.static()` was answered with `Content-Length: 0`.
- `file_stream()` with a `Range` could send more bytes than the `Content-Range` declared.
- `unquote=True` of one route also decoded the parameters of other routes.
- `priority=` raised a `TypeError` with every listener decorator but `before_server_start`.
- A client that read a large response slowly was cut off before its end.
- With several applications and worker processes, only the first application had its debug mode and its `shared_ctx` in the workers.
- `redirect()` wrote a space in a path as `+`, which leads to another URL.
- The `index` file of a static directory was sent even if it was a link to a file outside of the directory.
- Workers that `app.m.restart()` had replaced stayed as zombie processes.
- A server whose application had started a daemon process with the start method `fork` did not stop before that process had done its work, or never.
- A worker process that had crashed or been killed was not replaced, and the log did not mention it.
- On Windows, a server with worker processes cut off the requests in progress when it stopped, and did not run its stop listeners.
- A WebSocket handler that raised an exception closed the connection with 1000, the code for a normal end.
- `RESPONSE_TIMEOUT = 0` ended each handler that took more than a tenth of a second, instead of setting no limit.
- Each request for a file of `app.static()` was answered with 500 if its path, or the `url_prefix` of its blueprint, had a parameter.
- Clients kept an old copy of the `index` file of a static directory after it had been edited.
- After a restart with `zero_downtime=True` whose new worker took more than 30 seconds to start, the old worker went on answering, with the old code, until the server stopped.
- The handlers of a signal that `await app.dispatch(...)` runs could disappear while they waited, collected by Python's garbage collector, and were cut off when the server stopped.
- A `Cookie` header of 8 KB full of backslashes held a worker for more than a tenth of a second, since the time to read it grew with the square of its length.

And of Sanic Extensions 25.12.0:

- The Redoc page of the API documentation is empty since the address it loads Redoc from serves version 3.
- They could not be used without `pydantic`, which they do not install.
- `validate()` read `?flag=false` as true for a dataclass or an attrs class, and answered `?tag=a` with 400 for some fields that take a list.
- `openapi.body(..., validate=True)` answered each request with 400 if the body was described with its media type.
- In the OpenAPI document, all methods of a route had the same `operationId`, views with a common base class showed each other's descriptions, and the decorators of WebSocket handlers had no effect.
- A type such as `list[Client]` could not be injected into another dependency.
- The background logger lost records, and wrote none at all if a handler wrote to a file.
- The health monitor restarted workers that were not blocked, and ignored two of its settings.
- Each request paid for dependency injection and CORS, also in applications that use neither.

If a problem in Sanic affects you, open an [issue](https://github.com/alexliyu7352/oldman-sanic/issues) with a link to the one in Sanic's repository.

## How it is switched on and off

The package installs a `.pth` file, which registers an import hook whenever Python starts. The hook does nothing until a program imports Sanic, and nothing at all with `OLDMAN_SANIC=off`.

Python reads `.pth` files in its `site-packages` only. In a directory made by `pip install --target` or named in `PYTHONPATH`, and where Python starts without its `site` module (`python -S`, some bundlers), two lines at the top of the program turn it on:

```python
import oldman_sanic

oldman_sanic.install()
```

## Documentation

The documentation is at [oldman-sanic.go5.si](https://oldman-sanic.go5.si), in English and Chinese. It began as Sanic's user guide and describes what oldman-sanic does. The settings that only the server under it has, such as the number of its threads, are described in [Configuration](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/configuration.md) and are read from `OLDMAN_SERVER_*` variables.

## Questions and contribution

Questions, problem reports and pull requests are welcome in the [issues](https://github.com/alexliyu7352/oldman-sanic/issues). An application that runs on Sanic and does not run here is a bug; a short program that shows it helps most.

The tests are run with `pytest tests`, and Sanic's own with `python tests/upstream/run.py`.

## License

[MIT](https://github.com/alexliyu7352/oldman-sanic/blob/main/LICENSE), as Sanic.
