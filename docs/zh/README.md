# 文档

oldman-sanic 是一个 Python Web 框架和 Web 服务器，处理函数使用 `async`/`await`。它能运行基于 [Sanic](https://github.com/sanic-org/sanic) 25.12 编写的应用：导入语句、`sanic` 命令、设置与扩展都保持原样。其底下的 HTTP 服务器是 [oldman-server](https://github.com/alexliyu7352/oldman-server)，用 C++ 编写。

```sh
pip install oldman-sanic
```

| 章节 | 内容 |
|---|---|
| [入门](getting-started.md) | 安装与第一个应用 |
| [基础](basics/README.md) | 应用、处理函数、请求、响应、路由、中间件 |
| [进阶](advanced/README.md) | 类视图、流式传输、WebSocket、信号、自定义命令 |
| [最佳实践](best-practices/README.md) | 蓝图、异常、日志、测试 |
| [运行](running/README.md) | 配置、开发、`sanic` 命令、工作进程 |
| [部署](deployment/README.md) | Caddy、nginx、Docker |
| [操作指南](how-to/README.md) | 常见问题的完整示例 |
| [Sanic Extensions](sanic-ext/README.md) | OpenAPI、CORS、模板、依赖注入、验证 |
| [Sanic Testing](sanic-testing/README.md) | 测试客户端 |

## 已有的 Sanic 项目

`oldman-sanic check` 会读取项目，列出需要修改的地方和行为不同的地方，并标出文件与行号。它只读取，不做任何修改。

```sh
pip install oldman-sanic
oldman-sanic check path/to/project
```

后续步骤以及如何退回，见[迁移已有项目](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#migrating-an-existing-project)。oldman-sanic 不支持的功能（例如 TLS 和 ASGI）见[不支持的功能](https://github.com/alexliyu7352/oldman-sanic/blob/main/README.md#what-does-not)，刻意与 Sanic 不同的地方见[与 Sanic 的差异](https://github.com/alexliyu7352/oldman-server/blob/main/docs/en/differences.md)。

## 关于这些页面

这些页面最初是 Sanic 社区组织（Sanic Community Organization）为 Sanic 25.12 编写的[用户指南](https://sanic.dev/)，采用其 [MIT 许可证](https://github.com/alexliyu7352/oldman-sanic/blob/main/docs/LICENSE)。我们正在逐页对照 oldman-sanic 核对。尚未核对的页面会在页首说明，其中的内容可能与 oldman-sanic 的实际行为不同，或者 oldman-sanic 并不具备。

oldman-sanic 独立于 Sanic 社区组织，未获其背书。页面中的错误请在[这里](https://github.com/alexliyu7352/oldman-sanic/issues)反馈，不要提交给 Sanic。

<!-- source: en/README.md @ 4f01fb49 -->
