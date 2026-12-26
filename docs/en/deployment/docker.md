# Docker deployment

This page builds an image of an application and runs it, alone and behind nginx.

## Build image

The project has three files:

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

- **The address must be `0.0.0.0`.** The default, 127.0.0.1, is reachable only from inside of the container.
- **Use an image based on Debian, such as `slim`.** The server is a compiled extension, which is not available for Alpine Linux. There, the package falls back to a slower server that is written in Python.
- **Write `CMD` as a list**, as here. The server is then the first process of the container and receives the signal of `docker stop`.

Build the image:

```shell
docker build -t myapp .
```

## Start container

```shell
docker run --name myapp -p 8000:8000 -d myapp
```

`http://localhost:8000` answers:

```text
OK!
```

### Number of workers

If you limit the CPUs of the container, give the number of workers yourself:

```shell
docker run --name myapp -p 8000:8000 --cpus=2 -d myapp sanic server:app --host=0.0.0.0 --workers=2
```

`--fast` starts a worker for each CPU of the machine. It takes notice of `--cpuset-cpus`, but not of `--cpus`.

### Stopping

`docker stop` waits 10 seconds and then kills the container. The server lets requests in progress finish for up to 15 seconds. If your requests take long, let Docker wait longer, or set the server's limit lower:

```shell
docker stop --time=20 myapp
```
```shell
docker run -e SANIC_GRACEFUL_SHUTDOWN_TIMEOUT=8 --name myapp -p 8000:8000 -d myapp
```

## Use Docker Compose

[Compose](https://docs.docker.com/compose/) starts several containers together. Here nginx stands in front of the application. Create `nginx.conf`:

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

And `compose.yaml`:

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

Start both:

```shell
docker compose up -d
```

`http://localhost` now answers through nginx. The application has no `ports` of its own and can only be reached through it. For TLS, see [nginx](nginx.md) and [Caddy](caddy.md).

<!-- from: guide/content/en/guide/deployment/docker.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
