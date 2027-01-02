[English](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md) | 简体中文

# oldman-sanic

**兼容 Sanic 25.12，吞吐量是它的 3 至 4.5 倍。导入方式相同，API 相同，应用代码不用修改。**

| | |
|---|---|
| 构建 | [![CI](https://github.com/alexliyu7352/oldman-sanic/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alexliyu7352/oldman-sanic/actions/workflows/ci.yml) |
| 文档 | [![User guide](https://img.shields.io/badge/user%20guide-oldman--sanic-blue)](https://oldman-sanic.go5.si/zh-Hans) [![Differences](https://img.shields.io/badge/differences-from%20Sanic-blue)](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/differences.md) [![Benchmarks](https://img.shields.io/badge/benchmarks-vs%20Sanic-blue)](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/benchmarks.md) |
| 安装包 | [![PyPI](https://img.shields.io/pypi/v/oldman-sanic.svg)](https://pypi.org/project/oldman-sanic/) [![Python versions](https://img.shields.io/pypi/pyversions/oldman-sanic.svg)](https://pypi.org/project/oldman-sanic/) [![Wheel](https://img.shields.io/pypi/wheel/oldman-sanic.svg)](https://pypi.org/project/oldman-sanic/) [![License](https://img.shields.io/pypi/l/oldman-sanic.svg)](https://github.com/alexliyu7352/oldman-sanic/blob/main/LICENSE) [![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://docs.astral.sh/ruff/) |
| 支持 | [![Issues](https://img.shields.io/github/issues/alexliyu7352/oldman-sanic.svg)](https://github.com/alexliyu7352/oldman-sanic/issues) |
| 统计 | [![Monthly downloads](https://img.shields.io/pypi/dm/oldman-sanic.svg)](https://pepy.tech/project/oldman-sanic) [![Weekly downloads](https://img.shields.io/pypi/dw/oldman-sanic.svg)](https://pepy.tech/project/oldman-sanic) |

oldman-sanic 用来运行为 [Sanic](https://github.com/sanic-org/sanic) 编写的应用。它是 **Python 3.12+** 的 Web 服务器与 Web 框架，handler 使用 `async`/`await`。现有项目安装之后照原来的方式启动，`from sanic import Sanic`、`sanic` 命令、设置和扩展都保持不变。

本项目持续维护，并修复 Sanic 中尚未解决的问题。

[源代码](https://github.com/alexliyu7352/oldman-sanic) | [文档](https://oldman-sanic.go5.si/zh-Hans) | [问题反馈](https://github.com/alexliyu7352/oldman-sanic/issues) | [版本发布](https://github.com/alexliyu7352/oldman-sanic/releases)

## 性能

- **吞吐量是 Sanic 的 3 至 4.5 倍**：使用同样的 CPU 核，handler 返回 JSON 或页面、原样返回请求体、读取网址中的参数时都是如此。静态文件最高为 4.8 倍。
- **每秒超过一百万个请求**：18 核上运行 36 个 worker，每秒回答 127 万个小 JSON 请求，Sanic 为 41 万。
- **低延迟**：满载时小 JSON 的 p99 延迟为 0.9 至 1.2 毫秒，Sanic 为 4.1 至 5.7 毫秒。
- **C++ 核心**：网络 I/O、HTTP 解析、路由查找、multipart 表单解析和文件读取都由 C++ 完成。Sanic 的 HTTP 解析与路由查找在 Python 中执行。
- **支持 epoll 与 io_uring**：默认使用 epoll，设置环境变量 `OLDMAN_SERVER_NATIVE_REACTOR_BACKEND=io_uring` 改用 io_uring。系统不允许使用 io_uring 时改用 epoll，并记录一条警告。

下表是 oldman-sanic 的每秒请求数，括号里是 Sanic 25.12.1 的多少倍。两边运行同一个程序，使用同样的 CPU：

| 请求 | Ryzen 7 3800X：4 个 worker，4 核 | 双路 Xeon Gold 6138：36 个 worker，18 核 | Xeon E5-1650 v4：4 个 worker，2 核 |
|---|---:|---:|---:|
| 小 JSON | 343,593（**3.09 倍**） | 1,268,395（**3.10 倍**） | 210,893（**4.00 倍**） |
| 原样返回 1 KiB 请求体 | 336,130（**3.34 倍**） | 1,250,727（**3.36 倍**） | 218,292（**4.53 倍**） |
| 每个请求的网址都不同 | 356,514（**3.37 倍**） | 1,267,357（**3.18 倍**） | 223,891（**4.35 倍**） |
| 中文页面，3 KB | 298,239（**3.33 倍**） | 980,472（**3.24 倍**） | 175,140（**4.18 倍**） |
| 静态文件，4 KiB | 35,585（**4.77 倍**） | 114,638（**4.31 倍**） | 16,057（**2.88 倍**） |
| 已登录用户，JSON | 226,848（**3.44 倍**） | 706,124（**2.98 倍**） | 104,477（**3.36 倍**） |
| handler 等待 1 毫秒 | 225,096（**1.99 倍**） | 717,951（**2.05 倍**） | 140,169（**2.84 倍**） |
| 已登录用户，订单页 | 78,147（**1.60 倍**） | 234,368（**1.51 倍**） | 35,702（**1.71 倍**） |

- 已登录用户的请求带有浏览器的请求头和 cookie，并经过两个中间件。
- 事件循环的计时器和应用自身的代码，在两种服务器上开销相同，这部分占比越大，倍数越低。订单页等待两次 1 毫秒（相当于查询两次数据库），再用 Python 拼出 20 行的表格。
- 吞吐量随 worker 数增长。在 Xeon Gold 上，小 JSON 从 1 个 worker 的每秒 46,053 个请求增长到 18 个 worker 的 841,913 个。
- 经过本项目的开销很小：在所有这些测试中，与直接使用 [oldman-server](https://github.com/alexliyu7352/oldman-server) 相差不到 4%。请求体是 JSON 时，本项目使服务器执行的指令增加约 10%。

2027-01-01 用 oldman-sanic 0.2.6 与 oldman-server 0.2.4 测得。测试方法、更多布局和 io_uring 的结果见[性能测试](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/benchmarks.md#三台机器上的-024)。

C++ 服务器在 Linux 上运行，其他系统见[安装](#安装)。

## 与 Sanic 的关系

- **源自 Sanic。** 框架部分是 Sanic 25.12.1 的 fork，同样采用 MIT 许可证。应用、路由、蓝图、中间件、信号、监听器、请求和响应都是在 Sanic 的代码上继续开发的。底层的 HTTP 服务器换成了用 C++ 编写的 [oldman-server](https://github.com/alexliyu7352/oldman-server)。
- **兼容官方版本。** 以 Sanic 25.12.1 的公开接口为准，`sanic.__version__` 返回的也是这个版本号。每次改动都用 Sanic 自己的测试集检验：其中 1,400 多项通过，没有通过的连同原因列在 [known.toml](https://github.com/alexliyu7352/oldman-sanic/blob/main/tests/upstream/known.toml)。
- **独立维护。** Sanic 仓库里尚未处理的 issue 和 pull request 会逐步整理，适用的部分在本项目的新版本中修复。见[已修复的 Sanic 问题](#已修复的-sanic-问题)。
- **不是官方项目。** oldman-sanic 独立于 Sanic Community Organization，也没有得到它的认可。使用本项目时遇到的问题请在这里反馈，不要提交给 Sanic。

## 安装

```sh
pip install oldman-sanic
```

支持 Python 3.12、3.13 和 3.14。C++ 服务器支持 Linux（x86_64 与 aarch64，glibc 2.28 或更高版本）；macOS、Windows 和其他 Linux 系统使用 Python 实现的服务器。

同时使用 [Sanic Extensions](https://github.com/sanic-org/sanic-ext)（OpenAPI、数据校验、依赖注入、模板）时：

```sh
pip install "oldman-sanic[ext]"
```

环境里可以保留原版 Sanic，装有 oldman-sanic 时不会用到它。sanic-ext 等扩展依赖原版的安装包，类型检查工具和 `importlib.metadata.version("sanic")` 查看的也是它。

## Hello World 示例

```python
from sanic import Sanic
from sanic.response import json

app = Sanic("my-hello-world-app")


@app.route("/")
async def test(request):
    return json({"hello": "world"})
```

保存为 `hello.py`，用 `sanic hello.app` 运行：

```
Main  2026-12-25 12:45:19 -0800 INFO: oldman-server 0.1.5: my-hello-world-app on http://127.0.0.1:8000 (production mode, 1 worker)
Srv 0 2026-12-25 12:45:19 -0800 INFO: Starting native worker [1436284]
```

用 `curl localhost:8000 -i` 查看响应：

```
HTTP/1.1 200 OK
content-type: application/json
Content-Length: 17
Connection: keep-alive

{"hello":"world"}
```

## 迁移现有项目

1. 检查项目。这个命令读取项目的 Python 文件、Dockerfile、systemd 单元和依赖声明，列出必须修改的地方和行为不同的地方，并给出文件与行号。它不运行也不修改任何内容。

   ```sh
   pip install oldman-sanic
   oldman-sanic check path/to/project
   ```

   有必须修改的地方时退出码为 1。`--json` 输出供其他程序读取的列表。
2. 把 `oldman-sanic` 加入项目的依赖，照原来的方式启动：`python server.py` 或 `sanic server:app --workers 4`。日志第一行显示当前的服务器：`oldman-server 0.1.5: ...`。
3. 需要换回原版时，执行 `pip uninstall oldman-sanic`；如果环境里装有 Sanic，再执行 `pip install --force-reinstall --no-deps sanic==<版本>`，因为两个包的 `sanic` 命令同名，卸载其中一个会删除它。只想对比而不卸载时，设置环境变量 `OLDMAN_SANIC=off`，程序就在原版 Sanic 上运行。

## 支持的功能

- `sanic`、`sanic_routing`、`sanic_testing` 三个模块，名称同 Sanic，例如 `SanicException` 与 `SanicTestClient`。
- `sanic` 命令中用于运行应用的选项，以及执行 `@app.command` 函数的 `exec`。
- 从 `SANIC_*` 环境变量读取设置；使用 Sanic 日志名称（`sanic.root`、`sanic.access` 等）的日志配置继续有效。
- Sanic Extensions：装有 `sanic-ext` 时同 Sanic 一样自动加载，其中的 `HEAD`、`OPTIONS` 和 CORS 由服务器处理。本项目自带一份 25.12.0 版，并[修复了其中的问题](#已修复的-sanic-问题)；不论装的是哪个版本，使用的都是这一份。
- sanic-cors、sanic-jwt 和 Sentry 的集成。
- 与 Sanic 相同的进程结构：主进程、每个 worker 一个进程，以及用 `app.manager.manage()` 启动的进程。
- `json()` 与 `request.json`：使用 orjson，不使用 Sanic 的 ujson。只有 orjson 不支持的内容才交给 ujson：超过 64 位的整数、具名元组、`__json__()`、`indent=`。
- `app.test_client`、用于异步测试的 `app.asgi_client`，以及应用自己的测试里的 `mock.patch("sanic....")`。

## 不支持的功能

| 功能 | 替代方式 |
|---|---|
| TLS（`ssl=`、`--cert`）、HTTP/3 | 在应用前面放置 nginx 等代理 |
| ASGI（`uvicorn server:app`） | `python server.py` 或 `sanic` 命令 |
| 目录列表（`directory_view=True`） | 代理，或索引文件 |
| inspector、`--daemon`、`sanic app status` | systemd 或其他进程管理器 |
| 启动横幅、交互式 shell | |

使用 TLS、HTTP/3、ASGI、目录列表和后台模式时会报错并说明原因。inspector 的设置、横幅与交互式 shell 的选项可以保留，没有效果。

有些行为是刻意不同的，完整列表见[与 Sanic 的差异](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/differences.md)。其中较容易遇到的有：

- 每个路由都会回答 `HEAD` 与 `OPTIONS`。
- 响应中间件出错时回答 500；Sanic 只记录日志，并照原样发送响应。
- JSON 中 ASCII 以外的字符以 UTF-8 发送，不写成 `\u` 转义。NaN 与无穷大输出为 `null`；枚举成员输出为它的值，即使枚举定义了 `__json__()`。
- 应用传入自己的 `protocol=` 类时，由 Python 实现的服务器提供服务。同一进程里有两个应用都传入时，只有第一个应用的类生效。
- 连接属于 C++ 服务器，`request.transport` 与 `request.protocol` 是它的替代对象。
- 应用配置里的 `CORS_*`、`PRELOAD`、`TRUSTED_PROXIES` 属于应用和它的扩展。服务器有同名的设置，只从 `OLDMAN_SERVER_*` 环境变量读取。

## 已修复的 Sanic 问题

Sanic 25.12.1 的下列问题在本项目中已经修复（部分列举）：

- 用 `app.add_task()` 添加的没有名称的任务，可能在等待时被 Python 的垃圾回收收走，就此消失。
- 对 `app.static()` 的文件发 `HEAD` 请求，得到的是 `Content-Length: 0`。
- `file_stream()` 处理 `Range` 时，发送的字节数可能超过 `Content-Range` 声明的范围。
- 一个路由设置的 `unquote=True` 会让其他路由的参数也被解码。
- 除 `before_server_start` 以外，监听器装饰器使用 `priority=` 时抛出 `TypeError`。
- 客户端若慢慢读取较大的响应，会在响应结束前被断开。
- 有多个应用和工作进程时，只有第一个应用的调试模式和 `shared_ctx` 在工作进程中生效。
- `redirect()` 会把路径中的空格写成 `+`，而 `+` 会指向另一个 URL。
- 静态目录的 `index` 文件，即使是指向目录之外某个文件的链接，也照样发送。
- `app.m.restart()` 替换下来的工作进程留在系统中，成了僵尸进程。
- 应用用 `fork` 方式启动了 daemon 进程时，服务要等该进程做完工作才停止；工作没有尽头时，服务永远停不下来。
- 工作进程崩溃或被杀死后没有被替换，日志中也没有记录。
- 在 Windows 上，带工作进程的服务停止时会切断进行中的请求，也不运行它的停止监听器。
- WebSocket 处理函数引发异常时，连接以 1000 关闭，而这个代码表示正常结束。
- `RESPONSE_TIMEOUT = 0` 会结束每个超过十分之一秒的处理函数，而不是不限时。
- 路径或蓝图的 `url_prefix` 含有参数时，`app.static()` 的每个文件请求都回答 500。
- 静态目录的 `index` 文件被原地修改后，客户端仍保留旧的副本。
- 使用 `zero_downtime=True` 重启、新的工作进程启动超过 30 秒时，旧的工作进程仍用旧代码回答请求，直到服务停止。
- `await app.dispatch(...)` 运行的信号处理函数，等待时可能被 Python 的垃圾回收器收走而消失，服务停止时也会被中断。
- 一个充满反斜杠的 8 KB `Cookie` 标头，会让工作进程被占用超过十分之一秒，因为读取它的时间随标头长度的平方增长。

以及 Sanic Extensions 25.12.0 的下列问题：

- API 文档的 Redoc 页面是空白的：它加载 Redoc 的地址现在提供的是第 3 版。
- 没有 `pydantic` 就无法使用，而安装时并不会装上它。
- `validate()` 用于 dataclass 或 attrs 类时，把 `?flag=false` 读成真；部分接受列表的字段收到 `?tag=a` 时回答 400。
- `openapi.body(..., validate=True)` 的请求体按媒体类型描述时，每个请求都回答 400。
- OpenAPI 文档中，同一路由的各个方法使用相同的 `operationId`；有共同基类的视图互相显示对方的描述；WebSocket handler 的装饰器不起作用。
- `list[Client]` 这样的类型无法注入到另一个依赖中。
- 后台日志会丢失记录；有写入文件的 handler 时，一条也不写。
- 健康监视会重启没有阻塞的 worker，它的两项设置不起作用。
- 每个请求都要承担依赖注入和 CORS 的开销，两者都没有使用的应用也是如此。

如果 Sanic 的某个问题影响到你，请提交 [issue](https://github.com/alexliyu7352/oldman-sanic/issues)，并附上 Sanic 仓库中对应 issue 的链接。

## 启用与停用

安装包带有一个 `.pth` 文件，Python 每次启动时登记一个导入钩子。程序导入 Sanic 之前，钩子不做任何事；设置了 `OLDMAN_SANIC=off` 时完全不起作用。

Python 只读取 `site-packages` 里的 `.pth` 文件。安装在 `pip install --target` 或 `PYTHONPATH` 指定的目录中，或者 Python 启动时不加载 `site` 模块（`python -S`、部分打包工具）时，在程序最前面加两行来启用：

```python
import oldman_sanic

oldman_sanic.install()
```

## 文档

文档在 [oldman-sanic.go5.si](https://oldman-sanic.go5.si/zh-Hans)，有简体、繁体中文和英文，源自 Sanic 用户指南，内容以 oldman-sanic 的实际行为为准。底层服务器独有的设置（例如线程数）见[配置](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/configuration.md)，从 `OLDMAN_SERVER_*` 环境变量读取。

## 提问与贡献

欢迎在 [issues](https://github.com/alexliyu7352/oldman-sanic/issues) 提问、反馈问题，也欢迎提交 pull request。能在 Sanic 上运行、在这里却不能运行的应用，都算作本项目的错误；附上一小段能重现问题的程序最有帮助。

运行测试用 `pytest tests`，运行 Sanic 自己的测试用 `python tests/upstream/run.py`。

## 许可证

与 Sanic 相同，采用 [MIT](https://github.com/alexliyu7352/oldman-sanic/blob/main/LICENSE) 许可证。
