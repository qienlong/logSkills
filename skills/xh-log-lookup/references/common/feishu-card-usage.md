# 飞书卡片发送常见问题

## 1. chat_id 获取方式

| 场景 | 获取方法 |
|------|---------|
| 当前飞书私聊 | 从 Hermes 上下文获取(格式 ou_xxx) |
| 当前飞书群聊 | 从 Hermes 上下文获取(格式 oc_xxx) |
| 无法获取时 | 设置 resolve_chat=true 尝试从 source_query 反查 |
| 都失败 | 需配置 WORKBUDDY_HOME_CHANNEL_CHAT_ID 作为 fallback |

## 2. data schema 校验失败常见原因

| 错误信息 | 修复方法 |
|---------|---------|
| summary_fields[0] 必须含 label 和 value 字段 | 改为数组元素格式: `[{"label":"用户","value":"xxx"}]` |
| call_chain[0] 必须是 dict | 改为数组元素格式: `[{"timestamp":"...", "serviceName":"..."}]` |
| 缺少必填字段 | 确保 log_count/summary_fields/call_chain/analysis 都存在 |

## 3. 正确的 data 示例

> ⚠️ **call_chain 必须使用 CLS 原生字段名**：`timestamp`、`serviceName`、`level`、`message`。
> 不要使用 `method`/`service`/`error` 等别名，渲染器只认 CLS 原生 key。

```json
{
  "log_count": 1,
  "summary_fields": [
    {"label": "用户", "value": "20180108000018882260"},
    {"label": "渠道", "value": "SGSC_CODE"},
    {"label": "时间", "value": "2026-07-20 01:02:05"},
    {"label": "错误", "value": "用户设备信息组装失败"}
  ],
  "call_chain": [
    {
      "timestamp": "2026-07-20 01:02:05",
      "serviceName": "guide-order",
      "level": "ERROR",
      "message": "TmdServiceImpl.grantCredit() — IllegalStateException: 设备信息组装失败"
    }
  ],
  "analysis": "直接原因：设备信息组装失败。可能原因：字段缺失/格式不符/历史数据不完整"
}
```

## 4. 发送流程

```text
1. 组装 data
2. 调用 validate_card_schema(data) 校验
   - valid=true: 继续
   - valid=false: 修复 schema 后重试
3. 调用 send_feishu_card(title, color, data, chat=..., source_query=...)
   - exit_code=0: 成功,静默
   - exit_code!=0: 降级纯文本输出
```

## 5. 颜色选择规则

| color | 使用场景 |
|-------|---------|
| red | ERROR 级别错误、系统异常 |
| yellow | WARN 级别、无结果、会话失效、需要人工介入 |
| green | 正常成功、健康检查通过 |
| grey | 信息展示(可选) |