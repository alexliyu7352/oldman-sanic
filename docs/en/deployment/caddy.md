# Caddy deployment

[Caddy](https://caddyserver.com/) is a web server and proxy that obtains and renews the TLS certificates of your domains by itself, and speaks HTTP/2 and HTTP/3. In this example the application listens on 127.0.0.1:8001 only, and Caddy serves it as `https://example.com`.

Most package managers have Caddy, under the name `caddy`.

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

Save it as `proxied_example.py` and start it:

```bash
SANIC_PROXIES_COUNT=1 sanic proxied_example --port 8001
```

Caddy tells the application the address of the client in headers whose names begin with `X-Forwarded-`. `SANIC_PROXIES_COUNT=1` says that one proxy stands in front of the application, so that it uses them. [Proxy headers](../advanced/proxy-headers.md) explains the details.

## Caddy is simple

One command is enough, if no other web server runs on the machine. Ports 80 and 443 need the rights of root on most Linux systems.

```bash
caddy reverse-proxy --from example.com --to 127.0.0.1:8001
```

This obtains the certificate, redirects HTTP to HTTPS, sends the headers with the client's address, and passes on streams and WebSockets. The site answers with HTTP/1.1, HTTP/2 and HTTP/3. For HTTP/3, open the port 443 for UDP in your firewall as well.

For more than one site or more options, write a configuration file. This `Caddyfile` does the same as the command:

```
example.com {
    reverse_proxy 127.0.0.1:8001
}
```

The packages of most Linux distributions run Caddy as a service that reads `/etc/caddy/Caddyfile`. Reload it after a change:

```bash
systemctl reload caddy
```

## Advanced configuration

An application can serve static files under the same URLs as its handlers, with `app.static("/", "static", index="index.html")`. Caddy can do it too, without involving Python:

```
app.example.com {
    route {
        # A static file if there is one ...
        file_server {
            root /srv/myapp/static
            precompressed br gzip
            pass_thru
        }
        # ... otherwise the application
        reverse_proxy unix//run/myapp/app.sock
    }
}
```

`precompressed` sends `app.js.br` or `app.js.gz` in place of `app.js`, if there is such a file and the browser supports it. The application in this example listens on a unix socket: `sanic proxied_example --unix /run/myapp/app.sock`. [Running as a service](nginx.md#running-as-a-service) shows a systemd unit for it.

[Caddy's documentation](https://caddyserver.com/docs/) describes all options.

<!-- from: guide/content/en/guide/deployment/caddy.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
