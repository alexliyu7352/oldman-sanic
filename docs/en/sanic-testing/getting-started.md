# Getting Started

The test clients send requests to your application from a test and return the response. They come with oldman-sanic; the package `sanic-testing` is not needed. If it is installed, it is not used.

## Install

The clients use [httpx](https://www.python-httpx.org/), which has to be installed as well:

```sh
pip install httpx
```

The examples on this page are for [pytest](https://docs.pytest.org/): `pip install pytest`.

## Basic Usage

### Writing a sync test

Every application has a client as `app.test_client`:

```python
import pytest
from sanic import Sanic, response

@pytest.fixture
def app():
    sanic_app = Sanic("TestSanic")

    @sanic_app.get("/")
    def basic(request):
        return response.text("foo")

    return sanic_app

def test_basic_test_client(app):
    request, response = app.test_client.get("/")

    assert request.method.lower() == "get"
    assert response.body == b"foo"
    assert response.status == 200
```

The client returns two objects: the request as the handler received it, and the response.

> [!NOTE]
> The names of applications must be unique, but a fixture creates a new application with the same name for each test. The test clients therefore switch the check for the name off. If your tests create applications before a client has been used, switch it off yourself, for example in `conftest.py`: `Sanic.test_mode = True`.

### Writing an async test

`app.test_client` cannot be used in a test function that is itself `async`. The client for those is `app.asgi_client`. For pytest, install the plugin `pytest-asyncio`:

```sh
pip install pytest-asyncio
```

```python
import pytest
from sanic import Sanic, response

@pytest.fixture
def app():
    sanic_app = Sanic("TestSanic")

    @sanic_app.get("/")
    def basic(request):
        return response.text("foo")

    return sanic_app

@pytest.mark.asyncio
async def test_basic_asgi_client(app):
    request, response = await app.asgi_client.get("/")

    assert request.method.lower() == "get"
    assert response.body == b"foo"
    assert response.status == 200
```

[Test Clients](clients.md) describes both, and a third one for several requests to the same server.

<!-- from: guide/content/en/plugins/sanic-testing/getting-started.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
