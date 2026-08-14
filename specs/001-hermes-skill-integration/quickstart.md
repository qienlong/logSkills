# Quickstart: Hermes Skill Integration

**Feature**: 001-hermes-skill-integration
**Date**: 2026-07-20

本文件是集成产物的端到端验证指南。完成 implement 阶段后,按本指南逐步验证集成是否成功。

> 本指南只包含验证步骤和预期结果,不包含实现代码。实现细节见 tasks.md 和 implement 阶段产物。

---

## 前置条件

在运行本指南前,确保以下条件已满足:

### 1. hermes_venv 可用

```bash
ls /Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3
# 预期:输出路径,无 "No such file"
```

### 2. hermes_venv 已装 pytest(research R-003 发现缺失)

```bash
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -c "import pytest; print(pytest.__version__)"
# 预期:输出版本号(如 7.x.x)
# 若报 ImportError,执行:/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/pip install pytest
```

### 3. ~/.hermes/.env 已配置凭证

```bash
grep -E "FEISHU_APP_ID|CLS_TOPIC_ID_PROD|WORKBUDDY_HOME_CHANNEL_CHAT_ID" ~/.hermes/.env
# 预期:3 个环境变量都有值
```

### 4. my-skills 目录未被修改

```bash
git -C /Users/longxiaoqiang/PycharmProjects/my-skills status --porcelain
# 预期:输出为空(SC-002)
```

### 5. Hermes config.yaml 已备份

```bash
cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak.$(date +%Y%m%d)
# 预期:备份成功
```

---

## 验证场景 1:产物结构完整性

**目标**: 确认 logSkills 目录结构与 plan.md Project Structure 一致。

### 步骤

```bash
cd /Users/longxiaoqiang/PycharmProjects/logSkills

# 1. 检查 3 个 skill 目录
ls skills/xh-log-lookup/SKILL.md skills/xh-sso-access/SKILL.md skills/run-my-skills/SKILL.md
# 预期:3 个文件都存在

# 2. 检查 6 个 module reference
ls skills/xh-log-lookup/references/modules/
# 预期:loan-core.md channel-access.md traffic-product.md order-account.md ops-backend.md gateway-guide.md

# 3. 检查 common reference(至少 8 个)
ls skills/xh-log-lookup/references/common/ | wc -l
# 预期:>= 8

# 4. 检查 MCP Server 产物
ls server/logskills_log/server.py server/logskills_log/tools/
# 预期:server.py + 5 个 tools/*.py(validate_card_schema 在 send_feishu_card.py 或独立文件)

# 5. 检查测试骨架
ls tests/unit/ tests/module/
# 预期:3 个 unit 测试 + 2 个 module 测试

# 6. 检查配置片段
ls config/hermes-mcp-registration.yaml
# 预期:文件存在
```

### 预期结果

所有路径检查通过,无 "No such file" 错误。

---

## 验证场景 2:宪法原则 II 合规性(allowed-tools)

**目标**: 确认所有 SKILL.md 的 allowed-tools 不含 `Bash(python3 ...)`。

### 步骤

```bash
cd /Users/longxiaoqiang/PycharmProjects/logSkills

# 扫描所有 SKILL.md 的 allowed-tools
grep -rn "Bash(python3" skills/*/SKILL.md
# 预期:无输出(退出码 1)

# 也可以用 grep -c 统计
grep -rc "Bash(python3" skills/*/SKILL.md
# 预期:每个文件都是 0
```

### 预期结果

- `grep -rn "Bash(python3" skills/*/SKILL.md` 无输出(SC-003)
- `grep -rc "Bash(python3" skills/*/SKILL.md` 每个文件返回 0

---

## 验证场景 3:MCP Server 启动与工具调用

**目标**: 确认 logskills_log Server 能通过 stdio 启动,6 个工具可被调用。

### 步骤

#### 3.1 手动启动 Server(不开 Hermes)

```bash
cd /Users/longxiaoqiang/PycharmProjects/logSkills
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 server/logskills_log/server.py --help
# 预期:输出 help 信息,无 ImportError
```

#### 3.2 注册到 Hermes config.yaml

```bash
# 检查 config.yaml 是否已有 logskills_log 注册项
grep "logskills_log" ~/.hermes/config.yaml
# 预期:输出包含 logskills_log 的行

# 如果没有,手动合并 config/hermes-mcp-registration.yaml 到 ~/.hermes/config.yaml 的 mcp_servers 字段下
```

#### 3.3 重启 Hermes 并验证工具加载

```bash
# 重启 Hermes(具体命令取决于 Hermes 安装方式)
# 重启后,在 Hermes agent 中执行:
# "列出 logskills_log 可用的工具"
# 预期:agent 返回 6 个工具名(query/send_feishu_card/validate_card_schema/validate_query_anchors/resolve_workspace/argus_session)
```

#### 3.4 验证工具首次响应时间

```bash
# 在 Hermes agent 中执行:
# "用 logskills_log 的 resolve_workspace 工具 check 模式检查工作区映射"
# 预期:3 秒内返回 JSON 结果(SC-004)
```

### 预期结果

- Server 能启动,无 ImportError
- Hermes config.yaml 包含 logskills_log 注册项
- 6 个工具全部可被 agent 列出
- 首次工具响应 < 3 秒(SC-004)

---

## 验证场景 4:日志查询端到端

**目标**: 用真实业务标识符验证日志查询全链路(User Story 1)。

### 步骤

```bash
# 在 Hermes agent 中执行:
# "查一下 orderId=20161002000002677537 这笔订单的下单异常"
# 预期:agent 路由到 order-account module,调用 query 工具,加载日志后调用 send_feishu_card 工具发卡片
```

### 预期结果

- agent 识别业务域为 `order-account`(不是 `loan-core` 或其他)
- 调用 `mcp__logskills_log__query` 构造包含 `message:"20161002000002677537"` 的 CLS 查询
- 日志加载后调用 `mcp__logskills_log__send_feishu_card` 发送卡片
- 用户收到飞书卡片,包含:traceId、关键日志节点、时间戳、CLS 链接
- agent 会话只输出"已发送飞书卡片。"(退出码 0 时)
- 全流程 < 5 分钟(SC-001)

---

## 验证场景 5:SSO 会话恢复

**目标**: 验证 SSO skill 能检测会话失效并恢复(User Story 2)。

### 步骤

```bash
# 在 Hermes agent 中执行:
# "检查 Argus 登录态"
# 预期:agent 调用 argus_session(action="verify-cookie"),返回 has_argus_token 状态

# 如果 has_argus_token=false:
# agent 应调用 argus_session(action="ensure-window"),显示飞书扫码二维码
# 用户扫码后,agent 再次 verify-cookie,返回 true
```

### 预期结果

- agent 调用 `mcp__logskills_log__argus_session` 工具
- 会话有效时返回 `has_argus_token: true`
- 会话失效时引导飞书扫码,扫码后恢复
- 90% 场景不需要用户手动切换工具(SC-007)

---

## 验证场景 6:smoke 测试

**目标**: 验证 run-my-skills skill 能扫描产物并输出健康度报告(User Story 3)。

### 步骤

```bash
# 在 Hermes agent 中执行:
# "跑一下 smoke 测试"
# 预期:agent 触发 run-my-skills skill,扫描 logSkills/scripts 和 logSkills/server/logskills_log/tools
```

### 预期结果

- agent 扫描 logSkills 自己的目录(不扫 my-skills)
- 输出健康度报告,包含:
  - 3 个 skill 的发现状态(✅/❌)
  - 6 个 MCP 工具的调用状态(✅/FAIL)
  - allowed-tools 合规性(0 个「违反宪法原则 II」标记)
- 全流程 < 60 秒(SC-005)

---

## 验证场景 7:module reference 入口校验

**目标**: 验证 6 个 module 的流程追踪入口表能与当前代码匹配(SC-006)。

### 步骤

```bash
# 在 Hermes agent 中执行:
# "用 validate_query_anchors 工具校验所有 module 的入口表"
# 预期:agent 调用 validate_query_anchors(all=true, summary=false)
```

### 预期结果

- 6 个 module 各自 ≥ 5 条入口记录(SC-006)
- 每条记录的 `方法入口` 字段能在对应项目 controller 或 @Service 源码中找到匹配
- 校验结果汇总:VALID 数量 + STALE 数量 + MISSING 数量 = 总数
- STALE 和 MISSING 的记录给出修复建议

---

## 验证场景 8:my-skills 只读不变量

**目标**: 确认集成过程未修改 my-skills(宪法原则 I,SC-002)。

### 步骤

```bash
git -C /Users/longxiaoqiang/PycharmProjects/my-skills status --porcelain
# 预期:输出为空
```

### 预期结果

- `git status --porcelain` 返回空(SC-002)
- my-skills 目录无任何文件被新增/修改/删除

---

## 故障排查

### 问题 1:MCP Server 启动失败

```bash
# 查看 stderr 日志
cat ~/.hermes/logs/mcp-stderr.log | grep logskills-log | tail -20

# 常见原因:
# 1. ImportError: 检查 hermes_venv 是否有 mcp/requests/dotenv/yaml
# 2. ModuleNotFoundError: 检查 server.py 的 sys.path 注入是否正确
# 3. 文件不存在: 检查 config.yaml 的 args 路径
```

### 问题 2:Hermes 未发现 skill

```bash
# 检查 Hermes skills 扫描路径
grep "skills" ~/.hermes/config.yaml | head -5

# 确认 logSkills/skills 在扫描路径中
# 如果不在,需要在 config.yaml 的 skills_dirs(或类似字段)添加 logSkills/skills
```

### 问题 3:工具调用超时

```bash
# 查看 MCP 工具调用日志
cat ~/.hermes/logs/mcp-stderr.log | grep "tool_call" | tail -20

# 常见原因:
# 1. CLS API 不可用:检查网络和 CLS_TOPIC_ID_PROD 环境变量
# 2. 飞书 API 限流:send_feishu_card 有重试,但限流严重时会失败
# 3. argus_session 的 AppleScript 超时:检查 Chrome 是否运行
```

### 问题 4:飞书卡片发送失败

```bash
# 查看审计日志
ls /private/tmp/xh-log-lookup-route/
cat /private/tmp/xh-log-lookup-route/fallback.json 2>/dev/null
cat /private/tmp/xh-log-lookup-route/selection.json 2>/dev/null

# 常见原因:
# 1. chat_id 反查失败:检查 source_query 是否为用户原始问题原文
# 2. schema 校验失败:先用 validate_card_schema 工具校验 data
# 3. 凭证缺失:检查 FEISHU_APP_ID/FEISHU_APP_SECRET
```

---

## 通过标准

所有 8 个验证场景全部通过,即集成完成:

| 场景 | 验证目标 | 通过标准 |
|---|---|---|
| 1 | 产物结构完整性 | 所有路径检查通过 |
| 2 | 宪法原则 II 合规性 | `grep -rc "Bash(python3"` 每文件为 0 |
| 3 | MCP Server 启动与工具调用 | 6 工具可调用,首次响应 < 3 秒 |
| 4 | 日志查询端到端 | 5 分钟内收到飞书卡片 |
| 5 | SSO 会话恢复 | 90% 场景无需手动切换工具 |
| 6 | smoke 测试 | 60 秒内输出健康度报告 |
| 7 | module reference 入口校验 | 6 module 各 ≥ 5 条,VALID+STALE+MISSING=总数 |
| 8 | my-skills 只读不变量 | `git status --porcelain` 返回空 |

任一场景失败,回到 implement 阶段修复后重测。修复过程中如发现宪法与实际需求冲突,先修宪法再继续(宪法 Governance 节)。
