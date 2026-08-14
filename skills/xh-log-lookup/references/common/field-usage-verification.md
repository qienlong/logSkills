# 字段使用情况验证案例（2026-08-12）

## 用户问题

"查询一下360、榕树、还呗、洋钱罐贷超模式额度结果查询是否有用到次级额度"

## 错误流程（导致错误结论）

1. 查询：`serviceName:"thor-app-gateway" AND message:"secAmount" AND NOT message:"secAmount=null"`
2. 结果：200 条日志，但分析时发现所有 `secAmount=null`
3. 错误结论：四个渠道均未使用次级额度
4. 发送错误卡片：标题"未使用次级额度"

## 正确流程（修正后）

1. 查询：`serviceName:"thor-app-gateway" AND message:"secAmount"`
2. 结果：200+ 条日志
3. 用 `execute_code` 分析：
   ```python
   # 提取 secAmount 和 creditAmount
   sec_amount_match = re.search(r'"secAmount":(\d+\.?\d*)', message)
   credit_amount_match = re.search(r'"creditAmount":(\d+\.?\d*)', message)
   
   # 统计各渠道（从 loanChannel 字段提取）
   channel_match = re.search(r'"loanChannel":"([^"]+)"', message)
   ```
4. 统计结果：
   - 还呗(huanbeiapi01): 50 条，平均 ¥16,859.82
   - 洋钱罐(yangqgapi01): 34 条，平均 ¥10,552.63
   - 榕树(rongsapi01): 11 条，平均 ¥11,318.18
   - 360(360proapi01): 5 条，平均 ¥12,300.00
   - 360(360zxapi01): 3 条，平均 ¥8,400.00
5. 发送修正卡片：标题"次级额度使用情况（最终结论）"

## 关键教训

### 1. 查询条件陷阱

**错误查询**：
```
serviceName:"thor-app-gateway" 
AND message:"secAmount" 
AND NOT message:"secAmount=null"
```

问题：`NOT message:"secAmount=null"` 排除了所有包含字符串 `"secAmount=null"` 的日志，但如果字段值确实为 null，查询会返回 0。

**正确查询**：
```
serviceName:"thor-app-gateway" 
AND message:"secAmount"
```

然后用代码过滤：
```python
# 从 JSON 中解析字段值
import json, re
match = re.search(r'"secAmount":(\d+\.?\d*|null)', message)
value = match.group(1) if match else None
```

### 2. 验证流程

当查询条件包含 `NOT` 子句导致 0 命中时：

1. **第一步**：去掉 `NOT` 条件重查
2. **第二步**：分析返回数据，提取目标字段
3. **第三步**：统计有值/无值比例，而非仅看 null 占比
4. **第四步**：按渠道分组统计（若有多个 channelCode）

### 3. 修正卡片规范

当发现结论有误时：

- ✅ 立即发送修正卡片，标题标注"（修正）"或"（最终结论）"
- ✅ 包含完整统计数据和样例
- ✅ 说明修正原因："初查询条件过严导致 0 命中被误读"
- ❌ 不要等待用户确认再修正
- ❌ 不要仅输出文本说明，必须发新卡片

### 4. 历史会话参考

使用 `session_search` 查看类似问题的历史分析：

```python
session_search(query="贷超模式 次级额度", limit=3)
```

发现历史会话中已有正确分析方法，应先参考避免重复犯错。

## 字段提取正则模式

### JSON 字段提取

```python
# 字段有值
r'"fieldName":(\d+\.?\d*)'

# 字段为 null
r'"fieldName":null'

# 字段为字符串
r'"fieldName":"([^"]*)"'

# 组合匹配（值或 null）
r'"fieldName":(\d+\.?\d*|null)'
```

### 渠道提取

```python
# 从 loanChannel 字段提取渠道代码
channel_match = re.search(r'"loanChannel":"([^"]+)"', message)
channel = channel_match.group(1) if channel_match else 'unknown'
```

## 适用场景

此模式适用于以下查询：

- 检查某个字段是否存在且有值
- 统计字段使用率（有值/无值比例）
- 按渠道分组统计字段分布
- 验证 API 返回字段是否包含业务所需数据