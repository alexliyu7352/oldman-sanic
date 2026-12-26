# Docker 部署

本页为一个应用构建镜像，并分别运行它：单独运行，以及放在 nginx 后面运行。

## 构建镜像

项目有三个文件：

```text
myapp
├── Dockerfile
├── requirements.txt
└── server.py
```

```python
# server.py
from sanic import Sanic, text

app = Sanic("MyApp")

@app.get("/")
async def hello(request):
    return text("OK!")
```

```text
# requirements.txt
oldman-sanic
```

```dockerfile
# Dockerfile
FROM python:3.14-slim

WORKDIR /srv/myapp

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["sanic", "server:app", "--host=0.0.0.0", "--port=8000"]
```

- **地址必须是 `0.0.0.0`。** 默认的 127.0.0.1 只能从容器内部访问。
- **使用基于 Debian 的镜像，例如 `slim`。** 服务器是一个编译好的扩展，Alpine Linux 上没有它。在那里，软件包会退回到用 Python 编写的、较慢的服务器。
- **把 `CMD` 写成列表**，如这里所示。这样服务器就是容器中的第一个进程，并会收到 `docker stop` 发出的信号。

构建镜像：

```shell
docker build -t myapp .
```

## 启动容器

```shell
docker run --name myapp -p 8000:8000 -d myapp
```

访问 `http://localhost:8000`，得到：

```text
OK!
```

### 工作进程数量

如果限制了容器的 CPU，就自己指定工作进程的数量：

```shell
docker run --name myapp -p 8000:8000 --cpus=2 -d myapp sanic server:app --host=0.0.0.0 --workers=2
```

`--fast` 会为机器的每个 CPU 启动一个工作进程。它会考虑 `--cpuset-cpus`，但不考虑 `--cpus`。

### 停止容器

`docker stop` 等待 10 秒，然后杀掉容器。服务器最多让进行中的请求完成 15 秒。如果请求耗时较长，就让 Docker 等待更久，或者把服务器的限制调低：

```shell
docker stop --time=20 myapp
```
```shell
docker run -e SANIC_GRACEFUL_SHUTDOWN_TIMEOUT=8 --name myapp -p 8000:8000 -d myapp
```

## 使用 Docker Compose

[Compose](https://docs.docker.com/compose/) 可以同时启动多个容器。这里 nginx 位于应用前面。创建 `nginx.conf`：

```nginx
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      '';
}

upstream myapp {
    keepalive 100;
    server myapp:8000;
}

server {
    listen 80;
    listen [::]:80;

    client_max_body_size 100m;

    location / {
        proxy_pass http://myapp;
        proxy_http_version 1.1;
        proxy_buffering off;
        proxy_set_header Host $http_host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
    }
}
```

再创建 `compose.yaml`：

```yaml
services:
  myapp:
    build: .
    environment:
      SANIC_PROXIES_COUNT: 1
    stop_grace_period: 20s
    restart: always

  nginx:
    image: nginx:stable
    ports:
      - "80:80"
    depends_on:
      - myapp
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
    restart: always
```

同时启动两者：

```shell
docker compose up -d
```

`http://localhost` 现在通过 nginx 响应。应用本身没有 `ports` 设置，只能通过 nginx 访问。TLS 的配置见 [nginx](nginx.md) 与 [Caddy](caddy.md)。

<!-- source: en/deployment/docker.md @ 3031664f -->
<!-- from: guide/content/en/guide/deployment/docker.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
