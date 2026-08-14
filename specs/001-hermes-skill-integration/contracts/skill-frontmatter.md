# Skill Frontmatter Contracts: 3 SKILL.md

**Feature**: 001-hermes-skill-integration
**Date**: 2026-07-20

本文件定义 3 个 SKILL.md 的 frontmatter 契约和正文章节约束。宪法原则 II 要求 `allowed-tools` 只含 MCP 工具名 + 必要内置工具,宪法原则 III 要求正文保留 5 个核心章节。

---

## Skill 1: `xh-log-lookup`

**定位**: 日志查询主控 skill,处理生产/测试环境 CLS 日志查询、业务异常排查、根因分析。

### Frontmatter 契约

```yaml
---
name: xh-log-lookup
description: 当用户需要查询生产或测试环境 CLS 日志、定位借款/下单/签约/权益/Hold单/放款/还款等问题,或需要 traceId/orderId/contractNo/mobile/idNo 排查时使用。
allowed-tools:
  - mcp__logskills_log__query
  - mcp__logskills_log__send_feishu_card
  - mcp__logskills_log__validate_card_schema
  - mcp__logskills_log__validate_query_anchors
  - mcp__logskills_log__resolve_workspace
  - read_file
  - grep
disable: false
---
```

**约束**:
- `allowed-tools` 不得含 `Bash(python3 ...)`(SC-003)
- `allowed-tools` 不得含 `lark-cli`(原 my-skills 用 lark-cli 搜消息,logSkills 内化到 send_feishu_card 工具)
- `description` 必须覆盖 6 个业务域的关键词(借款/下单/签约/权益/Hold/放款/还款),Hermes agent 用于路由

### 正文 5 章节(宪法原则 III 强制)

| 章节 | 内容要求 | 改写自 |
|---|---|---|
| 意图分类 | 数据统计/流程追踪/健康检查/SSO 4 类,每类含识别特征和查询策略 | my-skills SKILL.md「意图分类」表 |
| 业务路由 | 6 个业务域的关键词→module 映射表,优先级:标识符→业务链路→服务健康→服务别名 | my-skills SKILL.md「业务路由」表(重写关键词) |
| 标准工作流 | 6 步流程:提取意图→组装SQL→判断统计模式→执行查询→0命中排查→发飞书卡片 | my-skills SKILL.md「标准工作流」(重写业务关键词) |
| 强制规则 | 触发前提/数据统计约束/SQL条件下沉/锚点校验/无结果排查/API优先级/结论输出/来源识别 | my-skills SKILL.md「强制规则」(保留骨架,重写服务映射表) |
| References | 6 个 module + 8-10 个 common 文档的索引 | my-skills SKILL.md「References」(重写文件名) |

### 关键改造点(相对 my-skills)

1. **服务映射表重写**:从 14 行(order/protocol/h5-loan/cif/account/...)改为按 6 个业务域分组,每域列出对应 serviceName
2. **业务路由关键词重写**:`签约/绑卡` → `loan-core` 域的关键词;`下单/订单` → `order-account` 域;不再沿用 apply/order/sign/benefit/loan/debt/repay/hold 8 个旧模块名
3. **工具调用替换**:所有 `Bash(python3 ${WORKBUDDY_SKILL_DIR}/scripts/cls_query.py *)` → `mcp__logskills_log__query`
4. **lark-cli 移除**:原 `Bash(LARK_CLI_NO_PROXY=1 lark-cli im +messages-search *)` 等能力内化到 `send_feishu_card` 工具的 `resolve_chat` 逻辑

---

## Skill 2: `xh-sso-access`

**定位**: 内部 Web 应用 SSO 会话管理 skill,处理 Argus/JANUS/PMP 登录和 cookie 维护。

### Frontmatter 契约

```yaml
---
name: xh-sso-access
description: 内部 Web 应用 SSO 会话处理。当 Argus、JANUS、PMP、boss-mgr、droolsCms 或内部页面需要登录/会话恢复/本地 Chrome cookie 验证/飞书扫码 fallback 时使用。
metadata:
  hermes:
    version: 2.0.0
    platforms: [macos]
    tags: [sso, argus, janus, pmp, local-chrome, cookie]
allowed-tools:
  - mcp__logskills_log__argus_session
  - read_file
  - grep
disable: false
---
```

**约束**:
- `platforms: [macos]`:SSO skill 依赖 AppleScript,仅 macOS(宪法原则 IV)
- `allowed-tools` 只有 1 个 MCP 工具 `argus_session` + 2 个内置工具
- 不得含 `Bash(python3 ...)` 或 `Bash(osascript ...)`

### 正文 5 章节

| 章节 | 内容要求 |
|---|---|
| 意图分类 | SSO 平台识别:JANUS(飞书扫码)/PMP(RSA 密码)两类 |
| 业务路由 | 应用域名→SSO 平台映射(Argus→JANUS,boss-mgr/droolsCms→PMP) |
| 标准工作流 | 确认域名→ensure-window→verify-cookie→(失效)扫码/登录→回到原流程 |
| 强制规则 | 禁止云端 browser_navigate 访问内部 SSO;禁止操作 active tab;cookie 不注入云端浏览器 |
| References | janus-argus-sso.md / pmp-sso-login.md / applescript-cookie-extraction.md |

### 关键改造点

1. **工具调用替换**:`Bash(python3 .../argus_session.py ensure-window)` → `mcp__logskills_log__argus_session(action="ensure-window")`
2. **AppleScript 调用内化**:原 `Bash(osascript ...)` 的 AppleScript 调用内化到 `argus_session` 工具实现,不在 SKILL.md 暴露
3. **路径修复**:原 `argus_session.py` 路径 `/Users/user/.hermes/skills/xh-smart/xh-sso-access/tools/argus_session.py` 是示例路径,实际通过 MCP 工具调用,不在 SKILL.md 硬编码路径

---

## Skill 3: `run-my-skills`

**定位**: smoke 测试 skill,扫描 logSkills 产物并验证集成健康度。

### Frontmatter 契约

```yaml
---
name: run-my-skills
description: Smoke 测试。扫描 logSkills 自己的 scripts/ 和 tools/ 目录,验证 3 个 skill 的发现状态、5 个 MCP 工具的调用状态、allowed-tools 合规性。
allowed-tools:
  - mcp__logskills_log__validate_query_anchors
  - mcp__logskills_log__validate_card_schema
  - mcp__logskills_log__resolve_workspace
  - read_file
  - grep
  - glob
disable: false
---
```

**约束**:
- `allowed-tools` 不得含 `Bash(python3 ...)`(原 my-skills 的 run-my-skills 可能用 Bash 扫描,logSkills 改用 `glob` + `grep` 内置工具)
- 不需要 `query`/`send_feishu_card`/`argus_session` 工具(smoke 测试不查真实日志、不发真卡片、不走 SSO)

### 正文 5 章节

| 章节 | 内容要求 |
|---|---|
| 意图分类 | 单一意图:smoke 测试(无业务路由) |
| 业务路由 | 无(单意图 skill) |
| 标准工作流 | 4 步:扫描 skills 目录→校验 frontmatter→调用 MCP 工具 ping→输出健康度报告 |
| 强制规则 | 扫描范围限定 logSkills/scripts 和 logSkills/tools(不扫 my-skills);超时 60 秒;失败工具标记 FAIL |
| References | 无(单文件 skill) |

### 关键改造点

1. **扫描目录替换**:原 my-skills 的 run-my-skills 扫描 `my-skills/scripts` 和 `my-skills/tools`,改为扫描 `logSkills/scripts` 和 `logSkills/server/logskills_log/tools`
2. **合规性检查新增**:扫描每个 SKILL.md 的 allowed-tools,若含 `Bash(python3` 标记为「违反宪法原则 II」
3. **MCP 工具健康检查**:调用 `validate_query_anchors(check=true)` / `validate_card_schema(data={})` / `resolve_workspace(check=true)` 验证 3 个工具可用(不调 query/send_feishu_card/argus_session 避免副作用)

---

## 通用 frontmatter 约束

### 强制字段

所有 3 个 SKILL.md 必须包含:
- `name`: skill 名,与目录名一致
- `description`: Hermes 路由用描述,覆盖关键业务词
- `allowed-tools`: 工具列表,只含 `mcp__logskills_log__*` + 内置工具
- `disable`: `false`

### 可选字段

- `metadata.hermes.version`: Hermes 版本(仅 xh-sso-access 需要,因 platforms 约束)
- `metadata.hermes.platforms`: 平台约束(仅 xh-sso-access 需要 `[macos]`)
- `metadata.hermes.tags`: 标签(可选)

### 禁止字段

- `Bash(python3 ...)`: 宪法原则 II 禁止
- `Bash(osascript ...)`: 内化到 MCP 工具
- `Bash(lark-cli ...)`: 内化到 send_feishu_card
- 硬编码路径(如 `/Users/user/.hermes/skills/...`):用相对路径或 MCP 工具调用

---

## allowed-tools 合规性校验规则

smoke 测试 skill (run-my-skills) 扫描时,对每个 SKILL.md 的 allowed-tools 执行:

```text
for each entry in allowed-tools:
  if entry starts with "Bash(":
    if entry contains "python3" or "osascript" or "lark-cli":
      mark as "违反宪法原则 II"
      record line number
  elif entry starts with "mcp__":
    validate format "mcp__<server>__<tool>"
  elif entry in ["read_file", "grep", "glob", "write_file", "edit_file"]:
    pass  # 允许的内置工具
  else:
    mark as "未知工具"
```

**通过条件**:0 个「违反宪法原则 II」标记(SC-003)
