# CLS HTTP API Query

## When To Use

Use `mcp__logskills_log__query` 工具(method 默认 `auto`)进行 CLS 日志查询。MVP 阶段优先走内部 HTTP API 路径,API 失败时返回 `cls_url` 供 WorkBuddy 浏览器或本地 Chrome 备用路径使用。

## MCP 工具签名

```text
mcp__logskills_log__query(
    query: str,              # CLS 查询 SQL,如 'serviceName:"order" AND message:"签约"'
    env: str = "prod",       # 环境,'prod' 或 'test'
    method: str = "auto",    # 'auto'/'api'/'workbuddy'/'local-chrome'
    api_limit: int = 500,    # API 路径最大拉取条数
    output: str | None,      # 输出文件路径(可选)
    require_complete: bool = False,  # 强制完整数据(仅 local-chrome)
    use_local_chrome: bool = False,  # 启用本地 Chrome 备用路径
    close: bool = False,     # 关闭本地 Chrome 备用窗口
) -> dict
```

## Endpoint

```text
https://datasight-1300455117.internal.clsconsole.tencent-cloud.com/api/cls?i=cls/SearchLog&uin=100034610027
```

This is the internal CLS console proxy. `secret_id` and `secret_key` are intentionally not required and must not be treated as prerequisites.

## Payload Shape

```json
{
  "service": "cls",
  "region": "ap-beijing",
  "action": "SearchLog",
  "version": "2020-10-16",
  "data": {
    "Query": "serviceName:\"order\" AND message:\"签约\"",
    "SamplingRate": 1,
    "From": 1779897600000,
    "To": 1779984000000,
    "QueryOptimize": 0,
    "SyntaxRule": 1,
    "Limit": 100,
    "Sort": "desc",
    "HighLight": true,
    "TopicId": "f6748b3a-8ab8-4191-b848-cb90b1598901",
    "UseNewAnalysis": true
  }
}
```

`Query` carries the raw query string and can contain Chinese. Browser fallback URLs still need ASCII `queryBase64`.

## Response Handling

`lib/cls_api.py` 的 `_parse_cls_logs` 解析 `list` 字段,统一字段名为 `timestamp/serviceName/level/message/traceId`:

- `timestamp`: 毫秒时间戳或字符串。
- `serviceName`: 服务名(对应 workspace_roots.json 的 service_name)。
- `level`: 日志级别(ERROR/WARN/INFO),无 level 字段时默认 INFO。
- `message`: 日志内容,优先取 `message`,然后 `content`,然后 `log`。
- `traceId`: 链路 ID,无 traceId 时回退到 `requestId`。

完整性字段:

- `loaded_count`: 实际拉取条数(`len(logs)`)。
- `log_count`: CLS 返回的 `total_count`,无则等于 `loaded_count`。
- `is_complete`: `loaded_count >= log_count` 且 `loaded_count < api_limit`。
- `has_more`: `log_count > loaded_count`。

## Fallback Rules

- `source=api` and `is_complete=true`: analyze API results directly.
- `source=api` and `is_complete=false`: non-statistical analysis may use the sample with a yellow completeness warning; statistical analysis must fall back.
- `source=api_failed`: use returned `cls_url` in WorkBuddy.
- `source=workbuddy`: only `cls_url` returned, no logs — open in built-in browser.
- `source=local-chrome`: only `cls_url` returned (MVP 未实现完整本地 Chrome 路径,需手动操作)。

## 返回结构

```json
{
  "source": "api",
  "logs": [...],
  "output_path": "/tmp/cls_output_1779984000.txt",
  "loaded_count": 42,
  "log_count": 42,
  "is_complete": true,
  "has_more": false,
  "fallback_method": null,
  "cls_url": "https://datasight-.../cls/search?...",
  "services": ["order", "cif"],
  "contracts": ["CK202607200001"]
}
```
