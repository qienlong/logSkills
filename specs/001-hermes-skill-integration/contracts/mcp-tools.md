# MCP Tool Contracts: logskills_log

**Feature**: 001-hermes-skill-integration
**Date**: 2026-07-20

本文件定义 `logskills_log` MCP Server 暴露的 6 个工具的输入/输出契约。工具名前缀 `mcp__logskills_log__` 是 Hermes 的 MCP 工具命名约定。

> 注:原 spec FR-002 要求 5 个工具,Phase 0 research R-001 把 send_feishu_card 的 schema 校验拆成独立工具 `validate_card_schema`,实际为 6 个工具。这是 research 阶段的细化,不违反宪法原则 II(仍然都是 MCP 工具,无 `Bash(python3 ...)`)。

---

## Tool 1: `mcp__logskills_log__query`

**用途**: 查询 CLS(腾讯云日志服务)日志,支持 API 优先 + 浏览器 fallback + 本地 Chrome 备用三路径。

**参数**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| env | enum | ❌ | `prod` | 环境,`prod` 或 `test` |
| query | string | ✅ | - | CLS 查询 SQL,如 `serviceName:"order" AND message:"20161002000002677537"` |
| method | enum | ❌ | `auto` | 查询方法:`auto`/`api`/`workbuddy`/`local-chrome` |
| api_limit | integer | ❌ | `500` | API 路径最大拉取条数 |
| output | string | ❌ | `/tmp/cls_output_<timestamp>.txt` | 输出文件路径 |
| require_complete | boolean | ❌ | `false` | 强制完整数据(仅 local-chrome 路径有效) |
| use_local_chrome | boolean | ❌ | `false` | 启用本地 Chrome 备用路径 |
| close | boolean | ❌ | `false` | 关闭本地 Chrome 备用窗口(独立调用) |

**返回**: JSON

```json
{
  "source": "api" | "workbuddy" | "local-chrome",
  "logs": [{"timestamp": "...", "serviceName": "...", "level": "...", "message": "...", "traceId": "..."}],
  "output_path": "/tmp/cls_output_xxx.txt",
  "loaded_count": 123,
  "log_count": 456,
  "is_complete": false,
  "has_more": true,
  "fallback_method": "workbuddy",
  "cls_url": "https://datasight-.../cls/search?...",
  "services": ["order", "h5-loan"],
  "contracts": ["CK123", "CS456"]
}
```

**错误码**:
- `INCOMPLETE_DATA`: require_complete=true 但无法完整加载,返回 `suggested_actions`
- `api_failed`: CLS API 不可用,降级到 fallback_method
- `invalid_query`: 查询语法错误

**原脚本**: `my-skills/xh-smart/xh-log-lookup/scripts/cls_query.py`(762 行,只读参照)

---

## Tool 2: `mcp__logskills_log__send_feishu_card`

**用途**: 发送飞书卡片到指定会话,支持 chat_id 反查和多种发送目标策略。

**参数**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| title | string | ✅ | - | 卡片标题 |
| color | enum | ✅ | - | 卡片颜色:`blue`/`green`/`yellow`/`red`/`grey` |
| data | object | ✅ | - | 卡片数据,符合 feishu_card_schema(见 Tool 3) |
| chat | string | ❌ | - | 显式指定 chat_id(优先级最高) |
| source_query | string | ❌ | - | 用户原始问题,用于反查 chat_id |
| resolve_chat | boolean | ❌ | `false` | 启用 chat_id 反查 |
| at_sender | boolean | ❌ | `false` | @ 提问者(群聊) |
| quiet_success | boolean | ❌ | `false` | 成功时 stdout 为空 |
| debug_log_dir | string | ❌ | `/private/tmp/xh-log-lookup-route` | 审计日志目录 |
| window_minutes | integer | ❌ | `15` | 反查时间窗口(分钟) |

**返回**: JSON

```json
{
  "status": "sent" | "unresolved" | "failed",
  "message_id": "om_xxxxx",
  "chat_id": "oc_xxxxx",
  "exit_code": 0
}
```

**退出码语义**(宪法原则 II 要求的护栏):
- `exit_code=0` → 卡片已发送,调用方应静默或只输出"已发送飞书卡片。"
- `exit_code!=0` → 调用方应输出纯文本 fallback,说明失败原因

**原脚本**: `my-skills/xh-smart/xh-log-lookup/scripts/send_feishu_card.py`(1702 行,只读参照)

---

## Tool 3: `mcp__logskills_log__validate_card_schema`

**用途**: 独立校验飞书卡片 data schema,不发送。供 smoke 测试和开发期调试使用。

**参数**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| data | object | ✅ | - | 待校验的卡片数据 |

**返回**: JSON

```json
{
  "valid": true | false,
  "errors": ["顶层字段 summary 不允许,请用 summary_fields", "log_count 必须是整数"],
  "normalized_data": {...}
}
```

**schema 规则**(从 my-skills SKILL.md 的 send_feishu_card.py --data schema 强制契约迁移):
- 顶层只允许:`summary_fields`、`call_chain`、`log_count`、`table_data`、`analysis`
- 禁止:`summary`、`time_range`、`total_logs`、`error_breakdown`、`root_cause`
- `summary_fields`=`[{label, value}]`
- `call_chain`=非空日志对象列表
- `log_count`=`>=0` 整数
- `table_data`=`[{headers: list, rows: list[list]}]`
- `analysis`=字符串
- `log_count > 0` 时至少提供 `summary_fields`/`call_chain`/`table_data`/`analysis` 之一

**原脚本**: `my-skills/xh-smart/xh-log-lookup/scripts/send_feishu_card.py`(schema 校验部分,约 300 行)

---

## Tool 4: `mcp__logskills_log__validate_query_anchors`

**用途**: 校验 module reference 的流程追踪入口表中,方法入口/serviceName/日志锚点是否仍与当前代码匹配。

**参数**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| all | boolean | ❌ | `true` | 校验所有 module |
| summary | boolean | ❌ | `false` | 只输出汇总,不输出每条详情 |
| modules_dir | string | ❌ | `logSkills/skills/xh-log-lookup/references/modules` | module 目录路径 |

**返回**: JSON

```json
{
  "total": 30,
  "valid": 22,
  "stale": 5,
  "missing": 3,
  "results": [
    {
      "module": "loan-core",
      "scene": "借款首页加载失败",
      "method_entry": "LoanController#loadHomePage",
      "service_name": "h5-loan",
      "status": "VALID" | "STALE" | "MISSING",
      "message": "固定日志前缀 \"借款首页加载完成\" 仍匹配" | "message 不匹配,建议改用 ..."
    }
  ]
}
```

**状态定义**:
- `VALID`: 方法入口存在 + serviceName 匹配 + 固定 message 片段仍命中
- `STALE`: 方法存在但 message 不匹配(代码已改)
- `MISSING`: 方法不存在、源码缺失或服务不匹配

**原脚本**: `my-skills/xh-smart/xh-log-lookup/scripts/validate_query_anchors.py`(376 行,只读参照)

---

## Tool 5: `mcp__logskills_log__resolve_workspace`

**用途**: 解析业务项目本地仓库路径,维护 serviceName → 项目名 → 仓库路径映射表。

**参数**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| check | boolean | ❌ | `false` | 只检查映射表是否有效,不更新 |
| update | boolean | ❌ | `false` | 扫描 XH_WORKSPACE_ROOTS 更新映射表 |

**返回**: JSON

```json
{
  "workspace_roots": ["/Users/longxiaoqiang/IdeaProjects"],
  "mappings": [
    {"service_name": "h5-loan", "project": "H5LoanProject", "repo_path": "/Users/longxiaoqiang/IdeaProjects/H5LoanProject", "valid": true},
    {"service_name": "order", "project": "order", "repo_path": "/Users/longxiaoqiang/IdeaProjects/order", "valid": true}
  ],
  "invalid_count": 0,
  "updated_at": "2026-07-20T14:00:00"
}
```

**配置文件**: `logSkills/server/logskills_log/config/workspace_roots.json`

**环境变量**:
- `XH_WORKSPACE_ROOTS`: 工作区根目录,`:` 分隔多个(如 `/Users/longxiaoqiang/IdeaProjects`)

**原脚本**: `my-skills/xh-smart/xh-log-lookup/scripts/resolve_workspace.py`(219 行,只读参照)

---

## Tool 6: `mcp__logskills_log__argus_session`

**用途**: 管理 Argus/CLS 的 SSO 会话(本地 Chrome 专用窗口、cookie 验证、cookie 提取)。

**参数**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| action | enum | ✅ | - | `ensure-window`/`verify-cookie`/`extract-cookie` |
| window_id | string | ❌ | - | Chrome 窗口 ID(ensure-window 返回,其他 action 需要) |
| url | string | ❌ | `https://argus.xhdev.xyz/favicon.ico` | ensure-window 导航目标 |

**返回**: JSON

```json
// ensure-window
{"window_id": "12345", "url": "https://argus.xhdev.xyz/favicon.ico"}

// verify-cookie
{"has_argus_token": true, "cookie_expires_at": "2026-07-21T00:00:00"}

// extract-cookie
{"argus_token": "eyJhbG...", "source": "xhr"}
```

**平台约束**: 仅 macOS(宪法原则 IV,AppleScript 依赖)

**原脚本**: `my-skills/xh-smart/xh-sso-access/tools/argus_session.py`(151 行,只读参照)

---

## 通用约定

### 错误返回格式

所有工具错误返回统一格式:

```json
{
  "error": "ERROR_CODE",
  "message": "人类可读错误描述",
  "suggested_actions": ["建议1", "建议2"]
}
```

### 日志输出

- 业务日志 → stderr(写入 `~/.hermes/logs/mcp-stderr.log`)
- 工具返回 → stdout(MCP 协议)
- 审计日志 → `debug_log_dir` 指定的文件系统路径

### 凭证读取

所有工具从 `~/.hermes/.env` 读取凭证,不在代码中硬编码:

| 凭证 | 环境变量 | 用途 |
|---|---|---|
| `FEISHU_APP_ID` | 飞书应用 ID | send_feishu_card |
| `FEISHU_APP_SECRET` | 飞书应用密钥 | send_feishu_card |
| `FEISHU_BOT_USER_ID` | 飞书机器人 user_id | send_feishu_card |
| `WORKBUDDY_HOME_CHANNEL_CHAT_ID` | 默认私聊 chat_id | send_feishu_card fallback |
| `CLS_TOPIC_ID_PROD` | 生产 CLS topic | query |
| `CLS_TOPIC_ID_TEST` | 测试 CLS topic | query |
| `XH_WORKSPACE_ROOTS` | 工作区根目录 | resolve_workspace |
