# Class Based Views

## Why use them?

### The problem

A common pattern when designing an API is to have multiple functionality on the same endpoint that depends upon the HTTP method.

While both of these options work, they are not good design practices and may be hard to maintain over time as your project grows.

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

### The solution

Class-based views are simply classes that implement response behavior to requests. They provide a way to compartmentalize handling of different HTTP request types at the same endpoint.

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

## Defining a view

A class-based view should subclass `sanic.views.HTTPMethodView`. You can then implement class methods with the name of the corresponding HTTP method. If a request is received whose method the view does not define, a `405: Method not allowed` response is generated.

Two methods are answered even if the view does not define them. A `HEAD` request is handled by `get`, and its response has no body. An `OPTIONS` request gets status 204 with an `Allow` header listing the methods.

> [!NOTE]
> **Different from Sanic**
> Sanic answers both with 405 unless the view defines `head` or `options`.

To register a class-based view on an endpoint, the `app.add_route` method is used. The first argument should be the defined class with the method `as_view` invoked, and the second should be the URL endpoint.

The available methods are:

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

  # You can also use async syntax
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

## Path parameters

You can use path parameters exactly as discussed in [the routing section](../basics/routing.md).

```python
class NameView(HTTPMethodView):

  def get(self, request, name):
    return text("Hello {}".format(name))

app.add_route(NameView.as_view(), "/<name>")
```

## Decorators

As discussed in [the decorators section](../best-practices/decorators.md), often you will need to add functionality to endpoints with the use of decorators. You have two options with CBV:

1. Apply to _all_ HTTP methods in the view
2. Apply individually to HTTP methods in the view

Let's see what the options look like:

### Apply to all methods

If you want to add any decorators to the class, you can set the `decorators` class variable. These will be applied to the class when `as_view` is called.

```python
class ViewWithDecorator(HTTPMethodView):
  decorators = [some_decorator_here]

  def get(self, request, name):
    return text("Hello I have a decorator")

  def post(self, request, name):
    return text("Hello I also have a decorator")

app.add_route(ViewWithDecorator.as_view(), "/url/<name>")
```

### Apply to individual methods

To decorate some methods only, decorate them individually.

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

## Generating a URL

This works just like [generating any other URL](../basics/routing.md#generating-a-url), except that the class name is a part of the endpoint.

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

<!-- from: guide/content/en/guide/advanced/class-based-views.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
