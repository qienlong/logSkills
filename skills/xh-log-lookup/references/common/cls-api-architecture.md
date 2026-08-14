# CLS API 架构：接口、鉴权与配置路径

回答"日志查询是怎么工作的"类问题。

## 数据流

```
用户问题 → Hermes → MCP server (logskills_log) → HTTP POST → CLS 内网 API → JSON 日志
```

不需要浏览器。浏览器是 API 失败时的 fallback。

## API 端点

**源码位置**：`logSkills/server/logskills_log/lib/cls_api.py` 第 38 行

```
https://datasight-1300455117.internal.clsconsole.tencent-cloud.com/api/cls?i=cls/SearchLog&uin=100034610027
```

- 腾讯云 CLS 内部域名（`internal.clsconsole.tencent-cloud.com`），仅公司内网可达
- POST JSON，body 为 `{"service":"cls","region":"ap-beijing","action":"SearchLog","version":"2020-10-16","data":{...}}`

## 鉴权：内网信任模型

**没有 API Key / Token / Authorization 头。** 请求只带两个 header：

```python
headers={
    "Content-Type": "application/json",
    "User-Agent": "logskills-log/1.0",
}
```

（源码第 119-122 行）

依赖的是内网可达性 — `internal.clsconsole.tencent-cloud.com` 只有公司网络能解析和访问。外部请求（如 Hermes 云端工具 `web_extract`）会被直接拦截。

SSL 证书因为企业内部 CA，Python 默认不信任，代码中关闭了验证（第 112 行 `ssl._create_unverified_context()`）。

## Topic 配置

**源码位置**：`cls_api.py` 第 22-35 行

| 环境 | Topic ID | 可覆盖环境变量 |
|------|----------|--------------|
| prod | `f6748b3a-8ab8-4191-b848-cb90b1598901` | `CLS_TOPIC_ID_PROD` |
| test | `1f92a7ca-cf46-4f4f-92dd-72c5df5910dc` | `CLS_TOPIC_ID_TEST` |

默认时间窗口：prod `now-7d,now`，test `now-1d,now`。

## MCP Server 注册

**文件**：`~/.hermes/config.yaml` 第 679-685 行

```yaml
logskills_log:
  command: /Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3
  args:
    - /Users/longxiaoqiang/PycharmProjects/logSkills/server/logskills_log/server.py
    - --log-level
    - none
  enabled: true
```

- 与 horae 的 6 个 MCP server 共用同一个 venv
- stdio 协议，不通过 HTTP 端口暴露

## 两路径设计

| 路径 | 方法 | 触发条件 | 鉴权 |
|------|------|---------|------|
| API（主力） | `method=auto` / `method=api` | 默认 | 内网信任 |
| 浏览器 fallback | `method=workbuddy` | API 失败 | 使用返回的 `cls_url` 排查网络/登录状态 |
| 本地 Chrome | `method=local-chrome` | 手动指定 | 使用返回的 `cls_url` 手动访问 |

## 与 Argus 后台页面的区别

**Argus 后台**（如 `argus.xhdev.xyz/cls/clsDatasightSave`）是纯 Web 页面，没有对应的 HTTP API 接口，只能走浏览器操作。这和 CLS 日志查询是两套完全不同的访问路径。
