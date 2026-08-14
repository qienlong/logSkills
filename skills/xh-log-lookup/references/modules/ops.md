# Module: ops(DevOps 运维平台)

## 覆盖项目

| 项目名 | serviceName | 入口模式 | 仓库路径 |
|--------|-------------|---------|---------|
| ops5.0-server | `ops-webadmin` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/ops5.0-server |
| ops5.0-server | `ops-api` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/ops5.0-server |
| ops5.0-server | `ops-rest` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/ops5.0-server |

## 意图分类

- 运维后台(ops-webadmin HTTP): 应用发布 / 配置管理 / 数据库管理 / 消息队列 / 加密密钥 / 文件传输 / 权限管理
- 运维 API(ops-api HTTP): 发布回调 / 配置同步 / 密钥查询加解密 / TDMQ 发消息 / 流程回调
- Janus 同步接收(ops-rest HTTP): 接收 Janus 同步的用户和组织数据

## 流程追踪入口表

| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 工作流当前状态 | WorkFlowController#currentStatus | `currentStatus 数据转换异常{}` | `serviceName:"ops-webadmin" AND message:"currentStatus"` | 查询成功率 | HTTP 入口 `/admin/workflow/currentStatus` |
| 工作流我的任务数 | WorkFlowController#myTaskCount | `请求流程中心失败 {}` | `serviceName:"ops-webadmin" AND message:"请求流程中心失败"` | 调用失败率 | HTTP 入口 `/admin/workflow/myTaskCount` |
| Web 发布工单新增 | RelJobWebController#add | 无稳定日志锚点(源码未见日志调用) | `serviceName:"ops-webadmin"` | 新增成功率 | HTTP 入口 `/admin/release/jobWeb/add` |
| Web 发布执行 | RelJobWebController#release | 无稳定日志锚点(源码未见日志调用) | `serviceName:"ops-webadmin"` | 发布成功率 | HTTP 入口 `/admin/release/jobWeb/rel` |
| SQL 工单新增 | DbSqlInfoController#add | 无稳定日志锚点(源码未见日志调用) | `serviceName:"ops-webadmin"` | 新增成功率 | HTTP 入口 `/admin/db/sqlInfo/add` |
| SFTP 账号创建 | SftpController#create | `create sftpAccountDTO: {}` | `serviceName:"ops-webadmin" AND message:"create sftpAccountDTO"` | 创建成功率 | HTTP 入口 `/admin/sftpAccount` |
| SFTP 账号删除 | SftpController#delete | `delete sftpAccount id: {}` | `serviceName:"ops-webadmin" AND message:"delete sftpAccount"` | 删除成功率 | HTTP 入口 `/admin/sftpAccount/delete` |
| SFTP 账号更新 | SftpController#update | `update sftpAccountDTO: {}` | `serviceName:"ops-webadmin" AND message:"update sftpAccountDTO"` | 更新成功率 | HTTP 入口 `/admin/sftpAccount/update` |
| 发布前端信息查询 | ReleaseController#findJobWebByJobId | `根据jobId查询前端发布信息参数:jobId:{}` | `serviceName:"ops-api" AND message:"根据jobId查询前端发布信息"` | 查询成功率 | HTTP 入口 `/release/getJobWeb` |
| 应用发布信息查询 | ReleaseController#findJobAppByJobId | `查询应用发布信息参数:jobId:{}` | `serviceName:"ops-api" AND message:"查询应用发布信息"` | 查询成功率 | HTTP 入口 `/release/getJobApp` |
| 数据库发布信息查询 | ReleaseController#findJobDbByJobId | `查询数据库发布信息参数:jobId:{}` | `serviceName:"ops-api" AND message:"查询数据库发布信息"` | 查询成功率 | HTTP 入口 `/release/getJobDb` |
| 应用发布状态更新 | ReleaseController#updateJobStatus | `修改应用发布状态请求参数:request:{}` | `serviceName:"ops-api" AND message:"修改应用发布状态"` | 更新成功率 | HTTP 入口 `/release/updateStatus` |
| 应用发布流程回调 | ReleaseController#callBackReleaseJob | `应用发布流程回调:{}` | `serviceName:"ops-api" AND message:"应用发布流程回调"` | 回调成功率 | HTTP 入口 `/release/callBackJob` |
| 发布清单查询 | ReleaseController#findJobListByFilter | `发布清单查询参数:过滤参数:{};排序参数:{};分页参数:{}` | `serviceName:"ops-api" AND message:"发布清单查询参数"` | 查询成功率 | HTTP 入口 `/release/jobList` |
| 配置审批流程回调 | ConfigureController#release | `配置审批流程回调参数:{}` | `serviceName:"ops-api" AND message:"配置审批流程回调"` | 回调成功率 | HTTP 入口 `/configure/release` |
| 密钥单个查询 | CryptoKeyController#queryInfoByKeyId | `单个查询密钥,请求参数={},请求应用={}` | `serviceName:"ops-api" AND message:"单个查询密钥"` | 查询成功率 | HTTP 入口 `/cryptoKey` |
| 密钥加密 | CryptoKeyController#encrypt | `jwe加密接口请求参数={},当前请求应用={}` | `serviceName:"ops-api" AND message:"jwe加密接口"` | 加密成功率 | HTTP 入口 `/cryptoKey/encrypt` |
| TDMQ 发送消息 | TdmqTopicController#sendMessage | `send pulsar msg dto={}` | `serviceName:"ops-api" AND message:"send pulsar msg"` | 发送成功率 | HTTP 入口 `/tdmqTopic/sendMessage` |
| 工作流回调 | WorkflowController#callBack | `流程回调参数:{}` | `serviceName:"ops-api" AND message:"流程回调参数"` | 回调成功率 | HTTP 入口 `/workflow/callBack` |
| 组织同步创建 | RestOrgController#create | `org create {}` | `serviceName:"ops-rest" AND message:"org create"` | 同步成功率 | HTTP 入口 `/Organizations/create` |
| 组织同步更新 | RestOrgController#update | `org update {}` / `org update success {}` | `serviceName:"ops-rest" AND message:"org update"` | 同步成功率 | HTTP 入口 `/Organizations/update` |
| 组织同步删除 | RestOrgController#delete | `org delete success {}` | `serviceName:"ops-rest" AND message:"org delete"` | 同步成功率 | HTTP 入口 `/Organizations/delete` |
| 用户同步创建 | RestUserInfoController#create | `user create {}` / `user create: insert {}` | `serviceName:"ops-rest" AND message:"user create"` | 同步成功率 | HTTP 入口 `/Users/create` |
| 用户同步更新 | RestUserInfoController#update | `user update success {}` | `serviceName:"ops-rest" AND message:"user update"` | 同步成功率 | HTTP 入口 `/Users/update` |
| 用户同步删除 | RestUserInfoController#delete | `user delete success {}` / `user delete 删除失败，数据不存在 {}` | `serviceName:"ops-rest" AND message:"user delete"` | 同步成功率 | HTTP 入口 `/Users/delete` |

## Controller 服务说明

`ops-webadmin`、`ops-api`、`ops-rest` 均已在生产 CLS 近 7 天用对应 `serviceName` 查询到 `source=api` 结果。源码入口位于 `ops5.0-server/app/app-webadmin`、`ops5.0-server/app/app-api`、`ops5.0-server/app/app-rest` 下的 Controller 类。

## 常见诊断模式

### 发布/配置/流程问题

```text
1. 发布类问题优先查 ops-api ReleaseController 或 ops-webadmin RelJobWebController
2. 配置审批查 ops-api ConfigureController#release
3. 流程回调查 ops-api WorkflowController#callBack 或 ops-webadmin WorkFlowController
4. 有 jobId/orderId/flowOrderId 时,优先用标识符查询
```

### Janus 用户/组织同步问题

```text
1. 用户同步查 ops-rest RestUserInfoController#create/update/delete
2. 组织同步查 ops-rest RestOrgController#create/update/delete
3. 用用户名、用户 ID、组织 ID 或同步时间窗口定位日志
4. 检查 success 日志和失败提示是否同时存在
```

## 上下游依赖

- **ops-webadmin(HTTP)** → ops5.0-server service 层,覆盖后台发布、DB、MQ、KMS、SFTP、权限等运维能力
- **ops-api(HTTP)** → 发布系统、配置中心、流程中心、KMS、TDMQ 等接口能力
- **ops-rest(HTTP)** → 接收 Janus 同步的组织和用户数据
