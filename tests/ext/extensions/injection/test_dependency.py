from typing import Optional

import pytest

from sanic import Request, text

from sanic_ext.exceptions import InitError


class Foo:
    def bar(self):
        return "foobar"


def test_dependency_added(app):
    foo = Foo()
    foobar = Foo()

    app.ext.dependency(foo)
    app.ext.dependency(foobar, name="something")

    assert app.ctx._dependencies.foo is foo
    assert app.ctx._dependencies.something is foobar


def test_dependency_injection(app):
    foo = Foo()

    app.ext.dependency(foo)

    @app.get("/getfoo")
    async def getfoo(request: Request, foo: Foo):
        return text(foo.bar())

    _, response = app.test_client.get("/getfoo")

    assert response.text == "foobar"


def test_dependency_injection_head(app):
    foo = Foo()

    app.ext.dependency(foo)

    @app.get("/getfoo")
    async def getfoo(request: Request, foo: Foo):
        return text(foo.bar())

    _, response = app.test_client.head("/getfoo")

    assert int(response.headers.get("content-length", 0)) == 6


@pytest.mark.parametrize("optional", (False, True))
def test_dependency_of_a_generic_type(app, optional):
    class Service:
        def __init__(self, foos: list[Foo]) -> None:
            self.foos = foos

    class OptionalService:
        def __init__(self, foos: Optional[list[Foo]]) -> None:
            self.foos = foos

    service = OptionalService if optional else Service

    def get_foos() -> list[Foo]:
        return [Foo(), Foo()]

    app.ext.add_dependency(list[Foo], get_foos)
    app.ext.add_dependency(service)

    @app.get("/")
    async def handler(request: Request, service: service, foos: list[Foo]):
        return text(f"{len(service.foos)} {len(foos)}")

    _, response = app.test_client.get("/")
    assert response.text == "2 2"


def test_constant_of_a_generic_type(app):
    class Service:
        def __init__(self, names: list[str]) -> None:
            self.names = names

    app.ext.add_constant("names", ["a", "b"])
    app.ext.add_dependency(Service)

    @app.get("/")
    async def handler(request: Request, service: Service):
        return text(" ".join(service.names))

    _, response = app.test_client.get("/")
    assert response.text == "a b"


def test_generic_type_that_is_not_registered(app):
    class Service:
        def __init__(self, foos: list[Foo]) -> None: ...

    app.ext.add_dependency(list[int], lambda: [1])
    app.ext.add_dependency(Service)
    app.router.finalize()

    with pytest.raises(InitError, match="foos: list"):
        app.ext._injection_registry.finalize(
            app, app.ext._constant_registry, set()
        )
