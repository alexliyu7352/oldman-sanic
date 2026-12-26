# Documentation

oldman-sanic is a Python web framework and web server with `async`/`await` handlers. It runs applications written for [Sanic](https://github.com/sanic-org/sanic) 25.12: the imports, the `sanic` command, the settings and the extensions stay as they are. The HTTP server under it is [oldman-server](https://github.com/alexliyu7352/oldman-server), written in C++.

```sh
pip install oldman-sanic
```

| Section | What it covers |
|---|---|
| [Getting started](getting-started.md) | Installation and the first application |
| [Basics](basics/README.md) | The application, handlers, requests, responses, routing, middleware |
| [Advanced](advanced/README.md) | Class-based views, streaming, WebSockets, signals, custom commands |
| [Best practices](best-practices/README.md) | Blueprints, exceptions, logging, testing |
| [Running](running/README.md) | Configuration, development, the `sanic` command, worker processes |
| [Deployment](deployment/README.md) | Caddy, nginx, Docker |
| [How to](how-to/README.md) | Complete examples for common questions |
| [Sanic Extensions](sanic-ext/README.md) | OpenAPI, CORS, templates, dependency injection, validation |
| [Sanic Testing](sanic-testing/README.md) | The test clients |

## An existing Sanic project

`oldman-sanic check` reads a project and lists what has to be changed and what behaves differently, each with its file and line. It runs and changes nothing.

```sh
pip install oldman-sanic
oldman-sanic check path/to/project
```

The next steps, and how to go back, are in [Migrating an existing project](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#migrating-an-existing-project). What oldman-sanic does not have, such as TLS and ASGI, is listed in [What does not work](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#what-does-not), and what it does differently on purpose in [Differences from Sanic](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md).

## About these pages

They began as the [user guide of Sanic](https://sanic.dev/) 25.12, by the Sanic Community Organization, under its [MIT license](https://github.com/alexliyu7352/oldman-sanic/blob/main/docs/LICENSE). They are being checked against oldman-sanic one by one. A page that has not been checked yet says so at its top: it may describe something that oldman-sanic does differently or does not have.

oldman-sanic is independent of the Sanic Community Organization and is not endorsed by it. Please report mistakes in these pages [here](https://github.com/alexliyu7352/oldman-sanic/issues), not to Sanic.
