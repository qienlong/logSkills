# Module: traffic-flow(引流/流量对接)

## 覆盖项目

| 项目名 | serviceName | 入口模式 | 仓库路径 |
|--------|-------------|---------|---------|
| thor | `thor-app-gateway` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/thor |
| thor | `thor-app-job` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/thor |
| thor | `thor-app-web` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/thor |
| zeus | `zeusapi` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/zeus |
| zeus-platform-service-impl | `zeus-platform-service` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/zeus-platform-service-impl |

## 意图分类

- 榕树渠道 API(zeusapi HTTP): 签名验证 / 授信 / 借款 / 提现 / 还款
- 数据序列化配置(thor-app-gateway/thor-app-job/thor-app-web HTTP): 节点增删改查
- 逾期通知(zeus-platform-service Dubbo): 度小满资金流处理
- API 协议(zeus-platform-service Dubbo): PDF 协议列表查询
- 滴滴借款(zeus-platform-service Dubbo): 绑卡申请 / 确认

## 流程追踪入口表

| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 榕树账户消息查询 | ApiController#queryAccountMsg | `rongShuApiSwitchs：{}` | `serviceName:"zeusapi" AND message:"rongShuApiSwitchs"` | 查询成功率 | HTTP 入口 |
| 榕树授信查询 | ApiController#sendQueryCredit | `cid:{},channelCode:{}` | `serviceName:"zeusapi" AND message:"sendQueryCredit"` | 授信成功率 | HTTP 入口 |
| 榕树借款确认 | ApiController#confirmLoan | `rongShuApiSwitch：{}` | `serviceName:"zeusapi" AND message:"confirmLoan"` | 确认成功率 | HTTP 入口 |
| 榕树提现 | ApiController#withDraw | `withDraw 榕树提现接口，验证签名失败!` | `serviceName:"zeusapi" AND message:"withDraw"` | 签名失败率 | HTTP 入口 |
| 新增节点 | DataSerializeConfigController#save | `新增节点入参:{}` | `serviceName:"thor-app-gateway" AND message:"新增节点"` | 新增成功率 | HTTP 入口 |
| 新增根节点 | DataSerializeConfigController#saveRoot | `新增根节点入参:{}` | `serviceName:"thor-app-gateway" AND message:"新增根节点"` | 新增成功率 | HTTP 入口 |
| 修改节点 | DataSerializeConfigController#update | `修改节点入参:{}` | `serviceName:"thor-app-gateway" AND message:"修改节点"` | 修改成功率 | HTTP 入口 |
| 删除节点 | DataSerializeConfigController#delete | `删除节点入参:{}` | `serviceName:"thor-app-gateway" AND message:"删除节点"` | 删除成功率 | HTTP 入口 |
| 配置明细查询 | DataSerializeConfigController#detail | `配置明细查询入参:{}` | `serviceName:"thor-app-gateway" AND message:"配置明细查询"` | 查询成功率 | HTTP 入口 |
| 度小满逾期通知 | @Service OverdueNoticeServiceImpl#resultNotice | `[度小满]度小满无资金流入库处理失败!` | `serviceName:"zeus-platform-service" AND message:"度小满"` | 处理失败率 | RPC 入口(zeus-platform-service 无 controller) |
| PDF 协议查询 | @Service ApiProtocolServiceImpl#queryPdfProtocolList | `当前订单信息不存在。订单号:{}` | `serviceName:"zeus-platform-service" AND message:"订单信息不存在"` | 订单缺失率 | RPC 入口(zeus-platform-service 无 controller) |
| 滴滴绑卡申请 | @Service DidiApiLoanServiceImpl#bindBankCardApply | `[滴滴绑卡]，当前订单信息不存在。滴滴订单号:{}` | `serviceName:"zeus-platform-service" AND message:"滴滴绑卡"` | 绑卡失败率 | RPC 入口(zeus-platform-service 无 controller) |

## RPC 服务说明

`zeus-platform-service-impl` 项目无 `controller` 目录,通过 Spring `@Service` 注解暴露 Dubbo 接口(31 个 @Service 文件)。方法入口格式为 `@Service ClassName#method`。详见 `common/trace-dubbo-profile-filter.md`。

## 常见诊断模式

### 榕树接口签名失败

```text
1. 用 cid 查 zeusapi 的 withDraw/confirmRepay 日志
2. 检查 "验证签名失败" 关键词
3. 检查请求参数是否被篡改
4. 检查渠道密钥是否过期
```

### 度小满资金流入库失败

```text
1. 查 zeus-platform-service 的 resultNotice 日志
2. 检查 "度小满无资金流入库处理失败" 关键词
3. 检查 result 参数是否包含有效资金流数据
4. 检查入库目标表是否可写
```

### 滴滴绑卡失败

```text
1. 用滴滴订单号查 bindBankCardApply 日志
2. 检查 "当前订单信息不存在" 关键词
3. 检查订单是否已同步到本地库
4. 检查 bindBankCardConfrim 是否重试
```

## 上下游依赖

- **zeusapi(HTTP)** → channel(RPC,合作公司)、weixin-h5api(RPC,银行卡)
- **thor-app-gateway/thor-app-job/thor-app-web(HTTP)** → 数据序列化存储
- **zeus-platform-service(RPC)** → order(订单)、cif(客户信息)
- 线程特征: `http-nio-8080-exec-*`(HTTP) → `DubboServerHandler-*`(RPC)
