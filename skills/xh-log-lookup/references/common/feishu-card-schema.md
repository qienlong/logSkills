# 飞书卡片 Schema

## When To Use

`mcp__logskills_log__send_feishu_card` 工具的 `data` 参数必须符合本 schema。`mcp__logskills_log__validate_card_schema` 工具可独立校验 data 是否合规。

## 顶层允许字段(5 个)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `summary_fields` | `list[dict]` | 否 | 摘要字段,每项含 `label` 和 `value` |
| `call_chain` | `list[dict]` | 否 | 调用链日志,非空列表 |
| `log_count` | `int` | 是 | 日志总数,>= 0 |
| `table_data` | `list[dict]` | 否 | 表格数据,每项含 `headers` 和 `rows` |
| `analysis` | `string` | 否 | 诊断结论文本 |

## 顶层禁止字段(历史遗留)

以下字段在迁移自 my-skills 时必须改写:

| 禁止字段 | 替代字段 |
|---------|---------|
| `summary` | `summary_fields` |
| `time_range` | `summary_fields`(label=time_range) |
| `total_logs` | `log_count` |
| `error_breakdown` | `table_data` 或 `analysis` |
| `root_cause` | `analysis` |

## 内容要求

- `log_count > 0` 时,必须至少提供 `summary_fields`/`call_chain`/`table_data`/`analysis` 之一。
- `log_count = 0` 且无内容字段时,卡片渲染"无匹配日志"。

## 校验返回结构

`lib/feishu_card_schema.py` 的 `validate()` 返回:

```json
{
  "valid": true,
  "errors": [],
  "normalized_data": {
    "summary_fields": [...],
    "log_count": 10
  }
}
```

校验失败时 `valid=false`,`errors` 列出所有错误(支持多错误累积)。

## 示例

### 合规卡片 data

```json
{
  "log_count": 2,
  "summary_fields": [
    {"label": "查询对象", "value": "orderId=20161002000002677537"},
    {"label": "环境", "value": "生产 logsvr-prod"},
    {"label": "命中日志", "value": "2 笔"}
  ],
  "call_chain": [
    {
      "timestamp": "2026-07-20 16:48:14",
      "serviceName": "order",
      "level": "WARN",
      "traceId": "20f1224f851f4050b50d49a1f5d3eb31",
      "message": "客户调额后可用额度不足"
    }
  ],
  "analysis": "订单 20161002000002677537 因客户可用额度不足触发调额失败,建议引导客户提额或更换支付方式。"
}
```

### CLS 原生字段(直接透传)

`call_chain` 中的 item 可直接使用 CLS API 返回的原始字段(`timestamp`/`serviceName`/`level`/`traceId`/`message`),无需额外转换。

### 无结果卡片

```json
{
  "log_count": 0
}
```

渲染为黄色卡片,标题"⚠️ 未查询到相关日志"。

## 校验工具用法

```text
mcp__logskills_log__validate_card_schema(data={...})
```

返回 `{valid, errors, normalized_data}`,可用于在 `send_feishu_card` 前预检 data 是否合规。
