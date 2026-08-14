# Module: customer-order(客户订单服务)

## 覆盖项目

| 项目名 | serviceName | 入口模式 | 仓库路径 |
|--------|-------------|---------|---------|
| order | `order` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/order |
| cif | `cif` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/cif |

## 意图分类

- 对公账户管理(order Dubbo): 新增 / 状态变更 / 凭证上传
- 密码服务(cif Dubbo): 初始化 / 修改 / 校验

## 流程追踪入口表

| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 新增对公账号 | @Service CorporateAccountServiceImpl#addCorporateAccountInfo | `新增对公账号请求参数：{}` | `serviceName:"order" AND message:"新增对公账号"` | 新增成功率 | RPC 入口(order 无 controller) |
| 对公状态变更 | @Service CorporateAccountServiceImpl#updateCorporateAccountStatus | `申请定单状态变更数据失败!!` | `serviceName:"order" AND message:"定单状态变更"` | 变更失败率 | RPC 入口(order 无 controller) |
| 对公凭证上传 | @Service CorporateAccountServiceImpl#uploadCredentialFile | `对公凭证上传请求申请单号参数：{}` | `serviceName:"order" AND message:"对公凭证上传"` | 上传成功率 | RPC 入口(order 无 controller) |
| 密码初始化 | @Service SnrUserNormalPasswordServiceImpl#initPassword | `[initPassword].request【{}】` | `serviceName:"cif" AND message:"initPassword"` | 初始化成功率 | RPC 入口(cif 无 controller) |
| 密码修改 | @Service SnrUserNormalPasswordServiceImpl#modifyPassword | `[modifyPassword].request【{}】` | `serviceName:"cif" AND message:"modifyPassword"` | 修改成功率 | RPC 入口(cif 无 controller) |
| 密码校验 | @Service SnrUserNormalPasswordServiceImpl#checkPassword | `[checkPassword].request【{}】` | `serviceName:"cif" AND message:"checkPassword"` | 校验成功率 | RPC 入口(cif 无 controller) |

## RPC 服务说明

`order`(113 个 @Service 文件)和 `cif`(1 个 @Service 文件)项目无 `controller` 目录,通过 Spring `@Service` 注解暴露 Dubbo 接口。方法入口格式为 `@Service ClassName#method`。详见 `common/trace-dubbo-profile-filter.md`。

## 常见诊断模式

### 对公账户状态变更失败

```text
1. 用申请单号查 order 的 updateCorporateAccountStatus 日志
2. 检查 "申请定单状态变更数据失败" 关键词
3. 检查订单当前状态是否允许变更
4. 检查下游 guide-order 是否返回成功
```

### 密码服务异常

```text
1. 用客户号查 cif 的 initPassword/modifyPassword/checkPassword 日志
2. 检查 executeService 的 start/end 标记是否完整
3. 检查密码策略是否满足
4. 检查加密算法是否一致
```

## 上下游依赖

- **order(RPC)** → cif(客户信息)
- **cif(RPC)** → 被 guide-order/guide-account/h5-loan/lanaya-api 等调用
- 线程特征: `DubboServerHandler-*`(RPC 入口)
