# 自定义 CLI 命令

服务通过 [`sanic` 命令](../running/running.md#通过命令运行)启动。你可以向它添加自己的命令。命令的基本调用方式如下：

```sh
sanic path.to:app exec <command> [--arg=value]
```

`Sanic` 实例的 `@app.command` 装饰器可以让一个函数从命令行调用。

```python
@app.command
async def hello(name="world"):
    print(f"Hello, {name}.")
```

`exec` 动作会运行这个命令。

```sh
sanic path.to:app exec hello --name=Adam
```

命令的处理函数可以是同步的，也可以是异步的。函数的每个参数都会变成同名的命令选项，所以参数 `user_name` 通过 `--user_name=Adam` 传入。没有给出的选项保持参数的默认值；参数没有默认值时为 `None`。位置参数，以及函数没有声明的选项都会被拒绝；`**kwargs` 不会收集它们。

命令注册在应用上，蓝图无法注册命令。

默认情况下，函数名就是命令名。你可以向装饰器传入 `name` 参数来改名。

```python
@app.command(name="greet")
async def hello(name="world"):
    print(f"Hello, {name}.")
```

```sh
sanic path.to:app exec greet --name=Adam
```

> [!WARNING]
> 参数不会被转换，也不会被验证：命令行上给出的每个值都以字符串形式传入，每个选项都必须带值。处理函数的返回值会被忽略。

<!-- source: en/advanced/commands.md @ dc027618 -->
<!-- from: guide/content/en/guide/advanced/commands.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
