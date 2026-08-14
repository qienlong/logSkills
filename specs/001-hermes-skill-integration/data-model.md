# Data Model: Hermes Skill Integration

**Feature**: 001-hermes-skill-integration
**Date**: 2026-07-20

本文件定义集成项目的核心实体、字段、关系和状态转换。无数据库 schema,所有实体为文件系统产物或运行时内存对象。

---

## 实体 1: MCP Server (`logskills_log`)

**定义**: 单一 MCP Server 实例,通过 stdio 被 Hermes 启动,聚合 5 个原 Python 脚本的能力。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| name | string | ✅ | 固定 `logskills_log`,与 Hermes config.yaml 的 `mcp_servers.<name>` 对应 |
| command | string | ✅ | `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3` |
| args | string[] | ✅ | `[logSkills/server/logskills_log/server.py, --log-level, none]` |
| enabled | boolean | ✅ | `true` |
| transport | enum | ✅ | `stdio`(固定) |
| tools | Tool[] | ✅ | 5 个工具实例 |

**关系**:
- 1 Server : N Tools(1:5)
- 1 Server : 1 Hermes config.yaml 注册项

**验证规则**:
- `name` 必须唯一(不与 horae 现有 6 个 server 冲突)
- `command` 路径必须存在且可执行
- `args[0]` 必须指向 logSkills 内的 server.py(不得指向 my-skills)
- `tools` 数量必须 ≥ 5(FR-002)

---

## 实体 2: MCP Tool

**定义**: logskills_log Server 暴露的工具,每个对应原 my-skills 的一个 Python 脚本职责。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| name | string | ✅ | MCP 工具名(如 `query`、`send_feishu_card`、`validate_card_schema`、`validate_query_anchors`、`resolve_workspace`、`argus_session`) |
| full_name | string | ✅ | `mcp__logskills_log__<name>`,用于 SKILL.md allowed-tools |
| description | string | ✅ | MCP 工具描述,Hermes agent 用于路由 |
| parameters | Parameter[] | ✅ | 工具入参 |
| returns | string | ✅ | 返回值描述(JSON schema 或文本) |
| source_script | string | ✅ | 原 my-skills 脚本路径(只读参照,如 `my-skills/xh-smart/xh-log-lookup/scripts/cls_query.py`) |

**关系**:
- N Tools : 1 Server
- 1 Tool : N Parameters

**验证规则**:
- `full_name` 必须以 `mcp__logskills_log__` 开头
- `parameters` 中不得有 `Bash(python3 ...)` 形式的参数(宪法原则 II)

### 工具清单(基于 R-001 决策)

| full_name | 原 script | 行数 | 参数数(估) |
|---|---|---|---|
| `mcp__logskills_log__query` | cls_query.py | 762 | 8(env/query/method/api_limit/output/require_complete/use_local_chrome/close) |
| `mcp__logskills_log__send_feishu_card` | send_feishu_card.py | 1702 | 10(title/color/data/chat/source_query/resolve_chat/at_sender/quiet_success/debug_log_dir/window_minutes) |
| `mcp__logskills_log__validate_card_schema` | send_feishu_card.py(schema 部分) | ~300 | 1(data) |
| `mcp__logskills_log__validate_query_anchors` | validate_query_anchors.py | 376 | 3(all/summary/modules_dir) |
| `mcp__logskills_log__resolve_workspace` | resolve_workspace.py | 219 | 2(check/update) |
| `mcp__logskills_log__argus_session` | argus_session.py | 151 | 3(action/window_id/url) |

> 注:实际 6 个工具(比 FR-002 的 5 个多 1 个,因为 R-001 把 send_feishu_card 的 schema 校验拆成独立工具)。这是 research 阶段的细化决策,不违反宪法。

---

## 实体 3: Skill (SKILL.md)

**定义**: Hermes agent 的路由入口,每个 skill 含 frontmatter + 正文 5 章节。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| name | string | ✅ | skill 名(如 `xh-log-lookup`、`xh-sso-access`、`run-my-skills`) |
| description | string | ✅ | Hermes 用于路由的 skill 描述 |
| allowed-tools | string[] | ✅ | 允许调用的工具列表(只含 `mcp__logskills_log__*` + `read_file`/`grep`) |
| disable | boolean | ✅ | `false` |
| body_sections | Section[] | ✅ | 正文 5 章节:意图分类/业务路由/标准工作流/强制规则/References |
| references_dir | string | - | references 目录路径(run-my-skills 无) |

**关系**:
- 1 Skill : N AllowedTools
- 1 Skill : 0..1 ReferencesDir

**验证规则**:
- `allowed-tools` 中不得出现 `Bash(python3 ...)`(宪法原则 II,SC-003)
- `body_sections` 必须包含全部 5 个核心章节(FR-008)
- `name` 不得与 my-skills 的 skill 重名(避免 Hermes 扫描冲突)

---

## 实体 4: Module Reference

**定义**: 业务模块的日志查询知识库,每个对应一组业务项目。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| name | string | ✅ | 模块文件名(如 `loan-core.md`) |
| business_domain | string | ✅ | 业务域(loan-core/channel-access/traffic-product/order-account/ops-backend/gateway-guide) |
| covered_projects | string[] | ✅ | 覆盖的项目列表(如 `["H5LoanProject"]`) |
| entry_table | EntryRecord[] | ✅ | 流程追踪入口表,至少 5 条(SC-006) |
| service_mapping | ServiceMapping[] | ✅ | serviceName → 项目名映射 |

**关系**:
- 1 ModuleReference : N EntryRecords(≥5)
- 1 ModuleReference : N ServiceMappings

**验证规则**:
- `entry_table` 每条记录必须有 6 列:场景/方法入口/日志锚点/推荐查询/关键指标/说明(FR-006)
- `方法入口` 字段必须能在对应项目 controller 或 @Service 源码中找到匹配(SC-006)
- `covered_projects` 中的项目名必须与 `/Users/longxiaoqiang/IdeaProjects/<name>` 目录对应

### EntryRecord 字段(表格骨架,宪法原则 III)

| 列 | 类型 | 必填 | 说明 |
|---|---|---|---|
| 场景 | string | ✅ | 业务场景描述(如"借款首页加载失败") |
| 方法入口 | string | ✅ | `Controller#method` 或 `@Service#method`(RPC) |
| 日志锚点/关键词 | string | ✅ | 稳定日志前缀(如 `"借款首页加载完成"`) |
| 推荐查询 | string | ✅ | CLS 查询 SQL 模板 |
| 关键指标 | string | - | 成功率/耗时/异常码等 |
| 说明 | string | - | 补充说明 |

---

## 实体 5: Common Reference

**定义**: 跨模块复用的通用工具文档。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| name | string | ✅ | 文件名(如 `cls-api-query.md`) |
| topic | string | ✅ | 主题(CLS API/飞书卡片/SSO/工作区等) |
| applies_to | string[] | ✅ | 适用的 module 或 skill |

**清单**(8-10 个,从 my-skills 迁移并重写):

| name | topic | 迁移自 |
|---|---|---|
| cls-api-query.md | CLS HTTP API | my-skills common/cls-api-query.md |
| cls-topic-field-reference.md | CLS topic 字段 | my-skills common/cls-topic-field-reference.md |
| feishu-card-schema.md | 飞书卡片 schema | my-skills common/feishu-card-template.md(重命名) |
| query-anchor-validation.md | 锚点校验机制 | 新增(validate_query_anchors 工具的文档) |
| workspace-resolution.md | 工作区解析 | 新增(resolve_workspace 工具的文档) |
| update-target-branch.md | 分支更新 | my-skills common/update-target-branch.md |
| trace-dubbo-profile-filter.md | Dubbo 追踪 | my-skills common/trace-dubbo-profile-filter.md |
| efficient-query-pattern.md | 高效查询 | my-skills common/efficient-query-pattern-20260517.md |
| janus-argus-sso.md | JANUS/Argus SSO | my-skills xh-sso-access/references/janus-argus-sso.md |
| pmp-sso-login.md | PMP SSO | my-skills xh-sso-access/references/pmp-sso-login.md |

---

## 实体 6: Hermes Config Registration

**定义**: Hermes config.yaml 中 logskills_log 的注册项。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| mcp_servers.logskills_log.command | string | ✅ | hermes_venv/bin/python3 绝对路径 |
| mcp_servers.logskills_log.args | string[] | ✅ | [server.py 路径, --log-level, none] |
| mcp_servers.logskills_log.enabled | boolean | ✅ | true |

**验证规则**:
- 不得覆盖 horae 现有 6 个 server 注册项(FR-009)
- 追加前检测冲突:若 `mcp_servers.logskills_log` 已存在,提示用户而非静默覆盖(spec Edge Case)

---

## 状态转换

### logskills_log Server 生命周期

```text
[未注册] --implement--> [已注册到 config.yaml] --Hermes 启动--> [stdio 运行中] --工具调用--> [工具执行] --Hermes 关闭--> [已停止]
```

### Skill 触发流程

```text
[用户提问] --Hermes 路由--> [匹配 SKILL.md description] --加载--> [skill 就绪] --调用 MCP 工具--> [工具返回] --生成结论--> [发飞书卡片] --退出码 0--> [静默]
                                                                                                                            --退出码非 0--> [纯文本 fallback]
```

### Module Reference 入口校验状态

```text
[未校验] --validate_query_anchors 工具--> [校验中] --方法入口+serviceName+message 匹配--> [VALID]
                                                              --message 不匹配--> [STALE]
                                                              --方法不存在--> [MISSING]
```

---

## 关键不变量(Invariants)

1. **I-001**: `find logSkills -type f` 的结果中,任何文件的运行时 import 不得指向 my-skills 路径(开发期注释除外)
2. **I-002**: `git -C my-skills status --porcelain` 始终返回空(集成过程中 my-skills 不被修改)
3. **I-003**: 所有 SKILL.md 的 `allowed-tools` 中,`grep -c "Bash(python3"` 返回 0
4. **I-004**: `logskills_log` Server 不得 import `horae.services.*` 或 `horae.models.*`(边界约束)
5. **I-005**: 6 个 module reference 的 `entry_table` 各自 ≥ 5 条记录
6. **I-006**: 所有凭证(飞书/CLS/SSO)从 `~/.hermes/.env` 读取,不得硬编码或存储在 logSkills 仓库
