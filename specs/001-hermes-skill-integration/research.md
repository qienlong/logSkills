# Phase 0 Research: Hermes Skill Integration

**Feature**: 001-hermes-skill-integration
**Date**: 2026-07-20
**Status**: Complete

本文件解决 plan.md Constitution Check 中标记的 3 个风险点 + 补充调研 2 个关键集成模式。

---

## R-001: send_feishu_card.py(1702 行)的 MCP 工具拆分粒度

### 背景

send_feishu_card.py 是 my-skills 中最大的脚本(1702 行),承担了卡片 schema 校验、chat_id 反查、卡片发送、审计日志等多职责。直接改写为单个 MCP 工具会导致工具臃肿、参数过多。

### 决策

**拆分为 2 个 MCP 工具 + 3 个内部 lib 模块**:

| 类型 | 名称 | 职责 | 原脚本行号范围(估) |
|---|---|---|---|
| MCP 工具 | `send_feishu_card` | 发送飞书卡片(主入口),参数:title/color/data/chat/source_query | 1-1702 主流程 |
| MCP 工具 | `validate_card_schema` | 独立校验卡片 data schema,不发送;供 smoke 测试和调试用 | schema 校验函数 |
| lib 模块 | `feishu_card_schema.py` | 卡片 data schema 定义与校验逻辑(顶层 5 字段约束) | 内部函数 |
| lib 模块 | `chat_resolver.py` | chat_id 反查逻辑(--resolve-chat + --source-query) | 反查函数 |
| lib 模块 | `feishu_client.py` | 飞书 OpenAPI HTTP 客户端(发卡片、搜消息、mget 消息) | HTTP 调用 |

### 理由

1. **schema 校验独立成工具**:smoke 测试和开发期调试经常需要只校验不发卡,独立工具避免每次调试都发真卡片到飞书
2. **HTTP 客户端独立成 lib**:chat_resolver 和 send_feishu_card 都需要调飞书 API,共享 client 避免重复
3. **不拆成更多工具**:FR-002 只要求 5 个 MCP 工具,过度拆分会让 SKILL.md allowed-tools 膨胀,违反宪法原则 II 的"只允许必要工具"

### 备选方案(已否决)

- ❌ 拆成 5 个工具(send/validate/resolve_search/messages_mget/messages_send):lark-cli 的 messages-search/mget/send 在 my-skills 中是独立 Bash 工具,但 logSkills 不再走 lark-cli,这些能力内化到 chat_resolver 即可
- ❌ 保持单工具不拆:1702 行逻辑塞一个工具,参数会超过 10 个,MCP 工具签名可读性差

---

## R-002: channel/lanaya/cif 无 HTTP controller 项目的处理策略

### 背景

spec FR-017 要求在 implement 阶段判断这 3 个项目是否为 RPC 服务或纯数据层。已扫描确认:

| 项目 | @Service 类样本 | 结论 |
|---|---|---|
| channel | `InnerService.java`、`SettlementCostServiceImpl.java`、`CompanyServiceImpl.java` | Spring @Service RPC 服务 |
| lanaya | `AdvertiserOutBandServiceImpl.java`、`XwdHouseLabelServiceImpl.java`、`XwdTicketLabelServiceImpl.java` | Spring @Service RPC 服务 |
| cif | `SnrUserNormalPasswordServiceImpl.java` | Spring @Service RPC 服务 |

### 决策

**3 个项目纳入对应 module,但在流程追踪入口表中标注「RPC 服务入口」而非「HTTP Controller 入口」**:

| 项目 | 归属 module | 入口表标注 | 处理方式 |
|---|---|---|---|
| channel | `channel-access.md` | `RPC: InnerService` | 流程追踪入口表的 `方法入口` 列写 `@Service 类名#方法名`,`serviceName` 列写 CLS 中的服务名(如 `channel`),`日志锚点` 列写 RPC 调用前后的日志 |
| lanaya | `gateway-guide.md` | `RPC: AdvertiserOutBandService` | 同上 |
| cif | `order-account.md` | `RPC: SnrUserNormalPasswordService` | 同上 |

### 理由

1. **RPC 服务也有日志**:虽然无 HTTP 入口,但 @Service 方法被调用时同样会打印日志(通常通过 Dubbo Filter 或 AOP),CLS 中可按 `serviceName:"channel"` 查询
2. **业务链路可能跨 RPC**:例如 order 服务调 channel 服务的 `SettlementCostService`,追踪链路时需要 channel 的 RPC 入口锚点
3. **表格骨架不变**:仍然用 `场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明` 六列,只是 `方法入口` 列的值从 `Controller#method` 变成 `@Service#method`

### 备选方案(已否决)

- ❌ 移出 modules 只在 common 索引中列出:会丢失 RPC 服务的日志追踪能力,业务链路跨 RPC 时无法定位
- ❌ 单独建 `rpc-services.md` module:违反 6 个 module 的分组决策,且 RPC 服务与 HTTP 入口在业务上属于同一域

---

## R-003: hermes_venv 依赖清单确认

### 背景

宪法原则 IV 要求依赖包必须装在 hermes_venv。plan.md Technical Context 列出 5 个依赖,需逐一确认。

### 决策

已通过 `hermes_venv/bin/python3 -c "import ..."` 实测:

| 依赖包 | 状态 | 版本 | 用途 |
|---|---|---|---|
| `mcp` (含 FastMCP) | ✅ 可用 | `from mcp.server.fastmcp import FastMCP` 成功 | MCP Server 框架 |
| `requests` | ✅ 可用 | 2.34.2 | CLS HTTP API + 飞书 OpenAPI |
| `python-dotenv` | ✅ 可用 | `import dotenv` 成功 | 加载 ~/.hermes/.env |
| `pyyaml` | ✅ 可用 | 6.0.3 | config.yaml 读写 |
| `pytest` | ❌ 缺失 | - | 测试框架 |

### 行动

**implement 阶段第一个任务**:安装 pytest 到 hermes_venv:

```bash
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/pip install pytest
```

不在 spec/plan 阶段执行,因为宪法原则 V 要求按 tasks.md 顺序执行,且安装依赖属于 implement 阶段动作。

### 备选方案(已否决)

- ❌ 用 hermes_venv 已有的 `unittest` 替代 pytest:my-skills 的 5 个测试文件都用 pytest 风格(assert + fixtures),迁移成本高
- ❌ 为 logSkills 单独建 venv:违反宪法原则 IV

---

## R-004: horae MCP Server 模式参照(补充调研)

### 背景

宪法原则 II 要求 logskills_log 与 horae 现有 6 个 server 同模式。需确认"同模式"的具体内容。

### 决策

已扫描 horae 的 `hermes_mcp/db_server.py` 头部,确认标准模式:

```python
#!/usr/bin/env python3
import argparse, json, os, sys
# 项目根目录加入 sys.path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_script_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)
# 加载 .env
from dotenv import load_dotenv
_env_path = os.path.join(_project_root, '.env')
if os.path.exists(_env_path):
    load_dotenv(_env_path)
else:
    load_dotenv()  # 回退到 ~/.hermes/.env
from mcp.server.fastmcp import FastMCP
# stderr 业务日志
def _log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] [logskills-log] {msg}", file=sys.stderr, flush=True)
mcp = FastMCP("logskills_log")
# 注册工具
@mcp.tool()
def query(...): ...
if __name__ == "__main__":
    mcp.run()  # stdio
```

### config.yaml 注册项格式(参照 horae-db)

```yaml
mcp_servers:
  logskills_log:
    command: /Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3
    args:
    - /Users/longxiaoqiang/PycharmProjects/logSkills/server/logskills_log/server.py
    - --log-level
    - none
    enabled: true
```

### 理由

- **sys.path 注入**:让 `from lib.feishu_client import ...` 等 import 能工作
- **.env 双路径**:优先项目根目录,回退到 `~/.hermes/.env`(宪法原则 IV 的凭证复用)
- **stderr 日志**:stdout 被 MCP 协议占用,业务日志必须走 stderr(会写入 `~/.hermes/logs/mcp-stderr.log`)
- **`--log-level none`**:与 horae 现有 server 一致,抑制 FastMCP 框架日志,只保留业务日志

---

## R-005: 14 个业务项目的 serviceName 映射(补充调研)

### 背景

my-skills 的 SKILL.md 有一张「日志服务名和项目名映射关系表」,把 CLS 的 `serviceName` 映射到本地项目名。新业务领域需要重建这张表。

### 决策

已扫描 14 个项目的 controller 顶层路径和 pom.xml artifactId,推导出初步映射(implement 阶段需用 scan_controllers.py 校准):

| module | 项目 | CLS serviceName(推测) | 别名 |
|---|---|---|---|
| loan-core | H5LoanProject | `h5-loan` | 借款服务,借款,H5借款 |
| channel-access | zeus | `zeus` | 渠道服务,zeus |
| channel-access | weixin_h5api | `weixin-h5api` | 微信H5,微信API |
| channel-access | channel | `channel` | 渠道RPC,渠道服务 |
| traffic-product | thor | `thor` | 流量平台,thor |
| traffic-product | zeus-platform-service-impl | `zeus-platform` | 平台服务,zeus-platform |
| order-account | order | `order` | 订单服务,订单 |
| order-account | guide-order | `guide-order` | 引导订单 |
| order-account | guide-account | `guide-account` | 引导账户 |
| order-account | cif | `cif` | 客户信息,客户档案 |
| ops-backend | bossmgr | `bossmgr` | 运营后台,boss |
| gateway-guide | lanaya-api | `lanaya-api` | Lanaya API,网关API |
| gateway-guide | lanayafront | `lanaya-front` | Lanaya前置,网关前置 |
| gateway-guide | lanaya | `lanaya` | Lanaya RPC,网关RPC |

### 理由

- **serviceName 推测规则**:取 pom.xml artifactId 的 kebab-case,或取项目目录名的 kebab-case
- **别名推导**:从 README 首行 + controller 顶层路径推导中文别名
- **implement 阶段校准**:scan_controllers.py 扫描每个项目的 application.yml/dubbo 配置,确认实际注册到 CLS 的 serviceName

### 备选方案(已否决)

- ❌ 在 spec/plan 阶段就固定 serviceName:用户明确决策"由我在 implement 阶段直接扫描 controller 提取",提前固定会偏离决策
- ❌ 沿用 my-skills 的服务映射表:my-skills 覆盖的是客户订单组服务(order/protocol/h5-loan/cif 等),与 logSkills 的 6 个业务域分组不一致

---

## Re-check: Constitution Check Post-Research

Phase 0 研究完成后重新核对宪法:

| 原则 | Phase 0 前状态 | Phase 0 后状态 | 变化 |
|---|---|---|---|
| I. my-skills 只读 | ✅ PASS | ✅ PASS | 无变化,research 全程只读扫描 |
| II. MCP 直连优先 | ✅ PASS(有风险) | ✅ PASS | send_feishu_card 拆分方案明确(R-001),不违反原则 |
| III. References 骨架复用 | ✅ PASS(有风险) | ✅ PASS | channel/lanaya/cif 纳入 module 但标注 RPC(R-002),表格骨架不变 |
| IV. stdio + hermes_venv | ✅ PASS(有风险) | ✅ PASS | pytest 缺失但可在 implement 安装(R-003),不影响 stdio + hermes_venv 模式 |
| V. Spec-Kit 工作流 | ✅ PASS | ✅ PASS | 无变化 |

**结论**:无宪法违反,可进入 Phase 1 设计。
