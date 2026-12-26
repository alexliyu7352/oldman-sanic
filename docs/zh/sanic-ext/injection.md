# 依赖注入

处理函数可以带有一些参数，由框架为每个请求创建。框架依据处理函数的类型注解找到它们。用途例如：

- 当前会话的用户，由请求的某个标头找到
- 用你自己的类表示的路径参数
- 数据库连接等服务

`app.ext` 有两个方法用于此：

| 方法 | 参数 |
|---|---|
| `app.ext.add_dependency(type, constructor=None, request_arg=None)` | `type`：要查找的类型注解<br>`constructor`：返回对象的函数；没有它时调用 `type`<br>`request_arg`：构造函数中接收请求的参数名，用于没有类型注解的情况，例如 `lambda` |
| `app.ext.dependency(obj, name=None)` | `obj`：已经存在的对象；处理函数通过它的类获取它 |

## 来自路径参数的对象

路径参数以关键字参数的形式传给构造函数。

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

对象即 `IceCream(flavor="chocolate")` 的结果。

## 构造函数

构造函数可以是函数、协程函数或类方法。带有 `Request` 注解的参数会接收请求。其他参数是路径参数，或者本身也是依赖。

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

一个类可以依赖另一个类，两个类都要添加：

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

如果缺少某个依赖，或者两个依赖互相依赖，服务器不会启动，错误信息中会写出它们的名字。

每个请求、每个需要它的地方，都会创建一个对象。

## 来自请求的对象

构造函数可以读取请求，也可以等待其他操作，例如查询数据库。它在请求中间件之前运行，此时还没有正文。需要正文的构造函数要自己先接收正文：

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

### 请求进行到后面时

使用这个设置时，对象在请求中间件之后创建，此时正文已经存在。构造函数可以使用中间件放入 `request.ctx` 的内容，无需调用 `receive_body()`。

```python
app.config.INJECTION_SIGNAL = "http.handler.before"
```

在第一次使用 `app.ext` 之前设置它。默认值为 `"http.routing.after"`。两者都是服务器的[信号](../advanced/signals.md#内置信号)。

## 服务

像连接池这样在应用存在期间一直存在的对象，用 `dependency()` 添加。处理函数拿到的对象带有类型，从 `request.app.ctx` 取得的则没有。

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

对于已经放在别处的对象，同样可以用 `add_dependency()` 添加：

```python
def get_db(request: Request):
    return request.app.ctx.db_conn

@app.before_server_start
async def setup_db(app):
    app.ctx.db_conn = FakeConnection()
    app.ext.add_dependency(FakeConnection, get_db)
```

## 常量

配置中的值按参数名注入：

```python
app.ext.add_constant("limit", 25)

@app.get("/")
async def handler(request, limit: int):
    return json(limit)
```

`add_constant()` 同时会设置 `app.config.LIMIT`。`app.ext.load_constants({"unit": "kg"})` 可以一次添加多个。设置 `INJECTION_LOAD_CUSTOM_CONSTANTS = True` 后，应用添加到配置中的每个设置都可以注入。

参数必须有类型注解，注解是什么类型都可以。

## 泛型

类型注解必须与添加的类型相同：`Foo` 不等于 `Foo[str]`。`dependency()` 使用对象所属的类，所以在这个例子中，注解为 `Test[str]` 的处理函数拿不到对象，并回应 500：

```python
class Test(typing.Generic[T]):
    test: T

app.ext.dependency(Test())

@app.get("/")
def test(request, test: Test[str]):
    ...
```

应当改为用完整类型添加：

```python
_singleton = Test()
app.ext.add_dependency(Test[str], lambda: _singleton)
```

> [!NOTE]
> **与 Sanic 不同**
>
> 构造函数的参数也可以带有这样的类型，例如 `list[Client]`，前提是已经添加。

## 开销

不注入任何东西的应用，使用这个扩展没有任何开销。如果启动之前添加了什么，或者某个处理函数有一个没有其他来源的参数，那么每个请求都会查看它的处理函数是否需要对象。

在监听器中通过 `app.amend()` 添加的处理函数，只有在启动前已满足上面两个条件之一时，才能获得依赖。否则会记录一条警告，对它的请求会以状态码 500 失败。

<!-- source: en/sanic-ext/injection.md @ 13e4319e -->
<!-- from: guide/content/en/plugins/sanic-ext/injection.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
