# Sanic Application

## Instance

The basic building block of an application is the `Sanic` instance. By custom it is created in a file called `server.py`, although this is not required.

```python
# /path/to/server.py

from sanic import Sanic

app = Sanic("MyHelloWorldApp")
```

## Application context

Most applications need to share data or objects between different parts of the code. For this the application instance has a `ctx` object, to which you can attach anything that should exist as long as the application does.

The most common pattern is to attach a database instance to the application.

```python
app = Sanic("MyApp")
app.ctx.db = Database()
```

While the previous example will work and is illustrative, it is typically considered best practice to attach objects in one of the two application startup [listeners](listeners.md).

```python
app = Sanic("MyApp")

@app.before_server_start
async def attach_db(app, loop):
    app.ctx.db = Database()
```

## App Registry

A `Sanic` instance is entered in a registry when it is created, and can be fetched from there later. This is useful in places where the instance is not otherwise accessible.

```python
# ./path/to/server.py
from sanic import Sanic

app = Sanic("my_awesome_server")

# ./path/to/somewhere_else.py
from sanic import Sanic

app = Sanic.get_app("my_awesome_server")
```

If you call `Sanic.get_app("non-existing")` on an app that does not exist, it raises `sanic.exceptions.SanicException` by default. You can instead have the method return a new instance with that name.

```python
app = Sanic.get_app(
    "non-existing",
    force_create=True,
)
```

If there is **only one** `Sanic` instance registered, then calling `Sanic.get_app()` with no arguments returns that instance.

```python
Sanic("My only app")

app = Sanic.get_app()
```

## Configuration

The configuration is held in the `config` attribute of the `Sanic` instance. Configuration can be modified either with dot notation or like a dictionary.

```python
app = Sanic('myapp')

app.config.DB_NAME = 'appdb'
app.config['DB_USER'] = 'appuser'

db_settings = {
    'DB_HOST': 'localhost',
    'DB_NAME': 'appdb',
    'DB_USER': 'appuser'
}
app.config.update(db_settings)
```

> [!NOTE]
> Config keys _should_ be uppercase. But, this is mainly by convention, and lowercase will work most of the time.
> ```python
> app.config.GOOD = "yay!"
> app.config.bad = "boo"
> ```

There is much [more detail about configuration](../running/configuration.md) later on.

## Factory pattern

Many of the examples in these docs will show the instantiation of the `Sanic` instance in a file called `server.py` in the "global scope" (i.e. not inside a function). This is a common pattern for very simple "hello world" style applications, but it is often beneficial to use a factory pattern instead.

A "factory" is just a function that returns an instance of the object you want to use. This allows you to abstract the instantiation of the object, but also may make it easier to isolate the application instance.

A super simple factory pattern could look like this:

```python
# ./path/to/server.py
from sanic import Sanic
from path.to.config import MyConfig
from path.to.some.blueprint import bp


def create_app() -> Sanic:
    app = Sanic("MyApp", config=MyConfig())
    app.blueprint(bp)
    return app
```

The `sanic` command recognizes a factory and calls it to get the application.

```sh
sanic path.to.server:create_app
```

A factory that has a parameter is given the parsed command line arguments in it.

## Customization

The application instance can be customized in several ways when it is created.

### Custom configuration

The simplest form of custom configuration is to pass your own object to the application instance.

If you create a custom configuration object, it is *highly* recommended that you subclass `sanic.config.Config` to inherit its behavior. You could use this option for adding properties, or your own set of custom logic.

```python
from sanic.config import Config

class MyConfig(Config):
    FOO = "bar"

app = Sanic(..., config=MyConfig())
```

A useful example of this feature would be if you wanted to use a config file in a form that differs from what is [supported](../running/configuration.md#using-sanicupdate_config).

```python
from typing import Any, Dict

import toml
from sanic import Sanic, text
from sanic.config import Config

class TomlConfig(Config):
    def __init__(self, *args, path: str, **kwargs):
        super().__init__(*args, **kwargs)

        with open(path, "r") as f:
            self.apply(toml.load(f))

    def apply(self, config):
        self.update(self._to_uppercase(config))

    def _to_uppercase(self, obj: Dict[str, Any]) -> Dict[str, Any]:
        retval: Dict[str, Any] = {}
        for key, value in obj.items():
            upper_key = key.upper()
            if isinstance(value, list):
                retval[upper_key] = [
                    self._to_uppercase(item) if isinstance(item, dict) else item
                    for item in value
                ]
            elif isinstance(value, dict):
                retval[upper_key] = self._to_uppercase(value)
            else:
                retval[upper_key] = value
        return retval

toml_config = TomlConfig(path="/path/to/config.toml")
app = Sanic(toml_config.APP_NAME, config=toml_config)
```

### Custom context

By default, the application context is a [`SimpleNamespace()`](https://docs.python.org/3/library/types.html#types.SimpleNamespace) that allows you to set any properties you want on it. However, you also have the option of passing any object whatsoever instead.

```python
app = Sanic(..., ctx=1)
```

```python
app = Sanic(..., ctx={})
```

```python
class MyContext:
    ...

app = Sanic(..., ctx=MyContext())
```

> [!NOTE]
> **Different from Sanic**
> The object you pass is used even when it is empty. Sanic replaces an empty one, such as `{}`, with a `SimpleNamespace`.

### Custom requests

It is sometimes helpful to have your own `Request` class, and have the application use it instead of the default. One example is if you wanted to modify the default `request.id` generator.

> [!NOTE]
> It is important to remember that you are passing the *class* not an instance of the class.

```python
import time

from sanic import Request, Sanic, text

class NanoSecondRequest(Request):
    @classmethod
    def generate_id(*_):
        return time.time_ns()

app = Sanic(..., request_class=NanoSecondRequest)

@app.get("/")
async def handler(request):
    return text(str(request.id))
```

### Custom error handler

See [exception handling](../best-practices/exceptions.md#custom-error-handling) for more.

```python
from sanic.handlers import ErrorHandler

class CustomErrorHandler(ErrorHandler):
    def default(self, request, exception):
        ''' handles errors that have no error handlers assigned '''
        # Your custom error handling logic...
        return super().default(request, exception)

app = Sanic(..., error_handler=CustomErrorHandler())
```

### Custom dumps function

It may sometimes be necessary or desirable to provide a custom function that serializes an object to JSON data.

```python
from functools import partial

import ujson
from sanic import Sanic

dumps = partial(ujson.dumps, escape_forward_slashes=False)
app = Sanic(__name__, dumps=dumps)
```

Or, perhaps use another library or create your own.

```python
from orjson import dumps

app = Sanic("MyApp", dumps=dumps)
```

### Custom loads function

Similar to `dumps`, you can also provide a custom function for deserializing data.

```python
from orjson import loads

app = Sanic("MyApp", loads=loads)
```

### Custom typed application

> [!NOTE]
> oldman-sanic creates the module `sanic` when it is imported. Type checkers and editors do not import it, and so do not find it. Install Sanic's own package as well, `pip install sanic`, and they read that one. It is not used when the application runs.

The type annotation of a default application instance is:

```python
sanic.app.Sanic[sanic.config.Config, types.SimpleNamespace]
```

It refers to two generic types:

1. The first is the type of the configuration object. It defaults to `sanic.config.Config`, but can be any subclass of that.
2. The second is the type of the application context. It defaults to [`SimpleNamespace()`](https://docs.python.org/3/library/types.html#types.SimpleNamespace), but can be **any object** as shown above.

Let's look at some examples of how the type will change.

Consider this example where we pass a custom subclass of `sanic.config.Config` and a custom context object.

```python
from sanic import Sanic
from sanic.config import Config

class CustomConfig(Config):
    pass

app = Sanic("test", config=CustomConfig())
reveal_type(app) # N: Revealed type is "sanic.app.Sanic[main.CustomConfig, types.SimpleNamespace]"
```
```
sanic.app.Sanic[main.CustomConfig, types.SimpleNamespace]
```

Similarly, when passing a custom context object, the type will change to reflect that.

```python
from sanic import Sanic

class Foo:
    pass

app = Sanic("test", ctx=Foo())
reveal_type(app)  # N: Revealed type is "sanic.app.Sanic[sanic.config.Config, main.Foo]"
```
```
sanic.app.Sanic[sanic.config.Config, main.Foo]
```

Of course, you can set both the config and context to custom types.

```python
from sanic import Sanic
from sanic.config import Config

class CustomConfig(Config):
    pass

class Foo:
    pass

app = Sanic("test", config=CustomConfig(), ctx=Foo())
reveal_type(app)  # N: Revealed type is "sanic.app.Sanic[main.CustomConfig, main.Foo]"
```
```
sanic.app.Sanic[main.CustomConfig, main.Foo]
```

This pattern is particularly useful if you create a custom type alias for your application instance so that you can use it to annotate listeners and handlers.

```python
# ./path/to/types.py
from sanic.app import Sanic
from sanic.config import Config
from myapp.context import MyContext
from typing import TypeAlias

MyApp: TypeAlias = Sanic[Config, MyContext]
```

```python
# ./path/to/listeners.py
from myapp.types import MyApp

def add_listeners(app: MyApp):
    @app.before_server_start
    async def before_server_start(app: MyApp):
        # do something with your fully typed app instance
        await app.ctx.db.connect()
```

```python
# ./path/to/server.py
from myapp.types import MyApp
from myapp.context import MyContext
from myapp.config import MyConfig
from myapp.listeners import add_listeners

app = Sanic("myapp", config=MyConfig(), ctx=MyContext())
add_listeners(app)
```

### Custom typed request

You can also customize the type of the request object. This is useful if you want to add custom properties to the request object, or be able to access your custom properties of a typed application instance.

The default type of a request instance is:

```python
sanic.request.Request[
    sanic.app.Sanic[sanic.config.Config, types.SimpleNamespace],
    types.SimpleNamespace
]
```

It refers to two generic types:

1. The first is the type of the application instance. It defaults to `sanic.app.Sanic[sanic.config.Config, types.SimpleNamespace]`, but can be any subclass of that.
2. The second is the type of the request context. It defaults to `types.SimpleNamespace`, but can be **any object** as shown above in [custom requests](#custom-requests).

Let's look at some examples of how the type will change.

Expanding upon the full example above where there is a type alias for a customized application instance, we can also create a custom request type so that we can access those same type annotations.

Of course, you do not need type aliases for this to work. We are only showing them here to cut down on the amount of code shown.

```python
from sanic import Request
from myapp.types import MyApp
from types import SimpleNamespace

def add_routes(app: MyApp):
    @app.get("/")
    async def handler(request: Request[MyApp, SimpleNamespace]):
        # do something with your fully typed app instance
        results = await request.app.ctx.db.query("SELECT * FROM foo")
```

Perhaps you have a custom request object that generates a custom context object. You can type annotate it to properly access those properties with your IDE as shown here.

```python
from sanic import Request, Sanic
from sanic.config import Config

class CustomConfig(Config):
    pass

class Foo:
    pass

class RequestContext:
    foo: Foo

class CustomRequest(Request[Sanic[CustomConfig, Foo], RequestContext]):
    @staticmethod
    def make_context() -> RequestContext:
        ctx = RequestContext()
        ctx.foo = Foo()
        return ctx

app = Sanic(
    "test", config=CustomConfig(), ctx=Foo(), request_class=CustomRequest
)

@app.get("/")
async def handler(request: CustomRequest):
    # Full access to typed:
    # - custom application configuration object
    # - custom application context object
    # - custom request context object
    pass
```

See more information in the [custom request context](request.md#custom-request-context) section.

<!-- from: guide/content/en/guide/basics/app.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
