# nginx 部署

nginx 位于互联网与应用之间。它承担 oldman-sanic 不做的工作，即 TLS 与 HTTP/2；它还能在一个地址上服务多个站点与静态文件。本例中，应用只监听 127.0.0.1:8001，由 nginx 以 `https://example.com` 提供服务。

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

把它保存为 `/srv/myapp/proxied_example.py`。要试用的话，在该目录中启动：

```bash
SANIC_FORWARDED_SECRET=_EXAMPLE sanic proxied_example --port 8001
```

nginx 把客户端的地址放在 `Forwarded` 标头中。任何人都能发送这样的标头，所以应用只有在标头包含密钥 `FORWARDED_SECRET` 时才会相信它。请用你自己的值代替 `_EXAMPLE`，例如用 `openssl rand -hex 16` 生成，并同时用于下面的 nginx 配置。[代理标头](../advanced/proxy-headers.md)说明了细节。

## SSL 证书

安装 [Certbot](https://certbot.eff.org/)，为你的域名获取证书。这条命令会临时在 80 端口启动一个自己的 Web 服务器，以证明这些域名是你的。

```bash
certbot certonly --standalone -d example.com -d www.example.com
```

## nginx 配置

下面的内容写入 `/etc/nginx/conf.d/` 或 `/etc/nginx/sites-enabled/` 中的文件，或写入 `nginx.conf` 的 `http` 节中。

```nginx
ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

# 应用
upstream myapp {
  keepalive 100;
  server 127.0.0.1:8001;
  #server unix:/run/myapp/app.sock;
}

server {
  server_name example.com;
  listen 443 ssl http2 default_server;
  listen [::]:443 ssl http2 default_server;

  # 最大请求正文，与应用的 REQUEST_MAX_SIZE 相同。
  # 没有这一行时为 1 MB。
  client_max_body_size 100m;

  # 有静态文件就用它，否则交给应用
  location / {
    root /srv/myapp/static;
    try_files $uri @myapp;
  }
  location @myapp {
    proxy_pass http://myapp;
    # 请求与响应到达后立即转发，使用保持打开的连接
    proxy_http_version 1.1;
    proxy_request_buffering off;
    proxy_buffering off;
    proxy_set_header forwarded 'by="_EXAMPLE";$for_addr;proto=$scheme;host="$http_host"';
    # WebSockets
    proxy_set_header connection $connection_upgrade;
    proxy_set_header upgrade $http_upgrade;
  }
}

# 从 www.example.com 跳转到 example.com
server {
  listen 443 ssl http2;
  listen [::]:443 ssl http2;
  server_name ~^www\.(.*)$;
  return 308 $scheme://$1$request_uri;
}

# 从 HTTP 跳转到 HTTPS
server {
  listen 80 default_server;
  listen [::]:80 default_server;
  server_name ~^(?:www\.)?(.*)$;
  return 308 https://$1$request_uri;
}

# WebSocket 请求时为 "upgrade"，其他请求为空，从而保持连接打开
map $http_upgrade $connection_upgrade {
  default upgrade;
  ''      '';
}

# 按标头要求的格式给出客户端地址
map $remote_addr $for_addr {
  ~^[0-9.]+$          "for=$remote_addr";        # IPv4
  ~^[0-9A-Fa-f:.]+$   "for=\"[$remote_addr]\"";  # IPv6，用方括号与引号括起
  default             "for=unknown";             # Unix socket
}
```

> [!TIP]
> - nginx 1.25.1 及以后的版本会对 `listen … http2` 记录警告。请在那里写 `listen 443 ssl;`，并把 `http2 on;` 单独写成一行。
> - 保持与应用的连接打开，靠的是 `upstream` 一节。如果 `proxy_pass` 中直接写地址，nginx 会为每个请求新开一个连接。

检查配置并重启 nginx：

```bash
nginx -t && systemctl restart nginx
```

应用现在在 `https://example.com` 上响应。如果 `/srv/myapp/static` 中有与 URL 同名的文件，nginx 会直接发送它；其他请求都交给应用，由应用处理包括 404 错误在内的响应。

## 作为服务运行

在使用 systemd 的 Linux 系统上，创建 `/etc/systemd/system/myapp.service`：

```ini
[Unit]
Description=My application
After=network.target

[Service]
DynamicUser=yes
WorkingDirectory=/srv/myapp
Environment=SANIC_FORWARDED_SECRET=_EXAMPLE
ExecStart=/srv/myapp/.venv/bin/sanic proxied_example --port 8001 --fast
Restart=always

[Install]
WantedBy=multi-user.target
```

立即启动，并在每次开机时启动：

```bash
systemctl daemon-reload
systemctl enable --now myapp
```

`/srv/myapp/.venv` 是安装了 oldman-sanic 的虚拟环境。`DynamicUser` 以一个只在运行期间存在、几乎无法写入文件的用户运行应用；如果使用 `User=myapp`，则以你自己创建的用户运行。

### 通过 unix socket

如果 nginx 与应用在同一台机器上，应用可以监听 unix socket，而不是端口。在 `[Service]` 节中加入下面的内容，它会创建目录 `/run/myapp`：

```ini
RuntimeDirectory=myapp
ExecStart=/srv/myapp/.venv/bin/sanic proxied_example --unix /run/myapp/app.sock --fast
```

在 `upstream` 节中，使用带 `unix:` 的那一行。不要把 socket 放在 `/tmp` 中：服务有自己的 `/tmp`，nginx 看不到它。

<!-- source: en/deployment/nginx.md @ 66eb9726 -->
<!-- from: guide/content/en/guide/deployment/nginx.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
