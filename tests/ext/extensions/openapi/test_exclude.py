import pytest

from sanic import Blueprint, Request, Sanic, text
from sanic.views import HTTPMethodView

from sanic_ext.extensions.openapi import openapi

from .utils import get_spec


def test_exclude_decorator(app: Sanic):
    @app.route("/test0")
    @openapi.exclude()
    async def handler0(request: Request):
        """
        openapi:
        ---
        summary: This is a summary.
        """
        return text("ok")

    @app.route("/test1")
    @openapi.definition(summary="This is a summary.", exclude=True)
    async def handler1(request: Request):
        return text("ok")

    spec = get_spec(app)
    paths = spec["paths"]
    assert len(paths) == 0


def test_exclude_bp(app: Sanic):
    bp1 = Blueprint("blueprint1")
    bp2 = Blueprint("blueprint2")

    @bp1.route("/op1")
    @openapi.summary("handler 1")
    async def handler1(request: Request):
        return text("bp1, ok")

    @bp2.route("/op2")
    @openapi.summary("handler 2")
    async def handler2(request: Request):
        return text("bp2, ok")

    app.blueprint(bp1)
    app.blueprint(bp2)

    openapi.exclude(bp=bp1)
    spec = get_spec(app)
    paths = spec["paths"]
    assert len(paths) == 1
    assert "/op2" in paths
    assert "/op1" not in paths
    assert paths["/op2"]["get"]["summary"] == "handler 2"


def test_websocket_routes(app: Sanic):
    @app.websocket("/one")
    @openapi.exclude()
    async def one(request, ws): ...

    @app.websocket("/two")
    @openapi.parameter("room", str)
    async def two(request, ws):
        """The second feed"""

    @app.websocket("/three")
    async def three(request, ws): ...

    paths = get_spec(app)["paths"]
    assert "/one" not in paths
    assert paths["/two"]["get"]["summary"] == "The second feed"
    assert paths["/two"]["get"]["parameters"][0]["name"] == "room"
    assert paths["/three"]["get"]["summary"] == "Three"


def test_exclude_a_blueprint_before_it_has_routes(app: Sanic):
    bp1 = Blueprint("blueprint1", url_prefix="/1")
    bp2 = Blueprint("blueprint2", url_prefix="/2")
    openapi.exclude(bp=bp1)

    class View(HTTPMethodView):
        async def get(self, request): ...

    for bp in (bp1, bp2):
        bp.add_route(lambda _: ..., "/handler", name="handler")
        bp.add_route(View.as_view(), "/view")
        app.blueprint(bp)

    assert set(get_spec(app)["paths"]) == {"/2/handler", "/2/view"}


@pytest.mark.parametrize("registered", (False, True))
def test_exclude_a_blueprint_but_for_one_handler(app: Sanic, registered):
    bp = Blueprint("bp")

    @bp.get("/one")
    async def one(_): ...

    @bp.get("/two")
    async def two(_): ...

    if registered:
        app.blueprint(bp)
    openapi.exclude(bp=bp)
    openapi.exclude(False)(two)
    if not registered:
        app.blueprint(bp)

    assert set(get_spec(app)["paths"]) == {"/two"}


def test_exclude_a_blueprint_and_take_it_back(app: Sanic):
    bp = Blueprint("bp")
    openapi.exclude(bp=bp)
    openapi.exclude(False, bp=bp)
    bp.add_route(lambda _: ..., "/", name="handler")
    app.blueprint(bp)

    assert set(get_spec(app)["paths"]) == {"/"}


def test_exclude_a_blueprint_of_another_application(app: Sanic):
    """Even if both have the same name."""
    openapi.exclude(bp=Blueprint("bp"))
    bp = Blueprint("bp")
    bp.add_route(lambda _: ..., "/", name="handler")
    app.blueprint(bp)

    assert set(get_spec(app)["paths"]) == {"/"}
