# “Static” 重定向

> 如何配置静态重定向？

## `app.py`

```python
### 设置 ###
import typing
import sanic, sanic.response

# 创建 Sanic 应用
app = sanic.Sanic(__name__)

# 这个字典表示你的“静态”
# 重定向。例如，这些值
# 可以从配置文件中读取。
REDIRECTS = {
    '/':'/hello_world',                     # 把 '/' 重定向到 '/hello_world'
    '/hello_world':'/hello_world.html'      # 把 '/hello_world' 重定向到 'hello_world.html'
}

# 这个函数会返回另一个函数，
# 该函数无论收到什么参数，
# 都返回配置好的值。
def get_static_function(value:typing.Any) -> typing.Callable[..., typing.Any]:
    return lambda *_, **__: value

### 路由 ###
# 遍历重定向
for number, (src, dest) in enumerate(REDIRECTS.items()):
    # 创建重定向响应对象
    response:sanic.HTTPResponse = sanic.response.redirect(dest)

    # 创建处理函数。通常只会有一个
    # sanic.Request 对象传给函数，
    # 这个对象会
    # 被忽略。
    handler = get_static_function(response)

    # 把 src 路径路由到处理函数。每条路由都需要
    # 自己的名字。
    app.route(src, name=f"redirect_{number}")(handler)

# 为一些文件和客户端资源设置路由
app.static('/files/', 'files', name='files')
app.static('/', 'client', name='client')

### 运行 ###
if __name__ == '__main__':
    app.run(
        '127.0.0.1',
        10000
    )
```

## `client/hello_world.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hello World</title>
</head>
<link rel="stylesheet" href="/hello_world.css">
<body>
    <div id='hello_world'>
        Hello world!
    </div>
</body>
</html>
```

## `client/hello_world.css`

```css
#hello_world {
    width: 1000px;
    margin-left: auto;
    margin-right: auto;
    margin-top: 100px;

    padding: 100px;
    color: aqua;
    text-align: center;
    font-size: 100px;
    font-family: monospace;

    background-color: rgba(0, 0, 0, 0.75);

    border-radius: 10px;
    box-shadow: 0 4px 8px 0 rgba(0, 0, 0, 0.75);
}

body {
    background-image: url("/files/grottoes.jpg");
    background-repeat: no-repeat;
    background-size: cover;
}
```

## `files/grottoes.jpg`

![湖泊](../../images/grottoes.jpg)

---

社区中还有一些资源可以参考：

- [静态路由示例](https://github.com/Perzan/sanic-static-routing-example)

<!-- source: en/how-to/static-redirects.md @ 580c712b -->
<!-- from: guide/content/en/guide/how-to/static-redirects.md, Sanic 25.12.1; verified with oldman-sanic 0.1.0 -->
