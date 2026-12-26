# html5tagger

[html5tagger](https://github.com/sanic-org/html5tagger/) builds HTML in Python, without template files. It is a package of its own, and does not need the extensions:

```sh
pip install html5tagger
```

```python
from html5tagger import Document
from sanic import Sanic
from sanic.response import html

app = Sanic("MyApp")

@app.get("/")
async def handler(request):
    names = ["one", "<two>"]
    doc = Document("My Webpage")
    doc.h1("Hello, world!")
    with doc.ul:
        for name in names:
            doc.li(name)
    return html(doc)
```

Text is escaped.

<!-- from: guide/content/en/plugins/sanic-ext/templating/html5tagger.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
