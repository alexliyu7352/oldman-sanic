import pytest

from sanic import Request, Sanic, text

from sanic_ext.extensions.openapi import openapi

from .utils import get_spec


def test_tag(app: Sanic):
    TAG_NAME = "test-tag-1"

    @app.route("/test0")
    async def handler0(request: Request, val1: int):
        """
        openapi:
        ---
        tags:
          - test-tag-1
        """
        return text("ok")

    @app.route("/test1")
    @openapi.tag(TAG_NAME)
    async def handler1(request: Request, val1: int):
        return text("ok")

    @app.route("/test2")
    @openapi.definition(tag=TAG_NAME)
    async def handler2(request: Request, val1: int):
        return text("ok")

    spec = get_spec(app)
    for i in range(3):
        assert f"/test{i}" in spec["paths"]
        tag = spec["paths"][f"/test{i}"]["get"]["tags"][0]
        assert tag == TAG_NAME


@pytest.mark.parametrize(
    "written,expected",
    (
        ("tags: session", ["session"]),
        ("tags: [session, 2]", ["session", "2"]),
        ("tags:\n  - name: session", ["session"]),
        ("tags:", None),
        ("", None),
        ("just text", None),
    ),
)
@pytest.mark.parametrize("websocket", (False, True))
def test_unusual_blocks_in_a_docstring(
    app: Sanic, written, expected, websocket
):
    async def handler(*_): ...

    handler.__doc__ = f"The summary\n\nopenapi:\n---\n{written}\n"
    if websocket:

        async def feed(request, ws): ...

        feed.__doc__ = handler.__doc__
        app.add_websocket_route(feed, "/")
    else:
        app.add_route(handler, "/")

    spec = get_spec(app)
    operation = spec["paths"]["/"]["get"]
    assert operation["summary"] == "The summary"
    assert operation.get("tags") == expected
    assert spec["tags"] == [{"name": name} for name in expected or ()]
