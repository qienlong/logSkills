# Module: janus(统一身份认证与授权管理)

## 覆盖项目

| 项目名 | serviceName | 入口模式 | 仓库路径 |
|--------|-------------|---------|---------|
| janus | `janus-web-mgt` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/janus |
| janus | `janus-web-janus` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/janus |
| janus | `janus-web-openapi` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/janus |

## 意图分类

- IAM 后台管理(janus-web-mgt HTTP): 组织架构 / 用户账号 / 应用系统 / 权限策略 / 密码策略
- Janus Web(janus-web-janus HTTP): 登录会话 / 个人资料 / 修改密码 / 动态口令
- Janus 对外 API(janus-web-openapi HTTP): OTP 校验 API

## 流程追踪入口表

| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 组织分页查询 | OrganizationsController#fetch | `fetch {}` | `serviceName:"janus-web-mgt" AND message:"fetch"` | 查询成功率 | HTTP 入口,源码为 debug 日志 |
| 组织新增 | OrganizationsController#insert | `-Add  :` | `serviceName:"janus-web-mgt" AND message:"-Add"` | 新增成功率 | HTTP 入口,源码为 debug 日志 |
| 组织更新 | OrganizationsController#update | `-update  :` | `serviceName:"janus-web-mgt" AND message:"-update"` | 更新成功率 | HTTP 入口,源码为 debug 日志 |
| 组织删除 | OrganizationsController#delete | `-delete  ids : {}` | `serviceName:"janus-web-mgt" AND message:"-delete"` | 删除成功率 | HTTP 入口,源码为 debug 日志 |
| 用户角色字典查询 | UserInfoController#fetchDictByRoleId | `-query fetchDictByRoleId  roleId :` | `serviceName:"janus-web-mgt" AND message:"fetchDictByRoleId"` | 查询成功率 | HTTP 入口,源码为 debug 日志 |
| 用户新增 | UserInfoController#insert | `-Add  :` | `serviceName:"janus-web-mgt" AND message:"-Add"` | 新增成功率 | HTTP 入口,源码为 debug 日志 |
| 用户修改密码 | UserInfoController#changePassword | `UserId {}` / `login fail , message {}` | `serviceName:"janus-web-mgt" AND message:"UserId"` | 修改成功率 | HTTP 入口,源码为 debug 日志 |
| 应用列表查询 | ApplicationsController#fetch | `List ` | `serviceName:"janus-web-mgt" AND message:"List"` | 查询成功率 | HTTP 入口,源码为 debug 日志 |
| 应用新增 | ApplicationsController#insert | `-Add  :` | `serviceName:"janus-web-mgt" AND message:"-Add"` | 新增成功率 | HTTP 入口,源码为 debug 日志 |
| 应用扩展属性更新 | ApplicationsController#updateExtendAttr | `-updateExtendAttr  id : {} , ExtendAttr : {}` | `serviceName:"janus-web-mgt" AND message:"updateExtendAttr"` | 更新成功率 | HTTP 入口,源码为 debug 日志 |
| 在线会话查询 | LoginSessionController#fetch | `history/session/fetch {}` | `serviceName:"janus-web-janus" AND message:"history/session/fetch"` | 查询成功率 | HTTP 入口,源码为 debug 日志 |
| 会话终止 | LoginSessionController#terminate | `terminate session Id {}` / `terminate Exception .` | `serviceName:"janus-web-janus" AND message:"terminate"` | 终止成功率 | HTTP 入口,源码为 trace/debug 日志 |
| 动态口令配置 | OneTimePasswordController#timebased | 无稳定日志锚点(源码未见日志调用) | `serviceName:"janus-web-janus"` | 配置成功率 | HTTP 入口,优先按 serviceName + 时间窗口排查 |
| 当前用户修改密码 | ChangePasswodController#changePasswod | 无稳定日志锚点(源码未见日志调用) | `serviceName:"janus-web-janus"` | 修改成功率 | HTTP 入口,优先按 serviceName + 时间窗口排查 |
| OTP 对外校验 | RestTimeBasedOtpController#getUser | 无稳定日志锚点(源码未见日志调用) | `serviceName:"janus-web-openapi"` | 校验成功率 | HTTP 入口,路径 `/api/otp/timebased/validate` |

## Controller 服务说明

`janus-web-mgt`、`janus-web-janus`、`janus-web-openapi` 均已在生产 CLS 近 7 天用对应 `serviceName` 查询到 `source=api` 结果。源码入口位于 `janus-webs/*/src/main/java` 下的 Controller 类。

## 常见诊断模式

### 组织/用户/应用管理异常

```text
1. 按问题对象选择 janus-web-mgt 的 OrganizationsController/UserInfoController/ApplicationsController 入口
2. 有明确用户、组织或应用标识时,用 serviceName + 标识符查询
3. 若使用 debug 日志锚点 0 命中,放宽为 serviceName + 时间窗口排查
4. 结合 traceId 查看同一请求的上下游日志
```

### 会话/密码/OTP 异常

```text
1. 会话管理查 janus-web-janus 的 LoginSessionController 日志
2. 修改密码和 OTP 配置若无稳定日志锚点,先按 serviceName + 时间窗口查最近日志
3. OTP 对外校验查 janus-web-openapi,优先结合调用时间和 username/token 相关上下文排查
```

## 上下游依赖

- **janus-web-mgt(HTTP)** → Janus 组织、用户、应用、权限、配置相关 service
- **janus-web-janus(HTTP)** → Janus 登录会话、用户资料、密码、OTP 相关 service
- **janus-web-openapi(HTTP)** → Janus OTP 校验能力
