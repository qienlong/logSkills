# Module: light-asset(导流/轻资产业务)

## 覆盖项目

| 项目名 | serviceName | 入口模式 | 仓库路径 |
|--------|-------------|---------|---------|
| H5LoanProject | `h5-loan` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/H5LoanProject |
| guide-order | `guide-order` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/guide-order |
| guide-account | `guide-account` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/guide-account |
| lanaya-api | `lanaya-api` | controller 目录 | /Users/longxiaoqiang/IdeaProjects/lanaya-api |
| weixin_h5api | `weixin-h5api` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/weixin_h5api |
| lanayafront | `lanaya-front` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/lanayafront |
| lanaya | `lanaya` | @Service Dubbo | /Users/longxiaoqiang/IdeaProjects/lanaya |

## 意图分类

- 导流借款分发(h5-loan HTTP → guide-order Dubbo): 借款渠道分发 / 授信被拒流程 / 渠道轮询 / 存量用户分发 / 联登地址 / 广告位 / 银行卡
- 渠道 API 借款(h5-loan HTTP → guide-order Dubbo): 可借款信息 / 借款试算 / 渠道跳转 / 确认借款 / 渠道协议 / 短信验证 / 负债查询
- 被拒导流(h5-loan HTTP → guide-order/guide-account/lanaya Dubbo): 被拒获额判断 / 被拒轮询借款 / 渠道额度 / 协议确认 / 弹窗
- 表单渠道/虚拟渠道(h5-loan HTTP → guide-order Dubbo): 协议签章 / 城市信息 / GPS定位 / 虚拟渠道借款试算下单
- 渠道评论/还款(h5-loan HTTP → guide-order/order Dubbo): 在架渠道 / 评星 / 订单提醒 / 还款计划试算确认
- 订单查询/签约/联运卡(guide-order Dubbo): 订单列表 / 还款订单 / 借还记录 / 联运卡授信 / 订单状态同步
- 授信扫描/额度管理(guide-account Dubbo): 授信终态扫描 / 额度失效检测 / 授信重推 / 获额判断
- 广告管理(lanaya-api HTTP): 广告列表 / 详情 / 注册点击
- 微信 H5 卡信息(weixin-h5api Dubbo): 银行卡 / 应还笔数 / 轻资产接口
- 苏宁/天猫通知(lanaya-front Dubbo): 授信 / 放款 / 批扣 / 订单状态
- 广告主接口(lanaya Dubbo): 对外接口 CRUD

## 流程追踪入口表

| 场景 | 方法入口 | 日志锚点/关键词 | 推荐查询 | 关键指标 | 说明 |
|------|---------|---------------|---------|---------|------|
| 导流借款渠道分发 | GuideLoanController#guideLoanChannelRule | `用户【{}】导流借款渠道分发参数为` | `serviceName:"h5-loan" AND message:"导流借款渠道分发"` | 分发成功率 | HTTP 入口→guide-order GuideLoanService |
| 授信被拒流程分发 | GuideLoanController#guideRejectedLoanAddInfo | `用户【{}】授信被拒流程分发参数为` | `serviceName:"h5-loan" AND message:"授信被拒流程分发"` | 分发成功率 | HTTP 入口→guide-order GuideLoanService |
| 被拒轮询进件 | GuideLoanController#guidePollChannels | `轻资产H5提现页查询渠道额度cid:` | `serviceName:"h5-loan" AND message:"查询渠道额度"` | 查询成功率 | HTTP 入口→guide-order GuideLoanService |
| 渠道信息查询 | GuideLoanController#guideChannelInfo | `用户【{}】导流转化率查询请求` | `serviceName:"h5-loan" AND message:"导流转化率"` | 查询成功率 | HTTP 入口→guide-order GuideLoanService |
| 联登地址获取 | GuideLoanController#getLoginUrl | `获取联登地址` | `serviceName:"h5-loan" AND message:"联登地址"` | 联登成功率 | HTTP 入口→guide-order GeneralService |
| 可借款信息查询 | GuideApiController#guideApiLoanInfo | `用户【{}】获取用户可借款信息参数为` | `serviceName:"h5-loan" AND message:"可借款信息"` | 查询成功率 | HTTP 入口→guide-order GuideApiService |
| 借款试算 | GuideApiController#guideLoanTrial | `订单号【{}】还款试算参数为` | `serviceName:"h5-loan" AND message:"还款试算"` | 试算成功率 | HTTP 入口→guide-order GuideApiService |
| 渠道确认借款 | GuideApiController#guideConfirmLoan | `用户【{}】,订单号【{}】,导流渠道确认借款参数为` | `serviceName:"h5-loan" AND message:"导流渠道确认借款"` | 确认成功率 | HTTP 入口→guide-order GuideApiService |
| 渠道跳转链接 | GuideApiController#guideScenceUrl | `用户【{}】,订单号【{}】,获取渠道跳转链接参数为` | `serviceName:"h5-loan" AND message:"渠道跳转链接"` | 跳转成功率 | HTTP 入口→guide-order GuideApiService |
| 渠道协议获取 | GuideApiController#getChannelProtocols | `获取渠道协议` | `serviceName:"h5-loan" AND message:"渠道协议"` | 获取成功率 | HTTP 入口→guide-order GuideApiService |
| 被拒导流获额 | RejectedGuideController#rejectedCreditLimit | `用户【{}】被拒导流获额、等级判断请求` | `serviceName:"h5-loan" AND message:"被拒导流获额"` | 获额判断成功率 | HTTP 入口→guide-account TmdCreditInfoService |
| 被拒轮询借款 | RejectedGuideController#rejectedGuideLoan | `用户【{}】被拒导流轮询渠道借款请求` | `serviceName:"h5-loan" AND message:"被拒导流轮询"` | 轮询成功率 | HTTP 入口→guide-order TmdLoanService |
| 被拒渠道额度 | RejectedGuideController#checkUserRejectedInfo | `用户【{}】被拒导流获取渠道额度请求` | `serviceName:"h5-loan" AND message:"被拒导流获取渠道额度"` | 查询成功率 | HTTP 入口→guide-account TmdCreditInfoService |
| 协议签章确认 | GuideFormChannelController#confirmProtocolXh | `小花协议签章` | `serviceName:"h5-loan" AND message:"小花协议签章"` | 签章成功率 | HTTP 入口→guide-order FormProtocolService |
| 表单城市查询 | GuideFormChannelController#getAllCities | `获取城市信息` | `serviceName:"h5-loan" AND message:"获取城市信息"` | 查询成功率 | HTTP 入口→guide-order FormAreaService |
| 虚拟渠道借款页 | GuideDummyController#getLoanPageInfo | `虚拟页面借款页信息` | `serviceName:"h5-loan" AND message:"虚拟页面借款页信息"` | 查询成功率 | HTTP 入口→guide-order DummyChannelService |
| 虚拟渠道下单 | GuideDummyController#confirmLoan | `虚拟渠道下单` | `serviceName:"h5-loan" AND message:"虚拟渠道"` | 下单成功率 | HTTP 入口→guide-order DummyChannelService |
| 还款计划查询 | GuideApiRepayController#repayPlan | `[h5-loan/guide/repay/repayPlan]还款计划` | `serviceName:"h5-loan" AND message:"repayPlan"` | 查询成功率 | HTTP 入口→guide-order GuideApiRepayService |
| 确认还款 | GuideApiRepayController#repaySubmit | `[h5-loan/guide/repay/repaySubmit]确认还款` | `serviceName:"h5-loan" AND message:"repaySubmit"` | 还款成功率 | HTTP 入口→guide-order GuideApiRepayService |
| 在架渠道查询 | GuideCommentController#getChannelList | `获取在架渠道` | `serviceName:"h5-loan" AND message:"获取在架渠道"` | 查询成功率 | HTTP 入口→order GuideCommentService |
| 订单列表查询(成功) | @Service GuideLoanBaseImpl#getChannelOrderList | `用户[{}]获取订单信息(SUCCESS),程序入口：[{}]` | `serviceName:"guide-order" AND message:"获取订单信息"` | 查询成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 还款中订单查询 | @Service GuideLoanBaseImpl#getGuideIngOrderByCid | `用户[{}]获取还款订单信息(ING),程序入口：[{}]` | `serviceName:"guide-order" AND message:"还款订单信息"` | 查询成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 分页订单查询 | @Service GuideLoanBaseImpl#getGuideOrderByCid | `用户:[{}] 获取[{}]页面 订单信息,程序入口` | `serviceName:"guide-order" AND message:"页面 订单信息"` | 查询成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 借还记录查询 | @Service GuideLoanBaseImpl#getOrderInfoListResult | `查询用户【{}】符合条件的借还记录参数为` | `serviceName:"guide-order" AND message:"借还记录"` | 查询成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 联运卡授信信息 | @Service GuideCardServiceImpl#guideSnbankCreditInfo | `user:[{}] 请求联运卡授信信息` | `serviceName:"guide-order" AND message:"联运卡授信信息"` | 授信查询成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 联运卡订单信息 | @Service GuideCardServiceImpl#guideSnbankOrderInfo | `[{}]请求联运卡订单信息` | `serviceName:"guide-order" AND message:"联运卡订单信息"` | 查询成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 联登地址获取 | @Service GeneralServiceImpl#getLoginUrl | `获取联登地址` | `serviceName:"guide-order" AND message:"联登地址"` | 联登成功率 | RPC 入口(guide-order 核心 Dubbo) |
| 订单状态同步 | @Service RejectedOrderServiceImpl#orderInfoSync | `【订单状态同步】失败` | `serviceName:"guide-order" AND message:"订单状态同步"` | 同步失败率 | RPC 入口(guide-order 核心 Dubbo) |
| 授信终态扫描(7天) | @Service CreditJobServiceImpl#scanIngCreditOut7Days | `【扫描七天以上无终态的授信订单】` | `serviceName:"guide-account" AND message:"扫描七天以上无终态"` | 扫描覆盖率 | RPC 入口(guide-account 核心 Dubbo) |
| 授信终态扫描(48h) | @Service CreditJobServiceImpl#scanIngCreditIn48hours | `【扫描48小时内无终态授信订单】` | `serviceName:"guide-account" AND message:"扫描48小时内无终态"` | 扫描覆盖率 | RPC 入口(guide-account 核心 Dubbo) |
| 额度失效检测 | @Service CreditJobServiceImpl#scanExpiredCreditOut1Days | `【额度状态in（有效） and T-1日额度失效】` | `serviceName:"guide-account" AND message:"额度失效"` | 失效处理率 | RPC 入口(guide-account 核心 Dubbo) |
| 授信重推判断 | @Service CreditLocalOrExtendServiceImpl#getRePushCreditId | `【判断授信重推熟悉单号】` | `serviceName:"guide-account" AND message:"授信重推"` | 重推判断成功率 | RPC 入口(guide-account 核心 Dubbo) |
| 获额判断 | @Service CreditLocalOrExtendServiceImpl#currentHadUsableAmount | `【导流当前是否已获额】` | `serviceName:"guide-account" AND message:"导流当前是否已获额"` | 获额判断准确率 | RPC 入口(guide-account 核心 Dubbo) |
| 授信信息上传 | @Service CreditInfoUploadImpl#uploadCreditInfo | `上传文件到SFTP服务器失败` | `serviceName:"guide-account" AND message:"SFTP"` | 上传成功率 | RPC 入口(guide-account 核心 Dubbo) |
| 广告列表查询 | AdvertiseController#queryAllAdsList | `queryAllAdsList查询广告列表请求报文:{}` | `serviceName:"lanaya-api" AND message:"queryAllAdsList"` | 查询成功率 | HTTP 入口 |
| 广告更多查询 | AdvertiseController#QueryAdsInfoListById | `queryAdsInfoListById查询广告更多请求报文:{}` | `serviceName:"lanaya-api" AND message:"queryAdsInfoListById"` | 查询成功率 | HTTP 入口 |
| 采量渠道客户信息 | AdvertiseController#getCustomerInfo | `查询cif系统获取采量渠道异常` | `serviceName:"lanaya-api" AND message:"采量渠道异常"` | 异常率 | HTTP 入口 |
| 广告注册 | AdvertiseOutController#registerPhoneNo | `begin to /advertisement/register {}` | `serviceName:"lanaya-api" AND message:"advertisement/register"` | 注册成功率 | HTTP 入口 |
| 银行卡金额查询 | @Service BankCardAndAmountOfMoneyServiceImpl#selectBankCardAndAmount | `selectBankCardAndAmount，cid为空` | `serviceName:"weixin-h5api" AND message:"selectBankCardAndAmount"` | cid 空值率 | RPC 入口(weixin_h5api 无 controller) |
| 轻资产卡详情 | @Service BasicInfoServiceImpl#getQzSimCardDetailInfo | `【weixin】调用轻资产接口-请求参数:cid:{}` | `serviceName:"weixin-h5api" AND message:"轻资产接口"` | 接口调用成功率 | RPC 入口(weixin_h5api 无 controller) |
| 苏宁授信通知 | @Service SnNoticeServiceImpl#saveSuNingCreditNotice | `查询suNingCreditNoticeRequest.getProductInfos:{` | `serviceName:"lanaya-front" AND message:"suNingCreditNotice"` | 通知处理率 | RPC 入口(lanayafront 无 controller) |
| 苏宁放款通知 | @Service SnNoticeServiceImpl#saveLoanInfoNotice | `【苏宁联运放款结果通知】调用guideorder入参为：【{}】` | `serviceName:"lanaya-front" AND message:"苏宁联运放款结果通知"` | 通知成功率 | RPC 入口(lanayafront 无 controller) |
| 订单状态通知 | @Service TmNoticeServiceImpl#orderStatusNotice | `接收到订单状态跟新数据为：{}` | `serviceName:"lanaya-front" AND message:"订单状态跟新"` | 通知处理率 | RPC 入口(lanayafront 无 controller) |
| 广告主接口查询 | @Service AdvertiserInterfaceServiceImpl#queryAdvertiserInterfaceDetail | `找不到广告主对外接口配置记录:{}` | `serviceName:"lanaya" AND message:"广告主对外接口配置记录"` | 记录缺失率 | RPC 入口(lanaya 无 controller) |

## RPC 服务说明

`guide-order`(29+ 个 @Service 文件)、`guide-account`(10+ 个 @Service 文件)、`weixin_h5api`、`lanayafront`(3 个 @Service 文件)和 `lanaya`(10 个 @Service 文件)项目无业务级 `controller` 入口,通过 Spring `@Service` 注解暴露 Dubbo 接口。方法入口格式为 `@Service ClassName#method`。详见 `common/trace-dubbo-profile-filter.md`。

### 核心 Dubbo 接口(guide-order)

#### GuideLoanService(导流分发服务)

包路径: `com.xhqb.guideorder.common.service.api.GuideLoanService`

| 方法 | 说明 | 调用方 |
|------|------|--------|
| guideLoanChannelRule | 借款分发和渠道分发的合并接口(借款入口) | h5-loan GuideLoanController |
| guideRejectedLoanAddInfo | 授信被拒流程 | h5-loan GuideLoanController |
| guidePollChannels | 授信被拒轮询进件 | h5-loan GuideLoanController |
| guideStockLoan | 存量用户被拒导流分发 | h5-loan GuideLoanController |
| guideChannelInfo | 导流分发转化率优化信息查询 | h5-loan GuideLoanController |
| frontProcessSelfCache | 预分发(缓存) | h5-loan GuideLoanController |
| guideCredit | 导流授信 | 内部 MQ 触发 |
| guideUserLoan | 首页借款及授信被拒导流分发信息查询 | appserver |
| guideLoanRefuse | 用信拒绝导流分发 | 内部 |

#### GuideApiService(渠道导流API服务)

包路径: `com.xhqb.guideorder.common.service.api.GuideApiService`
继承: `GuideAipBankService`(银行卡绑卡相关接口)

| 方法 | 说明 | 调用方 |
|------|------|--------|
| guideApiLoanInfo | 获取用户可借款信息 | h5-loan GuideApiController |
| guideLoanTrial | 借款试算 | h5-loan GuideApiController |
| guideScenceUrl | 获取渠道跳转链接 | h5-loan GuideApiController |
| guideConfirmLoan | 导流渠道确认借款 | h5-loan GuideApiController |
| getChannelProtocols | 获取渠道方协议 | h5-loan GuideApiController |
| smsVerify | 借还款验证码确认 | h5-loan GuideApiController |
| getUserDebt | 查询轻资产&联运负债 | h5-loan GuideApiController |
| guideSendSmsCode | 借款发送验证码 | h5-loan GuideApiController |
| getNewLoanOrderId | 获取新订单号 | h5-loan GuideApiController |
| getGuideBankCardInfo | 获取银行卡信息(继承自 GuideAipBankService) | h5-loan GuideApiController |
| guideBindCardApply | 绑卡申请(继承) | h5-loan GuideApiController |
| guideBindCardAuth | 绑卡确权(继承) | h5-loan GuideApiController |

#### 其他 guide-order Dubbo 接口

| 接口 | 说明 | 调用方 |
|------|------|--------|
| GuideCardService | 联运卡授信与订单信息 | h5-loan GuideLoanController |
| GeneralService | 联登地址等通用服务 | h5-loan GuideLoanController |
| GuideApiRepayService | 还款计划/试算/确认/验证码 | h5-loan GuideApiRepayController |
| DummyChannelService | 虚拟渠道借款页/试算/下单 | h5-loan GuideDummyController |
| FormProtocolService | 表单协议签章/下载 | h5-loan GuideFormChannelController |
| FormAreaService | 表单城市/GPS定位 | h5-loan GuideFormChannelController |
| FormBaseService | 表单用户信息/线索 | h5-loan GuideFormChannelController |
| TmdLoanService | 被拒导流借款/轮询 | h5-loan RejectedGuideController |
| GuideProtocolConfirmService | 协议确认 | h5-loan RejectedGuideController |

#### ChannelConfigService(渠道配置服务 — 查询 t_rejected_channel_info)

包路径: `com.xhqb.guideorder.common.service.api.ChannelConfigService`
实现类: `com.xhqb.guideorder.service.api.impl.ChannelConfigServiceImpl`
Dubbo 声明: `app/service-impl/src/main/resources/dubbo-provider.xml` 第 21 行
Mapper: `RejectedChannelInfoMapper` → 操作 `t_rejected_channel_info` 表
作者: 龙小强(2021/4/8)

**这是查询导流/轻资产渠道信息(t_rejected_channel_info)的核心 Dubbo 接口。** 从 h5-loan 到 guide-order 的渠道信息查询最终都落到这个接口。

| 方法 | 说明 | 数据源 |
|------|------|--------|
| getRejectedChannelInfo(channelNo) | 按渠道编号查渠道配置 | Redis `guide:channel_{channelNo}`(缓存 12h) → Miss → selectByChannelNo |
| selectByChannelNo(channelNo) | 按渠道编号实时查渠道配置 | 直接走 `rejectedChannelInfoMapper.selectByChannelNo()` → `t_rejected_channel_info` |

日志锚点: `查询渠道信息的请求参数为` / `查询渠道【{}】信息结果为`
推荐 CLS 查询: `serviceName:"guide-order" AND message:"查询渠道"`

**补充: guide-channel MCP server** 提供 `guidechannel_query` 工具，通过 lanayamgr 后台 API (`/rejectedConfig/rule/query`) 查询同一张表。使用前需 `mgrauth_start_login(system="lanayamgr")` 扫码登录。

> 注意: 同表还有一个 `RejectedChannelInfoService`(作者 youjunbin, 2021-10-18)，负责后台管理的 CRUD 分页，不是获取渠道信息的核心接口。

### 核心 Dubbo 接口(guide-account)

| 接口 | 说明 | 调用方 |
|------|------|--------|
| TmdCreditInfoService | 被拒导流获额/等级判断/渠道额度 | h5-loan RejectedGuideController、GuideLoanController |
| CreditJobService | 授信终态扫描/额度失效检测(定时任务) | 内部调度 |
| CreditLocalOrExtendService | 授信重推/获额判断 | 内部 |
| CreditInfoUploadService | 授信信息 SFTP 上传 | 内部 |

## 常见诊断模式

### 导流借款分发失败

```text
1. 用 cid 查 h5-loan 的 guideLoanChannelRule 日志
2. 检查 "导流借款渠道分发参数为" 关键词
3. 用 traceId 追踪到 guide-order 的 GuideLoanBaseImpl 日志
4. 检查分发渠道是否返回成功,是否有渠道规则匹配
```

### 被拒导流获额失败

```text
1. 用 cid 查 h5-loan 的 rejectedCreditLimit 日志
2. 检查 "被拒导流获额、等级判断请求" 关键词
3. 用 traceId 追踪到 guide-account 的 TmdCreditInfoService 日志
4. 检查获额判断是否返回预期结果,等级判断是否正确
```

### 渠道确认借款失败

```text
1. 用订单号查 h5-loan 的 guideConfirmLoan 日志
2. 检查 "导流渠道确认借款参数为" 关键词
3. 用 traceId 追踪到 guide-order 的 GuideApiService 日志
4. 检查渠道方是否返回确认成功,验证码是否校验通过
```

### 苏宁放款通知失败

```text
1. 用 ApplyNo 查 lanaya-front 的 saveLoanInfoNotice 日志
2. 检查 "调用guideorder入参" 是否完整
3. 检查 guide-order 是否返回成功
4. 检查通知重试机制是否触发
```

### 广告主接口配置缺失

```text
1. 用广告主 ID 查 lanaya 的 queryAdvertiserInterfaceDetail 日志
2. 检查 "找不到广告主对外接口配置记录" 关键词
3. 检查广告主是否已配置该接口类型
4. 检查接口配置是否被误删
```

## 上下游依赖

- **h5-loan(HTTP)** → guide-order(RPC)、guide-account(RPC)、cif(RPC)、order(RPC)、lanaya(RPC)、datainquiry(RPC)
  - 7 个核心 controller: GuideLoanController(导流分发)、GuideApiController(渠道API借款)、RejectedGuideController(被拒导流)、GuideFormChannelController(表单渠道)、GuideDummyController(虚拟渠道)、GuideCommentController(渠道评论)、GuideApiRepayController(还款)
  - 调用 guide-order 的 Dubbo 接口: GuideLoanService、GuideApiService、GuideCardService、GeneralService、GuideApiRepayService、DummyChannelService、FormBaseService/FormProtocolService/FormAreaService、TmdLoanService
  - 调用 guide-account 的 Dubbo 接口: TmdCreditInfoService
- **guide-order(RPC)** → order(RPC,订单)、cif(RPC,客户信息);被 h5-loan/zeus/lanaya-front 等调用,是轻资产域核心枢纽
  - 核心 Dubbo 接口: GuideLoanService(导流分发)、GuideApiService(渠道API借款)、GuideCardService(联运卡)、GeneralService(联登)、GuideApiRepayService(还款)、DummyChannelService(虚拟渠道)、FormBaseService/FormProtocolService/FormAreaService(表单渠道)、TmdLoanService(被拒导流)
- **guide-account(RPC)** → cif(RPC,客户信息);被 h5-loan/zeus 等调用,负责授信扫描与额度管理
  - 核心 Dubbo 接口: TmdCreditInfoService(被拒获额)、CreditJobService(授信扫描定时任务)、CreditLocalOrExtendService(授信重推/获额判断)
- **lanaya-api(HTTP)** → lanaya(RPC,广告主接口)、cif(RPC,客户信息)
- **lanaya-front(RPC)** → guide-order(RPC,订单查询)
- **lanaya(RPC)** → 数据库(广告主接口配置);被 h5-loan(广告位/协议)、lanaya-api 调用
- **weixin-h5api(RPC)** → 被 zeus/h5-loan 等调用
- 线程特征: `http-nio-8080-exec-*`(HTTP) → `DubboServerHandler-*`(RPC)
