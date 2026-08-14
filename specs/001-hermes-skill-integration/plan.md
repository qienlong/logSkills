# Implementation Plan: Hermes Skill Integration

**Branch**: `001-hermes-skill-integration` | **Date**: 2026-07-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-hermes-skill-integration/spec.md`

## Summary

将 my-skills 中的 3 个 skill(xh-log-lookup / xh-sso-access / run-my-skills)集成到本地 Hermes gateway agent。核心改造:把 5 个 Python 脚本(cls_query.py 762 行、send_feishu_card.py 1702 行、validate_query_anchors.py 376 行、resolve_workspace.py 219 行、argus_session.py 151 行)合并改写为单一 `logskills_log` MCP Server,通过 stdio 被 Hermes 启动,复用 horae 的 hermes_venv。references 保留 modules/+common/ 骨架,内容按 6 个业务域(loan-core / channel-access / traffic-product / order-account / ops-backend / gateway-guide)重写,覆盖 14 个业务项目的 controller 层入口。my-skills 保持只读参照,所有产物落在 logSkills。

## Technical Context

**Language/Version**: Python 3.12(复用 `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3` → python3.12),宪法原则 IV 强制约束,不单独创建 venv。

**Primary Dependencies**:
- `mcp.server.fastmcp.FastMCP`(MCP Python SDK,与 horae 现有 6 个 server 同栈)
- `requests`(CLS HTTP API、飞书 OpenAPI 调用,已在 hermes_venv)
- `python-dotenv`(加载 `~/.hermes/.env`,已在 hermes_venv)
- `pyyaml`(config.yaml 读写,标准库外依赖,需确认 hermes_venv 是否已有)
- macOS 内置 `osascript`(AppleScript,仅 SSO 备用路径)

**Storage**: 无数据库。运行时状态为:
- CLS 查询结果:临时文件 `/tmp/cls_output_*.txt` + 内存 JSON
- 飞书卡片发送审计:`/private/tmp/xh-log-lookup-route/*.json`(调试日志)
- 工作区映射:logSkills 内 `config/workspace_roots.json`(由 resolve_workspace 工具维护)
- 业务项目源码:**只读**扫描 `/Users/longxiaoqiang/IdeaProjects/<project>` 下的 controller 层

**Testing**: pytest(已在 hermes_venv)。测试骨架从 my-skills 迁移 5 个文件,数据按新业务领域补全:
- `test_cls_query_level.py`(CLS 查询级别与完整性)
- `test_send_feishu_card_data_schema.py`(飞书卡片 schema 校验)
- `test_send_feishu_card_target.py`(飞书卡片发送目标反查)
- `test_debt_module.py` → 改造为 `test_order_account_module.py`(业务模块入口表)
- `test_hold_module.py` → 改造为 `test_loan_core_module.py`(业务模块入口表)

**Target Platform**: macOS(SSO skill 的 Chrome/AppleScript 备用路径需要;非 SSO skill 不依赖平台特性)。Python 3.12 解释器在 hermes_venv 中。

**Project Type**: 集成型 skill 包(skills + MCP Server + references + tests),不是独立 web 服务或库。产物被 Hermes agent 通过 SKILL.md frontmatter 和 MCP Server 注册项发现并调用。

**Performance Goals**:
- MCP Server 启动到就绪:< 3 秒(SC-004)
- 单次 CLS API 查询返回:< 10 秒(API 路径,500 条以内)
- 单次飞书卡片发送:< 5 秒(含反查 chat_id)
- smoke 测试全量执行:< 60 秒(SC-005)
- 单笔业务异常根因定位:< 5 分钟(SC-001,含用户交互)

**Constraints**:
- **宪法原则 I**:my-skills 只读,禁止写入/修改/删除(`git -C my-skills status --porcelain` 必须为空,SC-002)
- **宪法原则 II**:SKILL.md allowed-tools 不允许 `Bash(python3 ...)`(grep 出现次数为 0,SC-003)
- **宪法原则 III**:references 保留 modules/+common/ 分层和四类表格骨架,不沿用 apply/order/sign/benefit/loan/debt/repay/hold 8 个旧模块名
- **宪法原则 IV**:MCP Server 走 stdio,复用 hermes_venv,不新建 venv
- **宪法原则 V**:严格遵循 specify→plan→tasks→implement→analyze 工作流
- **边界约束**:不得直接调用 horae 内部 Python 模块(`horae.services.*`),只能通过 MCP 工具调用
- **边界约束**:不得写入 horae 数据库或文件系统,只读访问需显式约束
- **凭证约束**:飞书/CLS/SSO 凭证复用 `~/.hermes/.env`,不在 logSkills 存储密钥
- **规模约束**:5 个脚本共约 3150 行需改写;6 个 module reference 各至少 5 条入口记录(SC-006)

**Scale/Scope**:
- 3 个 skill(含 SKILL.md + 配套 references)
- 1 个 MCP Server(暴露 5 个工具)
- 6 个 module reference 文件
- 8-10 个 common reference 文件(从 my-skills 迁移并重写)
- 5 个测试骨架文件(迁移并补全数据)
- 1 个 Hermes config.yaml 追加项
- 服务对象:5-10 名后端工程师
- 业务项目覆盖:14 个(controller 层扫描)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

宪法版本: logSkills Constitution v1.0.0(2026-07-20 批准)。以下逐条核对:

### Gate I: my-skills 只读参照 ✅ PASS

- **约束**:禁止向 my-skills 写入、修改、删除;禁止把 my-skills 注册为 Hermes skills 扫描路径;借鉴结构骨架必须复制到 logSkills 后再改写。
- **本 plan 合规性**:所有产物路径均在 `/Users/longxiaoqiang/PycharmProjects/logSkills` 下。implement 阶段只读扫描 my-skills 的 SKILL.md、scripts、references 作为参照,不写入。
- **验证方式**:`git -C /Users/longxiaoqiang/PycharmProjects/my-skills status --porcelain` 必须返回空(SC-002)。
- **风险**:无。

### Gate II: MCP 直连优先 ✅ PASS

- **约束**:Python 脚本必须改写为 MCP Server 工具;SKILL.md allowed-tools 只允许 MCP 工具名 + 必要内置工具,不允许 `Bash(python3 ...)`。
- **本 plan 合规性**:FR-001/FR-002 定义单一 `logskills_log` MCP Server 暴露 5 个工具;FR-004 强制 allowed-tools 只含 `mcp__logskills_log__*` + `read_file`/`grep`。
- **验证方式**:`grep -c "Bash(python3" specs/*/SKILL.md` 返回 0(SC-003);smoke 测试扫描合规性(FR-010)。
- **风险**:send_feishu_card.py 1702 行,改写为 MCP 工具时需拆分内部职责(反查/发送/schema 校验),否则单个工具过于臃肿。在 research.md 中评估拆分粒度。

### Gate III: References 骨架复用 ✅ PASS

- **约束**:保留 modules/+common/ 分层和四类表格骨架(流程追踪入口、查询锚点、意图分类、业务路由);不沿用 apply/order/sign/benefit/loan/debt/repay/hold 8 个模块名。
- **本 plan 合规性**:FR-005 定义 6 个新 module(loan-core/channel-access/traffic-product/order-account/ops-backend/gateway-guide);FR-006 强制保留 `场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明` 表格骨架;FR-008 强制 SKILL.md 保留五个核心章节。
- **验证方式**:6 个 module 文件各至少 5 条入口记录(SC-006);每个入口的 `方法入口` 字段能在对应项目 controller 源码中找到匹配。
- **风险**:channel/lanaya/cif 三个项目无 HTTP controller(FR-017),需在 implement 阶段判断是否为 RPC 服务(Dubbo @Service)或纯数据层。research.md 中记录判定策略。

### Gate IV: stdio 与 hermes_venv 复用 ✅ PASS

- **约束**:MCP Server 走 stdio 协议;Python 解释器复用 hermes_venv/bin/python3;依赖包必须装在 hermes_venv;config.yaml 的 command 指向 hermes_venv。
- **本 plan 合规性**:FR-001 强制 stdio + hermes_venv;FR-009 定义 config.yaml 注册项格式 `command: hermes_venv/bin/python3, args: [logSkills/.../logskills_log_server.py]`。
- **验证方式**:Hermes 启动后 `logskills_log` 5 个工具全部可调用,首次响应 < 3 秒(SC-004)。
- **风险**:hermes_venv 可能缺 `pyyaml`(config.yaml 读写需要)。Phase 0 research 任务 R-003 确认依赖清单。

### Gate V: Spec-Kit 工作流强制 ✅ PASS

- **约束**:specify → plan → tasks → implement → analyze;每个 feature 必须先有 spec.md;plan.md 必须含 Technical Context/Constitution Check/Project Structure;tasks.md 按 user story 组织;implement 后必须运行 speckit-analyze。
- **本 plan 合规性**:spec.md 已完成并通过质量校验;本 plan.md 正在生成,含三个必需章节;后续将走 speckit-tasks → speckit-implement → speckit-analyze。
- **验证方式**:speckit-analyze 跨产出物一致性校验通过。
- **风险**:无。

### Re-check 触发条件

Phase 1 设计完成后,如果出现以下情况需要重新核对宪法:
- data-model.md 或 contracts/ 引入新的实体或接口,可能违反边界约束(如直接调用 horae 内部模块)
- research.md 决策与宪法原则冲突(如决定保留 `Bash(python3 ...)` 作为过渡)
- 发现宪法与实际需求冲突 → 必须先修宪法再继续(宪法 Governance 节)

## Project Structure

### Documentation (this feature)

```text
specs/001-hermes-skill-integration/
├── spec.md              # ✅ 已完成 (/speckit-specify)
├── plan.md              # ✅ 本文件 (/speckit-plan)
├── research.md          # Phase 0 输出 (/speckit-plan)
├── data-model.md        # Phase 1 输出 (/speckit-plan)
├── quickstart.md        # Phase 1 输出 (/speckit-plan)
├── contracts/           # Phase 1 输出 (/speckit-plan)
│   ├── mcp-tools.md     # logskills_log 5 个工具签名
│   └── skill-frontmatter.md  # 3 个 SKILL.md frontmatter 契约
├── checklists/
│   └── requirements.md  # ✅ 已完成 (spec 质量校验)
└── tasks.md             # Phase 2 输出 (/speckit-tasks,本命令不创建)
```

### Source Code (repository root)

```text
logSkills/
├── .specify/                        # ✅ 已存在(spec-kit 配置 + memory/constitution.md)
├── .claude/                         # ✅ 已存在(clude skills 配置)
├── specs/
│   └── 001-hermes-skill-integration/  # ✅ 本 feature 产出目录
├── skills/                          # 🆕 集成产物:3 个 skill
│   ├── xh-log-lookup/
│   │   ├── SKILL.md                 # 主控 skill(日志查询)
│   │   └── references/
│   │       ├── modules/             # 6 个业务模块
│   │       │   ├── loan-core.md
│   │       │   ├── channel-access.md
│   │       │   ├── traffic-product.md
│   │       │   ├── order-account.md
│   │       │   ├── ops-backend.md
│   │       │   └── gateway-guide.md
│   │       └── common/              # 8-10 个通用工具文档
│   │           ├── cls-api-query.md
│   │           ├── cls-topic-field-reference.md
│   │           ├── feishu-card-schema.md
│   │           ├── query-anchor-validation.md
│   │           ├── workspace-resolution.md
│   │           ├── update-target-branch.md
│   │           ├── trace-dubbo-profile-filter.md
│   │           └── efficient-query-pattern.md
│   ├── xh-sso-access/
│   │   ├── SKILL.md                 # SSO skill
│   │   └── references/
│   │       ├── janus-argus-sso.md
│   │       ├── pmp-sso-login.md
│   │       └── applescript-cookie-extraction.md
│   └── run-my-skills/
│       └── SKILL.md                 # smoke 测试 skill(无 references)
├── server/                          # 🆕 MCP Server 产物
│   └── logskills_log/
│       ├── __init__.py
│       ├── server.py                # FastMCP 入口(stdio)
│       ├── tools/                   # 5 个工具实现
│       │   ├── cls_query.py         # 改写自 my-skills cls_query.py(762→重构)
│       │   ├── send_feishu_card.py  # 改写自 my-skills send_feishu_card.py(1702→拆分)
│       │   ├── validate_query_anchors.py  # 改写自 my-skills(376→重构)
│       │   ├── resolve_workspace.py # 改写自 my-skills(219→重构)
│       │   └── argus_session.py      # 改写自 my-skills(151→重构)
│       ├── lib/                     # 共享内部库(非 MCP 工具)
│       │   ├── cls_api.py           # CLS HTTP API 客户端
│       │   ├── feishu_client.py     # 飞书 OpenAPI 客户端
│       │   ├── feishu_card_schema.py  # 卡片 schema 校验
│       │   └── chat_resolver.py     # chat_id 反查逻辑
│       └── config/
│           └── workspace_roots.json  # 工作区根目录配置
├── scripts/                         # 🆕 一次性/调试脚本(不进 SKILL.md allowed-tools)
│   └── scan_controllers.py          # implement 阶段扫描 14 个项目 controller
├── tests/                           # 🆕 测试骨架(从 my-skills 迁移)
│   ├── conftest.py                  # pytest fixtures(hermes_venv python3)
│   ├── unit/
│   │   ├── test_cls_query_level.py
│   │   ├── test_send_feishu_card_data_schema.py
│   │   └── test_send_feishu_card_target.py
│   └── module/
│       ├── test_loan_core_module.py  # 改写自 test_hold_module.py
│       └── test_order_account_module.py  # 改写自 test_debt_module.py
├── config/                          # 🆕 集成配置
│   └── hermes-mcp-registration.yaml  # 追加到 ~/.hermes/config.yaml 的片段
└── README.md                        # 🆕 运行时开发指引(宪法 Governance 节要求)
```

**Structure Decision**:

采用 **单仓库 + 分层目录** 结构(非 monorepo),与 horae 的 `hermes_mcp/` 平级模式对齐:

1. `skills/` — 3 个 skill 目录,每个含 SKILL.md + references,与 my-skills 的 `xh-smart/` 子目录结构对齐,便于 Hermes 按现有 skills 扫描机制发现
2. `server/logskills_log/` — MCP Server 产物,与 horae 的 `hermes_mcp/db_server.py` 同模式(FastMCP + stdio + .env),`tools/` 子目录按原脚本 1:1 拆分,`lib/` 放共享内部逻辑(非 MCP 工具)
3. `scripts/` — 一次性脚本(如 controller 扫描器),宪法原则 II 允许临时脚本存在但不进 allowed-tools
4. `tests/` — 测试骨架,`unit/` 测 MCP 工具内部逻辑,`module/` 测业务模块入口表
5. `config/` — Hermes 配置追加片段(不直接覆盖 ~/.hermes/config.yaml,只提供片段供用户合并)
6. `README.md` — 宪法 Governance 节要求的运行时开发指引

**未选用的结构**:
- ❌ monorepo(packages/skills + packages/server):过度工程化,5-10 人小团队不需要
- ❌ 把 MCP Server 放在 `skills/xh-log-lookup/server/`:违反单一 server 聚合 5 个工具的设计,且 SSO 工具不属于 log-lookup skill
- ❌ 把 references 放在 `server/` 下:references 是 skill 的业务知识库,不是 server 的实现资源

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

无宪法违反项,本表为空。所有 5 条宪法原则均在 Constitution Check 中通过 PASS。
