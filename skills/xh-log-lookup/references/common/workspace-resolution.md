# Workspace 路径解析

## When To Use

`mcp__logskills_log__resolve_workspace` 工具用于维护 serviceName → 项目名 → 本地仓库路径的映射表。在以下场景使用:

- module reference 的方法入口需要扫描项目源码时
- validate_query_anchors 需要定位项目仓库时
- 新克隆项目后更新映射表

## MCP 工具签名

```text
mcp__logskills_log__resolve_workspace(
    check: bool = False,    # 只检查映射表是否有效,不更新
    update: bool = False,   # 扫描 XH_WORKSPACE_ROOTS 更新映射表
) -> dict
```

## 配置文件

`server/logskills_log/config/workspace_roots.json`:

```json
{
  "workspace_roots": ["/Users/longxiaoqiang/IdeaProjects"],
  "mappings": [
    {
      "service_name": "h5-loan",
      "project": "H5LoanProject",
      "repo_path": "/Users/longxiaoqiang/IdeaProjects/H5LoanProject",
      "valid": true
    }
  ],
  "updated_at": "2026-07-20T14:00:00"
}
```

## 23 个服务映射

| service_name | project | repo_path | 业务域 module |
|-------------|---------|-----------|--------------|
| `h5-loan` | H5LoanProject | /Users/longxiaoqiang/IdeaProjects/H5LoanProject | light-asset |
| `zeusapi` | zeus | /Users/longxiaoqiang/IdeaProjects/zeus | traffic-flow |
| `weixin-h5api` | weixin_h5api | /Users/longxiaoqiang/IdeaProjects/weixin_h5api | light-asset |
| `channel` | channel | /Users/longxiaoqiang/IdeaProjects/channel | promotion-channel (RPC) |
| `thor-app-gateway` | thor | /Users/longxiaoqiang/IdeaProjects/thor | traffic-flow |
| `thor-app-job` | thor | /Users/longxiaoqiang/IdeaProjects/thor | traffic-flow |
| `thor-app-web` | thor | /Users/longxiaoqiang/IdeaProjects/thor | traffic-flow |
| `zeus-platform-service` | zeus-platform-service-impl | /Users/longxiaoqiang/IdeaProjects/zeus-platform-service-impl | traffic-flow (RPC) |
| `order` | order | /Users/longxiaoqiang/IdeaProjects/order | customer-order |
| `guide-order` | guide-order | /Users/longxiaoqiang/IdeaProjects/guide-order | light-asset |
| `guide-account` | guide-account | /Users/longxiaoqiang/IdeaProjects/guide-account | light-asset |
| `cif` | cif | /Users/longxiaoqiang/IdeaProjects/cif | customer-order (RPC) |
| `boss-mgr-api` | bossmgr | /Users/longxiaoqiang/IdeaProjects/bossmgr | promotion-channel |
| `lanaya-api` | lanaya-api | /Users/longxiaoqiang/IdeaProjects/lanaya-api | light-asset |
| `lanaya-front` | lanayafront | /Users/longxiaoqiang/IdeaProjects/lanayafront | light-asset |
| `lanaya` | lanaya | /Users/longxiaoqiang/IdeaProjects/lanaya | light-asset (RPC) |
| `lanaya-mgr-api` | lanayamgr | /Users/longxiaoqiang/IdeaProjects/lanayamgr | light-asset (RPC) |
| `janus-web-mgt` | janus | /Users/longxiaoqiang/IdeaProjects/janus | janus |
| `janus-web-janus` | janus | /Users/longxiaoqiang/IdeaProjects/janus | janus |
| `janus-web-openapi` | janus | /Users/longxiaoqiang/IdeaProjects/janus | janus |
| `ops-webadmin` | ops5.0-server | /Users/longxiaoqiang/IdeaProjects/ops5.0-server | ops |
| `ops-api` | ops5.0-server | /Users/longxiaoqiang/IdeaProjects/ops5.0-server | ops |
| `ops-rest` | ops5.0-server | /Users/longxiaoqiang/IdeaProjects/ops5.0-server | ops |

## 信任的仓库标记

`_is_trusted_repo()` 通过以下标记文件判断路径是否是有效仓库:

- `.git`
- `pom.xml`(Maven Java 项目)
- `build.gradle`(Gradle 项目)
- `settings.gradle`
- `package.json`(Node.js 项目)

## 环境变量

`XH_WORKSPACE_ROOTS`(可选,路径分隔符分隔)用于补充 workspace_roots 列表。工具会合并配置文件中的 roots 和环境变量中的 roots。

## 返回结构

```json
{
  "workspace_roots": ["/Users/longxiaoqiang/IdeaProjects"],
  "mappings": [...],
  "invalid_count": 0,
  "updated_at": "2026-07-20T14:00:00"
}
```

`invalid_count > 0` 表示有映射的 repo_path 不存在或不是有效仓库,需运行 `update=true` 重新扫描。

## 使用流程

1. **首次使用**: `resolve_workspace(check=true)` 检查所有映射是否有效。
2. **有失效映射**: `resolve_workspace(update=true)` 扫描 workspace_roots 下的项目目录,自动修复路径。
3. **新克隆项目**: 直接修改 `workspace_roots.json` 或设置 `XH_WORKSPACE_ROOTS` 环境变量后 `update=true`。

## RPC 服务说明

`channel`、`cif`、`lanaya` 这 3 个项目无 HTTP controller(research R-002),是 Spring `@Service` 注解的 Dubbo RPC 服务。在 module reference 中方法入口需标注 `RPC:` 或 `@Service` 前缀。
