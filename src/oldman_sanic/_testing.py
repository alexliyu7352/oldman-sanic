"""sanic_testing's client for ASGI, app.asgi_client, on oldman-server's client
for async tests: it is awaited in the same way and returns the same, but sends
its requests to a server over a socket."""

from oldman_server.testing import AsyncTestClient

ASGI_HOST = "mockserver"
ASGI_PORT = 1234
ASGI_BASE_URL = f"http://{ASGI_HOST}:{ASGI_PORT}"


class SanicASGITestClient(AsyncTestClient):
    def __init__(
        self, app, base_url=ASGI_BASE_URL, suppress_exceptions=False
    ):
        super().__init__(app)

    async def request(self, method, url, gather_request=True, **kwargs):
        return await self._endpoint(
            "request",
            url,
            http_method=method,
            gather_request=gather_request,
            **kwargs,
        )
