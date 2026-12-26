# nginx deployment

nginx stands between the internet and the application. It does what oldman-sanic does not, TLS and HTTP/2, and it can serve several sites on one address and the static files. In this example the application listens on 127.0.0.1:8001 only, and nginx serves it as `https://example.com`.

## Proxied Sanic app

```python
from sanic import Sanic
from sanic.response import text

app = Sanic("proxied_example")

@app.get("/")
def index(request):
    # The address of the client and of the site, not those of the proxy
    return text(
        f"{request.remote_addr} connected to {request.url_for('index')}\n"
        f"Forwarded: {request.forwarded}\n"
    )
```

Save it as `/srv/myapp/proxied_example.py`. To try it, start it in that directory:

```bash
SANIC_FORWARDED_SECRET=_EXAMPLE sanic proxied_example --port 8001
```

nginx tells the application the address of the client in the header `Forwarded`. Anybody can send such a header, so the application only believes it if it contains the secret `FORWARDED_SECRET`. Choose your own in place of `_EXAMPLE`, for example with `openssl rand -hex 16`, and use it here and in the configuration of nginx. [Proxy headers](../advanced/proxy-headers.md) explains the details.

## SSL certificates

Install [Certbot](https://certbot.eff.org/) and obtain a certificate for your domains. For a moment, this command starts a web server of its own on port 80, to prove that the domains are yours.

```bash
certbot certonly --standalone -d example.com -d www.example.com
```

## Nginx configuration

The following goes into a file in `/etc/nginx/conf.d/` or `/etc/nginx/sites-enabled/`, or inside of the `http` section of `nginx.conf`.

```nginx
ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

# The application
upstream myapp {
  keepalive 100;
  server 127.0.0.1:8001;
  #server unix:/run/myapp/app.sock;
}

server {
  server_name example.com;
  listen 443 ssl http2 default_server;
  listen [::]:443 ssl http2 default_server;

  # The largest request body, as REQUEST_MAX_SIZE of the application.
  # Without this line it is 1 MB.
  client_max_body_size 100m;

  # A static file if there is one, otherwise the application
  location / {
    root /srv/myapp/static;
    try_files $uri @myapp;
  }
  location @myapp {
    proxy_pass http://myapp;
    # Pass requests and responses on as they arrive, over connections that stay open
    proxy_http_version 1.1;
    proxy_request_buffering off;
    proxy_buffering off;
    proxy_set_header forwarded 'by="_EXAMPLE";$for_addr;proto=$scheme;host="$http_host"';
    # WebSockets
    proxy_set_header connection $connection_upgrade;
    proxy_set_header upgrade $http_upgrade;
  }
}

# From www.example.com to example.com
server {
  listen 443 ssl http2;
  listen [::]:443 ssl http2;
  server_name ~^www\.(.*)$;
  return 308 $scheme://$1$request_uri;
}

# From HTTP to HTTPS
server {
  listen 80 default_server;
  listen [::]:80 default_server;
  server_name ~^(?:www\.)?(.*)$;
  return 308 https://$1$request_uri;
}

# "upgrade" for a WebSocket, empty for everything else, which keeps the connection open
map $http_upgrade $connection_upgrade {
  default upgrade;
  ''      '';
}

# The address of the client in the form that the header requires
map $remote_addr $for_addr {
  ~^[0-9.]+$          "for=$remote_addr";        # IPv4
  ~^[0-9A-Fa-f:.]+$   "for=\"[$remote_addr]\"";  # IPv6, in brackets and quotes
  default             "for=unknown";             # Unix socket
}
```

> [!TIP]
> - nginx 1.25.1 and later log a warning about `listen … http2`. Write `listen 443 ssl;` there, and `http2 on;` on a line of its own.
> - The `upstream` section is what keeps the connections to the application open. With the address in `proxy_pass`, nginx opens a new one for each request.

Check the configuration and restart nginx:

```bash
nginx -t && systemctl restart nginx
```

The application now answers at `https://example.com`. If a file with the name of the URL is in `/srv/myapp/static`, nginx sends it; all other requests reach the application, which also answers the 404 errors.

## Running as a service

On a Linux system with systemd, create `/etc/systemd/system/myapp.service`:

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

Start it, now and at each boot:

```bash
systemctl daemon-reload
systemctl enable --now myapp
```

`/srv/myapp/.venv` is the virtual environment in which oldman-sanic is installed. `DynamicUser` runs the application as a user that exists only while it runs and may hardly write files; with `User=myapp` it runs as a user that you have created.

### Over a unix socket

If nginx is on the same machine, the application can listen on a unix socket instead of a port. Add this to the `[Service]` section, which creates the directory `/run/myapp`:

```ini
RuntimeDirectory=myapp
ExecStart=/srv/myapp/.venv/bin/sanic proxied_example --unix /run/myapp/app.sock --fast
```

In the `upstream` section, use the line with `unix:`. Do not put the socket into `/tmp`: the service has a `/tmp` of its own, which nginx does not see.

<!-- from: guide/content/en/guide/deployment/nginx.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
