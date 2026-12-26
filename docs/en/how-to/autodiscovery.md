# Autodiscovery of Blueprints, Middleware, and Listeners

> How do I autodiscover the components I am using to build my application?

One of the first problems someone faces when building an application, is how to structure the project. The framework makes heavy use of decorators to register route handlers, middleware, and listeners. And, after creating blueprints, they need to be mounted to the application.

A possible solution is a single file in which **everything** is imported and applied to the `Sanic` instance. Another is passing the `Sanic` instance around as a global variable. Both of these solutions have their drawbacks.

An alternative is autodiscovery. You point your application at modules (already imported, or strings), and let it wire everything up.

## `server.py`

```python
from sanic import Sanic
from sanic.response import empty

import blueprints
from utility import autodiscover

app = Sanic("auto")
autodiscover(
    app,
    blueprints,
    "parent.child",
    "listeners.something",
    recursive=True,
)

app.route("/")(lambda _: empty())
```
```text
Main  20:01:56 INFO: oldman-server 0.1.5: auto on http://127.0.0.1:8000 (debug mode, 1 worker)
Main  20:01:57 DEBUG: Creating multiprocessing context using 'spawn'
Main  20:01:57 DEBUG: Starting a process: Sanic-Server-0-0
Main  20:01:57 DEBUG: Starting a process: Sanic-Reloader-0
Srv 0 20:01:57 INFO: Starting native worker [2507134]
Srv 0 20:01:57 DEBUG: Process ack: Sanic-Server-0-0 [2507134]
Srv 0 20:01:57 INFO: The native host serves auto without its fast path: TOUCHUP is off (debug mode turns it off)
Srv 0 20:01:57 DEBUG: something
Srv 0 20:01:57 DEBUG: something @ level1
Srv 0 20:01:57 DEBUG: something inside __init__.py
Srv 0 20:01:57 DEBUG: something @ nested
Srv 0 20:01:57 DEBUG: something @ level3
Srv 0 20:01:57 INFO: Worker ready [2507134]
```

## `utility.py`

```python

from glob import glob
from importlib import import_module, util
from inspect import getmembers
from pathlib import Path
from types import ModuleType
from typing import Union

from sanic.blueprints import Blueprint

def autodiscover(
    app, *module_names: Union[str, ModuleType], recursive: bool = False
):
    mod = app.__module__
    blueprints = set()
    _imported = set()

    def _find_bps(module):
        nonlocal blueprints

        for _, member in getmembers(module):
            if isinstance(member, Blueprint):
                blueprints.add(member)

    for module in module_names:
        if isinstance(module, str):
            module = import_module(module, mod)
            _imported.add(module.__file__)
        _find_bps(module)

        if recursive:
            base = Path(module.__file__).parent
            for path in glob(f"{base}/**/*.py", recursive=True):
                if path not in _imported:
                    name = "module"
                    if "__init__" in path:
                        *_, name, __ = path.split("/")
                    spec = util.spec_from_file_location(name, path)
                    specmod = util.module_from_spec(spec)
                    _imported.add(path)
                    spec.loader.exec_module(specmod)
                    _find_bps(specmod)

    for bp in blueprints:
        app.blueprint(bp)
```

## `blueprints/level1.py`

```python
from sanic import Blueprint
from sanic.log import logger

level1 = Blueprint("level1")

@level1.after_server_start
def print_something(app):
    logger.debug("something @ level1")
```

## `blueprints/one/two/level3.py`

```python
from sanic import Blueprint
from sanic.log import logger

level3 = Blueprint("level3")

@level3.after_server_start
def print_something(app):
    logger.debug("something @ level3")
```

## `listeners/something.py`

```python
from sanic import Sanic
from sanic.log import logger

app = Sanic.get_app("auto")

@app.after_server_start
def print_something(app):
    logger.debug("something")
```

## `parent/child/__init__.py`

```python
from sanic import Blueprint
from sanic.log import logger

bp = Blueprint("__init__")

@bp.after_server_start
def print_something(app):
    logger.debug("something inside __init__.py")
```

## `parent/child/nested.py`

```python
from sanic import Blueprint
from sanic.log import logger

nested = Blueprint("nested")

@nested.after_server_start
def print_something(app):
    logger.debug("something @ nested")
```

---

```text
here is the directory tree

. # run 'sanic server -d' here
├── blueprints
│   ├── __init__.py # you need to add this file, it can be empty
│   ├── level1.py
│   └── one
│       └── two
│           └── level3.py
├── listeners
│   └── something.py
├── parent
│   └── child
│       ├── __init__.py
│       └── nested.py
├── server.py
└── utility.py
```

```sh
source ./.venv/bin/activate # activate the virtual environment in which oldman-sanic is installed
sanic server -d # run this in the directory that contains server.py
```

Among these, the listeners write messages such as the following. The order of the blueprints' listeners may differ from start to start, because `autodiscover` collects the blueprints in a set.

```text
Srv 0 20:01:57 DEBUG: something
Srv 0 20:01:57 DEBUG: something @ level1
Srv 0 20:01:57 DEBUG: something inside __init__.py
Srv 0 20:01:57 DEBUG: something @ nested
Srv 0 20:01:57 DEBUG: something @ level3
```

<!-- from: guide/content/en/guide/how-to/autodiscovery.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
