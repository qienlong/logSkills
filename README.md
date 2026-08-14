# logSkills

将 my-skills 项目的 skills 集成到本地 Hermes gateway agent。产物落在 logSkills,my-skills 保持只读参照。

## 环境依赖

- **Python**: 3.12(复用 `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3`)
- **MCP 框架**: `mcp.server.fastmcp.FastMCP`(已装在 hermes_venv)
- **依赖包**: `requests` / `python-dotenv` / `pyyaml`(已装在 hermes_venv);`pytest` 9.1.1(已装)
- **运行平台**: macOS
- **凭证文件**: `~/.hermes/.env`(含 CLS topic_id、飞书 app_id/app_secret/chat_id 等)

## 目录结构

```
logSkills/
├── skills/                          # 1 个 skill
│   └── xh-log-lookup/               # 日志查询主控(P1 MVP)
│   │   ├── SKILL.md                 # frontmatter + 5 章节正文
│   │   └── references/
│   │       ├── common/              # 12 个通用 reference
│   │       └── modules/             # 7 个 module reference(6 个业务域 + 1 个专项链路)
├── server/logskills_log/            # 单一 MCP Server
│   ├── server.py                    # FastMCP 入口(stdio)
│   ├── tools/                       # 6 个 MCP 工具
│   │   ├── cls_query.py             # query
│   │   ├── send_feishu_card.py      # send_feishu_card
│   │   ├── validate_card_schema.py  # validate_card_schema
│   │   ├── validate_query_anchors.py # validate_query_anchors
│   │   ├── resolve_workspace.py     # resolve_workspace
│   │   └── argus_session.py         # argus_session(仅 macOS)
│   ├── lib/                         # 共享内部库
│   │   ├── cls_api.py               # CLS HTTP API client
│   │   ├── feishu_card_schema.py    # 飞书卡片 schema
│   │   ├── feishu_client.py         # 飞书 OpenAPI client
│   │   └── chat_resolver.py         # chat_id 反查
│   └── config/workspace_roots.json  # 项目路径映射表
├── scripts/                         # 一次性脚本(不进 allowed-tools)
│   └── scan_controllers.py          # controller/@Service 入口扫描
├── tests/                           # pytest 测试
│   ├── conftest.py                  # 共享 fixtures
│   ├── unit/                        # 单元测试
│   └── module/                      # 模块测试
├── config/hermes-mcp-registration.yaml  # Hermes config 追加片段
└── specs/001-hermes-skill-integration/  # spec-kit 产物
```

## 安装步骤

### 1. 确认 hermes_venv 可用

```bash
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 --version
# 预期: Python 3.12.x
```

### 2. 确认依赖已装

```bash
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -c "
import mcp, requests, dotenv, yaml, pytest
print('all deps OK')
"
```

### 3. 确认凭证文件存在

```bash
ls -la ~/.hermes/.env
# 预期: 文件存在,含 CLS_TOPIC_ID_PROD / FEISHU_APP_ID / FEISHU_APP_SECRET / FEISHU_CHAT_ID 等
```

### 4. 合并 MCP Server 注册到 Hermes

```bash
# 备份原配置
cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak.$(date +%Y%m%d)

# 查看 logSkills 提供的注册片段
cat config/hermes-mcp-registration.yaml

# 手动将 config/hermes-mcp-registration.yaml 的 logskills_log 项追加到 ~/.hermes/config.yaml 的 mcp_servers 字段下
# 或用 yq 合并:
# yq -i '.mcp_servers.logskills_log = load("config/hermes-mcp-registration.yaml").logskills_log' ~/.hermes/config.yaml
```

注册片段关键字段:
- `command`: `/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3`
- `args`: `[server/logskills_log/server.py, --log-level, none]`
- `enabled`: `true`

### 5. 注册 skill 目录到 Hermes

MCP Server 注册只让 6 个工具可用,SKILL.md(xh-log-lookup)还需加到 Hermes 的 `skills.external_dirs` 才能被发现和路由。

```bash
# 把 logSkills/skills/ 加到 ~/.hermes/config.yaml 的 skills.external_dirs 列表
# 手动编辑:在 skills.external_dirs 下追加一行
#   - /Users/longxiaoqiang/PycharmProjects/logSkills/skills
# 或用 Python 脚本追加:
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -c "
import yaml
p = '/Users/longxiaoqiang/.hermes/config.yaml'
with open(p) as f:
    cfg = yaml.safe_load(f)
ext = cfg.setdefault('skills', {}).setdefault('external_dirs', [])
new_dir = '/Users/longxiaoqiang/PycharmProjects/logSkills/skills'
if new_dir not in ext:
    ext.append(new_dir)
with open(p, 'w') as f:
    yaml.dump(cfg, f, default_flow_style=False, allow_unicode=True, sort_keys=False, width=120)
print('skills.external_dirs:')
for d in cfg['skills']['external_dirs']:
    print(f'  - {d}')
"
```

预期 `skills.external_dirs` 含两项:
- `/Users/longxiaoqiang/PycharmProjects/horae/hermes_skills`(原有)
- `/Users/longxiaoqiang/PycharmProjects/logSkills/skills`(新增)

### 6. 验证 MCP Server 可启动

```bash
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 server/logskills_log/server.py --help
# 预期: 无 ImportError,显示 --log-level 选项
```

### 7. 重启 Hermes,验证工具 + skill 加载

在 Hermes agent 中说"列出 logskills_log 可用的工具",预期返回 6 个工具:
1. `query` — CLS 日志查询
2. `send_feishu_card` — 发飞书卡片
3. `validate_card_schema` — 卡片 schema 校验
4. `validate_query_anchors` — 查询锚点校验
5. `resolve_workspace` — 项目路径解析
6. `argus_session` — SSO 会话管理(仅 macOS)

在 Hermes agent 中说"列出可用的 skills",预期含 1 个新 skill:
- `xh-log-lookup` — 日志查询主控

## 开发指南

### 运行测试

```bash
# 全量测试
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -m pytest tests/ -v

# 仅单元测试
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -m pytest tests/unit/ -v

# 仅模块测试
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -m pytest tests/module/ -v
```

### 添加新的 MCP 工具

1. 在 `server/logskills_log/tools/` 下创建 `new_tool.py`
2. 实现 `register(mcp, log_fn)` 函数,内部用 `@mcp.tool()` 装饰器注册
3. 在 `server/logskills_log/server.py` 追加 `from tools import new_tool` + `new_tool.register(mcp, _log)`
4. 在对应 SKILL.md 的 `allowed-tools` 追加 `mcp__logskills_log__new_tool`
5. 运行 `python3 server/logskills_log/server.py --help` 验证无 ImportError

### 重新扫描业务入口

当 17 个 Java 项目的 controller/@Service 入口有变更时,重新扫描入口:

```bash
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 scripts/scan_controllers.py
# 输出 17 个项目的 controller/@Service 入口清单
# 据此更新 skills/xh-log-lookup/references/modules/*.md
```

### 锚点校验

验证 module reference 的方法入口与项目源码匹配:

```bash
# 在 Hermes agent 中调用 validate_query_anchors 工具
# 或直接运行:
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -c "
import sys; sys.path.insert(0, 'server/logskills_log')
from tools.validate_query_anchors import _parse_module_entries, _validate_entry
from pathlib import Path
for md in sorted(Path('skills/xh-log-lookup/references/modules').glob('*.md')):
    for entry in _parse_module_entries(md):
        r = _validate_entry(entry, md.stem, lambda m: None)
        if r['status'] != 'VALID':
            print(f'{r[\"status\"]:7s} {md.name} | {entry[\"scene\"]}')
"
```

## 宪法约束

本项目遵循 `.specify/memory/constitution.md` v1.0.0 的五条核心原则:

1. **my-skills 只读参照** — 产物全部落在 logSkills,不修改 my-skills
2. **MCP 直连优先** — SKILL.md allowed-tools 只含 MCP 工具名 + 内置工具,无 `Bash(python3 ...)`
3. **References 骨架复用** — 保留 modules/+common/ 分层和表格骨架
4. **stdio + hermes_venv 复用** — MCP Server 走 stdio,复用 hermes_venv
5. **Spec-Kit 工作流强制** — specify → plan → tasks → implement → analyze

## 故障排查

### MCP Server 启动失败

**症状**: Hermes 报 "logskills_log server failed to start"

**排查**:
```bash
# 1. 手动启动 server 看错误
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 server/logskills_log/server.py --log-level debug
# 预期: 看到 "[logskills-log] MCP Server starting" 日志(stderr)

# 2. 检查依赖
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -c "from mcp.server.fastmcp import FastMCP; print('OK')"

# 3. 检查 .env 加载
ls -la ~/.hermes/.env
```

### CLS 查询返回 api_failed

**症状**: `query` 工具返回 `source=api_failed`

**排查**:
- `error` 含 "URLError" → 网络/VPN 问题,确认能访问 `datasight-1300455117.internal.clsconsole.tencent-cloud.com`
- `error` 含 "URLError" → 网络/VPN 问题,确认能访问 `datasight-1300455117.internal.clsconsole.tencent-cloud.com`
- `error` 含 "login"/"302"/"redirect" → 登录态异常,使用返回的 `cls_url` 在可访问 CLS 的浏览器中排查
- `error` 含 "JSONDecodeError" → CLS 返回非 JSON,检查 `cls_url` 对应页面和当前网络/登录状态

### 飞书卡片发送失败

**症状**: `send_feishu_card` 工具返回错误

**排查**:
- 检查 `~/.hermes/.env` 含 `FEISHU_APP_ID` / `FEISHU_APP_SECRET` / `FEISHU_CHAT_ID`
- 检查 `chat_id` 是否有效:用 `--resolve-chat` 反查
- 检查 `data` 是否符合 5 字段 schema:先用 `validate_card_schema` 预检

### 测试失败

**症状**: `pytest` 报错

**排查**:
```bash
# 确认 hermes_venv python3 可用
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -m pytest --version

# 查看具体失败用例
/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3 -m pytest tests/ -v --tb=short
```

### Hermes agent 找不到 skill

**症状**: 在 Hermes 中说"查日志"但 agent 未路由到 `xh-log-lookup`

**排查**:
- 确认 `skills/*/SKILL.md` 的 `description` 含相关关键词
- 确认 `disable: false`(未禁用)
- 确认 Hermes 已重启加载新 skill 配置
- 查看 `specs/001-hermes-skill-integration/quickstart.md` 的验证场景

## 相关文档

- [spec.md](specs/001-hermes-skill-integration/spec.md) — 功能规格
- [plan.md](specs/001-hermes-skill-integration/plan.md) — 实现计划
- [tasks.md](specs/001-hermes-skill-integration/tasks.md) — 任务清单
- [quickstart.md](specs/001-hermes-skill-integration/quickstart.md) — 快速验证指南(8 个场景)
- [constitution.md](.specify/memory/constitution.md) — 项目宪法 v1.0.0
