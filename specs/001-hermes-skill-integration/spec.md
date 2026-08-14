# Feature Specification: Hermes Skill Integration

**Feature Branch**: `001-hermes-skill-integration`

**Created**: 2026-07-20

**Status**: Draft

**Input**: User description: "将 my-skills 项目中的 xh-log-lookup、xh-sso-access、run-my-skills 三个 skill 集成到本地 Hermes gateway agent,产物落在 logSkills 项目中。references 保留骨架但内容按新业务领域重写,Python 脚本改写为 MCP Server,my-skills 保持只读参照。"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 日志查询:从业务异常到根因定位 (Priority: P1)

作为一个负责客户订单、借款、放款、还款等业务线的后端工程师,当生产或测试环境出现业务异常(如某笔订单失败、某次放款未到账、某个客户签约报错)时,我需要在 Hermes agent 中通过自然语言描述问题,agent 能够自动路由到正确的业务模块、构造正确的日志查询、加载完整日志、识别关键节点,并通过飞书卡片把结论发回给我,从而在 5 分钟内完成根因定位。

**Why this priority**: 日志查询是 my-skills 中最高频、最高价值的能力,也是 xh-log-lookup 的核心场景。如果没有这个能力,集成项目等于失败。这个 user story 独立可用——即使 SSO 和 smoke 测试都还没做好,只要日志查询能跑通,就交付了 MVP 价值。

**Independent Test**: 给定一个具体的 orderId 或业务异常描述,触发 agent 后能独立完成「识别业务域 → 构造 CLS 查询 → 加载日志 → 分析 → 发飞书卡片」全链路,不依赖 SSO skill(假设已登录态)和 smoke 测试。

**Acceptance Scenarios**:

1. **Given** 用户在 Hermes agent 中说"查一下 orderId=20161002000002677537 这笔订单的下单异常",**When** agent 触发日志查询 skill,**Then** agent 路由到 `order-account` 模块,构造包含 `message:"20161002000002677537"` 的 CLS 查询,加载日志后通过飞书卡片返回根因分析,卡片包含 traceId、关键日志节点、时间戳、CLS 链接
2. **Given** 用户说"近半小时订单服务有多少 ERROR",**When** agent 进入统计模式,**Then** agent 先用 API 探测 log_count,按规模分档决定精确或采样统计,结论中必须标注完整性状态(精确/采样/不完整)
3. **Given** 用户未提供 traceId 但描述了业务链路(如"客户借款申请失败"),**When** agent 路由到 `loan-core` 模块,**Then** agent 先校验模块 reference 中的方法入口和日志锚点是否仍与当前代码匹配,匹配则用推荐查询,不匹配则回退到本地代码搜索新日志前缀
4. **Given** 飞书卡片发送脚本返回退出码 0,**When** agent 准备输出结论,**Then** 当前会话只输出"已发送飞书卡片。"或静默,不得在会话中重复卡片内容
5. **Given** 飞书卡片发送脚本返回非 0,**When** agent 准备输出结论,**Then** agent 输出飞书兼容纯文本 fallback,说明发送失败原因,并附上 CLS 链接和证据

---

### User Story 2 - SSO 会话准备:登录态失效自动恢复 (Priority: P2)

作为一个需要访问内部 Web 应用(Argus 日志平台、PMP、boss-mgr、droolsCms)的工程师,当日志查询或其他 skill 触发时发现本地 Chrome 的 SSO 会话已失效,我需要 Hermes agent 能够自动检测会话状态、引导我完成飞书扫码(JANUS)或 RSA 密码登录(PMP),恢复会话后回到原流程,而不需要我手动切换工具或重新打开浏览器。

**Why this priority**: SSO 是日志查询的前置依赖,但只在会话失效时才触发。这个 skill 独立可用——可以单独触发"登录 PMP"或"检查 Argus cookie",不依赖日志查询 skill 的业务逻辑。

**Independent Test**: 用户说"检查 Argus 登录态"或"登录 PMP",agent 能独立完成 SSO 流程并返回会话状态,不需要先触发日志查询。

**Acceptance Scenarios**:

1. **Given** 用户要求访问 Argus 日志平台但本地 Chrome 无 `argus-token`,**When** agent 触发 SSO skill,**Then** agent 创建/复用专用 Chrome 窗口,导航到 JANUS 登录页,显示飞书扫码二维码,等待用户扫码后验证 cookie 并返回成功
2. **Given** 用户要求登录 PMP 或 boss-mgr,**When** agent 触发 SSO skill,**Then** agent 按 PMP SSO RSA 流程登录,验证本地窗口 cookie,返回登录结果
3. **Given** 日志查询 skill 在执行中发现 CLS 返回登录页,**When** agent 识别到会话失效,**Then** agent 自动切换到 SSO skill 恢复会话,恢复后自动回到日志查询流程
4. **Given** SSO 会话已建立,**When** agent 再次被要求访问内部应用,**Then** agent 复用已有会话,不重复登录

---

### User Story 3 - Smoke 测试:验证集成产物可运行 (Priority: P3)

作为一个维护 logSkills 集成项目的工程师,当我新增或修改了 skill、MCP Server 工具、references 文档后,我需要运行一个 smoke 测试 skill 来快速验证所有产物能被正确发现、MCP 工具能被调用、关键路径能跑通,从而在 1 分钟内得到"集成健康度"反馈,避免上线后才发现 skill 注册失败或 MCP Server 启动不了。

**Why this priority**: smoke 测试是开发期辅助工具,不影响线上用户使用日志查询和 SSO 能力。优先级最低,但能显著提升后续迭代的信心和速度。

**Independent Test**: 用户说"跑一下 smoke 测试",agent 能独立扫描 logSkills 目录、调用每个 MCP 工具的 ping/health 接口、输出健康度报告,不依赖日志查询或 SSO skill 的业务逻辑。

**Acceptance Scenarios**:

1. **Given** logSkills 中已产出 3 个 skill 和 1 个 MCP Server,**When** 用户触发 run-my-skills smoke 测试,**Then** skill 扫描 logSkills 自己的 `scripts/` 和 `tools/` 目录(不扫描 my-skills),输出每个 skill 的发现状态、SKILL.md frontmatter 合规性、allowed-tools 中是否只含 MCP 工具名
2. **Given** MCP Server 已注册到 Hermes config.yaml,**When** smoke 测试调用每个 MCP 工具,**Then** 每个工具返回非错误响应,超时或异常的工具被标记为 FAIL
3. **Given** 某个 skill 的 SKILL.md 含 `Bash(python3 ...)` 在 allowed-tools 中,**When** smoke 测试扫描合规性,**Then** 该 skill 被标记为"违反宪法原则 II",报告给出具体违规行号

---

### Edge Cases

- **my-skills 不可读或路径变更**:logSkills 产物应能在 my-skills 只读参照失效时仍独立运行——所有运行时依赖都在 logSkills 内,my-skills 仅作为开发期结构参照。
- **hermes_venv 缺失或 Python 版本不匹配**:MCP Server 启动失败时,smoke 测试应能给出明确诊断(如"python3 路径无效"或"mcp 包未安装")。
- **Hermes config.yaml 已有同名 MCP Server 注册项**:新增 logskills_log 时应检测冲突,提示用户而非静默覆盖。
- **CLS API 不可用且本地 Chrome 不可用**:日志查询 skill 应能降级为构造 CLS URL 交给用户手动打开,并在飞书卡片中说明"自动查询失败,请手动查看"。
- **业务关键词无法匹配任何 module**:agent 应主动询问用户确认业务域,而不是默认走某个模块或服务组全量查询。
- **channel/lanaya/cif 等无 HTTP controller 入口的项目**:在 implement 阶段扫描时,如果发现这些项目是 RPC 服务(Dubbo @Service)或纯数据层,应在 module reference 中标注"仅作数据查询/批量任务场景参考",不列入流程追踪入口表。
- **SSO 会话在多 skill 间共享**:多个 skill 同时需要 SSO 会话时,应复用同一个专用 Chrome 窗口,不重复创建。
- **飞书卡片发送脚本因网络问题失败**:应在退出码非 0 时重试一次,仍失败则降级为纯文本,不得无限重试阻塞流程。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 提供 `logskills_log` 单一 MCP Server,通过 stdio 协议被 Hermes 以子进程方式启动,复用 `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3` 作为解释器
- **FR-002**: `logskills_log` MCP Server MUST 暴露以下工具:`query`(原 cls_query.py)、`send_feishu_card`(原 send_feishu_card.py)、`validate_query_anchors`(原 validate_query_anchors.py)、`resolve_workspace`(原 resolve_workspace.py)、`argus_session`(原 argus_session.py)
- **FR-003**: 系统 MUST 产出 3 个 skill 的 SKILL.md,分别对应 `xh-log-lookup`、`xh-sso-access`、`run-my-skills`,落在 logSkills 目录下
- **FR-004**: 每个 SKILL.md 的 `allowed-tools` 字段 MUST 只包含 MCP 工具名(如 `mcp__logskills_log__query`)和必要内置工具(如 `read_file`、`grep`),不允许出现 `Bash(python3 ...)` 形式
- **FR-005**: 系统 MUST 在 `references/modules/` 下产出 6 个业务模块文件:`loan-core.md`、`channel-access.md`、`traffic-product.md`、`order-account.md`、`ops-backend.md`、`gateway-guide.md`
- **FR-006**: 每个 module reference MUST 保留 `场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明` 表格骨架,内容由对应业务项目的 controller 层提取
- **FR-007**: 系统 MUST 在 `references/common/` 下产出通用工具文档,覆盖 CLS API 查询、飞书卡片 schema、查询锚点校验、工作区解析、SSO 会话管理等通用机制
- **FR-008**: 每个 SKILL.md MUST 保留 `意图分类`、`业务路由`、`标准工作流`、`强制规则`、`References` 五个核心章节,具体规则内容按新业务领域重写
- **FR-009**: 系统 MUST 在 Hermes `~/.hermes/config.yaml` 的 `mcp_servers` 字段下追加 `logskills_log` 注册项,`command` 指向 `hermes_venv/bin/python3`,`args` 指向 logSkills 下的 server 入口文件
- **FR-010**: `run-my-skills` smoke 测试 skill MUST 扫描 logSkills 自己的 `scripts/` 和 `tools/` 目录,不扫描 my-skills
- **FR-011**: 系统 MUST 迁移 my-skills 中的测试骨架文件到 logSkills(如 `test_cls_query_level.py`、`test_send_feishu_card_data_schema.py`、`test_send_feishu_card_target.py`、`test_debt_module.py`、`test_hold_module.py`),测试数据按新业务领域在 implement 阶段补全
- **FR-012**: 系统 MUST 复用 `~/.hermes/.env` 中的飞书、CLS、SSO 凭证,不在 logSkills 中存储任何密钥
- **FR-013**: 系统 MUST 不修改、不删除、不向 my-skills 写入任何文件,my-skills 仅作为开发期只读参照
- **FR-014**: logSkills 产出的 skill MUST NOT 直接调用 horae 项目内部的 Python 模块(如 `horae.services.*`),只能通过 MCP 工具调用
- **FR-015**: logSkills 产出的 MCP Server MUST NOT 写入 horae 的数据库或文件系统,只读访问需在 server 实现中显式约束
- **FR-016**: 业务领域入口(14 个项目的 controller 层)MUST 在 implement 阶段直接扫描提取,spec/plan 阶段不预先列举具体 controller 路径
- **FR-017**: 对于 `channel`、`lanaya`、`cif` 这 3 个无 HTTP controller 入口的项目,系统 MUST 在 implement 阶段判断是否为 RPC 服务(Dubbo @Service)或纯数据层,决定是否纳入对应 module 的流程追踪入口表

### Key Entities *(include if feature involves data)*

- **MCP Server (`logskills_log`)**: 单一 MCP Server 实例,通过 stdio 被 Hermes 启动,聚合 5 个原 Python 脚本的能力。与 horae 现有 6 个 MCP Server(horae-db/horae-ei/horae-kb/horae-calendar/horae-render/horae-msg-format)同栈同模式。
- **Skill (SKILL.md)**: 3 个 skill 文件,每个含 frontmatter(name/description/allowed-tools/disable)+ 正文(意图分类/业务路由/标准工作流/强制规则/References)。是 Hermes agent 路由和调用的入口。
- **Module Reference**: 6 个业务模块文档,每个对应一组业务项目的日志查询入口表。是 xh-log-lookup skill 的业务知识库。
- **Common Reference**: 通用工具文档,覆盖 CLS API、飞书卡片 schema、SSO 流程等跨模块复用机制。是 module reference 的底层支撑。
- **业务领域项目 (14 个)**: thor / guide-order / guide-account / zeus / lanaya-api / H5LoanProject / weixin_h5api / bossmgr / zeus-platform-service-impl / channel / order / lanayafront / lanaya / cif。是 references 内容的数据源,通过扫描 controller 层提取入口表。
- **业务域分组 (6 个)**: loan-core(H5LoanProject)、channel-access(zeus/weixin_h5api/channel)、traffic-product(thor/zeus-platform-service-impl)、order-account(order/guide-order/guide-account/cif)、ops-backend(bossmgr)、gateway-guide(lanaya-api/lanayafront/lanaya)。是 module 文件的组织维度。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 用户在 Hermes agent 中用自然语言描述业务异常后,5 分钟内能收到包含根因分析的飞书卡片(覆盖 80% 的单笔排查场景)
- **SC-002**: 集成完成后,my-skills 项目目录的 git status 保持 clean(无任何文件被修改/新增/删除),可通过 `git -C /Users/longxiaoqiang/PycharmProjects/my-skills status --porcelain` 验证返回空
- **SC-003**: logSkills 中产出的所有 3 个 SKILL.md 的 `allowed-tools` 字段,通过 grep 检查 `Bash(python3` 出现次数为 0
- **SC-004**: Hermes 启动后,`logskills_log` MCP Server 能被成功加载,5 个工具(query/send_feishu_card/validate_query_anchors/resolve_workspace/argus_session)全部可被 agent 调用,首次调用响应时间在 3 秒内
- **SC-005**: 运行 `run-my-skills` smoke 测试后,1 分钟内输出健康度报告,覆盖 3 个 skill 的发现状态、5 个 MCP 工具的调用状态、allowed-tools 合规性
- **SC-006**: 6 个 module reference 各自包含至少 5 条流程追踪入口记录(场景/方法入口/日志锚点/推荐查询/关键指标/说明),且每个入口的 `方法入口` 字段能在对应业务项目的 controller 源码中找到匹配
- **SC-007**: SSO 会话失效场景下,agent 从识别失效到恢复会话并回到原流程,90% 的情况下不需要用户手动切换工具或重新打开浏览器
- **SC-008**: 集成产物全部落在 `/Users/longxiaoqiang/PycharmProjects/logSkills` 内,`find logSkills -type f` 的结果中不包含对 my-skills 路径的运行时依赖(开发期参照注释除外)

## Assumptions

- **目标用户**: 5-10 名后端工程师,熟悉客户订单/借款/放款/还款等业务线,日常使用 Hermes agent 辅助排查生产/测试环境问题
- **运行环境**: macOS(因 SSO skill 需要本地 Chrome + AppleScript 备用路径),Python 3.9+(复用 hermes_venv 的 python3.12),已安装 Hermes gateway agent
- **凭证复用**: 飞书、CLS、SSO 凭证已在 `~/.hermes/.env` 中配置完成,logSkills 不需要新增凭证管理
- **horae 现有 MCP Server 可用**: horae-db/horae-ei/horae-kb 等 6 个 server 已注册并在 Hermes 中正常运行,logSkills 不重复实现这些能力
- **my-skills 路径稳定**: `/Users/longxiaoqiang/PycharmProjects/my-skills` 在集成期间路径不变,作为只读参照源
- **业务项目路径稳定**: 14 个业务项目在 `/Users/longxiaoqiang/IdeaProjects/` 下路径不变,implement 阶段扫描 controller 时可访问
- **novel-creator 不在集成范围**: my-skills 中的 `novel/` 目录(小说创作 skill)不纳入本次集成
- **测试数据在 implement 阶段补全**: 本 spec 只要求迁移测试骨架文件,具体测试数据(mock orderId/traceId/日志样本)在 implement 阶段按新业务领域补全
- **宪法 v1.0.0 已批准**: 集成工作遵循 logSkills constitution v1.0.0 的五条核心原则,如发现宪法与实际需求冲突,先修宪法再继续
- **业务领域入口不预先列举**: 14 个项目的具体 controller 路径和业务语义在 implement 阶段直接扫描提取,spec/plan 阶段只确认业务域分组维度
