---
name: xh-log-lookup
description: 当用户需要查询生产或测试环境 CLS 日志、定位引流流量对接/导流轻资产/客户订单服务/推广渠道管理/JANUS 统一身份认证/ops 运维平台等问题,或需要 traceId/orderId/contractNo/cid/ApplyNo 排查时使用。覆盖 h5-loan/zeusapi/weixin-h5api/channel/thor-app-gateway/thor-app-job/thor-app-web/zeus-platform-service/order/guide-order/guide-account/cif/boss-mgr-api/lanaya-api/lanaya-front/lanaya/lanaya-mgr-api/janus-web-mgt/janus-web-janus/janus-web-openapi/ops-webadmin/ops-api/ops-rest 共 23 个服务。
allowed-tools:
  - mcp__logskills_log__query
  - mcp__logskills_log__send_feishu_card
  - mcp__logskills_log__validate_card_schema
  - mcp__logskills_log__validate_query_anchors
  - mcp__logskills_log__resolve_workspace
  - read_file
  - grep
disable: false
---

# xh-log-lookup: 日志查询主控

## 1. 意图分类

| 意图 | 识别特征 | 查询策略 |
|------|---------|---------|
| **数据统计** | "多少笔""成功率""占比""趋势""近 N 天/小时" | 用 `query` 工具拉取全量,按 level/resultCode 聚合;`require_complete=true` 时必须用 API 路径完整拉取 |
| **流程追踪** | "查一下""为什么失败""看 traceId/orderId/contractNo" | 用 `query` 工具按标识符查,时间范围默认 7 天(prod)/1 天(test),按 traceId 追全链路 |
| **健康检查** | "有没有报错""ERROR/WARN""异常" | 用 `query` 工具查 `level:"ERROR"` 或 `level:"WARN"`,时间范围近 1 小时 |
| **表写入检查** | "表数据写入情况""最近是否有数据写入" | 先搜代码定位表对应的 Mapper/Service,再查 CLS 日志分析写入成功/失败分布 |

## 2. 业务路由

### 服务映射表(按 6 业务域分组)

| 业务域 module | serviceName | 项目名                        | 入口模式 |
|-------------|-------------|----------------------------|---------|
| **traffic-flow**(引流/流量对接) | `thor-app-gateway` | thor                       | controller |
| | `zeusapi` | zeus                       | controller |
| | `thor-app-job` | thor                       | controller |
| | `thor-app-web` | thor                       | controller |
| | `zeus-platform-service` | zeus-platform-service-impl | @Service RPC |
| **light-asset**(导流/轻资产业务) | `h5-loan` | H5LoanProject              | controller |
| | `guide-order` | guide-order                | @Service RPC |
| | `guide-account` | guide-account              | @Service RPC |
| | `lanaya-api` | lanaya-api                 | controller |
| | `weixin-h5api` | weixin_h5api               | @Service RPC |
| | `lanaya-front` | lanayafront                | @Service RPC |
| | `lanaya` | lanaya                     | @Service RPC |
| | `lanaya-mgr-api` | lanayamgr                  | @Service RPC |
| **customer-order**(客户订单服务) | `order` | order                      | @Service RPC |
| | `cif` | cif                        | @Service RPC |
| **promotion-channel**(推广渠道管理) | `boss-mgr-api` | bossmgr                    | controller |
| | `channel` | channel                    | @Service RPC |
| **janus**(统一身份认证与授权管理) | `janus-web-mgt` | janus                     | controller |
| | `janus-web-janus` | janus                    | controller |
| | `janus-web-openapi` | janus                  | controller |
| **ops**(DevOps 运维平台) | `ops-webadmin` | ops5.0-server        | controller |
| | `ops-api` | ops5.0-server                    | controller |
| | `ops-rest` | ops5.0-server                   | controller |

### 路由优先级

1. **标识符优先**(最高优先级): 用户提到 traceId/TID/orderId/contractNo/cid/ApplyNo/滴滴订单号 → 直接用标识符查 CLS
2. **业务链路**: 用户提到引流/流量对接/榕树/度小满/滴滴 → `traffic-flow`;导流/轻资产/签约/授信/贷超/分发/前筛/广告/轻资产订单 → `light-asset`;用户信息/小花订单/合同 → `customer-order`;推广渠道/活动产品/广告位/合作公司 → `promotion-channel`;JANUS/IAM/统一身份认证/组织架构/用户账号/应用系统/权限策略/OTP → `janus`;ops/DevOps/应用发布/配置管理/数据库管理/消息队列/加密密钥/文件传输/Webhook/用户组织同步 → `ops`
3. **服务健康**: 用户提到 ERROR/WARN/异常 → 用 `serviceName` + `level:"ERROR"` 查
4. **服务别名**: h5-loan=H5LoanProject, zeus-platform-service=zeus-platform-service-impl, lanaya-front=lanayafront, thor-app-gateway/thor-app-job/thor-app-web=thor, zeusapi=zeus, boss-mgr-api=bossmgr, lanaya-mgr-api=lanayamgr, janus-web-mgt/janus-web-janus/janus-web-openapi=janus, ops-webadmin/ops-api/ops-rest=ops5.0-server

## 3. 标准工作流

```text
步骤 1: 提取意图
  - 从用户问题中提取: 标识符(traceId/orderId/contractNo/cid)、业务域、时间范围、环境(prod/test)
  - 若无环境信息,默认 prod;若无时间范围,默认 now-7d,now(prod) / now-1d,now(test)

步骤 2: 组装 SQL
  - 标识符查询: serviceName:"{svc}" AND message:"{identifier}"
  - traceId 查询: traceId:"{traceId}"(不限定 serviceName,查全链路)
  - TID 查询(重要):
    - TID 格式: `xxx.xxx.timestamp`(如 c24776c0148d414abebc9da53ff90b12.1180.17846305886906819)
    - **不要用 `traceId:"{TID}"** - 会返回 0 结果
    - **正确方式**: `message:"{完整TID}"` 或提取真实 traceId 后查 `traceId:"{真实traceId}"`
    - 日志中的 TID 位于 `TID` 字段或 message 中,真实 traceId 在 `traceId` 字段
    - 示例: TID=c24776c0148d414abebc9da53ff90b12.1180.17846305886906819,真实 traceId=b2a6433700760c32
  - 错误查询: serviceName:"{svc}" AND level:"ERROR"
  - 中文关键词: serviceName:"{svc}" AND message:"{中文关键词}"
  - **多服务查询(重要 — CLS 运算符优先级陷阱)**:
    - CLS 查询语法中 **AND 优先级高于 OR**，且**不支持括号分组**
    - ❌ `serviceName:"A" OR serviceName:"B" AND level:"ERROR"` → 实际执行 `A OR (B AND ERROR)`，A 的全部日志(含 INFO)都会被拉回，导致数据量爆炸
    - ❌ `(serviceName:"A" OR serviceName:"B") AND level:"ERROR"` → CLS 不支持括号，可能报错或行为不可预期
    - ✅ **正确方式**: 多服务时逐个服务单独查询 `serviceName:"X" AND level:"ERROR"`，禁止用 OR 串联
    - 如需聚合多服务统计，用 `execute_code` 从各服务查询结果的持久化文件解析后再聚合

步骤 3: 判断统计模式
  - 数据统计意图: require_complete=true,api_limit=500(或更大)
  - 流程追踪意图: require_complete=false,api_limit=100
  - 健康检查意图: require_complete=false,api_limit=30(单服务); 多服务时禁止 OR 串联，必须逐个服务查询

步骤 4: 执行查询
  - 调用 mcp__logskills_log__query(query=..., env=..., method="auto", api_limit=..., fields=...)
  - **推荐使用 `fields` 参数**（仅返回关键字段，去掉 stack_trace/error_stack，避免大堆栈截断）:
    - 常用: `fields="timestamp,level,message,serviceName,traceId,TID,requestURI"`
    - 不传 `fields` 时返回全量日志（含完整堆栈，极易触发截断），仅流程追踪（需看堆栈）时不传
    - 单条日志的 stack_trace 可达 15-50KB，即使 `api_limit=5` 也会截断 — `fields` 是解决截断的核心手段
  - 检查返回的 source 字段:
    - source=api: 直接用 logs 数组
    - source=api_failed: 检查 error 字段并使用返回的 cls_url 辅助排查网络/VPN/登录状态
    - source=workbuddy/local-chrome: 只有 cls_url,需手动操作

步骤 5: 0 命中排查
  - 检查 is_complete/has_more,若不完整需扩大 api_limit 或改浏览器路径
  - 0 命中时:
    a. 检查 topic 是否正确(应用日志 vs NGINX 日志,见 common/cls-topic-field-reference.md)
    b. 检查时间范围是否过窄
    c. 检查 serviceName 拼写
    d. 扩大时间范围或去掉 serviceName 限制重查

步骤 6: 发飞书卡片
  - 组装 data: { log_count, summary_fields, call_chain, analysis }
    - summary_fields: 数组,每项含 label 和 value 字段(如 {\"label\":\"用户\",\"value\":\"xxx\"})
    - call_chain: 数组,每项含 method/service/error 字段(如 {\"method\":\"xxx\",\"service\":\"guide-order\"})
    - log_count: 命中日志条数
    - analysis: 根因分析结论(简洁摘要)
  - 调用 mcp__logskills_log__validate_card_schema(data=...) 预检,valid=true 才继续
  - 调用 mcp__logskills_log__send_feishu_card:
    - 必须提供 chat 参数(如当前飞书会话的 chat_id,格式如 oc_xxx)
    - 若无 chat_id,尝试 resolve_chat=true 从 source_query 反查
    - title: 问题摘要,格式"渠道/服务 错误类型:关键信息"
    - color: red=ERROR, yellow=WARN/无结果, green=正常
    - source_query: 用户原始查询(便于追溯)
  - 成功返回 exit_code=0,失败时退出码非零需用纯文本 fallback
```

## 4. 强制规则

### 触发前提

- 必须有明确的 serviceName 或标识符(traceId/orderId/contractNo/cid)，禁止无目标全量扫描
- 测试环境读代码前必须确认分支(见 common/update-target-branch.md)

### loanSourceEnum 枚举分析（新增）

**loanSourceEnum（借款来源）** 是订单服务的核心字段，用于区分借款来源类型：

| 枚举值 | 含义 | 使用场景 |
|-------|------|---------|
| `SELF_SUPPORT` | 自营 | 小花自营渠道借款 |
| `API` | api引流 | 引流渠道借款（thor/zeusapi 固定使用） |

**引流服务 loanSourceEnum 赋值逻辑**：
- **thor-app-gateway**：所有渠道 Converter 硬编码 `setLoanSourceEnum(LoanSourceEnum.API)`
- **zeusapi**：固定使用 `API` 枚举值
- **不直接调用** LoanService.loanOrder，仅调用 PreLoanOrderService（申请前订单服务）

**PREMIUM_INSTALLMENT/BYR_H5 区分**：
- `loanSourceEnum`：借款来源（SELF_SUPPORT/API），引流服务固定为 API
- `loanSource`：贷款来源，order 服务内部字段，可能包含 PREMIUM_INSTALLMENT（保费分期）、BYR_H5（已废弃）
- 两者是**不同字段**，PREMIUM_INSTALLMENT 与引流服务的 loanSourceEnum 无关

**查询建议**：
- 查引流服务 loanSourceEnum 分布：`serviceName:"thor-app-gateway" AND message:"loanSourceEnum"`
- 查下单请求参数：`serviceName:"order" AND message:"[借款下单]下单请求为"`
- 提取 loanSourceEnum 值：从 JSON 日志中解析 `"loanSourceEnum":"..."` 字段

### 数据统计约束

- `require_complete=true` 时必须用 API 路径完整拉取,`is_complete=false` 时需降级说明
- 统计结论必须标注数据完整性和采样比例
- **大数据量处理**：当日志量超过系统处理能力（API返回数据被截断、无法完整加载）时：
  1. 立即停止完整拉取，改用分时段/分服务采样策略
  2. 明确标注"基于样本数据"，不声称完整统计
  3. 建议用户通过CLS控制台使用聚合查询（`SELECT count(*) GROUP BY ...`）
  4. 可分时段（每小时）、分服务（逐个serviceName）、分日志级别细化统计
  5. 禁止强行处理截断数据导致JSON解析失败或内存溢出

### SQL 条件下沉

- 标识符查询: `message:"{identifier}"` 下沉到 CLS Query
- level 过滤: `level:"ERROR"` 下沉到 CLS Query
- 中文过滤: 优先用 ASCII 标识符,中文只在 message 字段中匹配

### 锚点校验

- module reference 的方法入口必须与项目源码匹配
- 定期调用 `mcp__logskills_log__validate_query_anchors` 校验入口表
- STALE/MISSING 的入口需修复或标注

### 无结果排查

- 0 命中时按标准工作流步骤 5 的 a/b/c/d 顺序排查
- **serviceName 精确匹配陷阱**: 用户口述的服务名（如"thor""zeus"）与 CLS 中的 `serviceName` 字段（如 `thor-app-gateway`、`zeusapi`）不一定相同。**必须从服务映射表取精确 serviceName**，禁止用项目简短名/别名直接拼 SQL。例如查 thor 日志要用 `serviceName:"thor-app-gateway"`，而非 `serviceName:"thor"`。
- **0 命中不等于无数据**：当查询条件过于严格（如组合多个 NOT 条件）导致 0 命中时，**必须放宽条件重查**，不得直接下"无此字段"或"字段无值"的结论。正确做法是逐次放宽条件验证：
  - 第一次放宽：去掉 NOT 条件
  - 第二次放宽：去掉 serviceName 限制
  - 第三次放宽：扩大时间范围
  - 只有三次放宽后仍 0 命中，才能初步判断"可能无数据"，但仍需检查 topic/索引是否正确

### 字段使用情况检查（重要 — 查询模式陷阱）

当用户询问"某个字段是否有值"或"是否使用某个字段"时，**必须先用正向查询，不要用反向排除**。

**错误示例**：
- ❌ `message:"secAmount" AND NOT message:"secAmount=null"` — 过于严格，可能漏掉有效数据
- ❌ 先查 `secAmount=null` 占比，再推断"字段无值" — 结论不可靠

**正确模式**：
1. **正向查询优先**：`message:"secAmount" AND NOT message:"secAmount=null"` 可能返回空，但 **不代表字段无值**
2. **改用宽泛查询**：先查 `message:"secAmount"` 获取所有日志，再用 `execute_code` 过滤分析
3. **多渠道组合**：若涉及多个渠道（channelCode），逐个渠道查询，用代码聚合统计
4. **统计有值比例**：返回 `有值日志数/总日志数`，而非仅声称"全部为null"

**案例分析（2026-08-12）**：
- 用户问"360/榕树/还呗/洋钱罐贷超模式额度查询是否使用次级额度"
- 初次查询：`serviceName:"thor-app-gateway" AND message:"secAmount" AND NOT message:"secAmount=null"` → 返回 0 条
- 错误结论：四个渠道均未使用次级额度
- **修正查询**：`serviceName:"thor-app-gateway" AND message:"secAmount"` → 返回 200+ 条
- 正确结论：四个渠道均包含 secAmount 字段，且大部分有实际值（还呗 50 条、洋钱罐 34 条、榕树 11 条、360 8 条）
- 根因：初查询排除了过多条件，导致 0 命中被误读为"字段无值"
- **TID 查询特殊处理**(新增):
  - 若用 `traceId:"TID"` 返回 0 结果,立即改用 `message:"TID"` 重查
  - 从 message 命中的日志中提取真实 traceId(traceId 字段),再用 `traceId:"真实traceId"` 查全链路
  - TID 与 traceId 不是同一标识符:TID 是 SkyWalking 的全局 trace 标识,traceId 是应用日志的调用链标识
- 不得直接下"无日志"结论,必须检查 topic/时间/serviceName
- API 返回登录页 HTML 或 302 跳转时,使用返回的 `cls_url` 在可访问 CLS 的浏览器中排查网络/VPN/登录状态

### 大数据量统计场景

当日志查询返回数据量超过系统处理能力时：

**识别信号**：
- API返回数据被截断（tool response 显示 "[Truncated: ... chars]"）
- JSON解析失败（`Expecting value: line 1 column 1`）
- 数据量超过百万条级别
- **单条日志含大堆栈**（`error_stack`/`stack_trace` 可达 15-50KB），即使 `api_limit=5` 也会触发截断 — 此时仍按采样处理，不要反复降低 api_limit 重试

**处理策略**：
1. **采样统计**：使用分时间段、分服务的策略，每次查询单个服务单个小时的数据
2. **明确标注**：在飞书卡片中清晰标注"基于样本数据"，不声称完整统计
3. **替代方案**：引导用户通过CLS控制台：
   - 使用SQL聚合查询：`SELECT count(*) GROUP BY message`
   - 按服务分组：`SELECT serviceName, count(*) GROUP BY serviceName`
   - 按时间分桶：`SELECT date_format(timestamp, '%Y-%m-%d %H'), count(*) GROUP BY ...`
4. **飞书卡片输出**：即使基于样本，仍需通过飞书卡片输出（遵循宪法原则II护栏）
5. **数据完整性说明**：在analysis字段说明样本来源和局限性

**查询参数调整**：
- 大数据量场景：`api_limit=200-500`（不要设置过大）
- 分服务查询：添加 `serviceName:"具体服务名"` 条件
- 分时段查询：使用时间范围限定（如每小时区间）
- 不强求 `require_complete=true`，接受采样结果
- **单条日志大堆栈截断**：当日志条目含完整 `error_stack`/`stack_trace`（每条约 15-50KB）时，`api_limit=5` 返回仍可能超 1MB。此时不要反复降低 api_limit（降到 1-2 也无意义），直接在截断样本中提取可见字段做聚合，ERROR 类型和频次从 preview 中即可辨认

### 表写入检查流程

当用户询问某张表的数据写入情况时：

**步骤 1：代码定位**
- 用 `search_files` 在 workspace 中搜表名/Model 类名
- 找到对应的 Mapper.xml 和 Service 实现类
- 确认写入逻辑：INSERT 语句、调用链路、异步/同步模式

**步骤 2：日志查询**
- 从 Service 类中提取关键日志标识（如 `[用户活跃营销]`）
- 用 `query` 工具查 CLS 日志，时间范围默认 7 天
- 查成功日志：`serviceName:"xxx" AND message:"关键标识"`
- 查失败日志：`serviceName:"xxx" AND message:"关键标识" AND level:"WARN"`

**步骤 3：统计分析**
- 用 `execute_code` 解析日志 JSON（注意嵌套结构：`{"result": "..."}`)
- 统计：总数、成功数、失败数、事件类型分布、渠道分布、时间分布
- 采样数据需标注"采样"

**步骤 4：结论输出**
- 必须通过飞书卡片输出（遵循宪法原则II护栏）
- 包含：表名、写入服务、写入类、时间范围、成功/失败统计、分析结论
- 数据正常用 green 卡片，有异常用 yellow/red

**注意事项**：
- 日志 JSON 可能嵌套多层（CLS API 返回 `{"result": "字符串化JSON"}`），需二次解析
- `api_limit` 限制的是日志条数，不是字节数；含大堆栈的单条日志可达 50KB
- **异步写入场景**：若代码使用线程池异步写入（如 `Pool.MARKET_POOL.submit()`），日志时间可能与业务请求时间有秒级延迟，时间窗口需适当放宽

- `method=auto`: API 优先,失败 fallback 到 WorkBuddy 浏览器
- `method=api`: 强制 API,失败直接返回错误
- `method=workbuddy`: 只构造 URL,不开浏览器
- `method=local-chrome`: 本地 Chrome 备用(MVP 未完整实现)

### 结论输出(强制)

- **必须通过飞书卡片输出**,禁止直接输出 Markdown 表格或纯文本结论
- 用户明确要求飞书卡片形式时,即使查询结果简单也必须发卡片
- 卡片必须含: 查询对象/环境/时间范围/命中结果/诊断结论/CLS 跳转链接
- log_count=0 时用黄色卡片,说明 topic/时间/查询语句均正常

### 字段存在性 vs 返回值区分（重要）

当日志查询涉及"某字段是否有值"、"是否返回给渠道"等问题时，必须区分两个层面：

1. **内部查询结果**：CLS 日志中是否存在该字段、字段值是否为 null
2. **返回给渠道方**：接口转换器（Converter/FbService）是否将该字段写入返回报文

**常见误区**：
- 看到 `secAmount=18000.00` 就认为"返回给了渠道" — 错误，需检查转换器代码
- 看到转换器未使用某字段就说"没有该字段" — 错误，内部查询可能有值但接口设计不返回

**正确分析方法**：
- 查日志 → 确认字段是否存在、是否有值
- 查代码 → 确认转换器是否使用该字段、接口返回报文结构
- 区分表述："内部查询有值" vs "接口返回给渠道方"

### 输出语义(宪法原则 II 护栏)

- **卡片发送成功(exit_code=0)**: 调用方必须静默,不输出任何 Markdown/纯文本,直接结束
- **卡片发送失败(exit_code!=0)**: 降级为纯文本输出根因分析,告知用户卡片发送失败
- **禁止同时输出卡片和文本**: 违反此规则会导致信息重复,干扰用户阅读
- 发送卡片后,不要补充"已发送飞书卡片"之类的确认文字,卡片本身就是最终输出

### 结论修正流程（重要）

当发现已发送的飞书卡片结论有误时：

1. **立即发送修正卡片**，不要等待用户确认
2. **修正卡片标题需标注"（修正）"或"（最终结论）"**，区分于原始卡片
3. **修正卡片必须包含完整数据**，不能仅说"之前结论有误"而缺失统计信息
4. **说明修正原因**：如"初查询条件过严导致 0 命中被误读为字段无值"
5. **必要时验证历史会话**：用 `session_search` 查看是否有类似问题的分析，避免重复犯错

### 卡片 Schema 约束

- **顶层字段只允许**: `analysis`, `call_chain`, `log_count`, `summary_fields`, `table_data`
- `summary_fields`: 数组,每项必须含 `label` 和 `value` 字段(如 `{"label":"用户","value":"xxx"}`)
- ⚠️ **call_chain 必须使用 CLS 原生字段名**：`timestamp`、`serviceName`、`level`、`message`。不要使用 `method`/`service`/`error` 等别名，渲染器只认 CLS 原生 key。
  - **简化格式** `{timestamp, serviceName, level, message}` — 直传 CLS 日志字段，渲染为 markdown 表格（🔴/🟡）
  - ⚠️ 同一张卡片只用一种格式，混用导致渲染不一致
  - **空列表已允许**：schema 校验已修复，空列表 `[]` 不再触发错误（feishu_card_schema.py:143-144 已注释）。若无需展示调用链，可直接从 data 中移除 `call_chain` 字段，或传入空列表 `[]`
  - 详细示例见 `references/common/feishu-card-usage.md` §4
- `sections` **不是顶层字段**,若需多章节展示,用 `table_data` 或扩展 `summary_fields`
- 发送前必须调用 `validate_card_schema(data=...)` 校验,`valid=true` 才继续发送
- ⚠️ **空值字段规则**: 数组类型字段(`call_chain`/`table_data` 等)若无数据,应直接从 data 中移除,不要传空列表 `[]`

### 分析输出约束（强制 — 禁止推断域名/路径/接口名）

- **严格使用原始值**：分析日志时，所有域名、URL 路径、接口名称必须按 CLS 日志中的原始记录逐字引用，禁止自行推断、翻译、压缩或据拼音/语义转换为中文名称
- ❌ 错误示例：日志中出现 `yxh.fengzhui.cn` → 自行推断为"风啄"；`open-api.lumiaofuwu.cn` → 推断为"鹿苗"
- ✅ 正确做法：直接列出完整原始 URL，如 `https://3rd-proxy2.xhqb.com/yxh.fengzhui.cn/h5judgment/form/channel/apisemi/xiaohua/guide/api/getCreditInfo`
- 此约束适用于 `call_chain` 的 `method` 字段、`error` 字段、`analysis` 字段以及卡片外的任何补充说明
- 目的：确保用户能清楚识别具体是哪个域名、哪条路径、哪个接口发生问题，不引入歧义

### 来源识别

- 日志来源由 `source` 字段标识(api/api_failed/workbuddy/local-chrome)
- 统计分析只用 `source=api` 且 `is_complete=true` 的数据
- 采样数据需标注"采样"字样

### TID vs traceId 识别(新增)

- **TID(Terminal ID)**: SkyWalking 的全局 trace 标识,格式 `uuid.spanId.timestamp`
  - 示例: `c24776c0148d414abebc9da53ff90b12.1180.17846305886906819`
  - 出现在日志的 `TID` 字段或 message 文本中
  - 用 `message:"{完整TID}"` 查询
  
- **traceId**: 应用日志的调用链标识
  - 示例: `b2a6433700760c32`
  - 出现在日志的 `traceId` 字段
  - 用 `traceId:"{traceId}"` 查询
  - **重要**: 一个 TID 对应的调用链日志中,traceId 字段的值才是真正的调用链标识

- **查询策略**: 用户给 TID 时,先用 `message:"TID"` 找到日志,再从返回结果中提取真实 traceId,最后用 `traceId:"真实traceId"` 查完整调用链

### TID 异常排查陷阱（强制）

当用户给出 TID 要求排查异常原因时，**禁止在穷举完成前声称"无异常"**。

**核心陷阱**：guide-order 等服务的 WARN 日志 `TID` 字段有值但 `traceId` 可能为空字符串，`message` 字段也不一定包含 TID 前缀。仅用 `traceId` 或 `message` 搜 ERROR 会漏掉这些日志。

**穷举矩阵（必须逐项执行）**：

| # | 查询方式 | 目的 |
|---|---------|------|
| 1 | `TID:"{完整TID}" AND (level:"ERROR" OR level:"WARN")` | **最高优先级** — 捕获 TID 字段有值但 traceId 为空的 WARN/ERROR 日志 |
| 2 | `message:"{完整TID}" AND (level:"ERROR" OR level:"WARN")` | 兜底 message 中的 ERROR/WARN |
| 3 | 对返回的所有 traceId，逐个 `traceId:"xxx" AND (level:"ERROR" OR level:"WARN")` | 覆盖跨 span 的异常 |
| 4 | 提取日志中的 cid/orderId，在 TID 时间窗口 ±5 分钟搜 `level:"ERROR"` | 覆盖未打 TID 的异常 |
| 5 | 对消息中包含 `success:false` 或 `resultCode` 非空的 INFO 日志，提取 `error_stack` 检查 | 业务异常可能只打在 INFO 中 |

只有以上 5 项全部 0 命中时，才能告知用户"未找到异常"，并主动询问用户堆栈来源（可能是不同 topic、NGINX 日志、或 TID 尾部 span 差异）。

### 大数据量统计场景

## 5. References

### Module References(按业务域)

- [traffic-flow](references/modules/traffic-flow.md) — 引流/流量对接(thor/zeus/zeus-platform): 榕树 API/度小满/滴滴/引流/流量对接
- [thor-channelprice-code-trace](references/modules/thor-channelprice-code-trace.md) — thor channelPrice 赋值链路：渠道报文 → 转换器 → 业务服务 → 数据库查价，含调用链总览与关键代码行号
- [light-asset](references/modules/light-asset.md) — 导流/轻资产业务(h5-loan/guide-order/guide-account/lanaya-api/weixin-h5api/lanaya-front/lanaya): 导流/轻资产/签约/授信/贷超/分发/前筛/广告/轻资产订单
- [customer-order](references/modules/customer-order.md) — 客户订单服务(order/cif): 用户信息/小花订单/合同 
- [promotion-channel](references/modules/promotion-channel.md) — 推广渠道管理(bossmgr/channel): 推广渠道/活动产品/广告位/合作公司
- [janus](references/modules/janus.md) — 统一身份认证与授权管理(janus-web-mgt/janus-web-janus/janus-web-openapi): IAM/组织架构/用户账号/应用系统/权限策略/OTP
- [ops](references/modules/ops.md) — DevOps 运维平台(ops-webadmin/ops-api/ops-rest): 应用发布/配置管理/数据库管理/消息队列/加密密钥/文件传输/用户组织同步

### Common References

- [cls-api-query](references/common/cls-api-query.md) — CLS HTTP API 查询接口与返回结构
- [cls-topic-field-reference](references/common/cls-topic-field-reference.md) — CLS topic 字段对照表与应用日志特征
- [field-usage-verification](references/common/field-usage-verification.md) — 字段使用情况验证案例（次级额度查询陷阱与修正流程）
- [feishu-card-schema](references/common/feishu-card-schema.md) — 飞书卡片 data schema(5 字段约束)
- [feishu-card-usage](references/common/feishu-card-usage.md) — 飞书卡片发送流程、chat_id 获取、schema 示例
- [feishu-card-troubleshooting](references/common/feishu-card-troubleshooting.md) — 飞书卡片发送失败排查指南（数据格式错误、chat_id 缺失、URL 编码、ASCII 错误）
- [query-anchor-validation](references/common/query-anchor-validation.md) — 查询锚点校验工具用法
- [workspace-resolution](references/common/workspace-resolution.md) — Workspace 路径解析与项目映射
- [update-target-branch](references/common/update-target-branch.md) — 更新本地代码分支(按环境选分支)
- [trace-dubbo-profile-filter](references/common/trace-dubbo-profile-filter.md) — Dubbo ProfileFilter 全链路追踪
- [efficient-query-pattern](references/common/efficient-query-pattern.md) — 高效查询工作流与 fallback 路径
- [cls-api-architecture](references/common/cls-api-architecture.md) — CLS API 架构总览：端点/鉴权模型/topic 配置/代码路径，回答"日志查询怎么工作的"

### Case Studies

- [nwd-benefit-query-defect-case](references/nwd-benefit-query-defect-case.md) — 你我贷权益查询异常：ID_NOT_FOUND 状态未处理导致 BaseException（2026-08-13）
