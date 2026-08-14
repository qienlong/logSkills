# Module: promotion-channel(客户经营平台/推广渠道管理)

## 覆盖项目

| 项目名 | serviceName | 入口模式 | 仓库路径 |
|--------|-------------|---------|---------|
| bossmgr | `boss-mgr-api` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/bossmgr |
| channel | `channel` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/channel |

## 意图分类

- 活动产品管理(bossmgr HTTP): 新增 / 删除 / 状态变更 / 兑换状态
- 活动项目管理(bossmgr HTTP): 新增 / 删除
- 广告位管理(bossmgr HTTP): 分组层级初始化
- 合作公司管理(channel Dubbo): 新增 / 更新 / 统计处理

## 流程追踪入口表

| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 活动产品新增 | ActivityProductController#saveAndUpdateProduct | `saveAndUpdateProduct customerInfo={}` | `serviceName:"boss-mgr-api" AND message:"saveAndUpdateProduct"` | 新增成功率 | HTTP 入口,路径 /saveAndUpdateProduct |
| 活动产品删除 | ActivityProductController#deleteProductById | `deleteProductById customerInfo={}` | `serviceName:"boss-mgr-api" AND message:"deleteProductById"` | 删除成功率 | HTTP 入口,路径 /deleteProductById |
| 产品状态变更 | ActivityProductController#changeProductStatus | `changeProductStatus customerInfo={}` | `serviceName:"boss-mgr-api" AND message:"changeProductStatus"` | 变更成功率 | HTTP 入口,路径 /changeProductStatus |
| 兑换状态变更 | ActivityProductController#changeProductExchangeStatusById | `changeProductExchangeStatusById customerInfo={}` | `serviceName:"boss-mgr-api" AND message:"changeProductExchangeStatusById"` | 变更成功率 | HTTP 入口,路径 /changeExchangeStatusById |
| 活动项目新增 | ActivityProjectController#saveAndUpdateProject | `saveAndUpdateProject request={}` | `serviceName:"boss-mgr-api" AND message:"saveAndUpdateProject"` | 新增成功率 | HTTP 入口,路径 /saveAndUpdateProject |
| 活动项目删除 | ActivityProjectController#deleteProjectById | `deleteProject request={}` | `serviceName:"boss-mgr-api" AND message:"deleteProject"` | 删除成功率 | HTTP 入口,路径 /deleteById |
| 广告分组初始化 | AdvController#initAdvGroupLevel | `initAdvGroupLevel ....` | `serviceName:"boss-mgr-api" AND message:"initAdvGroupLevel"` | 初始化成功率 | HTTP 入口,路径 /initAdvGroupLevel |
| 合作公司新增 | @Service CompanyServiceImpl#insertCompany | `参数校验通过，新增合作公司开始.` | `serviceName:"channel" AND message:"新增合作公司"` | 新增成功率 | RPC 入口(channel 无 controller) |
| 重新处理记录 | @Service ChannelStatisticsCrudServiceImpl#addProcessRecord | `添加重新处理记录失败` | `serviceName:"channel" AND message:"重新处理记录"` | 失败率 | RPC 入口(channel 无 controller) |

## RPC 服务说明

`channel` 项目无 `controller` 目录,通过 Spring `@Service` 注解暴露 Dubbo 接口。方法入口格式为 `@Service ClassName#method`。详见 `common/trace-dubbo-profile-filter.md`。

## 常见诊断模式

### 活动产品状态变更失败

```text
1. 用 productId 查 bossmgr 的 changeProductStatus 日志
2. 检查 "customerInfo" 参数是否完整
3. 检查产品当前状态是否允许变更
4. 检查操作人权限
```

### 活动项目删除失败

```text
1. 用 projectId 查 deleteProjectById 日志
2. 检查项目下是否有未结束的活动
3. 检查外键约束是否阻止删除
4. 检查操作人权限
```

### 渠道 RPC 调用失败

```text
1. 在 zeus 日志中找 CS 标记,定位调用的 channel 服务方法
2. 用 traceId 查 channel 服务的 SS/CR 日志
3. 检查 RPC 服务是否返回异常
4. 详见 common/trace-dubbo-profile-filter.md
```

## 上下游依赖

- **boss-mgr-api(HTTP)** → 数据库直连(运营后台主要操作 DB)
- **boss-mgr-api(HTTP)** → order(RPC,订单查询)、cif(RPC,客户信息)
- **channel(RPC)** → cif(客户信息)、order(订单)
- **channel(RPC)** → 被 zeus(HTTP)调用
- 线程特征: `http-nio-8080-exec-*`(bossmgr HTTP) → `DubboServerHandler-*`(channel RPC)
