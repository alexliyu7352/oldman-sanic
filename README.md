English | [简体中文](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.zh-CN.md)

# oldman-sanic

Runs applications written for [Sanic](https://github.com/sanic-org/sanic) on [oldman-server](https://github.com/alexliyu7352/oldman-server), a Python server with a C++ network layer. The application is not changed: `from sanic import Sanic` gives oldman-server's framework, which is derived from Sanic 25.12.1.

oldman-sanic is a separate project and is not affiliated with the Sanic Community Organization.

## Installation

```sh
pip install oldman-sanic
```

Requires Python 3.12 or later. The native host runs on Linux (x86_64 and aarch64, glibc 2.28 or later); elsewhere the server in Python is used.

The application then starts as before:

```sh
python server.py
sanic server:app --workers 4
```

The first line of the log shows which server runs: `oldman-server 0.1.4: MyApp on http://127.0.0.1:8000`.

Sanic's own package may stay installed. Extensions such as sanic-ext require it, and it is not used while oldman-sanic is there. Type checkers and `importlib.metadata.version("sanic")` look at the installed package, so they need it too.

## Checking a project

```sh
oldman-sanic check path/to/project
```

reads the Python files, Dockerfiles, units and requirements of a project and lists what has to be changed and what behaves differently, each with its file and line. It runs and changes nothing. The exit status is 1 if something has to be changed; `--json` prints the list for other programs.

## What works

- The modules `sanic`, `sanic_routing` and `sanic_testing`, with Sanic's names (`SanicException`, `SanicTestClient`) and version (25.12.1).
- Settings from `SANIC_*` variables. The settings that only oldman-server has are read from `OLDMAN_SERVER_*` too. `CORS_*`, `PRELOAD` and `TRUSTED_PROXIES` in the application's configuration belong to the application and its extensions; oldman-server's settings of these names are read from `OLDMAN_SERVER_*` only.
- Loggers under Sanic's names (`sanic.root`, `sanic.access`, ...), so an existing logging configuration applies.
- `json()` and `request.json` with everything ujson takes: integers beyond 64 bits, named tuples, `__json__()`, `indent=`. The text of a response may differ where its meaning does not: characters outside ASCII are sent as UTF-8, not as `\u` escapes. Two values are written differently: NaN and infinity become `null`, and a member of an Enum becomes its value even if the Enum has a `__json__()`.
- Sanic Extensions, loaded on their own as in Sanic, and sanic-cors, sanic-jwt and Sentry's integration.
- The processes of Sanic: the main process, one for each worker, and those started with `app.manager.manage()`.
- The `sanic` command with its options for running an application, and `exec` for the functions of `@app.command`.
- `app.test_client`, and `app.asgi_client` for async tests. The latter sends its requests to a server over a socket.
- `mock.patch("sanic....")` in the tests of an application.

## What does not

| Feature | Instead |
|---|---|
| TLS (`ssl=`, `--cert`), HTTP/3 | A proxy such as nginx in front of the application |
| ASGI (`uvicorn server:app`) | `python server.py` or the `sanic` command |
| Directory listings (`directory_view=True`) | A proxy, or an index file |
| The inspector, `--daemon`, `sanic app status` | systemd or another process manager |
| The startup banner, the interactive shell | |

TLS, HTTP/3 (`--http 3`, `version=3`), ASGI, directory listings and the background mode are refused with a message that says why. The inspector's settings and the options of the banner and the shell have no effect. `oldman-sanic check` lists where a project's Python files use any of these.

Some things behave differently on purpose, such as `HEAD` and `OPTIONS`, which every route answers. They are listed in [Differences from Sanic](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md). Those most likely to be noticed:

- An error in response middleware is answered with status 500. Sanic logs it and sends the response as it was.
- An application that passes its own `protocol=` class is served by the asyncio server, which is slower than the native host. If two applications in one process both pass one, only that of the first is used.
- `request.transport` and `request.protocol` stand in for a connection that belongs to the native host.

## How it is switched on and off

The package installs a `.pth` file, which registers an import hook whenever Python starts. The hook does nothing until a program imports Sanic.

- `OLDMAN_SANIC=off` in the environment turns it off: the program runs on Sanic itself, if that is installed.
- Python reads `.pth` files in its `site-packages` only. In a directory made by `pip install --target` or named in `PYTHONPATH`, and where Python starts without its `site` module (`python -S`, some bundlers), two lines at the top of the program turn it on:

  ```python
  import oldman_sanic

  oldman_sanic.install()
  ```

- Both packages install a `sanic` command under the same name, so uninstalling either removes it. `pip install --force-reinstall` with the name of the remaining one brings it back.

## Moving on without it

An application that is to stay on oldman-server can drop this package: replace `sanic` by `oldman_server` in the imports, `Sanic` by `OldmanServer`, and `SANIC_` by `OLDMAN_SERVER_` in the environment, and see [Differences from Sanic](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md) for the rest, JSON above all.

## License

MIT
