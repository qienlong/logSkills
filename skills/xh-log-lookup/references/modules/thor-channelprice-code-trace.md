# Thor channelPrice 赋值链路

当用户询问 thor 某个字段（如 `channelPrice`）的值从哪来时，直接按此链路追踪代码。

## 调用链路总览

```
渠道原始 JSON（channelPrice 可能为 null）
  ↓
① 报文转换: GenericRequestConvertor.service()
  converter.fromChannel(context) → 反序列化为 LoanApplyInBusiness/LoanTrailInBusiness
  此时 channelPrice=null（渠道方没传）
  ↓
② 业务服务链: PartnerLoanServiceImpl
  - loanTrial() 第 109-113 行
  - mapToLoanOrderRequest() 第 230-234 行
  逻辑: if (business.getChannelPrice() != null) 直接用，else 调 queryChannelPrice()
  ↓
③ 数据库查询: BaseService.queryChannelPrice()
  第 434-444 行
  priceConfigMapper.selectByChannelAndStatus(channel, 1)
  → 查 channel_price_config 表，取 price 字段
  ↓
④ 写入请求: trialRequest/orderRequest.setChannelPrice(price.toPlainString())
```

## 关键代码位置

| 步骤 | 文件 | 行号 | 说明 |
|------|------|------|------|
| 报文转换 | `thor-component/.../fbservice/GenericRequestConvertor.java` | 48-56 | `converter.fromChannel(context)` → 日志"转换后的请求" |
| 试算补偿 | `thor-component/.../biz/loan/impl/PartnerLoanServiceImpl.java` | 109-113 | 试算时 channelPrice 为 null 则查库 |
| 下单补偿 | 同上 | 230-234 | 下单时同样逻辑 |
| 库表查询 | `thor-component/.../biz/BaseService.java` | 434-444 | `selectByChannelAndStatus(channel, 1)` |

## 关键日志特征

- **转换后（可能为 null）**: `转换后的请求, channel: yangqgapi01, event: NS_LOAN_TRAIL, request :{...,"channelPrice":null,...}`
- **转换后（已有值）**: `转换后的请求, channel: yangqgapi01, event: NS_LOAN_TRAIL, request :{...,"channelPrice":"20.00",...}`
- **内部借款查询结果**: `[API]内部借款查询结果:{...,"channelPrice":"20.00","channel":"yangqgapi01",...}`
- **试算请求**: `[借款试算]api借款还款计划试算请求为:{...,"channelPrice":"20.00",...}`

## 相关服务

- **thor-app-gateway**: 日志中的 `serviceName`，非标准接口入口
- **order**: Dubbo RPC 被调方，`ApiTrialService.apiLoanTrial`、`ApiRepaymentTrialImpl`
- **cif**: 客户信息服务

## 数据库表

`channel_price_config` 表，关键字段：
- `channel_code`: 渠道编码（如 yangqgapi01）
- `price`: 定价（BigDecimal，如 20.00）
- `status`: 状态（1=启用）
