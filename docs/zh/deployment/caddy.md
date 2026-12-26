# Caddy 部署

[Caddy](https://caddyserver.com/) 是一个 Web 服务器与代理，它会自己获取并续期你的域名的 TLS 证书，并支持 HTTP/2 和 HTTP/3。本例中，应用只监听 127.0.0.1:8001，由 Caddy 以 `https://example.com` 提供服务。

大多数包管理器都有 Caddy，包名为 `caddy`。

## 应用

```python
from sanic import Sanic
from sanic.response import text

app = Sanic("proxied_example")

@app.get("/")
def index(request):
    # 客户端和站点的地址，而不是代理的地址
    return text(
        f"{request.remote_addr} connected to {request.url_for('index')}\n"
        f"Forwarded: {request.forwarded}\n"
    )
```

把它保存为 `proxied_example.py`，然后启动：

```bash
SANIC_PROXIES_COUNT=1 sanic proxied_example --port 8001
```

Caddy 通过名称以 `X-Forwarded-` 开头的标头告诉应用客户端的地址。`SANIC_PROXIES_COUNT=1` 表示应用前面有一个代理，应用因此会采用这些标头。[代理标头](../advanced/proxy-headers.md)说明了细节。

## Caddy 最简单的用法

如果机器上没有其他 Web 服务器，一条命令就够了。在大多数 Linux 系统上，端口 80 和 443 需要 root 权限。

```bash
caddy reverse-proxy --from example.com --to 127.0.0.1:8001
```

这条命令会获取证书、把 HTTP 跳转到 HTTPS、用标头传递客户端的地址，并转发流式传输与 WebSocket。站点通过 HTTP/1.1、HTTP/2 和 HTTP/3 响应。要使用 HTTP/3，还要在防火墙中打开 UDP 的 443 端口。

需要服务多个站点或使用更多选项时，就写一个配置文件。下面的 `Caddyfile` 与上面的命令作用相同：

```
example.com {
    reverse_proxy 127.0.0.1:8001
}
```

大多数 Linux 发行版的包会把 Caddy 作为服务运行，它读取 `/etc/caddy/Caddyfile`。修改后重新加载：

```bash
systemctl reload caddy
```

## 高级配置

应用可以用 `app.static("/", "static", index="index.html")`，在与处理函数相同的 URL 下提供静态文件。Caddy 也能做到这一点，而且无需经过 Python：

```
app.example.com {
    route {
        # 有静态文件就用它……
        file_server {
            root /srv/myapp/static
            precompressed br gzip
            pass_thru
        }
        # ……否则交给应用
        reverse_proxy unix//run/myapp/app.sock
    }
}
```

`precompressed` 的作用是：如果存在对应的压缩文件且浏览器支持，就发送 `app.js.br` 或 `app.js.gz`，而不是 `app.js`。本例中的应用监听一个 unix socket：`sanic proxied_example --unix /run/myapp/app.sock`。[作为服务运行](nginx.md#作为服务运行)一节给出了它的 systemd 单元。

[Caddy 的文档](https://caddyserver.com/docs/)列出了所有选项。

<!-- source: en/deployment/caddy.md @ 66eb9726 -->
<!-- from: guide/content/en/guide/deployment/caddy.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
