# html5tagger

[html5tagger](https://github.com/sanic-org/html5tagger/) 用 Python 构建 HTML，无需模板文件。它是独立的包，不需要 Sanic Extensions：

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

文字会被转义。

<!-- source: en/sanic-ext/templating-html5tagger.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/templating/html5tagger.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
