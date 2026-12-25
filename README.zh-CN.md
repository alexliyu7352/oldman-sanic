[English](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md) | 简体中文

# oldman-sanic

让为 [Sanic](https://github.com/sanic-org/sanic) 编写的应用运行在 [oldman-server](https://github.com/alexliyu7352/oldman-server) 上。oldman-server 是网络层用 C++ 编写的 Python 服务器。应用代码不用修改：`from sanic import Sanic` 得到的是 oldman-server 的框架，它源自 Sanic 25.12.1。

oldman-sanic 是独立的项目，与 Sanic Community Organization 没有关系。

## 安装

```sh
pip install oldman-sanic
```

需要 Python 3.12 或更高版本。原生主机支持 Linux（x86_64 与 aarch64，glibc 2.28 或更高版本），其他平台使用 Python 实现的服务器。

之后照原来的方式启动应用：

```sh
python server.py
sanic server:app --workers 4
```

日志第一行显示当前由哪个服务器运行：`oldman-server 0.1.4: MyApp on http://127.0.0.1:8000`。

环境里可以保留原版 Sanic。sanic-ext 等扩展依赖它，装有 oldman-sanic 时不会用到它。

## 检查项目

```sh
oldman-sanic check path/to/project
```

读取项目的 Python 文件、Dockerfile、systemd 单元和依赖声明，列出必须修改的地方和行为不同的地方，并给出文件与行号。它不运行也不修改任何内容。有必须修改的地方时退出码为 1；`--json` 输出供其他程序读取的列表。

## 支持的功能

- `sanic`、`sanic_routing`、`sanic_testing` 三个模块，名称（`SanicException`、`SanicTestClient`）与版本号（25.12.1）同 Sanic。
- 从 `SANIC_*` 环境变量读取设置；oldman-server 独有的设置也从 `OLDMAN_SERVER_*` 读取。
- 日志名称同 Sanic（`sanic.root`、`sanic.access` 等），已有的日志配置继续有效。
- `json()` 与 `request.json` 接受 ujson 接受的全部内容：超过 64 位的整数、具名元组、`__json__()`、`indent=`。
- Sanic Extensions（同 Sanic 一样自动加载），以及 sanic-cors、sanic-jwt 和 Sentry 的集成。
- `sanic` 命令中用于运行应用的选项，以及执行 `@app.command` 函数的 `exec`。
- `app.test_client`，以及用于异步测试的 `app.asgi_client`。后者通过套接字向服务器发送请求。
- 应用自己的测试里的 `mock.patch("sanic....")`。

## 不支持的功能

| 功能 | 替代方式 |
|---|---|
| TLS（`ssl=`、`--cert`）、HTTP/3 | 在应用前面放置 nginx 等代理 |
| ASGI（`uvicorn server:app`） | `python server.py` 或 `sanic` 命令 |
| 目录列表（`directory_view=True`） | 代理，或索引文件 |
| inspector、`--daemon`、`sanic app status` | systemd 或其他进程管理器 |
| 启动横幅、交互式 shell | |

使用这些功能时会报错并说明原因；横幅的选项可以保留，没有效果。

有些行为是刻意不同的，例如每个路由都会回答 `HEAD` 与 `OPTIONS`，完整列表见[与 Sanic 的差异](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/differences.md)。其中两项与应用的结构有关：

- 只有一个 worker 时由主进程提供服务，因此 `app.m` 只在有多个 worker、`fast=True` 或自动重载时存在。
- 连接属于原生主机，`request.transport` 与 `request.protocol` 是它的替代对象。

## 启用与停用

安装包带有一个 `.pth` 文件，Python 每次启动时登记一个导入钩子。程序导入 Sanic 之前，钩子不做任何事。

- 设置环境变量 `OLDMAN_SANIC=off` 可以停用：装有原版 Sanic 时，程序在原版上运行。
- Python 启动时不加载 `site` 模块的情况（`python -S`、部分打包工具），在程序最前面加两行来启用：

  ```python
  import oldman_sanic

  oldman_sanic.install()
  ```

- 卸载本包会同时删除 `sanic` 命令，用 `pip install --force-reinstall sanic` 可以恢复原版的命令。

## 去掉本包

打算长期使用 oldman-server 的应用可以去掉本包：导入中的 `sanic` 改为 `oldman_server`，`Sanic` 改为 `OldmanServer`，环境变量前缀 `SANIC_` 改为 `OLDMAN_SERVER_`，其余见[与 Sanic 的差异](https://github.com/alexliyu7352/oldman-server/blob/main/docs/zh/differences.md)，主要是 JSON 部分。

## 许可证

MIT
