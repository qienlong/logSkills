# 高效查询工作流(当前版)

## 何时读取

当查询耗时过长、CLS 页面状态异常、或需要说明为什么必须使用 MCP 工具而非手动浏览器操作时读取。

## 当前快速路径(MCP 直连)

1. 用 module reference 确认业务域和日志关键词。
2. 调用 `mcp__logskills_log__query` 工具,传入 `query`/`env`/`method=auto`/`fields=...`。
3. 工具优先走 CLS 内部 HTTP API,返回结构化日志数组 + 完整性字段。
4. 如 API 失败,工具返回 `cls_url` 供 WorkBuddy 浏览器 fallback。
5. 仅当 API 和 WorkBuddy 都不可用时,考虑 `method=local-chrome` 备用路径。

示例(MCP 工具调用,推荐带 fields):

```text
mcp__logskills_log__query(
    query='serviceName:"order" AND message:"20161002000002677537"',
    env="prod",
    method="auto",
    api_limit=500,
    fields="timestamp,level,message,serviceName,traceId,TID,requestURI"
)
```

## `fields` 参数(2026-07-22 新增)

**作用**: 只返回指定的关键字段，去掉 `error_stack`/`stack_trace` 等大字段，避免单条日志因大堆栈(15-50KB)触发 tool response 截断。

**推荐值**:
- 健康检查/统计: `"timestamp,level,message,serviceName,traceId,TID,requestURI"`
- 需要看错误堆栈时(流程追踪): 不传 `fields`，返回全量

**效果**: 单条日志从 1000+ 字符降至约 100 字符，`api_limit=30` 不再触发截断。

**实现**: 在 `cls_api.py` 的 `_parse_cls_logs` 之后过滤，CLS API 仍拉取全量用于完整性计数，只裁剪返回给 LLM 的数据。

## API 路径返回结构

```json
{
  "source": "api",
  "logs": [
    {
      "timestamp": "2026-07-20 16:48:14",
      "serviceName": "order",
      "level": "WARN",
      "traceId": "20f1224f851f4050b50d49a1f5d3eb31",
      "message": "客户调额后可用额度不足"
    }
  ],
  "loaded_count": 1,
  "log_count": 1,
  "is_complete": true,
  "has_more": false,
  "cls_url": "https://datasight-.../cls/search?...",
  "services": ["order"],
  "contracts": []
}
```

## 保留的经验结论

- Topic 和时间范围必须在查询中明确,避免 UI 状态漂移。`query` 工具会自动注入 `topic_id` 和 `time`。
- 测试环境默认查近 1 天,近 1 小时常返回 0。
- API 路径默认拉 500 条;`is_complete=false` 或 `has_more=true` 时需扩大 `api_limit` 或改用浏览器路径加载更多。
- 中文可进入 API `Query` 字段(内部 HTTP API 支持 UTF-8);但浏览器 fallback URL 的 `queryBase64` 仍需 ASCII 查询。
- 优先用 ASCII 标识符(orderId/traceId/contractNo)查询,再从返回的 message 全文中过滤中文。
- 多服务查询禁止用 OR 串联（CLS AND 优先级高于 OR 且不支持括号），必须逐个服务单独查询。

## Fallback 路径

### WorkBuddy 浏览器(`method=workbuddy`)

工具只返回 `cls_url`,不含 logs。需在 WorkBuddy 内置浏览器中打开 URL,手动加载更多并提取全文。适用于:

- API 返回 `api_failed`
- 需要浏览器交互式分析
- 需要加载超过 api_limit 的日志

### 本地 Chrome 备用(`method=local-chrome`)

MVP 阶段未实现完整本地 Chrome 自动化。工具返回 `cls_url` + 指引,需手动操作。完整实现(后续版本)将:

- 复用本地 Chrome 备用窗口
- 自动点击"加载更多"直到满足完整性要求
- 保存完整 `document.body.innerText` 到 output_path

只有切换到本地 Chrome 备用路径执行/提取时,统计模式才必须使用 `require_complete=true` 并按工具返回的拆分建议处理不完整数据。

## 完整性判定

| 场景 | is_complete | has_more | 处理 |
|------|------------|---------|------|
| API 成功,loaded < limit | true | false | 直接分析 |
| API 成功,loaded = limit | false | true | 扩大 api_limit 或改浏览器路径 |
| API 成功,loaded < total_count | false | true | 同上 |
| API 失败 | - | - | 用 cls_url 走 WorkBuddy |
