# 入门

测试客户端在测试中向你的应用发送请求，并返回响应。它们随 oldman-sanic 一起提供，无需安装 `sanic-testing` 包。即使安装了它，也不会被使用。

## 安装

客户端使用 [httpx](https://www.python-httpx.org/)，因此也需要安装它：

```sh
pip install httpx
```

本页示例使用 [pytest](https://docs.pytest.org/)：`pip install pytest`。

## 基本用法

### 编写同步测试

每个应用都有一个客户端，即 `app.test_client`：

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

客户端返回两个对象：处理函数收到的请求，以及响应。

> [!NOTE]
> 应用的名字必须唯一，但每个测试的 fixture 都会用同一个名字创建新的应用。因此测试客户端会关闭这项检查。如果你的测试在使用客户端之前就创建了应用，请自行关闭，例如在 `conftest.py` 中设置：`Sanic.test_mode = True`。

### 编写异步测试

`app.test_client` 不能用于本身就是 `async` 的测试函数。这类测试使用的客户端是 `app.asgi_client`。对于 pytest，请安装插件 `pytest-asyncio`：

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

[测试客户端](clients.md)一页介绍了这两种客户端，以及第三种：对同一服务器发送多个请求时使用的客户端。

<!-- source: en/sanic-testing/getting-started.md @ c7300eda -->
<!-- from: guide/content/en/plugins/sanic-testing/getting-started.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
