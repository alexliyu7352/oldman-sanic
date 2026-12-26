# TLS/SSL/HTTPS

> How do I run Sanic via HTTPS?

oldman-sanic does not serve TLS. A proxy in front of the application does: it holds the certificates, speaks HTTPS, HTTP/2 and HTTP/3 with the browsers, and passes the requests on to the application over HTTP. Sanic's `ssl` argument and the options `--cert`, `--key`, `--tls` and `--auto-tls` end the start with a message that says so.

## One domain

[Caddy](../deployment/caddy.md) needs the least work, because it obtains and renews the certificate by itself:

```sh
sanic myserver:app --host=127.0.0.1 --port=8000
```
```sh
sudo caddy reverse-proxy --from example.com --to 127.0.0.1:8000
```

[nginx](../deployment/nginx.md) is the other common choice. That page has a complete configuration.

Keep the application on 127.0.0.1 or on a [unix socket](../deployment/nginx.md#over-a-unix-socket), so that nobody reaches it without the proxy.

## Several domains

One proxy can serve many domains, each with its own certificate and its own application. In a `Caddyfile`:

```
example.com {
    reverse_proxy 127.0.0.1:8000
}

bigcorp.test, *.bigcorp.test {
    tls /etc/ssl/bigcorp/fullchain.pem /etc/ssl/bigcorp/privkey.pem
    reverse_proxy 127.0.0.1:8001
}
```

If one application serves several domains, give its routes a [`host`](../basics/routing.md). Pass the host name on to it, as the examples of both proxies do.

## The scheme and the address of the client

Without further settings, the application sees the proxy as its client, and `http` as the scheme. If you tell it about the proxy, it uses what the proxy says about the original request:

```sh
SANIC_PROXIES_COUNT=1 sanic myserver:app --host=127.0.0.1 --port=8000
```

- `request.scheme` is `https`, and `request.url_for()` creates `https://` URLs.
- `request.remote_addr` is the address of the client.

See [Proxy headers](../advanced/proxy-headers.md). 

> [!NOTE]
> **Different from Sanic**
> `request.conn_info` has no `ssl`, `cert` and `server_name`, which describe a TLS connection. Use `request.scheme` and `request.server_name`.

## Redirect HTTP to HTTPS

This is the proxy's work as well. Caddy does it for every domain by itself. The configuration for nginx has a [`server` section](../deployment/nginx.md#nginx-configuration) for it.

## TLS for local development

Caddy can also create a certificate for your own machine. See [Development](../running/development.md#tls-for-local-development).

## Get certificates for your domain names

Caddy obtains them from [Let's Encrypt](https://letsencrypt.org/) without your help. For nginx, use [Certbot](https://certbot.eff.org/):

```sh
sudo certbot certonly --standalone -d example.com -d www.example.com
```

All names go into one certificate. It is saved in `/etc/letsencrypt/live/example.com/`, after the first name.

<!-- from: guide/content/en/guide/how-to/tls.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
