# Custom CLI Commands

The server is started with the [`sanic` command](../running/running.md#running-via-command). You can add commands of your own to it. Commands are invoked using the following basic pattern:

```sh
sanic path.to:app exec <command> [--arg=value]
```

The `@app.command` decorator of a `Sanic` instance makes a function callable from the command line.

```python
@app.command
async def hello(name="world"):
    print(f"Hello, {name}.")
```

The `exec` action runs the command.

```sh
sanic path.to:app exec hello --name=Adam
```

Command handlers can be either synchronous or asynchronous. Each parameter of the function becomes an option of the command with the same name, so the parameter `user_name` is given as `--user_name=Adam`. An option that is not given leaves the parameter at its default, or at `None` if it has none. Positional arguments and options that the function does not declare are refused; `**kwargs` does not collect them.

Commands are registered on the application; a blueprint cannot register them.

By default, the name of the function will be the command name. You can override this by passing the `name` argument to the decorator.

```python
@app.command(name="greet")
async def hello(name="world"):
    print(f"Hello, {name}.")
```

```sh
sanic path.to:app exec greet --name=Adam
```

> [!WARNING]
> The arguments are not converted or validated: each value given on the command line arrives as a string, and every option needs a value. The return value of the handler is ignored.

<!-- from: guide/content/en/guide/advanced/commands.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
