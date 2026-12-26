# TLS/SSL/HTTPS

> 怎样通过 HTTPS 运行 Sanic？

oldman-sanic 不提供 TLS。证书由应用前面的代理保管：代理与浏览器之间使用 HTTPS、HTTP/2 和 HTTP/3，再以 HTTP 把请求转给应用。Sanic 的 `ssl` 参数，以及 `--cert`、`--key`、`--tls`、`--auto-tls` 选项，会让启动以一条说明此事的消息结束。

## 一个域名

[Caddy](../deployment/caddy.md) 需要的工作最少，因为它会自己获取并续期证书：

```sh
sanic myserver:app --host=127.0.0.1 --port=8000
```
```sh
sudo caddy reverse-proxy --from example.com --to 127.0.0.1:8000
```

[nginx](../deployment/nginx.md) 是另一种常见的选择。该页有完整的配置。

让应用只监听 127.0.0.1，或者监听一个 [unix socket](../deployment/nginx.md#通过-unix-socket)，这样没有经过代理的请求就无法到达它。

## 多个域名

一个代理可以服务多个域名，每个域名有自己的证书和自己的应用。在 `Caddyfile` 中：

```
example.com {
    reverse_proxy 127.0.0.1:8000
}

bigcorp.test, *.bigcorp.test {
    tls /etc/ssl/bigcorp/fullchain.pem /etc/ssl/bigcorp/privkey.pem
    reverse_proxy 127.0.0.1:8001
}
```

如果一个应用服务多个域名，为它的路由设置 [`host`](../basics/routing.md)。两种代理的示例都会把域名传给应用。

## 协议与客户端地址

不做其他设置时，应用把代理当作客户端，协议为 `http`。如果告诉应用前面有代理，它就采用代理转述的原始请求信息：

```sh
SANIC_PROXIES_COUNT=1 sanic myserver:app --host=127.0.0.1 --port=8000
```

- `request.scheme` 为 `https`，`request.url_for()` 生成 `https://` 开头的 URL。
- `request.remote_addr` 是客户端的地址。

参见[代理标头](../advanced/proxy-headers.md)。

> [!NOTE]
> **与 Sanic 不同**
> `request.conn_info` 没有 `ssl`、`cert` 和 `server_name`，它们描述的是 TLS 连接。请改用 `request.scheme` 与 `request.server_name`。

## 把 HTTP 跳转到 HTTPS

这也是代理的工作。Caddy 会自动为每个域名完成跳转。nginx 的配置中，有一节 [`server` 部分](../deployment/nginx.md#nginx-配置) 专门负责这件事。

## 本地开发时的 TLS

Caddy 也能为你自己的机器创建证书。参见[开发](../running/development.md#本地开发时的-tls)。

## 为域名获取证书

Caddy 会自动从 [Let's Encrypt](https://letsencrypt.org/) 获取证书，无需你操作。使用 nginx 时，用 [Certbot](https://certbot.eff.org/)：

```sh
sudo certbot certonly --standalone -d example.com -d www.example.com
```

所有域名都放进同一个证书。证书保存在 `/etc/letsencrypt/live/example.com/`，目录名取第一个域名。

<!-- source: en/how-to/tls.md @ 3f8ed543 -->
<!-- from: guide/content/en/guide/how-to/tls.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
