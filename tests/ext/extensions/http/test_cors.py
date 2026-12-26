from re import compile

import pytest

from sanic import Sanic, text

from sanic_ext import Extend, cors


ORIGIN = "https://a.example"


def _preflight(bare_app, path="/", headers="x-two", origin=ORIGIN):
    _, response = bare_app.test_client.options(
        path,
        headers={
            "origin": origin,
            "access-control-request-method": "GET",
            "access-control-request-headers": headers,
        },
    )
    assert response.status == 204
    return response.headers


@pytest.mark.parametrize(
    "origins",
    (
        "https://b.example, https://a.example",
        ["https://b.example", ORIGIN],
        ("https://b.example", ORIGIN),
        {"https://b.example", ORIGIN},
        frozenset((ORIGIN,)),
        compile("https://[ab][.]example"),
    ),
)
def test_origins(bare_app: Sanic, origins):
    bare_app.config.CORS_ORIGINS = origins
    Extend(bare_app)

    @bare_app.get("/")
    async def handler(_):
        return text("")

    @bare_app.get("/route")
    @cors(origin=origins)
    async def route(_):
        return text("")

    for path in ("/", "/route"):
        for origin, expected in ((ORIGIN, ORIGIN), ("https://c.example", None)):
            _, response = bare_app.test_client.get(path, headers={"origin": origin})
            assert response.headers.get("access-control-allow-origin") == (
                expected
            )


@pytest.mark.parametrize(
    "as_list", (", ".join, ",".join, list, tuple, set, frozenset)
)
@pytest.mark.parametrize("of_the_route", (False, True))
def test_lists(bare_app: Sanic, as_list, of_the_route):
    values = dict(
        allow_headers=as_list(["X-One", "X-Two"]),
        allow_methods=as_list(["PUT", "GET"]),
        expose_headers=as_list(["X-Three", "X-Four"]),
    )
    bare_app.config.CORS_ORIGINS = ORIGIN
    if not of_the_route:
        bare_app.config.CORS_ALLOW_HEADERS = values["allow_headers"]
        bare_app.config.CORS_METHODS = values["allow_methods"]
        bare_app.config.CORS_EXPOSE_HEADERS = values["expose_headers"]
    Extend(bare_app)

    async def handler(_):
        return text("")

    if of_the_route:
        handler = cors(**values)(handler)
    bare_app.add_route(handler, "/", methods=["GET", "POST"])

    headers = _preflight(bare_app)
    assert headers["access-control-allow-headers"] == "x-two"
    assert headers["access-control-allow-methods"] == "GET"
    exposed = headers["access-control-expose-headers"]
    assert set(exposed.split(",")) == {"x-three", "x-four"}
