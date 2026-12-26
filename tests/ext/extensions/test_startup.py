from typing import Union
from unittest.mock import Mock

import pytest

from sanic import Sanic, text

from sanic_ext import Config, Extend, Extension


def test_multiple_extensions(bare_app: Sanic):
    mock = Mock()

    class FooExtension(Extension):
        name = "foo"

        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)

        def startup(self, _) -> None:
            mock()

    class BarExtension(Extension):
        name = "bar"

        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)

        def startup(self, _) -> None:
            mock()

    bare_app.extend(extensions=[FooExtension, BarExtension, BarExtension])

    assert mock.call_count == 2


@pytest.mark.parametrize("instance", (True, False))
def test_multiple_extensions_pre_register(bare_app: Sanic, instance: bool):
    mock = Mock()

    class FooExtension(Extension):
        name = "foo"

        def startup(self, _) -> None:
            mock()

    class BarExtension(Extension):
        name = "bar"

        def startup(self, _) -> None:
            mock()

    foo: Union[type[Extension], Extension] = FooExtension
    bar: Union[type[Extension], Extension] = BarExtension
    if instance:
        foo = foo()  # type: ignore
        bar = bar()  # type: ignore

    Extend.register(foo)
    Extend.register(bar)
    bare_app.extend()

    assert mock.call_count == 2


@pytest.mark.parametrize(
    "settings",
    (
        {"oas_url_prefix": "/apidocs"},
        {"config": {"oas_url_prefix": "/apidocs"}},
        {"config": Config(oas_url_prefix="/apidocs")},
        {"config": Config(), "oas_url_prefix": "/apidocs"},
        {"config": {}, "oas_url_prefix": "/apidocs"},
    ),
    ids=("keywords", "dict", "Config", "Config and keywords", "dict and keywords"),
)
@pytest.mark.parametrize("extend", (Extend, Sanic.extend))
def test_settings_of_extend(bare_app: Sanic, settings, extend):
    extend(bare_app, **settings)
    assert bare_app.config.OAS_URL_PREFIX == "/apidocs"
    assert bare_app.ext.config.OAS_URL_PREFIX == "/apidocs"
    _, response = bare_app.test_client.get("/apidocs/openapi.json")
    assert response.status == 200


def test_settings_of_the_application_come_first(bare_app: Sanic):
    bare_app.config.OAS_URL_PREFIX = "/first"
    Extend(bare_app, oas_url_prefix="/second")
    assert bare_app.ext.config.OAS_URL_PREFIX == "/first"


@pytest.mark.parametrize("named", (False, True))
def test_middleware_that_a_listener_registers(bare_app: Sanic, named):
    """Without app.amend(): the routes are complete after these listeners."""
    bare_app.add_route(lambda _: text("open"), "/", name="route")

    def keep_out(request):
        return text("closed", status=403)

    def mark(request, response):
        response.headers["x-marked"] = "yes"

    @bare_app.before_server_start
    async def register(app):
        for middleware, attach_to in ((keep_out, "request"), (mark, "response")):
            if named:
                app.register_named_middleware(
                    middleware, [f"{app.name}.route"], attach_to
                )
            else:
                app.register_middleware(middleware, attach_to, priority=1)

    _, response = bare_app.test_client.get("/")
    assert response.status == 403
    assert response.headers["x-marked"] == "yes"
