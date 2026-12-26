# Templating

The extensions render templates of [Jinja](https://jinja.palletsprojects.com/). Install it, and there is nothing else to set up:

```sh
pip install Jinja2
```

## Rendering a template from a file

The templates are in the directory `templates`, which is looked for in the directory that the server is started in. The examples use this one, `templates/foo.html`:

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

Values are escaped in templates with the names `.html`, `.htm` and `.xml`, and in those made from a string. Besides the values of the handler, a template has `request`, and `url_for()` of the application.

### As a decorator

The template is loaded once, when the route is defined. The handler returns the values.

```python
@app.get("/")
@app.ext.template("foo.html")
async def handler(request: Request):
    return {"seq": ["one", "two"]}
```

The decorator takes `status`, `headers` and `content_type` for the response. If the handler returns a response of another kind, such as `text("...")`, it is sent as it is.

### As a function

`render()` returns a response, like `text()` and `json()` do. Status, headers and cookies can be different for each request.

```python
from sanic_ext import render

@app.get("/alt")
async def handler(request: Request):
    return await render(
        "foo.html", context={"seq": ["three", "four"]}, status=400
    )
```

### Both

`render()` without the name of a template uses that of the decorator.

```python
from sanic_ext import render

@app.get("/")
@app.ext.template("foo.html")
async def handler(request: Request):
    return await render(context={"seq": ["five", "six"]}, status=400)
```

## Rendering a template from a string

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

If the process has several applications, `render()` needs the argument `app` as well.

## The Jinja environment

`app.ext.environment` is the `Environment` of Jinja, where you add filters and global values:

```python
app.ext.environment.filters["shout"] = str.upper
app.ext.environment.globals["site"] = "Mine"
```

## Development

With [automatic reload](../running/development.md#automatic-reloader), the server also restarts after a change in the directory of the templates.

## Configuration

| Key | Default | Description |
|---|---|---|
| `TEMPLATING_PATH_TO_TEMPLATES` | `"templates"` | The directory of the templates, or a list of directories, searched in this order |
| `TEMPLATING_ENABLE_ASYNC` | `True` | Whether templates can wait for coroutines (`enable_async` of Jinja) |

Set them before the first use of `app.ext`.

<!-- from: guide/content/en/plugins/sanic-ext/templating/jinja.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
