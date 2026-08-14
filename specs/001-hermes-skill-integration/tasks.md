---

description: "Task list for Hermes Skill Integration feature"
---

# Tasks: Hermes Skill Integration

**Input**: Design documents from `/specs/001-hermes-skill-integration/`

**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/mcp-tools.md ✅, contracts/skill-frontmatter.md ✅, quickstart.md ✅

**Tests**: 测试骨架迁移作为 US1 的子任务(spec FR-011 决策:只迁移骨架,数据在 implement 阶段补全)

**Organization**: 按 spec 的 3 个 user story 组织(P1 日志查询 / P2 SSO / P3 smoke 测试),每个 story 独立可测。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行(不同文件,无依赖)
- **[Story]**: 所属 user story(US1/US2/US3)
- 所有路径相对于 logSkills 仓库根目录

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 项目初始化、依赖安装、目录结构创建

- [x] T001 Create project structure per plan.md: `skills/`, `server/logskills_log/`, `scripts/`, `tests/`, `config/` directories
- [x] T002 Install pytest to hermes_venv: `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/pip install pytest` (research R-003 发现缺失)
- [x] T003 [P] Create `README.md` skeleton with runtime dev guide placeholder (宪法 Governance 节要求)

**Checkpoint**: 目录结构就绪,pytest 可用

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: MCP Server 骨架 + 配置注册 + 共享 lib,所有 user story 都依赖这些基础

**⚠️ CRITICAL**: 本阶段完成前不得开始任何 user story

- [x] T004 Create MCP Server skeleton in `server/logskills_log/server.py`: FastMCP 实例 + stdio + .env 加载 + sys.path 注入 + stderr 日志(参照 research R-004 的 horae 模式)
- [x] T005 [P] Create workspace config in `server/logskills_log/config/workspace_roots.json`: 初始空映射表,含 `workspace_roots` 和 `mappings` 字段
- [x] T006 [P] Create Hermes config registration fragment in `config/hermes-mcp-registration.yaml`: `logskills_log` 注册项(command=hermes_venv/bin/python3, args=[server.py, --log-level, none], enabled=true)
- [x] T007 [P] Create pytest fixtures in `tests/conftest.py`: hermes_venv python3 路径、临时 CLS 输出目录、mock 飞书凭证 fixtures
- [x] T008 Verify MCP Server starts: `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 server/logskills_log/server.py --help` 无 ImportError(手动验证,不注册任何工具时 FastMCP 应能启动)

**Checkpoint**: Server 骨架可启动,config 片段就绪,测试 fixtures 可用 → user story 实现可开始

---

## Phase 3: User Story 1 - 日志查询:从业务异常到根因定位 (Priority: P1) 🎯 MVP

**Goal**: 用户在 Hermes agent 中用自然语言描述业务异常,agent 路由到正确业务模块、构造 CLS 查询、加载日志、通过飞书卡片返回根因分析

**Independent Test**: 给定 orderId=20161002000002677537,触发 agent 后独立完成「识别业务域→构造 CLS 查询→加载日志→发飞书卡片」全链路(假设 SSO 已登录态)

### Tests for User Story 1 (骨架迁移,数据后补)

> **NOTE**: 迁移测试骨架,数据填充在 T026。骨架先写好断言结构,实现前应 FAIL

- [x] T009 [P] [US1] Migrate test skeleton from `my-skills/xh-smart/xh-log-lookup/tests/test_cls_query_level.py` to `tests/unit/test_cls_query_level.py`(保留断言结构,数据用 placeholder)
- [x] T010 [P] [US1] Migrate test skeleton from `my-skills/xh-smart/xh-log-lookup/tests/test_send_feishu_card_data_schema.py` to `tests/unit/test_send_feishu_card_data_schema.py`
- [x] T011 [P] [US1] Migrate test skeleton from `my-skills/xh-smart/xh-log-lookup/tests/test_send_feishu_card_target.py` to `tests/unit/test_send_feishu_card_target.py`
- [x] T012 [P] [US1] Migrate test skeleton from `my-skills/xh-smart/xh-log-lookup/tests/test_hold_module.py` to `tests/module/test_loan_core_module.py`(改名为 loan_core,断言结构保留)
- [x] T013 [P] [US1] Migrate test skeleton from `my-skills/xh-smart/xh-log-lookup/tests/test_debt_module.py` to `tests/module/test_order_account_module.py`(改名为 order_account)

### Implementation for User Story 1

#### 共享 lib 模块(MCP 工具的内部依赖)

- [x] T014 [P] [US1] Implement CLS HTTP API client in `server/logskills_log/lib/cls_api.py`: 封装 CLS 内部 HTTP API,支持中文查询、返回结构化日志数组、完整性字段(loaded_count/log_count/is_complete/has_more)
- [x] T015 [P] [US1] Implement Feishu card schema in `server/logskills_log/lib/feishu_card_schema.py`: 顶层 5 字段约束(summary_fields/call_chain/log_count/table_data/analysis)、禁止字段校验、normalize 函数
- [x] T016 [P] [US1] Implement Feishu OpenAPI client in `server/logskills_log/lib/feishu_client.py`: 发卡片、搜消息(messages-search)、mget 消息、统一错误处理、凭证从 ~/.hermes/.env 读取
- [x] T017 [P] [US1] Implement chat_id resolver in `server/logskills_log/lib/chat_resolver.py`: --resolve-chat + --source-query 反查逻辑、@Tom 候选池退化搜索、审计日志写入 debug_log_dir

#### MCP 工具实现

- [x] T018 [US1] Implement `query` tool in `server/logskills_log/tools/cls_query.py`: 改写自 my-skills cls_query.py(762 行),参数 env/query/method/api_limit/output/require_complete/use_local_chrome/close,返回 contracts/mcp-tools.md Tool 1 定义的 JSON(依赖 T014)
- [x] T019 [US1] Implement `send_feishu_card` tool in `server/logskills_log/tools/send_feishu_card.py`: 改写自 my-skills send_feishu_card.py(1702 行),参数 title/color/data/chat/source_query/resolve_chat/at_sender/quiet_success/debug_log_dir/window_minutes,退出码语义:0=静默/非0=降级(依赖 T015, T016, T017)
- [x] T020 [US1] Implement `validate_card_schema` tool in `server/logskills_log/tools/validate_card_schema.py`: 独立 schema 校验工具(research R-001 拆分),参数 data,返回 valid/errors/normalized_data(依赖 T015)
- [x] T021 [US1] Implement `validate_query_anchors` tool in `server/logskills_log/tools/validate_query_anchors.py`: 改写自 my-skills(376 行),参数 all/summary/modules_dir,返回 VALID/STALE/MISSING 状态汇总
- [x] T022 [US1] Implement `resolve_workspace` tool in `server/logskills_log/tools/resolve_workspace.py`: 改写自 my-skills(219 行),参数 check/update,读 XH_WORKSPACE_ROOTS 环境变量,维护 workspace_roots.json(依赖 T005)
- [x] T023 [US1] Register 5 US1 tools in `server/logskills_log/server.py`: 用 @mcp.tool() 装饰器注册 query/send_feishu_card/validate_card_schema/validate_query_anchors/resolve_workspace

#### References 产物

- [x] T024 [P] [US1] Create 8 common reference files in `skills/xh-log-lookup/references/common/`: cls-api-query.md, cls-topic-field-reference.md, feishu-card-schema.md, query-anchor-validation.md, workspace-resolution.md, update-target-branch.md, trace-dubbo-profile-filter.md, efficient-query-pattern.md(从 my-skills 迁移并按新业务重写)
- [x] T025 [US1] Create controller scanner script in `scripts/scan_controllers.py`: 扫描 14 个项目(/Users/longxiaoqiang/IdeaProjects/{thor,guide-order,guide-account,zeus,lanaya-api,H5LoanProject,weixin_h5api,bossmgr,zeus-platform-service-impl,channel,order,lanayafront,lanaya,cif})的 controller 层 + @Service RPC 入口,输出 serviceName/方法入口/日志锚点候选清单
- [x] T026 [P] [US1] Create 6 module reference files in `skills/xh-log-lookup/references/modules/`: loan-core.md(H5LoanProject), channel-access.md(zeus/weixin_h5api/channel), traffic-product.md(thor/zeus-platform-service-impl), order-account.md(order/guide-order/guide-account/cif), ops-backend.md(bossmgr), gateway-guide.md(lanaya-api/lanayafront/lanaya)(基于 T025 扫描结果,每文件 ≥ 5 条入口记录,保留 6 列表格骨架,channel/lanaya/cif 标注 RPC 入口 per research R-002)
- [x] T027 [US1] Write `skills/xh-log-lookup/SKILL.md`: frontmatter(name/description/allowed-tools 只含 mcp__logskills_log__* + read_file/grep/disable)+ 正文 5 章节(意图分类/业务路由/标准工作流/强制规则/References),服务映射表按 6 业务域分组,业务路由关键词重写(per contracts/skill-frontmatter.md Skill 1 契约)

#### US1 集成与校验

- [x] T028 [US1] Run validate_query_anchors tool against 6 module references: 校验所有入口记录的 `方法入口` 字段能在对应项目源码中找到匹配,STALE/MISSING 的记录修复或标注(SC-006 验证)
- [x] T029 [US1] Fill test data in 5 migrated test skeletons: 用真实业务标识符(如 orderId=20161002000002677537 样本)填充 T009-T013 的 placeholder 数据,运行 `pytest tests/unit/ tests/module/` 全部通过
- [x] T030 [US1] Verify宪法原则 II compliance: `grep -rc "Bash(python3" skills/xh-log-lookup/SKILL.md` 返回 0(SC-003 验证)

**Checkpoint**: US1 完成 → 用户可在 Hermes agent 中用自然语言查日志并收到飞书卡片(MVP 交付)

---

## Phase 4: User Story 2 - SSO 会话准备:登录态失效自动恢复 (Priority: P2)

**Goal**: 日志查询或其他 skill 发现本地 Chrome SSO 会话失效时,自动检测、引导飞书扫码或 RSA 登录,恢复后回到原流程

**Independent Test**: 用户说"检查 Argus 登录态"或"登录 PMP",agent 独立完成 SSO 流程并返回会话状态

### Implementation for User Story 2

- [x] T031 [US2] Implement `argus_session` tool in `server/logskills_log/tools/argus_session.py`: 改写自 my-skills argus_session.py(151 行),参数 action(ensure-window/verify-cookie/extract-cookie)/window_id/url,内化 AppleScript 调用,返回 window_id/has_argus_token/argus_token(仅 macOS)
- [x] T032 [US2] Register argus_session tool in `server/logskills_log/server.py`: 追加 @mcp.tool() 装饰器
- [x] T033 [P] [US2] Migrate 3 SSO reference files to `skills/xh-sso-access/references/`: janus-argus-sso.md(JANUS 飞书扫码流程), pmp-sso-login.md(PMP RSA 登录流程), applescript-cookie-extraction.md(AppleScript 截断与 XHR workaround)— 从 my-skills 迁移并按 logSkills 路径重写
- [x] T034 [US2] Write `skills/xh-sso-access/SKILL.md`: frontmatter(name/description/allowed-tools 含 mcp__logskills_log__argus_session + read_file/grep/metadata.hermes.platforms=[macos])+ 正文 5 章节(意图分类:JANUS/PMP 两类/业务路由:域名→平台映射/标准工作流:确认域名→ensure-window→verify-cookie→失效则扫码/强制规则:禁止云端 browser_navigate 内部 SSO/References)(per contracts/skill-frontmatter.md Skill 2 契约)
- [x] T035 [US2] Implement SSO integration with US1: 在 `skills/xh-log-lookup/SKILL.md` 的标准工作流中增加「CLS 返回登录页时,路由到 xh-sso-access skill 恢复会话,恢复后回到日志查询」步骤

**Checkpoint**: US1 + US2 都独立可用 → 日志查询遇会话失效可自动恢复

---

## Phase 5: User Story 3 - Smoke 测试:验证集成产物可运行 (Priority: P3)

**Goal**: 运行 smoke 测试 skill,1 分钟内输出 3 个 skill 发现状态 + 6 个 MCP 工具调用状态 + allowed-tools 合规性报告

**Independent Test**: 用户说"跑一下 smoke 测试",agent 触发 run-my-skills skill 输出健康度报告

### Implementation for User Story 3

- [x] T036 [US3] Write `skills/run-my-skills/SKILL.md`: frontmatter(name=run-my-skills/description/allowed-tools 含 mcp__logskills_log__validate_query_anchors + validate_card_schema + resolve_workspace + read_file/grep/glob)+ 正文 5 章节(意图分类:单一 smoke 测试/业务路由:无/标准工作流:4 步扫描→校验→ping→报告/强制规则:扫描范围限定 logSkills/scripts 和 logSkills/server/logskills_log/tools,不扫 my-skills/References:无)(per contracts/skill-frontmatter.md Skill 3 契约)
- [x] T037 [US3] Implement smoke test workflow in SKILL.md 正文: 步骤1 用 glob 扫描 `skills/*/SKILL.md` 发现状态;步骤2 用 read_file+grep 校验 frontmatter allowed-tools 合规性(含 `Bash(python3` 标记为「违反宪法原则 II」);步骤3 调用 validate_query_anchors(check=true)/validate_card_schema(data={})/resolve_workspace(check=true) 验证 3 个工具可用;步骤4 输出健康度汇总报告

**Checkpoint**: 全部 3 个 user story 完成 → 集成产物可用、可验证、可监控

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 跨 story 的收尾工作

- [x] T038 [P] Write runtime dev guide in `README.md`: 环境依赖(hermes_venv/pytest/macOS)、安装步骤、Hermes config.yaml 合并指引、smoke 测试运行方式、常见故障排查(宪法 Governance 节要求)
- [x] T039 Run quickstart.md validation scenarios 1-8: 按 `specs/001-hermes-skill-integration/quickstart.md` 逐场景验证,记录失败项并修复
- [x] T040 Run `speckit-analyze` cross-artifact consistency check: 校验 spec.md/plan.md/tasks.md/contracts/ 的一致性(宪法原则 V 强制)
- [x] T041 Verify宪法不变量: `git -C /Users/longxiaoqiang/PycharmProjects/my-skills status --porcelain` 返回空(SC-002);`grep -rc "Bash(python3" skills/*/SKILL.md` 每文件为 0(SC-003);`find logSkills -type f` 无运行时 import 指向 my-skills(SC-008)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖,立即开始
- **Foundational (Phase 2)**: 依赖 Phase 1 → **阻塞所有 user story**
- **US1 (Phase 3)**: 依赖 Phase 2 → 独立可测(MVP)
- **US2 (Phase 4)**: 依赖 Phase 2 + T023(US1 的 server.py 注册机制)→ 与 US1 集成(T035)但独立可测
- **US3 (Phase 5)**: 依赖 Phase 2 + US1/US2 的 skill 产物存在(扫描对象)→ 独立可测
- **Polish (Phase 6)**: 依赖全部 user story 完成

### User Story Dependencies

- **US1 (P1)**: Phase 2 后可开始,无其他 story 依赖 → **MVP 首选**
- **US2 (P2)**: Phase 2 后可开始,T035 与 US1 集成但 SSO 流程本身独立可测
- **US3 (P3)**: Phase 2 后可开始,扫描对象依赖 US1/US2 产物存在,但 smoke 逻辑本身独立

### Within US1 (关键依赖链)

```text
T014 ─┐
T015 ─┼─ T018 (query tool)
T016 ─┐│
T017 ─┤└─ T019 (send_feishu_card tool)
      └── T020 (validate_card_schema tool)
T005 ──── T022 (resolve_workspace tool)
T021 (validate_query_anchors tool, 独立)
T025 ──── T026 (6 module references, 依赖扫描结果)
T024 (common refs, 独立) ─── T027 (SKILL.md, 依赖工具+references 就绪)
T027 ──── T028 (锚点校验) ──── T029 (测试数据填充) ──── T030 (合规校验)
```

### Parallel Opportunities

- **Phase 1**: T003 可与 T001/T002 并行
- **Phase 2**: T005/T006/T007 三个 [P] 任务可并行(不同文件)
- **Phase 3 US1**:
  - 测试骨架迁移 T009-T013 全部 [P],5 个可并行
  - lib 模块 T014-T017 全部 [P],4 个可并行
  - common references T024 可与 lib 模块并行
  - 6 个 module references T026 内部可拆分(但依赖 T025 扫描结果)
- **Phase 4 US2**: T033 可与 T031 并行(不同文件)
- **Phase 6**: T038 可与其他 polish 任务并行

---

## Parallel Example: User Story 1

```bash
# 并行启动 5 个测试骨架迁移:
Task: "Migrate test_cls_query_level.py to tests/unit/test_cls_query_level.py"
Task: "Migrate test_send_feishu_card_data_schema.py to tests/unit/"
Task: "Migrate test_send_feishu_card_target.py to tests/unit/"
Task: "Migrate test_hold_module.py → test_loan_core_module.py to tests/module/"
Task: "Migrate test_debt_module.py → test_order_account_module.py to tests/module/"

# 并行启动 4 个 lib 模块实现:
Task: "Implement lib/cls_api.py (CLS HTTP API client)"
Task: "Implement lib/feishu_card_schema.py (schema validation)"
Task: "Implement lib/feishu_client.py (Feishu OpenAPI client)"
Task: "Implement lib/chat_resolver.py (chat_id reverse lookup)"

# 并行启动 8 个 common reference 文件:
Task: "Create cls-api-query.md"
Task: "Create cls-topic-field-reference.md"
Task: "Create feishu-card-schema.md"
Task: "Create query-anchor-validation.md"
# ... (共 8 个)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only) — 推荐路径

1. **Phase 1 Setup** (T001-T003):创建目录 + 装 pytest + README 骨架
2. **Phase 2 Foundational** (T004-T008):MCP Server 骨架 + config 片段 + 测试 fixtures
3. **Phase 3 US1** (T009-T030):测试骨架 → lib 模块 → MCP 工具 → references → SKILL.md → 集成校验
4. **STOP and VALIDATE**: 按 quickstart.md 场景 1-4 验证 US1 独立可用
5. **可交付 MVP**: 用户能在 Hermes agent 中用自然语言查日志并收到飞书卡片

### Incremental Delivery

1. Setup + Foundational → 基础就绪
2. **+ US1** → 日志查询可用 → 验证 → 交付 MVP
3. **+ US2** → SSO 恢复可用 → 验证 → 交付
4. **+ US3** → smoke 测试可用 → 验证 → 交付
5. **+ Polish** → 文档/校验/不变量 → 完成集成

### Parallel Team Strategy(单人也可用,串行执行)

1. 完成 Setup + Foundational
2. Foundational 完成后:
   - US1 内部:5 个测试骨架 + 4 个 lib + 8 个 common ref 可并行(不同文件)
   - US1 内部:MCP 工具实现按依赖链串行
3. US1 完成后,US2 和 US3 可并行(不同 skill 目录)

---

## Notes

- **[P] 任务** = 不同文件,无依赖,可并行
- **[USx] 标签** = 任务归属 user story,用于追溯
- 每个 user story 应独立可完成、独立可测试
- 测试骨架先迁移(FAIL)→ 实现工具 → 填测试数据(PASS)
- 每完成一个 task 即勾选 `- [x]`;每完成一个 phase 即 commit
- 任何 checkpoint 可停下来独立验证 story
- **避免**:模糊任务、同文件冲突、跨 story 的强依赖破坏独立性
- **宪法护栏**:如发现宪法与实际需求冲突,先修宪法再继续(宪法 Governance 节)
