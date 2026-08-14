# 查询锚点校验

## When To Use

`mcp__logskills_log__validate_query_anchors` 工具用于校验 `references/modules/*.md` 中的流程追踪入口表是否与当前代码匹配。在以下场景使用:

- 修改 module reference 后自检
- 代码大版本升级后批量校验

## MCP 工具签名

```text
mcp__logskills_log__validate_query_anchors(
    all: bool = True,        # 校验所有 module
    summary: bool = False,   # 只输出汇总,不输出每条详情
    modules_dir: str = ".../skills/xh-log-lookup/references/modules",
) -> dict
```

## 入口表骨架(6 列)

每个 module reference 必须包含以下格式的入口表(宪法原则 III):

```markdown
| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 借款首页 | LoanController#loadHomePage | "进入借款首页" | serviceName:"h5-loan" AND message:"借款首页" | uv/pv | HTTP 入口 |
```

## 校验状态

| 状态 | 含义 | 触发条件 |
|------|------|---------|
| `VALID` | 入口有效 | 方法入口格式正确 + 方法名在项目源码中找到 + 日志锚点关键词在方法附近出现 |
| `STALE` | 入口过期 | 方法存在但日志锚点不匹配(代码已改,日志模板变了) |
| `MISSING` | 入口缺失 | 方法不存在、源码缺失或 serviceName 不匹配 |

## 方法入口格式

校验器支持以下格式:

| 格式 | 示例 | 说明 |
|------|------|------|
| `ClassName#method` | `LoanController#loadHomePage` | HTTP controller 入口 |
| `@Service ClassName#method` | `@Service SharingAgreementService#sharingAgreementNew` | RPC/Dubbo 服务入口 |
| `RPC: ClassName#method` | `RPC: CustomerInfoService#queryByIdCard` | RPC 入口(research R-002) |
| `HTTP: ClassName#method` | `HTTP: OrderController#create` | HTTP 入口(显式标注) |

## 返回结构

```json
{
  "total": 30,
  "valid": 25,
  "stale": 3,
  "missing": 2,
  "results": [
    {
      "module": "light-asset",
      "scene": "借款首页",
      "method_entry": "LoanController#loadHomePage",
      "log_anchor": "进入借款首页",
      "status": "VALID",
      "message": "MVP skip: 方法入口格式正确(LoanController#loadHomePage),完整校验需扫描项目源码"
    }
  ]
}
```

`summary=true` 时 `results` 只含 `module/scene/status` 三字段。

## MVP 阶段限制

MVP 实现只校验方法入口**格式**是否正确(能解析出 `ClassName#method`),不实际扫描项目源码。完整校验需要:

1. 通过 `resolve_workspace` 工具获取项目仓库路径
2. 在对应项目的 controller/service 目录 grep 方法名
3. 检查日志锚点关键词是否在方法体附近出现

完整校验逻辑在后续版本补全。

## 与 workspace_resolution 的关系

校验器需要知道每个 module 对应的项目仓库路径才能扫描源码。路径映射由 `resolve_workspace` 工具维护,配置文件在 `server/logskills_log/config/workspace_roots.json`。
