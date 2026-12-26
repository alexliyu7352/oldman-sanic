"""A handler that serves several methods, routes, blueprints or hosts."""

from sanic import Blueprint
from sanic.views import HTTPMethodView

from .utils import get_spec


def _operation_ids(spec):
    return {
        (path, method): operation["operationId"]
        for path, operations in spec["paths"].items()
        for method, operation in operations.items()
    }


def test_methods_of_a_route(app):
    @app.route("/ping", methods=["GET", "POST", "PUT"])
    async def ping(_): ...

    spec = get_spec(app)
    assert _operation_ids(spec) == {
        ("/ping", "get"): "get~ping",
        ("/ping", "post"): "post~ping",
        ("/ping", "put"): "put~ping",
    }
    assert list(spec["paths"]["/ping"]) == ["get", "post", "put"]


def test_views_with_a_common_base(app):
    class Base(HTTPMethodView):
        async def get(self, request, **_):
            """List them"""

        async def post(self, request, **_):
            """Create one"""

    class Cats(Base): ...

    class Dogs(Base): ...

    app.add_route(Cats.as_view(), "/cats")
    app.add_route(Dogs.as_view(), "/dogs/<dog_id:int>")

    spec = get_spec(app)
    assert _operation_ids(spec) == {
        ("/cats", "get"): "get~Cats",
        ("/cats", "post"): "post~Cats",
        ("/dogs/{dog_id}", "get"): "get~Dogs",
        ("/dogs/{dog_id}", "post"): "post~Dogs",
    }
    assert "parameters" not in spec["paths"]["/cats"]["get"]
    (parameter,) = spec["paths"]["/dogs/{dog_id}"]["get"]["parameters"]
    assert parameter["name"] == "dog_id"
    assert spec["paths"]["/cats"]["post"]["summary"] == "Create one"


def test_blueprints_with_a_common_handler(app):
    async def handler(_): ...

    for name in ("one", "two"):
        bp = Blueprint(name, url_prefix=name)
        bp.add_route(handler, "/")
        app.blueprint(bp)

    spec = get_spec(app)
    assert spec["paths"]["/one"]["get"]["tags"] == ["one"]
    assert spec["paths"]["/two"]["get"]["tags"] == ["two"]
    assert [tag["name"] for tag in spec["tags"]] == ["one", "two"]


def test_hosts_of_a_path(app):
    async def handler(_): ...

    app.add_route(handler, "/", host="one.com", name="one")
    app.add_route(handler, "/", host="two.com", name="two")

    for _ in range(2):  # the description is made at each start
        operation = get_spec(app)["paths"]["/"]["get"]
        assert sorted(server["url"] for server in operation["servers"]) == [
            "//one.com",
            "//two.com",
        ]


def test_tags_of_a_docstring_in_a_blueprint(app):
    bp = Blueprint("login", url_prefix="login")

    @bp.get("/plain")
    async def plain(_): ...

    @bp.get("/tagged")
    async def tagged(_):
        """Log in

        openapi:
        ---
        tags:
          - session
        """

    app.blueprint(bp)

    spec = get_spec(app)
    assert spec["paths"]["/login/plain"]["get"]["tags"] == ["login"]
    assert spec["paths"]["/login/tagged"]["get"]["tags"] == ["session"]
    assert {tag["name"] for tag in spec["tags"]} == {"login", "session"}
