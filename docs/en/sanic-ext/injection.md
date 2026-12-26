# Dependency Injection

A handler can have arguments that the framework creates for each request. It finds them by the type annotations of the handler. Uses are, for example:

- the user of the current session, found by a header of the request
- a path parameter as an object of your own class
- services such as a database connection

`app.ext` has two methods for this:

| Method | Arguments |
|---|---|
| `app.ext.add_dependency(type, constructor=None, request_arg=None)` | `type`: the annotation that is looked for<br>`constructor`: a function that returns the object; without one, `type` is called<br>`request_arg`: the name of the constructor's argument for the request, if it has no annotation, as in a `lambda` |
| `app.ext.dependency(obj, name=None)` | `obj`: an object that exists already; handlers get it by its class |

## Objects from path parameters

The path parameters are passed to the constructor as keyword arguments.

```python
@dataclass
class IceCream:
    flavor: str

    def __str__(self) -> str:
        return f"{self.flavor.title()} (Yum!)"

app.ext.add_dependency(IceCream)

@app.get("/<flavor:str>")
async def ice_cream(request, flavor: IceCream):
    return text(f"You chose: {flavor}")
```

```
$ curl localhost:8000/chocolate
You chose: Chocolate (Yum!)
```

The object is the result of `IceCream(flavor="chocolate")`.

## Constructors

A constructor is a function, a coroutine function or a class method. An argument with the annotation `Request` gets the request. Other arguments are path parameters, or dependencies themselves.

```python
@dataclass
class PersonID:
    person_id: int

@dataclass
class Person:
    person_id: PersonID
    name: str
    age: int

    @classmethod
    async def create(cls, request: Request, person_id: int):
        return cls(person_id=PersonID(person_id), name="noname", age=111)


app.ext.add_dependency(Person, Person.create)
app.ext.add_dependency(PersonID)

@app.get("/person/<person_id:int>")
async def person_details(
    request: Request, person_id: PersonID, person: Person
):
    return text(f"{person_id}\n{person}")
```

```
$ curl localhost:8000/person/123
PersonID(person_id=123)
Person(person_id=PersonID(person_id=123), name='noname', age=111)
```

A class can depend on another one. Both have to be added:

```python
class Alpha:
    ...

class Beta:
    def __init__(self, alpha: Alpha) -> None:
        self.alpha = alpha

app.ext.add_dependency(Alpha)
app.ext.add_dependency(Beta)

@app.get("/beta")
async def handler(request: Request, beta: Beta):
    return json(isinstance(beta.alpha, Alpha))
```

If a dependency is missing, or if two depend on each other, the server does not start, and the message names them.

An object is created for each request, and for each place that needs it.

## Objects from the request

A constructor can read the request, and wait for a database, for example. It runs before the request middleware and before the body is there. A constructor that needs the body receives it first:

```python
@dataclass
class UserProfile:
    name: str
    age: int
    email: str

async def compile_profile(request: Request):
    await request.receive_body()
    body = request.json
    days = (date.today() - date.fromisoformat(body["birthday"])).days
    return UserProfile(
        name=body["name"],
        age=days // 365,
        email=f"{body['name'].lower()}@something.com",
    )

app.ext.add_dependency(UserProfile, compile_profile)

@app.patch("/profile")
async def update_profile(request, profile: UserProfile):
    return json(
        {"name": profile.name, "age": profile.age, "email": profile.email}
    )
```

```
$ curl localhost:8000/profile -X PATCH -d '{"name": "Alice", "birthday": "2000-01-01"}'
{"name":"Alice","age":26,"email":"alice@something.com"}
```

### Later in the request

With this setting the objects are created after the request middleware, when the body is there. A constructor can then use what a middleware has put into `request.ctx`, and does not need `receive_body()`.

```python
app.config.INJECTION_SIGNAL = "http.handler.before"
```

Set it before the first use of `app.ext`. The default is `"http.routing.after"`. Both are [signals](../advanced/signals.md#built-in-signals) of the server.

## Services

An object that exists as long as the application, such as a connection pool, is added with `dependency()`. The handler gets it with its type, which `request.app.ctx` does not have.

```python
class FakeConnection:
    async def execute(self, query: str, **arguments):
        return "result"

@app.before_server_start
async def setup_db(app):
    app.ext.dependency(FakeConnection())

@app.get("/")
async def handler(request, conn: FakeConnection):
    response = await conn.execute("...")
    return text(response)
```

```
$ curl localhost:8000/
result
```

The same with `add_dependency()`, for an object that is somewhere else already:

```python
def get_db(request: Request):
    return request.app.ctx.db_conn

@app.before_server_start
async def setup_db(app):
    app.ctx.db_conn = FakeConnection()
    app.ext.add_dependency(FakeConnection, get_db)
```

## Constants

Values of the configuration are injected by the name of the argument:

```python
app.ext.add_constant("limit", 25)

@app.get("/")
async def handler(request, limit: int):
    return json(limit)
```

`add_constant()` also sets `app.config.LIMIT`. `app.ext.load_constants({"unit": "kg"})` adds several. With `INJECTION_LOAD_CUSTOM_CONSTANTS = True`, each setting that the application has added to its configuration can be injected.

The argument needs an annotation. Which one it is does not matter.

## Generic types

An annotation has to be the same as the type that was added: `Foo` is not `Foo[str]`. `dependency()` uses the class of the object, so a handler with the annotation `Test[str]` does not get the object in this example, and answers with 500:

```python
class Test(typing.Generic[T]):
    test: T

app.ext.dependency(Test())

@app.get("/")
def test(request, test: Test[str]):
    ...
```

Add it with the whole type instead:

```python
_singleton = Test()
app.ext.add_dependency(Test[str], lambda: _singleton)
```

> [!NOTE]
> **Different from Sanic**
>
> An argument of a constructor can have such a type too, for example `list[Client]`, if it was added.

## Cost

An application that injects nothing pays nothing for this extension. If anything is added before the start, or if a handler has an argument that nothing else gives it, each request looks up whether its handler needs an object.

A handler that is added with `app.amend()` in a listener gets its dependencies only if one of these conditions was true before the start. Otherwise a warning is logged, and the requests to it fail with the status 500.

<!-- from: guide/content/en/plugins/sanic-ext/injection.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
