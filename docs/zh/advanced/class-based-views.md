# 类视图

## 为什么使用它们？

### 问题

设计 API 时常见的做法，是让同一个端点根据 HTTP 方法执行不同的功能。

下面两种写法都能工作，但设计上并不好，随着项目变大，维护会越来越难。

```python
@app.get("/foo")
async def foo_get(request):
    ...

@app.post("/foo")
async def foo_post(request):
    ...

@app.put("/foo")
async def foo_put(request):
    ...

@app.route("/bar", methods=["GET", "POST", "PATCH"])
async def bar(request):
    if request.method == "GET":
        ...

    elif request.method == "POST":
        ...

    elif request.method == "PATCH":
        ...
```

### 解决办法

类视图就是实现请求响应行为的类。它把同一个端点上针对不同 HTTP 请求类型的处理分隔开来。

```python
from sanic.views import HTTPMethodView

class FooBar(HTTPMethodView):
    async def get(self, request):
        ...

    async def post(self, request):
        ...

    async def put(self, request):
        ...

app.add_route(FooBar.as_view(), "/foobar")
```

## 定义视图

类视图应继承 `sanic.views.HTTPMethodView`。然后用对应 HTTP 方法的名字实现类方法。如果收到的请求，其方法在视图中没有定义，就会生成 `405: Method not allowed` 响应。

即使视图没有定义，也有两个方法会得到响应。`HEAD` 请求由 `get` 处理，响应没有正文。`OPTIONS` 请求得到状态码 204，并带有列出各方法的 `Allow` 标头。

> [!NOTE]
> **与 Sanic 不同**
> Sanic 对这两者都返回 405，除非视图定义了 `head` 或 `options`。

要把类视图注册到某个端点上，使用 `app.add_route` 方法。第一个参数是调用过 `as_view` 的已定义类，第二个参数是 URL 端点。

可用的方法有：

- get
- post
- put
- patch
- delete
- head
- options

```python
from sanic.views import HTTPMethodView
from sanic.response import text

class SimpleView(HTTPMethodView):

  def get(self, request):
      return text("I am get method")

  # 也可以使用 async 语法
  async def post(self, request):
      return text("I am post method")

  def put(self, request):
      return text("I am put method")

  def patch(self, request):
      return text("I am patch method")

  def delete(self, request):
      return text("I am delete method")

app.add_route(SimpleView.as_view(), "/")
```

## 路径参数

路径参数的用法与[路由一节](../basics/routing.md)所述完全相同。

```python
class NameView(HTTPMethodView):

  def get(self, request, name):
    return text("Hello {}".format(name))

app.add_route(NameView.as_view(), "/<name>")
```

## 装饰器

正如[装饰器一节](../best-practices/decorators.md)所述，通常需要用装饰器为端点添加功能。类视图有两种做法：

1. 应用于视图中的_所有_ HTTP 方法
2. 分别应用于视图中的各个 HTTP 方法

下面看看两种做法的样子：

### 应用于所有方法

如果要为整个类添加装饰器，可以设置类变量 `decorators`。调用 `as_view` 时，它们会应用到这个类上。

```python
class ViewWithDecorator(HTTPMethodView):
  decorators = [some_decorator_here]

  def get(self, request, name):
    return text("Hello I have a decorator")

  def post(self, request, name):
    return text("Hello I also have a decorator")

app.add_route(ViewWithDecorator.as_view(), "/url/<name>")
```

### 应用于单个方法

如果只想装饰其中几个方法，就逐个装饰它们。

```python
class ViewWithSomeDecorator(HTTPMethodView):

    @staticmethod
    @some_decorator_here
    def get(request, name):
        return text("Hello I have a decorator")

    def post(self, request, name):
        return text("Hello I do not have any decorators")

    @some_decorator_here
    def patch(self, request, name):
        return text("Hello I have a decorator")
```

## 生成 URL

这与[生成其他任何 URL](../basics/routing.md#生成-url)的方法相同，只是端点中包含了类名。

```python
@app.route("/")
def index(request):
    url = app.url_for("SpecialClassView")
    return redirect(url)

class SpecialClassView(HTTPMethodView):
    def get(self, request):
        return text("Hello from the Special Class View!")

app.add_route(SpecialClassView.as_view(), "/special_class_view")
```

<!-- source: en/advanced/class-based-views.md @ dc027618 -->
<!-- from: guide/content/en/guide/advanced/class-based-views.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
