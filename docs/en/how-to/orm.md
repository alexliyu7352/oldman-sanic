# ORM

> How do I use SQLAlchemy with oldman-sanic?

Any ORM can be used. Prefer one that supports `async`/`await`: one that does not blocks the event loop while it waits for the database, and the worker serves no other request in the meantime. This page shows three:

- [SQLAlchemy](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Tortoise ORM](https://tortoise.github.io/)
- [Mayim](https://ahopkins.github.io/mayim/), for which you write the SQL yourself

The examples use SQLite, which needs no database server. For PostgreSQL or MySQL, install the driver and change the URL.

## SQLAlchemy

### Dependencies

```shell
pip install "sqlalchemy[asyncio]" aiosqlite
```

| Database | Driver | URL |
|---|---|---|
| SQLite | `aiosqlite` | `sqlite+aiosqlite:///test.db` |
| PostgreSQL | `asyncpg` | `postgresql+asyncpg://user:password@localhost/test` |
| MySQL | `aiomysql` | `mysql+aiomysql://user:password@localhost/test` |

### Define ORM Model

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

### Create the application and the engine

Each worker process needs an engine of its own, with its own connections. It is created when the worker starts and closed when it stops. The tables are created once, in the main process.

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

### Register routes

A handler opens a session for its request. `begin()` starts a transaction, which is committed at the end of the block, or rolled back if the block raises an exception.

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

`selectinload` loads the cars together with the person. Without it, `person.cars` would need another query at a place where nothing can be awaited, which SQLAlchemy refuses with an exception.

### Send requests

```sh
curl -X POST http://127.0.0.1:8000/user
{"name":"foo","cars":[{"brand":"Tesla"}]}
```

```sh
curl http://127.0.0.1:8000/user/1
{"name":"foo","cars":[{"brand":"Tesla"}]}
```

## Tortoise-ORM

### Dependencies

```shell
pip install tortoise-orm
```

This includes the driver for SQLite. For the others: `tortoise-orm[asyncpg]` or `tortoise-orm[asyncmy]`.

### Define ORM Model

The models look like those of Django.

```python
# ./models.py
from tortoise import Model, fields

class Users(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(50)

    def __str__(self):
        return f"I am {self.name}"
```

### Create the application

`register_tortoise`, a function of Tortoise for Sanic, connects to the database when a worker starts and disconnects when it stops. The tables are created once, in the main process.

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
> `register_tortoise` can create the tables too, with `generate_schemas=True`, but it leaves the connection of the main process open. With SQLite, the server then does not end when it is stopped.

### Register routes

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

### Send requests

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

Mayim works in one direction: you write the SQL query, and it turns the rows of the answer into objects. It has an extension for [Sanic Extensions](../sanic-ext/getting-started.md), which opens and closes the connections and passes the queries to the handlers that ask for them.

### Dependencies

```shell
pip install "mayim[sqlite]" sanic-ext pydantic
```

`mayim[postgres]` and `mayim[mysql]` are for the other databases.

### Define the model

The rows can become [dataclasses](https://docs.python.org/3/library/dataclasses.html), [pydantic](https://docs.pydantic.dev/) or [attrs](https://www.attrs.org/) models, or plain dictionaries.

```python
# ./models.py
from pydantic import BaseModel

class City(BaseModel):
    id: int
    name: str
    population: int
```

### Define SQL

The query is in a file with the name of the method that runs it, in the directory `queries` beside the program.

```sql
-- ./queries/select_all_cities.sql
SELECT id, name, population
FROM city
ORDER BY population DESC
LIMIT $limit OFFSET $offset;
```

### Create the application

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

For PostgreSQL, use `PostgresExecutor`, and `dsn="postgres://user:password@localhost/test"` instead of `pool`.

### Register routes

A handler gets the executor if it has a parameter of that type.

```python
# ./server.py
@app.get("/")
async def handler(request: Request, executor: CityExecutor):
    cities = await executor.select_all_cities()
    return json({"cities": [city.model_dump() for city in cities]})
```

### Send requests

With a table that has two cities in it:

```sh
sqlite3 cities.db "CREATE TABLE city (id INTEGER PRIMARY KEY, name TEXT, population INTEGER);
                   INSERT INTO city (name, population) VALUES ('Kabul', 1780000), ('Tirana', 270000);"
```

```sh
curl http://127.0.0.1:8000
{"cities":[{"id":1,"name":"Kabul","population":1780000},{"id":2,"name":"Tirana","population":270000}]}
```

<!-- from: guide/content/en/guide/how-to/orm.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
