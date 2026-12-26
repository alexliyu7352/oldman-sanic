# 代理配置

使用反向代理服务器（例如 nginx）时，`request.ip` 的值会是代理的 IP，通常是 `127.0.0.1`。这几乎总是你**不**想要的结果。

应用可以配置为使用代理标头来确定真实的客户端 IP，即 `request.remote_addr`。如果有相应的标头，完整的外部 URL 也会由标头字段构造出来。

> [!TIP]
> 如果不加以防范，恶意客户端可以利用代理标头伪造自己的 IP。为避免这类问题，除非明确启用，否则不会使用任何代理标头。

位于反向代理之后的服务，必须配置以下[配置项](../running/configuration.md)中的一个或多个：

- `FORWARDED_SECRET`
- `REAL_IP_HEADER`
- `PROXIES_COUNT`

```python
app.config.FORWARDED_SECRET = "super-duper-secret"
app.config.REAL_IP_HEADER = "CF-Connecting-IP"
app.config.PROXIES_COUNT = 2
```

## Forwarded 标头

要使用 `Forwarded` 标头，请把 `app.config.FORWARDED_SECRET` 设为可信代理服务器已知的值。这个密钥用于安全地识别特定的代理服务器。

不带密钥的元素会被忽略；如果没有设置密钥，连这个标头都不会被解析。

一旦找到可信的 forwarded 元素，其他所有代理标头都会被忽略，因为它已经包含了关于客户端的完整信息。

要进一步了解 `Forwarded` 标头，可以阅读相关的 [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Forwarded) 和 [Nginx](https://www.nginx.com/resources/wiki/start/topics/examples/forwarded/) 文章。

## 传统的代理标头

### IP 标头

当代理在某个已知标头中转发客户端 IP 地址时，可以用 `REAL_IP_HEADER` 配置项告诉应用是哪个标头。

### X-Forwarded-For

这个标头通常包含一串 IP 地址，每经过一层代理就添加一个。设置 `PROXIES_COUNT` 可以告诉应用要往前看多深，才能得到客户端真实的 IP。该值应等于链中*预期*的 IP 地址数量。

### 其他 X 标头

如果通过上述方法之一找到了客户端 IP，下列标头会用于 URL 的各个部分：

- x-forwarded-proto
- x-forwarded-host
- x-forwarded-port
- x-forwarded-path
- x-scheme

## 示例

下面的示例都假定端点如下：
```python
@app.route("/fwd")
async def forwarded(request):
    return json(
        {
            "remote_addr": request.remote_addr,
            "scheme": request.scheme,
            "server_name": request.server_name,
            "server_port": request.server_port,
            "forwarded": request.forwarded,
        }
    )
```

---

##### 示例 1

未配置 FORWARDED_SECRET 时，应当遵从 x 标头

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: for=1.1.1.1, for=injected;host=", for="[::2]";proto=https;host=me.tld;path="/app/";secret=mySecret,for=broken;;secret=b0rked, for=127.0.0.3;scheme=http;port=1234' \
    -H "X-Real-IP: 127.0.0.2" \
    -H "X-Forwarded-For: 127.0.1.1" \
    -H "X-Scheme: ws" \
    -H "Host: local.site" | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
```

```bash
# curl 响应
{
  "remote_addr": "127.0.0.2",
  "scheme": "ws",
  "server_name": "local.site",
  "server_port": 80,
  "forwarded": {
    "for": "127.0.0.2",
    "proto": "ws"
  }
}
```

---

##### 示例 2

现在配置了 FORWARDED_SECRET

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: for=1.1.1.1, for=injected;host=", for="[::2]";proto=https;host=me.tld;path="/app/";secret=mySecret,for=broken;;secret=b0rked, for=127.0.0.3;scheme=http;port=1234' \
    -H "X-Real-IP: 127.0.0.2" \
    -H "X-Forwarded-For: 127.0.1.1" \
    -H "X-Scheme: ws" \
    -H "Host: local.site" | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "[::2]",
  "scheme": "https",
  "server_name": "me.tld",
  "server_port": 443,
  "forwarded": {
    "for": "[::2]",
    "proto": "https",
    "host": "me.tld",
    "path": "/app/",
    "secret": "mySecret"
  }
}
```

---

##### 示例 3

Forwarded 标头为空，使用 X 标头

```sh
curl localhost:8000/fwd \
    -H "X-Real-IP: 127.0.0.2" \
    -H "X-Forwarded-For: 127.0.1.1" \
    -H "X-Scheme: ws" \
    -H "Host: local.site" | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "127.0.0.2",
  "scheme": "ws",
  "server_name": "local.site",
  "server_port": 80,
  "forwarded": {
    "for": "127.0.0.2",
    "proto": "ws"
  }
}
```

---

##### 示例 4

标头存在，但不匹配任何内容

```sh
curl localhost:8000/fwd \
    -H "Forwarded: nomatch" | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "",
  "scheme": "http",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {}
}

```

---

##### 示例 5

Forwarded 标头存在，但没有匹配的密钥，使用 X 标头

```sh
curl localhost:8000/fwd \
    -H "Forwarded: for=1.1.1.1;secret=x, for=127.0.0.1" \
    -H "X-Real-IP: 127.0.0.2" | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "127.0.0.2",
  "scheme": "http",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {
    "for": "127.0.0.2"
  }
}
```

---

##### 示例 6

格式不同，并同时命中标头的两端

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: Secret="mySecret";For=127.0.0.4;Port=1234' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "127.0.0.4",
  "scheme": "http",
  "server_name": "localhost",
  "server_port": 1234,
  "forwarded": {
    "secret": "mySecret",
    "for": "127.0.0.4",
    "port": 1234
  }
}
```

---

##### 示例 7

转义测试。引号对不做解释。

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: for=test;quoted="\,x=x;y=\";secret=mySecret' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "test",
  "scheme": "http",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {
    "for": "test",
    "quoted": "\\,x=x;y=\\",
    "secret": "mySecret"
  }
}
```

---

##### 示例 8

密钥不受第一个格式错误字段的影响

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: for=test;secret=mySecret;b0rked;proto=wss;' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "test",
  "scheme": "http",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {
    "for": "test",
    "secret": "mySecret"
  }
}
```

---

##### 示例 9

密钥不受第二个格式错误字段的影响

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: for=test;b0rked;secret=mySecret;proto=wss' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "",
  "scheme": "wss",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {
    "secret": "mySecret",
    "proto": "wss"
  }
}
```

---

##### 示例 10

意外中断不应丢失已有的可接受值

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: b0rked;secret=mySecret;proto=wss' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "",
  "scheme": "wss",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {
    "secret": "mySecret",
    "proto": "wss"
  }
}
```

---

##### 示例 11

字段规范化

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: PROTO=WSS;BY="CAFE::8000";FOR=unknown;PORT=X;HOST="A:2";PATH="/With%20Spaces%22Quoted%22/sanicApp?key=val";SECRET=mySecret' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "mySecret"
```

```bash
# curl 响应
{
  "remote_addr": "",
  "scheme": "wss",
  "server_name": "a",
  "server_port": 2,
  "forwarded": {
    "proto": "wss",
    "by": "[cafe::8000]",
    "host": "a:2",
    "path": "/With Spaces\"Quoted\"/sanicApp?key=val",
    "secret": "mySecret"
  }
}
```

---

##### 示例 12

把 "by" 字段用作密钥

```sh
curl localhost:8000/fwd \
    -H 'Forwarded: for=1.2.3.4; by=_proxySecret' | jq
```

```python
# 应用配置
app.config.PROXIES_COUNT = 1
app.config.REAL_IP_HEADER = "x-real-ip"
app.config.FORWARDED_SECRET = "_proxySecret"
```

```bash
# curl 响应
{
  "remote_addr": "1.2.3.4",
  "scheme": "http",
  "server_name": "localhost",
  "server_port": 8000,
  "forwarded": {
    "for": "1.2.3.4",
    "by": "_proxySecret"
  }
}

```

<!-- source: en/advanced/proxy-headers.md @ dc027618 -->
<!-- from: guide/content/en/guide/advanced/proxy-headers.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
