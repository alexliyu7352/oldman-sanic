# 快速开始

oldman-sanic 需要 Python 3.12、3.13 或 3.14。

## 安装

```sh
pip install oldman-sanic
```

这个包提供模块 `sanic` 和命令 `sanic`。应用的写法与 Sanic 相同，为 Sanic 写的应用可以原样运行。

## 你好，世界应用

```python
from sanic import Sanic
from sanic.response import text

app = Sanic("MyHelloWorldApp")

@app.get("/")
async def hello_world(request):
    return text("Hello, world.")
```

### 需要注意的地方

- 请求处理函数是一个函数，可以用 `def`，也可以用 `async def`。除非有理由不用，否则用 `async def`：这样工作进程在等待一个请求时，还能处理其他请求。参见[处理函数](basics/handlers.md)。
- `request` 对象是每个处理函数的第一个参数。没有表示“当前请求”的全局变量。
- 处理函数要返回响应对象，由 `text()`、`json()`、`html()` 等函数创建。直接 `return "Hello, world."` 会出错。参见[响应](basics/response.md)。

### 运行

把文件保存为 `server.py`，然后启动：

```sh
sanic server
```

访问 `http://localhost:8000`，会得到 `Hello, world.`

这个服务器也可以用于生产环境，运行应用不需要其他服务器。开发时，`--dev` 会在文件变化后重启服务器。生产环境中，增加[工作进程](running/running.md#工作进程)的数量可以使用更多 CPU。

```sh
sanic server --dev
```
```sh
sanic server --host=0.0.0.0 --workers=4
```

## 下一步

- [基础](basics/README.md)：路由、请求、响应、中间件与后台任务
- [运行](running/README.md)：设置与 `sanic` 命令
- [部署](deployment/README.md)：配合 nginx、Caddy 或 Docker
- [测试](sanic-testing/getting-started.md)：在测试中向应用发送请求

## Sanic Extensions

[Sanic Extensions](sanic-ext/getting-started.md) 是一个独立的包，提供许多 API 都需要的功能：

- **OpenAPI** 文档，支持 Redoc 与 Swagger
- **CORS** 标头
- 向路由处理函数**依赖注入**
- 查询参数与请求正文的**校验**
- 模板渲染
- 端点响应的序列化器

```sh
pip install oldman-sanic sanic-ext pydantic
```

sanic-ext 25.12.0 需要 `pydantic`，但不会自动安装它。

安装了这个包之后，应用启动时会加载它。`app.extend()` 用来配置它，`app.ext` 是它加到应用上的对象。

<!-- source: en/getting-started.md @ c7300eda -->
<!-- from: guide/content/en/guide/getting-started.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
