# NwdBenefitQueryConverter ID_NOT_FOUND 处理缺陷案例

## 问题描述

**时间**: 2026-08-13  
**TID**: 862ce36e34694a22b4d8dbdf7755255d.243389.17866110004100001  
**渠道**: niwodaiapi01（你我贷）  
**接口**: /thor-gateway/nonstandard/vip/benefitQuery

## 异常现象

调用你我贷权益查询接口返回 `{"code":10001,"message":"内部错误，接口调用失败"}`，ERROR 日志显示 `你我贷异常处理: 业务失败`。

## 根因分析

### 调用链追踪

```
1. 权益查询请求入参: partnerBenefitOrderId=BEN1983732752788504576, partnerOrderId=1983732752788361216
2. 借款订单查询结果: orderStatus=FAIL, orderId=20251030003719659184
3. Member服务权益查询: resultCode=CHECK_NO_RECORD, resultMsg=记录不存在, success=true
4. PartnerVipServiceImpl 设置 sysCode=ID_NOT_FOUND
5. NwdBenefitQueryConverter.convert() 第184行抛出异常: BaseException(BUSINESS_FAILURE)
```

### 代码缺陷位置

**文件**: `thor-partner/thor-partner-nwd/src/main/java/com/xhqb/thor/partner/nwd/converter/benefit/NwdBenefitQueryConverter.java`  
**方法**: `convert(NonstandardContext<LoanQueryInBusiness, LoanQueryInRetBusiness> context)`  
**行号**: 167-188

```java
private static NwdBenefitOrderStatusEnum convert(NonstandardContext<LoanQueryInBusiness, LoanQueryInRetBusiness> context) {
    NwdBenefitOrderStatusEnum status;
    if (RetSysCode.SUCCESS.getCode().equals(context.getSysCode())) {
        // 第169-178行: 处理SUCCESS状态
        LoanQueryInRetBusiness outEntity = context.getInRetParam().getBusiness().getOutEntity();
        String orderStatus = outEntity.getOrder().getOrderStatus().getCode();
        if (OrderStatusEnum.loanIngStatus().contains(orderStatus)) {
            status = NwdBenefitOrderStatusEnum.OPENING;
        } else if (OrderStatusEnum.isLoanFail(orderStatus)) {
            status = NwdBenefitOrderStatusEnum.OPEN_FAILED;
        } else {
            status = NwdBenefitOrderStatusEnum.OPEN_SUCCESS_PENDING_PAYMENT;
        }
    } else if (RetSysCode.PROCESSING.getCode().equals(context.getSysCode())) {
        // 第179-180行: 处理PROCESSING状态
        status = NwdBenefitOrderStatusEnum.OPENING;
    } else if (RetSysCode.DATA_NOT_FOUND.getCode().equals(context.getSysCode())){
        // 第181-183行: 处理DATA_NOT_FOUND状态
        status = NwdBenefitOrderStatusEnum.NOT_FOUND;
    } else {
        // 第184行: 其他状态（包括ID_NOT_FOUND）抛出异常
        throw new BaseException(RetSysCode.BUSINESS_FAILURE, context.getSysMessage());
    }
    return status;
}
```

### 问题根因

1. **借款订单状态为 FAIL**（失败），未成功放款
2. **Member 服务查询权益订单返回 CHECK_NO_RECORD**（记录不存在）
3. **PartnerVipServiceImpl 第200行**将 sysCode 设置为 `ID_NOT_FOUND`：
   ```java
   if (Objects.isNull(equityVo)) {
       context.setFailed(RetSysCode.ID_NOT_FOUND);
       return;
   }
   ```
4. **NwdBenefitQueryConverter 缺少对 ID_NOT_FOUND 的处理**，仅处理了：
   - SUCCESS（成功）
   - PROCESSING（处理中）
   - DATA_NOT_FOUND（数据未找到）

5. **ID_NOT_FOUND 状态落入 else 分支**，抛出 `BaseException(BUSINESS_FAILURE, context.getSysMessage())`

## 业务影响

当借款订单失败（FAIL）且权益订单不存在时，查询权益信息接口应返回 `OPEN_FAILED` 状态，但由于代码缺陷，实际返回内部错误，影响渠道方业务流程。

## 建议修复

### 方案 1：在 NwdBenefitQueryConverter 添加 ID_NOT_FOUND 处理

```java
private static NwdBenefitOrderStatusEnum convert(NonstandardContext<LoanQueryInBusiness, LoanQueryInRetBusiness> context) {
    NwdBenefitOrderStatusEnum status;
    if (RetSysCode.SUCCESS.getCode().equals(context.getSysCode())) {
        // ... 原有逻辑 ...
    } else if (RetSysCode.PROCESSING.getCode().equals(context.getSysCode())) {
        status = NwdBenefitOrderStatusEnum.OPENING;
    } else if (RetSysCode.DATA_NOT_FOUND.getCode().equals(context.getSysCode())){
        status = NwdBenefitOrderStatusEnum.NOT_FOUND;
    } else if (RetSysCode.ID_NOT_FOUND.getCode().equals(context.getSysCode())){
        // 新增：处理ID_NOT_FOUND状态
        // 当订单失败且权益订单不存在时，返回OPEN_FAILED
        status = NwdBenefitOrderStatusEnum.OPEN_FAILED;
    } else {
        throw new BaseException(RetSysCode.BUSINESS_FAILURE, context.getSysMessage());
    }
    return status;
}
```

### 方案 2：调整 PartnerVipServiceImpl 的 sysCode 设置

当订单为 FAIL 状态时，考虑使用不同的 sysCode（如 BUSINESS_FAILURE），而非 ID_NOT_FOUND。

## 调试技巧

1. **关键字检索**: 搜索 "你我贷异常处理" + "业务失败" 定位异常日志
2. **调用链追踪**: 通过 TID 字段查询完整调用链，识别 sysCode 赋值位置
3. **代码定位**: 根据 error_stack 中的类名、方法名、行号定位具体代码缺陷
4. **状态机分析**: 检查 sysCode 的所有可能取值与 Converter 的处理逻辑是否匹配

## 相关文件

- **NwdBenefitQueryConverter**: `thor-partner/thor-partner-nwd/src/main/java/com/xhqb/thor/partner/nwd/converter/benefit/NwdBenefitQueryConverter.java`
- **PartnerVipServiceImpl**: `thor-component/src/main/java/com/xhqb/thor/common/biz/vip/impl/PartnerVipServiceImpl.java`
- **RetSysCode**: `thor-core/src/main/java/com/xhqb/thor/core/enums/RetSysCode.java`

## 教训总结

1. **状态枚举完整性**: Converter 处理逻辑应覆盖所有可能的 sysCode 取值
2. **边界场景测试**: 借款失败 + 权益订单不存在的组合场景需充分测试
3. **异常信息可读性**: 抛出异常时应包含具体上下文信息，而非仅"业务失败"
4. **日志与代码对照**: 日志中的 sysCode/sysMessage 字段与代码中的 RetSysCode 枚举值需对照检查