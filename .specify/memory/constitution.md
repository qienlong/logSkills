<!--
Sync Impact Report
==================
Version change: (none) → 1.0.0
Project: logSkills (initial ratification)

Modified principles:
  - [PROJECT_NAME] → logSkills
  - [PRINCIPLE_1_NAME] → I. my-skills 只读参照
  - [PRINCIPLE_2_NAME] → II. MCP 直连优先
  - [PRINCIPLE_3_NAME] → III. References 骨架复用
  - [PRINCIPLE_4_NAME] → IV. stdio 与 hermes_venv 复用
  - [PRINCIPLE_5_NAME] → V. Spec-Kit 工作流强制

Added sections:
  - "环境与依赖约束" (replaces [SECTION_2_NAME])
  - "集成边界与扩展优先级" (replaces [SECTION_3_NAME])
  - "Governance" (replaces [GOVERNANCE_RULES])

Removed sections:
  - (none — initial ratification)

Templates requiring updates:
  - .specify/templates/plan-template.md ✅ no change needed (Constitution Check section is generic)
  - .specify/templates/spec-template.md ✅ no change needed (spec sections unaffected by principles)
  - .specify/templates/tasks-template.md ✅ no change needed (task organization unaffected)
  - .specify/templates/constitution-template.md ✅ source template unchanged

Follow-up TODOs:
  - (none)
-->

# logSkills Constitution

## Core Principles

### I. my-skills 只读参照

`/Users/longxiaoqiang/PycharmProjects/my-skills` 在本项目中是**只读参照源**，不是可修改的工作目录。所有集成的产物（skills、MCP Server、references、scripts、tests）必须落在 `/Users/longxiaoqiang/PycharmProjects/logSkills` 内。

- 禁止向 my-skills 写入、修改、删除任何文件。
- 禁止把 my-skills 的目录直接注册为 Hermes 的 `skills` 扫描路径；Hermes 只扫描 logSkills 下产出的 skills。
- 从 my-skills 借鉴结构骨架时，必须复制到 logSkills 后再改写，不得原地引用 my-skills 的文件路径作为运行时依赖。
- 借鉴范围限定为：SKILL.md 的 frontmatter 规范、`references/modules/` + `references/common/` 的分层方式、流程追踪入口表与查询锚点表的表格结构、意图分类与业务路由的编排方式。

### II. MCP 直连优先

Hermes 的设计哲学是「Prefer extending existing code → CLI command + skill → MCP server」，且要求「直接调用 MCP 工具，禁止绕路写脚本」。本项目集成的 skill 工具调用必须遵循：

- my-skills 中 `cls_query.py`、`send_feishu_card.py`、`validate_query_anchors.py`、`resolve_workspace.py`、`argus_session.py` 等 Python 脚本必须**改写为 MCP Server 工具**，不再以 `Bash(python3 ...)` 形式在 `allowed-tools` 中暴露。
- 每个 MCP Server 通过 stdio 协议被 Hermes 启动，与 `horae-db` / `horae-ei` / `horae-kb` 同模式。
- SKILL.md 的 `allowed-tools` 中只允许出现 MCP 工具名（如 `mcp__logskills_log__query`）和必要的内置工具（如 `read_file`、`grep`），**不允许**出现 `Bash(python3 ...)`。
- 例外：临时调试或一次性脚本可短时间存在 `scripts/` 下，但不得进入 SKILL.md 的 `allowed-tools`。

### III. References 骨架复用

my-skills 的 references 结构（`modules/` 业务模块 + `common/` 通用工具）和表格骨架（`流程追踪入口`、`查询锚点`、`意图分类`、`业务路由`）是经过验证的编排方式，本项目**保留骨架，重写内容**：

- `modules/` 下的业务模块文件名和数量按**新业务领域**重新规划，不沿用 apply/order/sign/benefit/loan/debt/repay/hold 这 8 个模块名。
- `common/` 下的通用工具文档按新业务领域对应的查询/输出/降级机制重写；CLS 专用文档（如 `cls-api-query.md`、`cls-dom-extraction.md`）只在新业务领域确实使用 CLS 时保留，否则替换为目标系统的对应文档。
- 每个 module reference 必须保留 `场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明` 表格骨架。
- SKILL.md 必须保留 `意图分类`、`业务路由`、`标准工作流`、`强制规则`、`References` 五个核心章节；具体规则内容按新业务领域重写。

### IV. stdio 与 hermes_venv 复用

集成产物的运行环境约束：

- 所有 MCP Server 必须走 **stdio 协议**，被 Hermes 通过 `config.yaml` 的 `mcp_servers` 字段以子进程方式启动。
- Python 解释器统一复用 `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3`，**不**为 logSkills 单独创建 venv。
- 依赖包（`mcp` / `FastMCP`、`requests` 等）必须安装在 `hermes_venv` 中；新增依赖前先检查 `hermes_venv` 是否已有。
- `config.yaml` 的 `mcp_servers.<name>.command` 必须指向 `hermes_venv/bin/python3`，`args` 指向 logSkills 下的 server 入口文件。
- macOS + Google Chrome + AppleScript 仅作为 SSO 类 skill 的可选备用路径；非 SSO 类 skill 不得引入 AppleScript 依赖。

### V. Spec-Kit 工作流强制

本项目使用 spec-kit 方法论驱动集成工作，工作流为 `specify → plan → tasks → implement → analyze`：

- 每个 feature 必须先有 `specs/<NNN>-<short-name>/spec.md` 才能进入 plan 阶段。
- `plan.md` 必须包含 Technical Context、Constitution Check、Project Structure 三个章节。
- `tasks.md` 必须按 user story 组织任务，每个任务符合 `- [ ] T001 [P?] [US?] Description with file path` 格式。
- 实现阶段必须按 `tasks.md` 顺序执行，每完成一个 task 即勾选；不得跳过 tasks 直接编码。
- 集成完成后必须运行 `speckit-analyze` 做跨产出物一致性校验。
- 宪法修正需要 bump 版本号（MAJOR/MINOR/PATCH），并在文件顶部 Sync Impact Report 中记录变更。

## 环境与依赖约束

- **Python**：3.9+，复用 `hermes_venv`。
- **MCP 框架**：`mcp.server.fastmcp.FastMCP`，与 horae 现有 6 个 MCP Server 同栈。
- **运行平台**：macOS（SSO 类 skill 的备用 Chrome/AppleScript 路径需要）；非 SSO skill 不依赖平台特性。
- **配置文件**：Hermes 主配置在 `/Users/longxiaoqiang/.hermes/config.yaml`；本项目的 MCP Server 注册项追加到该文件的 `mcp_servers` 字段下。
- **凭证**：飞书、CLS、SSO 等凭证复用 `~/.hermes/.env`，不在 logSkills 中存储任何密钥。
- **源码定位**：`XH_WORKSPACE_ROOTS` 环境变量在需要查本地源码时使用；新业务领域若不需要源码锚点校验，可不配置。

## 集成边界与扩展优先级

按 Hermes 设计哲学，扩展优先级为：

1. **优先复用 horae 现有 MCP Server**：`horae-db` / `horae-ei` / `horae-kb` / `horae-calendar` / `horae-render` / `horae-msg-format`。如果新 skill 的工具调用能直接走这些 server，则**不**新建 MCP Server。
2. **次选新建 MCP Server**：当 horae 现有 server 无法覆盖时，在 logSkills 下新建 MCP Server（如 `logskills_log_server.py`），通过 `config.yaml` 注册。
3. **最后才考虑 CLI/Skill**：仅当 MCP 方案明显过重时（如纯文本处理、一次性脚本），才以 SKILL.md + 内置工具方式实现。

**边界约束**：

- logSkills 产出的 skill **不得**直接调用 horae 项目内部的 Python 模块（如 `horae.services.*`）；只能通过 MCP 工具调用。
- logSkills 产出的 MCP Server **不得**写入 horae 的数据库或文件系统；只读访问需在 server 实现中显式约束。
- `run-my-skills` smoke 测试 skill 需要从 my-skills 迁移到 logSkills，并改为扫描 logSkills 自己的 `scripts/` 和 `tools/` 目录。

## Governance

- 本宪法是 logSkills 集成项目的最高约束，优先于 spec.md、plan.md、tasks.md 中的任何技术决策。
- 任何对宪法的修正必须 bump 版本号：
  - **MAJOR**：删除或重定义已有原则、改变集成边界。
  - **MINOR**：新增原则或实质性扩展已有原则。
  - **PATCH**：措辞、typo、非语义性澄清。
- 修正后必须在文件顶部 Sync Impact Report 中记录：版本变化、修改的原则、增删章节、需同步更新的模板文件。
- 实施过程中如发现宪法与实际需求冲突，必须先修宪法再继续实施，不得绕过。
- 运行时开发指引（如有）放在 logSkills 根目录的 `README.md` 或 `docs/` 下，不在宪法中重复。

**Version**: 1.0.0 | **Ratified**: 2026-07-20 | **Last Amended**: 2026-07-20
