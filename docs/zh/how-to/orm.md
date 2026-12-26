# ORM

> 如何在 oldman-sanic 中使用 SQLAlchemy？

任何 ORM 都可以使用。最好选择支持 `async`/`await` 的：等待数据库时不阻塞事件循环，否则工作进程在这段时间里无法处理其他请求。本页介绍三种：

- [SQLAlchemy](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Tortoise ORM](https://tortoise.github.io/)
- [Mayim](https://ahopkins.github.io/mayim/)，需要你自己写 SQL

示例使用 SQLite，无需数据库服务器。若使用 PostgreSQL 或 MySQL，请安装对应的驱动并修改 URL。

## SQLAlchemy

### 依赖

```shell
pip install "sqlalchemy[asyncio]" aiosqlite
```

| 数据库 | 驱动 | URL |
|---|---|---|
| SQLite | `aiosqlite` | `sqlite+aiosqlite:///test.db` |
| PostgreSQL | `asyncpg` | `postgresql+asyncpg://user:password@localhost/test` |
| MySQL | `aiomysql` | `mysql+aiomysql://user:password@localhost/test` |

### 定义 ORM 模型

```python
# ./models.py
from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True)

class Person(Base):
    __tablename__ = "person"

    name: Mapped[str]
    cars: Mapped[list["Car"]] = relationship(back_populates="user")

    def to_dict(self):
        return {"name": self.name, "cars": [{"brand": car.brand} for car in self.cars]}

class Car(Base):
    __tablename__ = "car"

    brand: Mapped[str]
    user_id: Mapped[int] = mapped_column(ForeignKey("person.id"))
    user: Mapped[Person] = relationship(back_populates="cars")
```

### 创建应用与引擎

每个工作进程都需要自己的引擎和自己的连接。引擎在工作进程启动时创建，停止时关闭。数据表只在主进程中创建一次。

```python
# ./server.py
from sanic import Sanic
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from models import Base

DATABASE = "sqlite+aiosqlite:///test.db"

app = Sanic("my_app")

@app.main_process_start
async def create_tables(app):
    engine = create_async_engine(DATABASE)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await engine.dispose()

@app.before_server_start
async def connect(app):
    app.ctx.engine = create_async_engine(DATABASE)
    app.ctx.session = async_sessionmaker(app.ctx.engine, expire_on_commit=False)

@app.after_server_stop
async def disconnect(app):
    await app.ctx.engine.dispose()
```

### 注册路由

处理函数为每个请求打开一个会话。`begin()` 开始一个事务：代码块正常结束时提交，若代码块引发异常则回滚。

```python
# ./server.py
from sanic import json
from sanic.exceptions import NotFound
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from models import Car, Person

@app.post("/user")
async def create_user(request):
    person = Person(name="foo", cars=[Car(brand="Tesla")])
    async with request.app.ctx.session.begin() as session:
        session.add(person)
    return json(person.to_dict(), status=201)

@app.get("/user/<pk:int>")
async def get_user(request, pk):
    async with request.app.ctx.session() as session:
        person = await session.scalar(
            select(Person).where(Person.id == pk).options(selectinload(Person.cars))
        )
    if person is None:
        raise NotFound(f"There is no user {pk}")
    return json(person.to_dict())
```

`selectinload` 会在加载用户的同时加载汽车。没有它的话，访问 `person.cars` 时就需要再查询一次，而那里不能 await，SQLAlchemy 会为此引发异常。

### 发送请求

```sh
curl -X POST http://127.0.0.1:8000/user
{"name":"foo","cars":[{"brand":"Tesla"}]}
```

```sh
curl http://127.0.0.1:8000/user/1
{"name":"foo","cars":[{"brand":"Tesla"}]}
```

## Tortoise-ORM

### 依赖

```shell
pip install tortoise-orm
```

其中已包含 SQLite 的驱动。其他数据库请安装 `tortoise-orm[asyncpg]` 或 `tortoise-orm[asyncmy]`。

### 定义 ORM 模型

模型的写法与 Django 相似。

```python
# ./models.py
from tortoise import Model, fields

class Users(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(50)

    def __str__(self):
        return f"I am {self.name}"
```

### 创建应用

`register_tortoise` 是 Tortoise 为 Sanic 提供的函数，工作进程启动时连接数据库，停止时断开。数据表只在主进程中创建一次。

```python
# ./main.py
from sanic import Sanic, response
from sanic.exceptions import NotFound
from tortoise import Tortoise
from tortoise.contrib.sanic import register_tortoise

from models import Users

DATABASE = {"db_url": "sqlite://test.db", "modules": {"models": ["models"]}}

app = Sanic("my_app")
register_tortoise(app, **DATABASE)

@app.main_process_start
async def create_tables(app):
    await Tortoise.init(**DATABASE)
    await Tortoise.generate_schemas()
    await Tortoise.close_connections()
```

> [!NOTE]
> `register_tortoise` 也可以通过 `generate_schemas=True` 创建数据表，但它会让主进程的连接保持打开。使用 SQLite 时，服务停止后就无法正常结束。

### 注册路由

```python
# ./main.py
@app.post("/user/<name>")
async def create(request, name):
    user = await Users.create(name=name)
    return response.json({"id": user.id}, status=201)

@app.get("/user")
async def list_all(request):
    users = await Users.all()
    return response.json({"users": [str(user) for user in users]})

@app.get("/user/<pk:int>")
async def get_user(request, pk):
    user = await Users.get_or_none(id=pk)
    if user is None:
        raise NotFound(f"There is no user {pk}")
    return response.json({"user": str(user)})
```

### 发送请求

```sh
sanic main:app
```

```sh
curl -X POST http://127.0.0.1:8000/user/foo
{"id":1}
```

```sh
curl http://127.0.0.1:8000/user
{"users":["I am foo"]}
```

```sh
curl http://127.0.0.1:8000/user/1
{"user":"I am foo"}
```

## Mayim

Mayim 只单向工作：你写 SQL 查询，它把查询结果的各行转换成对象。它有一个 [Sanic Extensions](../sanic-ext/getting-started.md) 的扩展，负责打开和关闭连接，并把查询传给需要它们的处理函数。

### 依赖

```shell
pip install "mayim[sqlite]" "oldman-sanic[ext]"
```

`mayim[postgres]` 与 `mayim[mysql]` 用于其他数据库。

### 定义模型

数据行可以转换为 [dataclasses](https://docs.python.org/3/library/dataclasses.html)、[pydantic](https://docs.pydantic.dev/) 或 [attrs](https://www.attrs.org/) 模型，也可以转换为普通字典。

```python
# ./models.py
from pydantic import BaseModel

class City(BaseModel):
    id: int
    name: str
    population: int
```

### 定义 SQL

查询写在一个文件中，文件名与执行它的方法名相同，放在程序旁边的 `queries` 目录中。

```sql
-- ./queries/select_all_cities.sql
SELECT id, name, population
FROM city
ORDER BY population DESC
LIMIT $limit OFFSET $offset;
```

### 创建应用

```python
# ./server.py
from mayim import SQLiteExecutor, SQLitePool
from mayim.extension import SanicMayimExtension
from sanic import Request, Sanic, json
from sanic_ext import Extend

from models import City

class CityExecutor(SQLiteExecutor):
    async def select_all_cities(self, limit: int = 4, offset: int = 0) -> list[City]:
        ...

app = Sanic("my_app")
Extend.register(SanicMayimExtension(executors=[CityExecutor], pool=SQLitePool("cities.db")))
```

使用 PostgreSQL 时，请改用 `PostgresExecutor`，并以 `dsn="postgres://user:password@localhost/test"` 代替 `pool`。

### 注册路由

如果处理函数带有该类型的参数，就会得到执行器。

```python
# ./server.py
@app.get("/")
async def handler(request: Request, executor: CityExecutor):
    cities = await executor.select_all_cities()
    return json({"cities": [city.model_dump() for city in cities]})
```

### 发送请求

假设表中有两座城市：

```sh
sqlite3 cities.db "CREATE TABLE city (id INTEGER PRIMARY KEY, name TEXT, population INTEGER);
                   INSERT INTO city (name, population) VALUES ('Kabul', 1780000), ('Tirana', 270000);"
```

```sh
curl http://127.0.0.1:8000
{"cities":[{"id":1,"name":"Kabul","population":1780000},{"id":2,"name":"Tirana","population":270000}]}
```

<!-- source: en/how-to/orm.md @ 13e4319e -->
<!-- from: guide/content/en/guide/how-to/orm.md, Sanic 25.12.1; verified with oldman-sanic 0.2.0 -->
