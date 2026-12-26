# 模板

Sanic Extensions 渲染 [Jinja](https://jinja.palletsprojects.com/) 模板。安装 Jinja 即可，无需其他设置：

```sh
pip install Jinja2
```

## 从文件渲染模板

模板放在目录 `templates` 中，该目录在服务器启动所在的目录下查找。示例使用这个文件 `templates/foo.html`：

```html
<!DOCTYPE html>
<html lang="en">
    <head>
        <title>My Webpage</title>
    </head>
    <body>
        <h1>Hello, world!</h1>
        <ul>
            {% for item in seq %}
            <li>{{ item }}</li>
            {% endfor %}
        </ul>
    </body>
</html>
```

名为 `.html`、`.htm` 与 `.xml` 的模板，以及由字符串生成的模板，会转义其中的值。除了处理函数的值，模板还可以使用 `request`，以及应用的 `url_for()`。

### 作为装饰器

模板在定义路由时加载一次。处理函数返回的是要填入模板的值。

```python
@app.get("/")
@app.ext.template("foo.html")
async def handler(request: Request):
    return {"seq": ["one", "two"]}
```

装饰器接受 `status`、`headers` 与 `content_type` 参数，用于响应。如果处理函数返回的是其他类型的响应，例如 `text("...")`，则原样发送。

### 作为函数

`render()` 与 `text()`、`json()` 一样返回响应。状态码、标头与 cookie 可以每个请求都不同。

```python
from sanic_ext import render

@app.get("/alt")
async def handler(request: Request):
    return await render(
        "foo.html", context={"seq": ["three", "four"]}, status=400
    )
```

### 两者并用

`render()` 不指定模板名称时，使用装饰器中的模板。

```python
from sanic_ext import render

@app.get("/")
@app.ext.template("foo.html")
async def handler(request: Request):
    return await render(context={"seq": ["five", "six"]}, status=400)
```

## 从字符串渲染模板

```python
from sanic_ext import render
from textwrap import dedent

@app.get("/")
async def handler(request):
    template = dedent("""
        <ul>
        {% for item in seq %}
            <li>{{ item }}</li>
        {% endfor %}
        </ul>
    """)
    return await render(
        template_source=template,
        context={"seq": ["three", "four"]},
    )
```

如果一个进程中有多个应用，`render()` 还需要参数 `app`。

## Jinja 环境

`app.ext.environment` 是 Jinja 的 `Environment`，可以在这里添加过滤器与全局值：

```python
app.ext.environment.filters["shout"] = str.upper
app.ext.environment.globals["site"] = "Mine"
```

## 开发

开启[自动重新加载](../running/development.md#自动重新加载器)后，模板目录中的文件有改动时，服务器也会重新启动。

## 配置

| 设置 | 默认值 | 说明 |
|---|---|---|
| `TEMPLATING_PATH_TO_TEMPLATES` | `"templates"` | 模板的目录，或按此顺序查找的目录列表 |
| `TEMPLATING_ENABLE_ASYNC` | `True` | 模板是否可以等待协程（Jinja 的 `enable_async`） |

在第一次使用 `app.ext` 之前设置它们。

<!-- source: en/sanic-ext/templating-jinja.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/templating/jinja.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
